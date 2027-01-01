"""Unit suite for the runner's judge sweep: its command, its samples, and its contract."""

import errno
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

import run_eval
from records.judge_verdict import FACET_QUESTIONS, INVENTORIES
from run_eval import (
    EVALS,
    JUDGE_FACETS,
    do_judge_runs,
    judge_argv,
    load_config,
)

from tests.folders import a_folder
from tests.support import (
    FEATURE_TASK_ID,
    PAGED_TASK_ID,
    SOME_MODEL,
    SOME_PROMPT,
    UNMEASURED_VERSION,
)

SOME_VERSION_LABEL = "v0.2.0"
A_DEV_LABEL = "dev-0123abcd-dirty"


class JudgeArgv(unittest.TestCase):
    def test_the_host_executor_invokes_the_cli_directly(self) -> None:
        argv = judge_argv(SOME_PROMPT, SOME_MODEL, use_claude_dev=False)
        self.assertEqual(argv[0], "claude")
        self.assertNotIn("--dangerously-skip-permissions", argv)

    def test_the_container_executor_wraps_the_same_claude_args(self) -> None:
        argv = judge_argv(SOME_PROMPT, SOME_MODEL, use_claude_dev=True)
        self.assertEqual(argv[:2], ["claude-dev", "--"])
        self.assertIn("--dangerously-skip-permissions", argv)
        self.assertIn(SOME_PROMPT, argv)


class VerdictRecord(unittest.TestCase):
    def test_a_facets_score_is_the_middle_reading(self) -> None:
        samples = [dict.fromkeys(JUDGE_FACETS, score) for score in (5.0, 1.0, 4.0)]

        record = run_eval.verdict_record(load_config().judge, samples, 0, 1.0)

        self.assertEqual(record["median"], dict.fromkeys(JUDGE_FACETS, 4.0))


class JudgeCall(unittest.TestCase):
    """One judgment of a recorded patch, with no judge process started."""

    A_SMALL_BOUND = 10

    def setUp(self) -> None:
        out = a_folder(self)
        (out / "change.patch").write_text(
            "diff --git a/src/A.java b/src/A.java\n+class A {}\n", encoding="utf-8"
        )
        self.judge = run_eval.JudgeInput(
            cfg=load_config(),
            task_prompt=SOME_PROMPT,
            brief_repo=out,
            brief_commit="0" * 40,
            out_dir=out,
            log=out / "run.log",
        )

    def test_a_prompt_past_the_bound_is_recorded_as_unjudged(self) -> None:
        no_output = SimpleNamespace(returncode=1, stdout="", stderr="")

        with (
            mock.patch.object(run_eval, "MAX_JUDGE_PROMPT_BYTES", self.A_SMALL_BOUND),
            mock.patch.object(run_eval, "sh", return_value=no_output),
        ):
            record = run_eval.run_judge(self.judge, use_claude_dev=True)

        assert record is not None
        self.assertEqual(
            (record["samples"], record["error"]), ([], run_eval.PROMPT_OVER_BOUND)
        )

    def test_a_judge_that_cannot_be_started_gives_no_sample(self) -> None:
        session = run_eval._JudgeSession(["claude"], self.judge.out_dir, {})
        too_long = OSError(errno.E2BIG, "Argument list too long")

        with mock.patch.object(run_eval, "sh", side_effect=too_long):
            sample = run_eval._judge_sample(self.judge, session, 0)

        self.assertEqual(sample, (None, 0.0))


class JudgeRuns(unittest.TestCase):
    """The post-hoc judge sweep over recorded run folders."""

    EPOCH = "a" * 40

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.runs = Path(holder.name)
        self.cfg = load_config()
        self.calls: list[tuple[Any, ...]] = []

    def record(
        self,
        name: str,
        *,
        judged: bool = False,
        status: str = "complete",
        kind: str = "feature",
    ) -> Path:
        out = self.runs / SOME_VERSION_LABEL / name
        out.mkdir(parents=True)
        result: dict[str, Any] = {"status": status}
        if judged:
            result["quality_judge"] = {"samples": [{"design_fit": 3}], "median": {}}
        (out / "result.json").write_text(json.dumps(result), encoding="utf-8")
        (out / "manifest.json").write_text(
            json.dumps(
                {
                    "prompt": SOME_PROMPT,
                    "sut": {"sha": self.EPOCH},
                    "task": {"id": FEATURE_TASK_ID, "kind": kind},
                }
            ),
            encoding="utf-8",
        )
        (out / "change.patch").write_text("diff --git\n", encoding="utf-8")
        return out

    def invoke(
        self,
        verdict: dict[str, Any] | None,
        *,
        epoch_in_clone: bool = True,
        scope: run_eval.JudgeScope = run_eval.ALL_RUNS,
    ) -> int:
        def fake_judge(*args: Any, **_kwargs: Any) -> dict[str, Any] | None:
            self.calls.append(args)
            return dict(verdict) if verdict is not None else None

        def fake_sh(*_args: Any, **_kwargs: Any) -> Any:
            return SimpleNamespace(returncode=0 if epoch_in_clone else 1)

        real_judge, real_sh = run_eval.run_judge, run_eval.sh
        run_eval.run_judge, run_eval.sh = fake_judge, fake_sh  # type: ignore[assignment]
        self.addCleanup(setattr, run_eval, "run_judge", real_judge)
        self.addCleanup(setattr, run_eval, "sh", real_sh)
        with redirect_stdout(io.StringIO()):
            return do_judge_runs(self.cfg, runs_dir=self.runs, scope=scope)

    @staticmethod
    def verdict(**overrides: Any) -> dict[str, Any]:
        base: dict[str, Any] = {
            "median": dict.fromkeys(JUDGE_FACETS, 3),
            "cost_usd": 1.0,
        }
        base.update(overrides)
        return base

    def result_of(self, out: Path) -> dict[str, Any]:
        payload = json.loads((out / "result.json").read_text(encoding="utf-8"))
        assert isinstance(payload, dict)
        return payload

    def scored_by(self, name: str, model: str) -> Path:
        out = self.record(name, judged=True)
        payload = self.result_of(out)
        payload["quality_judge"] |= {
            "model": model,
            "rubric": self.cfg.judge.rubric.name,
        }
        (out / "result.json").write_text(json.dumps(payload), encoding="utf-8")
        return out

    def test_a_patch_too_large_to_judge_records_its_error_and_fails_no_sweep(
        self,
    ) -> None:
        out = self.record("r1")
        unjudged = {"samples": [], "error": run_eval.PROMPT_OVER_BOUND, "cost_usd": 0.0}

        code = self.invoke(unjudged)

        self.assertEqual(code, 0)
        self.assertEqual(
            self.result_of(out)["quality_judge"]["error"], run_eval.PROMPT_OVER_BOUND
        )

    def test_a_run_on_another_tool_is_judged(self) -> None:
        out = self.record("r1")
        manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        manifest["tool"] = "codex"
        (out / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

        self.invoke(self.verdict())

        self.assertTrue(self.result_of(out)["quality_judge"]["post_hoc"])

    def test_another_judges_score_stays_unless_asked(self) -> None:
        self.scored_by("r1", SOME_MODEL)

        self.invoke(self.verdict())

        self.assertEqual(self.calls, [])

    def test_a_rejudge_replaces_another_judges_score_alone(self) -> None:
        replaced = self.scored_by("r1", SOME_MODEL)
        kept = self.scored_by("r2", self.cfg.judge.model)

        self.invoke(self.verdict(), scope=run_eval.JudgeScope(rejudge=True))

        self.assertTrue(self.result_of(replaced)["quality_judge"]["post_hoc"])
        self.assertNotIn("post_hoc", self.result_of(kept)["quality_judge"])

    def test_a_rejudge_keeps_the_verdict_it_replaces(self) -> None:
        replaced = self.scored_by("r1", SOME_MODEL)
        payload = self.result_of(replaced)
        before, oldest = payload["quality_judge"], {"model": "the-first-judge"}
        payload["earlier_quality_judges"] = [oldest]
        (replaced / "result.json").write_text(json.dumps(payload), encoding="utf-8")

        self.invoke(self.verdict(), scope=run_eval.JudgeScope(rejudge=True))

        self.assertEqual(
            self.result_of(replaced)["earlier_quality_judges"], [oldest, before]
        )

    def test_a_rejudge_with_a_lost_sample_leaves_the_recorded_score(self) -> None:
        scored = self.scored_by("r1", SOME_MODEL)
        before = self.result_of(scored)
        partial = self.verdict(samples=[{}], samples_requested=3)

        failures = self.invoke(partial, scope=run_eval.JudgeScope(rejudge=True))

        self.assertEqual(self.result_of(scored), before)
        self.assertNotEqual(failures, 0)

    def test_a_failed_rejudge_keeps_the_recorded_score(self) -> None:
        out = self.scored_by("r1", SOME_MODEL)

        code = self.invoke(
            self.verdict(error="no parsable samples"),
            scope=run_eval.JudgeScope(rejudge=True),
        )

        self.assertEqual(code, 1)
        self.assertEqual(self.result_of(out)["quality_judge"]["model"], SOME_MODEL)

    def test_only_unjudged_complete_runs_are_judged(self) -> None:
        already = self.record("r1", judged=True)
        self.record("r2", status="timeout")
        fresh = self.record("r3")
        code = self.invoke(self.verdict())
        self.assertEqual(code, 0)
        self.assertEqual(len(self.calls), 1)
        self.assertTrue(self.result_of(fresh)["quality_judge"]["post_hoc"])
        self.assertNotIn("post_hoc", self.result_of(already)["quality_judge"])

    def test_the_briefs_read_from_the_sut_clone_at_the_epoch_commit(self) -> None:
        self.record("r1")
        self.invoke(self.verdict())
        (judge,) = self.calls[0]
        self.assertEqual(judge.task_prompt, SOME_PROMPT)
        self.assertEqual(judge.brief_repo, self.cfg.clone)
        self.assertEqual(judge.brief_commit, self.EPOCH)

    def test_a_missing_epoch_commit_fails_and_judges_nothing(self) -> None:
        out = self.record("r1")
        code = self.invoke(self.verdict(), epoch_in_clone=False)
        self.assertEqual(code, 1)
        self.assertEqual(self.calls, [])
        self.assertNotIn("quality_judge", self.result_of(out))

    def test_an_empty_sanitized_patch_leaves_the_record_unwritten(self) -> None:
        out = self.record("r1")
        code = self.invoke(None)
        self.assertEqual(code, 0)
        self.assertNotIn("quality_judge", self.result_of(out))

    def test_version_and_task_filters_scope_the_sweep(self) -> None:
        self.record("r1")
        self.assertEqual(
            self.invoke(
                self.verdict(),
                scope=run_eval.JudgeScope(versions=(UNMEASURED_VERSION,)),
            ),
            0,
        )
        self.assertEqual(self.calls, [])
        self.assertEqual(
            self.invoke(
                self.verdict(), scope=run_eval.JudgeScope(tasks=(PAGED_TASK_ID,))
            ),
            0,
        )
        self.assertEqual(self.calls, [])
        self.invoke(
            self.verdict(),
            scope=run_eval.JudgeScope((SOME_VERSION_LABEL,), (FEATURE_TASK_ID,)),
        )
        self.assertEqual(len(self.calls), 1)

    def test_the_dev_version_covers_the_run_folders_of_every_dev_label(self) -> None:
        dev_runs = run_eval.JudgeScope(versions=("dev",))

        self.assertTrue(dev_runs.covers_version(A_DEV_LABEL))
        self.assertFalse(dev_runs.covers_version(SOME_VERSION_LABEL))

    def test_a_refusal_run_is_never_judged(self) -> None:
        out = self.record("r1", kind="refusal")
        code = self.invoke(self.verdict())
        self.assertEqual(code, 0)
        self.assertEqual(self.calls, [])
        self.assertNotIn("quality_judge", self.result_of(out))

    def test_a_recorded_sampleless_verdict_is_rejudged(self) -> None:
        out = self.record("r1")
        payload = self.result_of(out)
        payload["quality_judge"] = {"samples": [], "error": "no parsable samples"}
        (out / "result.json").write_text(json.dumps(payload), encoding="utf-8")
        code = self.invoke(self.verdict())
        self.assertEqual(code, 0)
        self.assertEqual(len(self.calls), 1)
        self.assertNotIn("error", self.result_of(out)["quality_judge"])

    def test_a_sampleless_verdict_still_lands_and_reports_failure(self) -> None:
        out = self.record("r1")
        code = self.invoke(self.verdict(error="no parsable samples", cost_usd=0.0))
        self.assertEqual(code, 1)
        self.assertTrue(self.result_of(out)["quality_judge"]["post_hoc"])


class JudgeContract(unittest.TestCase):
    def test_the_pinned_rubric_output_contract_carries_every_runner_facet(self) -> None:
        rubric = load_config().judge.rubric.read_text(encoding="utf-8")
        contract = json.loads(rubric.rsplit("```json", 1)[1].split("```")[0])

        self.assertEqual(
            {facet: tuple(contract[facet]) for facet in JUDGE_FACETS}, FACET_QUESTIONS
        )
        self.assertEqual(set(contract), {*FACET_QUESTIONS, *INVENTORIES})

    def test_the_pinned_rubric_exists_inside_the_bench(self) -> None:
        rubric = load_config().judge.rubric.resolve()
        self.assertTrue(rubric.is_file())
        self.assertEqual(rubric.parent, (EVALS / "judge").resolve())


if __name__ == "__main__":
    unittest.main()
