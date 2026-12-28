#!/usr/bin/env python3
"""Tests for agent_dev_profiles: the per-tool facts, their serialization, and the contracts with each command."""

import dataclasses
import json
import pathlib
import re
import subprocess
import tomllib
import typing
import unittest

import agent_dev_config as c
import agent_dev_profiles as p

from tests.support import (
    SOME_DOMAIN,
    SOME_MODEL_TAG,
    SOME_OPUS_PIN,
    SOME_OTHER_MODEL_TAG,
    SOME_RO,
    SOME_RW,
    SOME_SONNET_PIN,
)

TOOLS_DIR = pathlib.Path(__file__).resolve().parent.parent
ENGINE = TOOLS_DIR / "agent-dev"
DOCKERFILE = TOOLS_DIR / "Dockerfile"
AND_LIST_IN_A_SEMICOLON_LIST = r"(?m)&&.*; \\$"
INSTALLER = TOOLS_DIR / "install.sh"
HARNESS = TOOLS_DIR.parent.parent / "harness"

SOME_HAIKU_PIN = "claude-haiku-4-5"
SOME_HAIKU_MODEL_TAG = "qwen3:4b"
SOME_FABLE_PIN = "claude-fable-5-1[1m]"
PIN_OUTSIDE_THE_FAMILY = "some-other-pin"
UNKNOWN_TOOL = "nonesuch"

# What each client sends, and what a session might try instead. squid matches
# the regex against path plus query, so both lists carry the query.
CLAUDE_ADMITTED_PATHS = (
    "/v1/messages",
    "/v1/messages?beta=true",
    "/v1/messages/count_tokens",
    "/v1/messages/count_tokens?beta=true",
)
CLAUDE_REFUSED_PATHS = (
    "/v1/messagesX",
    "/v1/messages/x",
    "/v1/messages/../api/pull",
    "/v1/messages?/../../api/pull",
    "/v1/messages%3F/../../api/pull",
    "/api/pull",
    "/api/tags",
    "/v1/models",
    "/v1/chat/completions",
    "v1/messages",
    "/",
)
OPENCODE_ADMITTED_PATHS = ("/v1/chat/completions", "/v1/chat/completions?x=1")
OPENCODE_REFUSED_PATHS = (
    "/v1/chat/completionsX",
    "/v1/chat/completions/x",
    "/v1/chat/completions?/../../api/pull",
    "/v1/chat/completions%3F/../../api/pull",
    "/api/pull",
    "/v1/models",
    "/v1/messages",
    "/",
)
# The comment that opens the registry block of every shipped allow-list.
TOOLCHAIN_HEADER = "# the image's toolchains"

# The operations every command's help must document: the verbs and the
# engine's own flags. --ide is documented only where the profile offers it.
VERBS = ("build", "update", "access", "cleanup", "help")
ENGINE_FLAGS = (
    "--rw",
    "--ro",
    "--allow",
    "--open-egress",
    "--allowlist-egress",
    "--ow",
    "--open-weight",
)


def a_config(**overrides) -> c.Config:
    base = c.Config(rw=(SOME_RW,), ro=(SOME_RO,), allow=(SOME_DOMAIN,))
    return dataclasses.replace(base, **overrides)


def an_ow_config(*models: tuple[str, str]) -> c.OpenWeightConfig:
    """Map the given names, or an opus and a sonnet pin; the first is the session's."""
    mapped = models or (
        (SOME_OPUS_PIN, SOME_MODEL_TAG),
        (SOME_SONNET_PIN, SOME_OTHER_MODEL_TAG),
    )
    return c.OpenWeightConfig(models=mapped, model=mapped[0][0])


def toolchain_hosts(command: str) -> set[str]:
    """Collect the hosts a shipped policy lists from its toolchain header to the end of the allow-list."""
    text = (TOOLS_DIR / f"{command}.toml").read_text()
    block = text.partition(TOOLCHAIN_HEADER)[2].partition("\n]")[0]
    return set(re.findall(r'(?m)^\s*"([^"]+)"', block))


def loader_keys() -> set[str]:
    """Collect the profile field names the engine's profile loop has a case arm for."""
    text = ENGINE.read_text().split('PROFILE_TEXT="$(config_py profile)"', 1)[1]
    body = text.split("done <<EOF", 1)[0].split("while IFS= read -r line", 1)[1]
    keys = set()
    for line in body.splitlines():
        match = re.match(r"\s+([A-Z_]+)\)", line)
        if match:
            keys.add(match.group(1))
    return keys


def emitted_keys(profile: p.Profile) -> set[str]:
    return {line.split("=", 1)[0] for line in p.shell_profile(profile).splitlines()}


class ClaudeSettings(unittest.TestCase):
    def test_without_ow_only_the_sandbox_is_declared(self):
        settings = json.loads(p.claude_session_settings(a_config(), open_weight=False))
        self.assertEqual(settings, p.SANDBOX_OFF)

    def test_with_ow_the_endpoint_the_token_and_the_map_ride_in_settings(self):
        # The env block, not the container environment: a settings-file env
        # overrides the process environment, and --settings outranks every
        # project file, so a project cannot point the session elsewhere.
        cfg = a_config(open_weight=an_ow_config())
        settings = json.loads(p.claude_session_settings(cfg, open_weight=True))
        self.assertEqual(settings["sandbox"], p.SANDBOX_OFF["sandbox"])
        self.assertEqual(
            settings["env"],
            {
                "ANTHROPIC_BASE_URL": f"http://proxy:{c.OW_PROXY_PORT}",
                "ANTHROPIC_AUTH_TOKEN": p.CLAUDE_PLACEHOLDER_TOKEN,
                "API_TIMEOUT_MS": str(c.OW_TIMEOUT_MS),
            },
        )
        self.assertEqual(
            settings["modelOverrides"],
            {SOME_OPUS_PIN: SOME_MODEL_TAG, SOME_SONNET_PIN: SOME_OTHER_MODEL_TAG},
        )
        # The root session names a mapped model, or its own name reaches
        # the peer unmapped.
        self.assertEqual(settings["model"], SOME_OPUS_PIN)

    def test_ow_without_a_table_is_refused(self):
        with self.assertRaises(c.ConfigError):
            p.claude_session_settings(a_config(), open_weight=True)


# The top-level keys OpenCode's published config schema accepts that the
# emitter may use; the schema rejects every other top-level key.
OPENCODE_TOP_LEVEL_KEYS = {
    "$schema",
    "update",
    "share",
    "providers",
    "model",
    "agents",
}


class OpenCodeSettings(unittest.TestCase):
    def settings(self, config: c.Config, *, open_weight: bool) -> dict:
        return json.loads(p.opencode_session_settings(config, open_weight=open_weight))

    def test_without_ow_the_update_check_is_off_and_no_provider_is_set(self):
        settings = self.settings(a_config(), open_weight=False)
        self.assertEqual(settings["update"], "disable")
        self.assertEqual(settings["share"], "disabled")
        self.assertNotIn("providers", settings)

    def test_every_top_level_key_is_one_the_schema_accepts(self):
        cfg = a_config(open_weight=an_ow_config())
        for open_weight in (False, True):
            with self.subTest(open_weight=open_weight):
                self.assertLessEqual(
                    set(self.settings(cfg, open_weight=open_weight)),
                    OPENCODE_TOP_LEVEL_KEYS,
                )

    def test_with_ow_the_provider_points_at_the_reverse_port(self):
        cfg = a_config(open_weight=an_ow_config())
        provider = self.settings(cfg, open_weight=True)["providers"][
            p.OPENCODE_PROVIDER
        ]
        self.assertEqual(provider["package"], p.OPENCODE_COMPATIBLE_PACKAGE)
        self.assertEqual(
            provider["settings"],
            {
                "baseURL": f"http://proxy:{c.OW_PROXY_PORT}/v1",
                "apiKey": p.OPENCODE_PLACEHOLDER_KEY,
                "timeout": c.OW_TIMEOUT_MS,
            },
        )

    def test_the_map_keys_the_pins_the_agents_name_and_rewrites_each_id(self):
        cfg = a_config(open_weight=an_ow_config())
        models = self.settings(cfg, open_weight=True)["providers"][p.OPENCODE_PROVIDER][
            "models"
        ]
        self.assertEqual(
            models,
            {
                f"anthropic/{SOME_OPUS_PIN}": {"modelID": SOME_MODEL_TAG},
                f"anthropic/{SOME_SONNET_PIN}": {"modelID": SOME_OTHER_MODEL_TAG},
            },
        )

    def test_the_session_model_is_the_mapped_root_model(self):
        cfg = a_config(open_weight=an_ow_config())
        settings = self.settings(cfg, open_weight=True)
        self.assertEqual(
            settings["model"], f"{p.OPENCODE_PROVIDER}/anthropic/{SOME_OPUS_PIN}"
        )

    def test_the_title_model_is_the_lowest_mapped_tier(self):
        # Title generation runs as the title agent; unpinned it reaches the
        # peer as a model the map does not cover.
        three = an_ow_config(
            (SOME_OPUS_PIN, SOME_MODEL_TAG),
            (SOME_HAIKU_PIN, SOME_HAIKU_MODEL_TAG),
            (SOME_SONNET_PIN, SOME_OTHER_MODEL_TAG),
        )
        settings = self.settings(a_config(open_weight=three), open_weight=True)
        self.assertEqual(
            settings["agents"]["title"]["model"],
            f"{p.OPENCODE_PROVIDER}/anthropic/{SOME_HAIKU_PIN}",
        )

    def test_a_name_outside_the_claude_family_never_becomes_the_title_model(self):
        mixed = an_ow_config(
            (SOME_OPUS_PIN, SOME_MODEL_TAG),
            (PIN_OUTSIDE_THE_FAMILY, SOME_HAIKU_MODEL_TAG),
        )
        settings = self.settings(a_config(open_weight=mixed), open_weight=True)
        self.assertEqual(settings["agents"]["title"]["model"], settings["model"])

    def test_a_single_mapped_model_serves_both_roles(self):
        one = an_ow_config((SOME_OPUS_PIN, SOME_MODEL_TAG))
        settings = self.settings(a_config(open_weight=one), open_weight=True)
        self.assertEqual(settings["agents"]["title"]["model"], settings["model"])

    def test_a_map_with_no_family_name_gives_the_title_role_to_the_session_model(self):
        other = an_ow_config((PIN_OUTSIDE_THE_FAMILY, SOME_HAIKU_MODEL_TAG))
        settings = self.settings(a_config(open_weight=other), open_weight=True)
        self.assertEqual(
            settings["agents"]["title"]["model"],
            f"{p.OPENCODE_PROVIDER}/anthropic/{PIN_OUTSIDE_THE_FAMILY}",
        )

    def test_ow_without_a_table_is_refused(self):
        with self.assertRaises(c.ConfigError):
            p.opencode_session_settings(a_config(), open_weight=True)


class VibeSettings(unittest.TestCase):
    def variables(self, config: c.Config, *, open_weight: bool) -> dict[str, str]:
        text = p.vibe_session_settings(config, open_weight=open_weight)
        return dict(line.split("=", 1) for line in text.split("\n"))

    def ow_variables(self, *models: tuple[str, str]) -> dict[str, str]:
        cfg = a_config(open_weight=an_ow_config(*models))
        return self.variables(cfg, open_weight=True)

    def test_without_ow_the_update_check_the_flag_fetch_and_mouse_capture_are_off(
        self,
    ):
        self.assertEqual(
            self.variables(a_config(), open_weight=False),
            {
                "VIBE_ENABLE_UPDATE_CHECKS": "false",
                "VIBE_EXPERIMENTS__ENABLE": "false",
                "VIBE_ENABLE_MOUSE_CAPTURE": "false",
            },
        )

    def test_every_line_is_one_vibe_variable_assignment(self):
        cfg = a_config(open_weight=an_ow_config())
        for open_weight in (False, True):
            text = p.vibe_session_settings(cfg, open_weight=open_weight)
            for line in text.split("\n"):
                with self.subTest(open_weight=open_weight, line=line):
                    self.assertRegex(line, r"^VIBE_[A-Z_]+=\S")

    def test_the_document_never_declares_telemetry(self):
        # The engine declares telemetry off from the profile, and the policy's
        # [telemetry] table lifts that; a copy here could not be lifted.
        cfg = a_config(open_weight=an_ow_config())
        for open_weight in (False, True):
            with self.subTest(open_weight=open_weight):
                self.assertNotIn(
                    "VIBE_ENABLE_TELEMETRY",
                    self.variables(cfg, open_weight=open_weight),
                )
        self.assertEqual(p.VIBE.telemetry_off, "VIBE_ENABLE_TELEMETRY=false")

    def test_with_ow_one_keyless_generic_provider_points_at_the_reverse_port(self):
        providers = json.loads(self.ow_variables()["VIBE_PROVIDERS"])
        self.assertEqual(
            providers,
            [
                {
                    "name": p.VIBE_OW_PROVIDER,
                    "api_base": f"http://proxy:{c.OW_PROXY_PORT}/v1",
                    "api_key_env_var": "",
                    "backend": "generic",
                }
            ],
        )

    def test_the_reverse_port_address_is_the_one_opencode_is_given(self):
        cfg = a_config(open_weight=an_ow_config())
        opencode = json.loads(p.opencode_session_settings(cfg, open_weight=True))
        base_url = opencode["providers"][p.OPENCODE_PROVIDER]["settings"]["baseURL"]
        providers = json.loads(self.variables(cfg, open_weight=True)["VIBE_PROVIDERS"])
        self.assertEqual(providers[0]["api_base"], base_url)

    def test_each_mapped_alias_is_served_by_the_peer_under_its_tag(self):
        models = json.loads(self.ow_variables()["VIBE_MODELS"])
        self.assertEqual(
            models,
            {
                SOME_OPUS_PIN: {
                    "name": SOME_MODEL_TAG,
                    "provider": p.VIBE_OW_PROVIDER,
                    "alias": SOME_OPUS_PIN,
                },
                SOME_SONNET_PIN: {
                    "name": SOME_OTHER_MODEL_TAG,
                    "provider": p.VIBE_OW_PROVIDER,
                    "alias": SOME_SONNET_PIN,
                },
            },
        )

    def test_the_active_model_is_the_mapped_root_model(self):
        variables = self.ow_variables(
            (SOME_SONNET_PIN, SOME_OTHER_MODEL_TAG), (SOME_OPUS_PIN, SOME_MODEL_TAG)
        )
        self.assertEqual(variables["VIBE_ACTIVE_MODEL"], SOME_SONNET_PIN)

    def test_with_ow_the_catalog_is_off_and_the_timeout_is_the_shared_one(self):
        variables = self.ow_variables()
        self.assertEqual(variables["VIBE_ENABLE_MODEL_CATALOG"], "false")
        self.assertEqual(
            float(variables["VIBE_API_TIMEOUT"]) * 1000, float(c.OW_TIMEOUT_MS)
        )

    def test_ow_without_a_table_is_refused(self):
        with self.assertRaises(c.ConfigError):
            p.vibe_session_settings(a_config(), open_weight=True)

    def test_a_root_model_name_with_a_line_feed_is_refused(self):
        # The prepare step splits the document on line feeds, so the second
        # half would be exported as a variable of its own.
        cfg = a_config(open_weight=an_ow_config(("a\nVIBE_ENABLE_TELEMETRY=true", "t")))
        with self.assertRaises(c.ConfigError):
            p.vibe_session_settings(cfg, open_weight=True)

    def test_a_tag_with_a_line_feed_stays_inside_its_json_value(self):
        variables = self.ow_variables((SOME_OPUS_PIN, "t\nVIBE_X=1"))
        self.assertNotIn("VIBE_X", variables)
        models = json.loads(variables["VIBE_MODELS"])
        self.assertEqual(models[SOME_OPUS_PIN]["name"], "t\nVIBE_X=1")


class CodexSettings(unittest.TestCase):
    def settings(self, config: c.Config) -> dict:
        return tomllib.loads(p.codex_session_settings(config, open_weight=False))

    def test_every_launch_declares_the_update_check_the_daemon_and_telemetry_off(
        self,
    ):
        self.assertEqual(
            self.settings(a_config()),
            {
                "check_for_update_on_startup": False,
                "cli_auth_credentials_store": "file",
                "approvals_reviewer": "auto_review",
                "features": {"daemon_auto_start": False, "daemon_updates": False},
                "analytics": {"enabled": False},
                "feedback": {"enabled": False},
            },
        )

    def test_the_policys_telemetry_switch_lifts_both_declarations_and_nothing_else(
        self,
    ):
        declared = self.settings(a_config())
        lifted = self.settings(a_config(telemetry=True))
        self.assertEqual(set(declared) - set(lifted), {"analytics", "feedback"})
        self.assertEqual(lifted, {k: v for k, v in declared.items() if k in lifted})

    def test_the_document_never_turns_a_switch_on(self):
        # A table written as `enabled = true` would upload from a session
        # whose intake hosts the operator allowed for another reason.
        for telemetry in (False, True):
            text = p.codex_session_settings(
                a_config(telemetry=telemetry), open_weight=False
            )
            with self.subTest(telemetry=telemetry):
                self.assertNotIn("= true", text)

    def test_the_document_names_no_provider_and_no_base_url(self):
        # A provider entry here would reach a host the allow-list never named.
        settings = self.settings(a_config(open_weight=an_ow_config()))
        self.assertFalse(
            {"model_provider", "model_providers", "openai_base_url"} & set(settings)
        )

    def test_a_string_value_is_written_as_a_quoted_toml_string(self):
        text = p._toml_table("t", {"key": 'a "quoted" \\ value'})
        self.assertEqual(tomllib.loads(text), {"t": {"key": 'a "quoted" \\ value'}})


class CodexShape(unittest.TestCase):
    """What crosses from the host's ~/.codex is named, read-only, and holds no login or session."""

    def root(self, path: str) -> p.StateRoot:
        return next(root for root in p.CODEX.roots if root.path == path)

    def test_nothing_is_shared_read_write(self):
        for root in p.CODEX.roots:
            with self.subTest(root=root.path):
                self.assertEqual(root.share_rw_dirs, ())
                self.assertEqual(root.share_rw_files, ())
                self.assertEqual(root.project_dir, "")

    def test_exactly_three_names_cross_from_the_codex_home(self):
        # Everything else stays private: the login, the sessions, and
        # config.toml, which Codex replaces by a rename a single-file mount
        # refuses. Codex writes inside plugins, skills and rules, and a
        # read-only mount would fail each of those writes.
        self.assertEqual(
            self.root(".codex").share_ro, ("AGENTS.md", "hooks.json", "themes")
        )

    def test_the_codex_home_is_per_project_and_the_agents_home_per_run(self):
        self.assertEqual(self.root(".codex").lifetime, "project")
        self.assertEqual(self.root(".agents").lifetime, "run")
        self.assertEqual(self.root(".agents").share_ro, ("skills",))

    def test_both_homes_the_hosts_codex_loads_from_are_protected(self):
        self.assertEqual(set(p.CODEX.protected), {".codex", ".agents"})

    def run_prepare(self, *arguments: str) -> str:
        """Run the prepare step with the host's sh and `echo` standing in for codex."""
        result = subprocess.run(
            ["sh", "-c", p.CODEX.prepare, "sh", "echo", *arguments],
            env={"PATH": "/usr/bin:/bin"},
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
        return result.stdout

    def test_the_prepare_step_puts_the_daemon_switch_first_and_keeps_every_argument(
        self,
    ):
        self.assertEqual(
            self.run_prepare("exec", "two words", "*"),
            "--no-daemon exec two words *\n",
        )


class VibeStateShape(unittest.TestCase):
    """What crosses from the host's ~/.vibe is named, read-only, and holds no secret or session."""

    def root(self, path: str) -> p.StateRoot:
        return next(root for root in p.VIBE.roots if root.path == path)

    def test_nothing_is_shared_read_write(self):
        for root in p.VIBE.roots:
            with self.subTest(root=root.path):
                self.assertEqual(root.share_rw_dirs, ())
                self.assertEqual(root.share_rw_files, ())
                self.assertEqual(root.project_dir, "")

    def test_exactly_eight_names_cross_from_the_vibe_home(self):
        # Everything else stays private: the key, the trust file, the sessions
        # and config.toml, which Vibe saves by a rename a single-file mount
        # refuses.
        self.assertEqual(
            self.root(".vibe").share_ro,
            (
                "AGENTS.md",
                "agents",
                "hooks",
                "hooks.toml",
                "plugins",
                "prompts",
                "skills",
                "skills.toml",
            ),
        )

    def test_the_vibe_home_is_per_project_and_the_agents_home_per_run(self):
        self.assertEqual(self.root(".vibe").lifetime, "project")
        self.assertEqual(self.root(".agents").lifetime, "run")
        self.assertEqual(self.root(".agents").share_ro, ("skills",))

    def test_both_homes_the_hosts_vibe_loads_from_are_protected(self):
        self.assertEqual(set(p.VIBE.protected), {".vibe", ".agents"})

    def test_the_key_lives_in_the_shadow_so_no_store_is_relocated(self):
        self.assertEqual(
            (p.VIBE.credential_env, p.VIBE.credential_ow_path, p.VIBE.credential_file),
            ("", "", ""),
        )

    def test_the_settings_variable_is_the_one_the_prepare_step_reads(self):
        self.assertEqual(p.VIBE.settings_env, p.VIBE_SETTINGS_ENV)
        self.assertIn(f"for line in ${p.VIBE_SETTINGS_ENV};", p.VIBE.prepare)
        self.assertTrue(p.VIBE.prepare.rstrip().endswith('exec "$@"'))


class PinnedNameRank(unittest.TestCase):
    def test_names_sort_by_family_tier_and_a_name_outside_the_family_sorts_last(self):
        unordered = [
            SOME_HAIKU_PIN,
            PIN_OUTSIDE_THE_FAMILY,
            SOME_FABLE_PIN,
            SOME_SONNET_PIN,
            SOME_OPUS_PIN,
        ]
        self.assertEqual(
            sorted(unordered, key=p.name_rank),
            [
                SOME_FABLE_PIN,
                SOME_OPUS_PIN,
                SOME_SONNET_PIN,
                SOME_HAIKU_PIN,
                PIN_OUTSIDE_THE_FAMILY,
            ],
        )


class InferencePath(unittest.TestCase):
    """Each profile's regex, matched as squid matches it: unanchored search over path plus query."""

    def test_the_claude_shape_is_the_messages_endpoint_and_its_token_count(self):
        pattern = re.compile(p.CLAUDE.inference_path_regex)
        for admitted in CLAUDE_ADMITTED_PATHS:
            with self.subTest(path=admitted):
                self.assertIsNotNone(pattern.search(admitted))
        for refused in CLAUDE_REFUSED_PATHS:
            with self.subTest(path=refused):
                self.assertIsNone(pattern.search(refused))

    def test_the_opencode_shape_is_the_chat_endpoint_only(self):
        pattern = re.compile(p.OPENCODE.inference_path_regex)
        for admitted in OPENCODE_ADMITTED_PATHS:
            with self.subTest(path=admitted):
                self.assertIsNotNone(pattern.search(admitted))
        for refused in OPENCODE_REFUSED_PATHS:
            with self.subTest(path=refused):
                self.assertIsNone(pattern.search(refused))

    def test_every_shape_a_profile_names_is_anchored_at_both_ends(self):
        # An unanchored shape would admit the model-management paths.
        for name, profile in p.PROFILES.items():
            if not profile.inference_path_regex:
                continue
            with self.subTest(profile=name):
                self.assertTrue(profile.inference_path_regex.startswith("^/"))
                self.assertTrue(profile.inference_path_regex.endswith("$"))

    def test_only_codex_links_its_login_and_the_other_tools_keep_their_store(self):
        # A link on another tool would mount its key directory into sessions.
        links = {name: profile.credential_link for name, profile in p.PROFILES.items()}
        self.assertEqual(
            links,
            {"claude": "", "opencode": "", "vibe": "", "codex": ".codex/auth.json"},
        )
        self.assertEqual(p.CLAUDE.credential_env, "CLAUDE_SECURESTORAGE_CONFIG_DIR")

    def test_a_login_link_outside_a_project_root_is_refused(self):
        # The launcher writes the link into a shadow it created itself.
        for link in (".agents/auth.json", ".codex/sub/auth.json", ".codex/other"):
            with self.subTest(link=link):
                broken = dataclasses.replace(p.CODEX, credential_link=link)
                with self.assertRaises(c.ConfigError):
                    p.shell_profile(broken)

    def test_a_profile_with_a_held_key_and_a_login_link_is_refused(self):
        # The key store is the directory the link mounts read-write.
        broken = dataclasses.replace(p.CODEX, key_env="SOME_API_KEY")
        with self.assertRaises(c.ConfigError):
            p.shell_profile(broken)

    def test_a_profile_names_a_whole_request_shape_or_none(self):
        # The engine refuses --ow on the short name and the reader refuses the
        # table on the regex: one field set alone would let one of the two pass.
        for name, profile in p.PROFILES.items():
            shape = (
                profile.inference_path_regex,
                profile.inference_allow,
                profile.inference_short,
            )
            with self.subTest(profile=name):
                self.assertEqual(len({bool(field) for field in shape}), 1, shape)

    def test_the_vibe_shape_is_the_chat_endpoint_only(self):
        # Vibe's generic backend posts the same OpenAI-style request.
        pattern = re.compile(p.VIBE.inference_path_regex)
        for admitted in OPENCODE_ADMITTED_PATHS:
            with self.subTest(path=admitted):
                self.assertIsNotNone(pattern.search(admitted))
        for refused in OPENCODE_REFUSED_PATHS:
            with self.subTest(path=refused):
                self.assertIsNone(pattern.search(refused))


class StateRootShape(unittest.TestCase):
    def test_the_engine_has_an_arm_for_every_lifetime(self):
        engine = ENGINE.read_text()
        for lifetime in typing.get_args(p.Lifetime):
            with self.subTest(lifetime=lifetime):
                self.assertRegex(engine, rf"(?m)^\s+{lifetime}\)\s+SHADOW=")

    def test_no_root_sits_inside_another_root(self):
        # The engine gives each nested root's parents their own tmpfs; a root
        # that was also another root's parent would be mounted twice.
        for name, profile in p.PROFILES.items():
            paths = [root.path for root in profile.roots]
            for path in paths:
                with self.subTest(profile=name, root=path):
                    self.assertFalse(
                        [other for other in paths if other.startswith(path + "/")]
                    )

    def test_the_root_record_carries_its_lifetime(self):
        lines = p.shell_profile(p.OPENCODE).splitlines()
        self.assertIn("ROOT=.local/share/opencode|opencode-data||project", lines)
        self.assertIn("ROOT=.config/opencode|opencode-config||run", lines)


class FencesInTheShellView(unittest.TestCase):
    """Each tool's fences must know every tool's host config and every other tool's command."""

    def lines(self, profile: p.Profile, key: str) -> list[str]:
        return [
            line.split("=", 1)[1]
            for line in p.shell_profile(profile).splitlines()
            if line.startswith(key + "=")
        ]

    def test_each_profile_names_the_others_commands_and_never_its_own(self):
        for name, profile in p.PROFILES.items():
            expected = sorted(o.command for n, o in p.PROFILES.items() if n != name)
            with self.subTest(profile=name):
                self.assertEqual(sorted(self.lines(profile, "OTHER_COMMAND")), expected)

    def test_every_profile_lists_every_tools_protected_paths(self):
        everything = {
            path for profile in p.PROFILES.values() for path in profile.protected
        }
        for name, profile in p.PROFILES.items():
            with self.subTest(profile=name):
                listed = [
                    line.split("|")[0] for line in self.lines(profile, "PROTECTED")
                ]
                self.assertEqual(sorted(listed), sorted(everything))

    def test_a_path_names_its_own_tools_binary_first_then_the_tool_that_reads_it(self):
        # ~/.claude is protected by both tools: each names its own binary for it.
        self.assertIn(".claude|claude", self.lines(p.CLAUDE, "PROTECTED"))
        self.assertIn(".claude|opencode", self.lines(p.OPENCODE, "PROTECTED"))
        self.assertIn(".config/opencode|opencode", self.lines(p.CLAUDE, "PROTECTED"))


class OpenCodeImageStage(unittest.TestCase):
    """The opencode stage runs package scripts, and the proxy starts from the same image."""

    def stage(self) -> str:
        text = DOCKERFILE.read_text().split("FROM base AS opencode\n", 1)[1]
        return re.split(r"(?m)^FROM ", text, maxsplit=1)[0]

    def instructions(self) -> list[str]:
        return [
            line for line in self.stage().splitlines() if re.match(r"[A-Z]+ ", line)
        ]

    def test_no_npm_install_runs_as_root(self):
        user = "root"
        for line in self.stage().splitlines():
            if line.startswith("USER "):
                user = line.split()[1]
            if "npm install" in line and not line.lstrip().startswith("#"):
                self.assertEqual(user, "dev", line)

    def test_the_package_directory_joins_path_last(self):
        # First on PATH, a package could shadow squid in the proxy container.
        paths = [line for line in self.instructions() if line.startswith("ENV PATH=")]
        self.assertEqual(paths, ['ENV PATH="${PATH}:/opt/opencode/bin"'])

    def test_the_shipped_default_is_the_major_line_the_profile_was_read_on(self):
        # A new major could drop the settings variable, the service switch or
        # the state directories unnoticed, so a build never floats across one.
        self.assertEqual(p.OPENCODE.default_version, p.OPENCODE_MAJOR)
        self.assertRegex(p.OPENCODE_MAJOR, r"^[0-9]+$")

    def test_the_stage_hands_the_version_to_npm_as_a_range(self):
        # npm reads a bare major as a range and installs its newest release.
        self.assertIn('"@opencode/cli@${OPENCODE_VERSION}"', self.stage())

    def test_the_stage_installs_one_package_and_no_seed(self):
        self.assertEqual(self.stage().count("npm install "), 1)
        self.assertNotIn("opencode-seed", self.stage())

    def test_the_prepare_step_switches_the_shared_service_off_then_runs_the_command(
        self,
    ):
        self.assertIn("opencode service set disabled true", p.OPENCODE.prepare)
        self.assertTrue(p.OPENCODE.prepare.rstrip().endswith('exec "$@"'))

    def test_the_prepare_step_declares_mouse_capture_off_for_the_client(self):
        # With capture on, the terminal's own selection and copy do not work.
        self.assertEqual(json.loads(p.OPENCODE_CLIENT_SETTINGS), {"mouse": False})
        self.assertIn(
            f"export OPENCODE_CLI_CONFIG_CONTENT='{p.OPENCODE_CLIENT_SETTINGS}'; ",
            p.OPENCODE.prepare,
        )


class CodexImageStage(unittest.TestCase):
    """The codex stage installs from the npm registry, and the proxy starts from the same image."""

    def stage(self) -> str:
        text = DOCKERFILE.read_text().split("FROM base AS codex\n", 1)[1]
        return re.split(r"(?m)^FROM ", text, maxsplit=1)[0]

    def commands(self) -> list[str]:
        return [
            line
            for line in self.stage().replace("\\\n", " ").splitlines()
            if not line.lstrip().startswith("#")
        ]

    def test_the_one_npm_install_runs_unprivileged_and_runs_no_package_script(self):
        user = "root"
        installs = []
        for line in self.commands():
            if line.startswith("USER "):
                user = line.split()[1]
            if "npm install" in line:
                installs.append(line)
                self.assertEqual(user, "dev", line)
        self.assertEqual(len(installs), 1)
        self.assertIn(" --ignore-scripts ", installs[0])

    def test_the_package_directory_joins_path_last(self):
        # First on PATH, a package could shadow squid in the proxy container.
        paths = [line for line in self.commands() if line.startswith("ENV PATH=")]
        self.assertEqual(paths, ['ENV PATH="${PATH}:/opt/codex/bin"'])

    def version_runs(self) -> list[str]:
        return re.findall(
            r'HOME="\$smoke" codex ([^;]*)--version', "\n".join(self.commands())
        )

    def test_the_stage_hands_the_version_to_npm_as_a_range(self):
        # npm reads a tag as that release and a bare minor as a range.
        self.assertIn('"@openai/codex@${CODEX_VERSION}"', self.stage())

    def test_the_shipped_default_floats_on_the_newest_release(self):
        # Codex has no major line to hold; the version run is the backstop.
        self.assertEqual(p.CODEX.default_version, p.CODEX_DEFAULT_VERSION)
        self.assertEqual(p.CODEX_DEFAULT_VERSION, "latest")

    def test_the_build_runs_the_installed_command_and_one_control(self):
        # With package scripts off, the version run is what proves the
        # platform binary arrived.
        self.assertEqual(len(self.version_runs()), 2)

    def test_the_build_fails_when_an_unknown_option_is_accepted(self):
        # The flag check holds only while Codex refuses what it does not
        # know, so each build proves that on the release it installed.
        self.assertIn(
            'if HOME="$smoke" codex --agent-dev-no-such-option --version; then',
            self.stage(),
        )

    def test_the_version_run_passes_every_flag_the_launcher_adds(self):
        # Codex refuses an option or a value it does not know, so a release
        # that drops one of these fails the build.
        flags, _ = self.version_runs()
        injected = [
            flag for default in p.CODEX_PERMISSION_DEFAULT for flag in default.flags
        ]
        self.assertEqual(flags.split(), ["--no-daemon", *injected])
        self.assertIn(' --no-daemon "$@"', p.CODEX_PREPARE)

    def test_no_download_is_handed_to_an_interpreter(self):
        for line in self.commands():
            with self.subTest(line=line[:60]):
                self.assertNotRegex(line, r"\b(curl|wget)\b")

    def test_the_settings_directory_exists_and_belongs_to_root(self):
        # The engine would create a missing mount point too; a directory the
        # dev account owned would be the one case a build could get wrong.
        directory = p.CODEX.settings_mount.rsplit("/", 1)[0]
        made = [line for line in self.commands() if f" {directory}" in line]
        self.assertEqual(len(made), 1, made)
        root_part = made[0].split("&&")[-1]
        self.assertIn(f"install -d -m 0755 {directory}", root_part)
        self.assertNotIn("-o dev", root_part)
        self.assertLess(
            self.commands().index(made[0]), self.commands().index("USER dev")
        )

    def test_the_stage_ends_as_the_unprivileged_account(self):
        users = [
            line.split()[1] for line in self.commands() if line.startswith("USER ")
        ]
        self.assertEqual(users[-1:], ["dev"])


class VibeImageStage(unittest.TestCase):
    """The vibe stage may run package build scripts, and the proxy starts from the same image."""

    def stage(self) -> str:
        text = DOCKERFILE.read_text().split("FROM base AS vibe\n", 1)[1]
        return re.split(r"(?m)^FROM ", text, maxsplit=1)[0]

    def test_no_pip_install_runs_as_root(self):
        user = "root"
        installs = 0
        for line in self.stage().splitlines():
            if line.startswith("USER "):
                user = line.split()[1]
            if "pip install" in line and not line.lstrip().startswith("#"):
                installs += 1
                self.assertEqual(user, "dev", line)
        self.assertEqual(installs, 1)

    def test_the_venv_directory_joins_path_last(self):
        # First on PATH, a package's script could shadow squid in the proxy
        # container, and the venv's python3 would shadow the system one.
        paths = [
            line for line in self.stage().splitlines() if line.startswith("ENV PATH=")
        ]
        self.assertEqual(paths, ['ENV PATH="${PATH}:/opt/vibe/bin"'])

    def package_spec(self, version: str) -> str:
        """Run the stage's own statement that picks the pip requirement, for one version."""
        joined = self.stage().replace("\\\n", " ")
        chooser = re.search(r"if \[[^;]*\]; then [^;]*spec=.*?; fi\b", joined)
        assert chooser is not None
        result = subprocess.run(
            ["sh", "-c", chooser.group(0) + '; printf %s "$spec"'],
            env={"PATH": "/usr/bin:/bin", "VIBE_VERSION": version},
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
        return result.stdout

    def test_a_named_version_installs_exactly_that_release(self):
        self.assertEqual(self.package_spec("9.8.7"), "mistral-vibe==9.8.7")

    def test_the_word_latest_installs_the_newest_release(self):
        self.assertEqual(self.package_spec("latest"), "mistral-vibe")

    def test_a_bare_major_installs_the_newest_release_of_that_line(self):
        self.assertEqual(self.package_spec("3"), "mistral-vibe==3.*")

    def test_the_shipped_default_is_the_major_line_the_profile_was_read_on(self):
        # A new major could drop a variable name or the config order
        # unnoticed, so a build never floats across one.
        default = re.search(r"(?m)^ARG VIBE_VERSION=(\S+)$", self.stage())
        assert default is not None
        self.assertEqual(default.group(1), p.VIBE.default_version)
        self.assertEqual(p.VIBE.default_version, p.VIBE_MAJOR)
        self.assertRegex(p.VIBE_MAJOR, r"^[0-9]+$")

    def test_the_build_checks_every_setting_the_launcher_declares(self):
        # Vibe ignores an unknown setting, so a release that renamed one would
        # run with it unset; the build's schema check is the only backstop.
        cfg = a_config(open_weight=an_ow_config())
        declared = [p.VIBE.telemetry_off]
        for open_weight in (False, True):
            text = p.vibe_session_settings(cfg, open_weight=open_weight)
            declared.extend(text.split("\n"))
        fields = {
            line.split("=", 1)[0].removeprefix("VIBE_").split("__")[0].lower()
            for line in declared
        }
        joined = self.stage().replace("\\\n", " ")
        check = re.search(r"model_fields.*?'\s+((?:[a-z_]+\s*)+);", joined)
        assert check is not None
        self.assertEqual(set(check.group(1).split()), fields)

    def test_the_stage_ends_as_the_unprivileged_account(self):
        users = [
            line.split()[1]
            for line in self.stage().splitlines()
            if line.startswith("USER ")
        ]
        self.assertEqual(users[-1:], ["dev"])


def pinned_models(tool_dir: str) -> set[str]:
    """Collect the model every harness agent pins for one tool."""
    pins = set()
    for agent in HARNESS.glob(f"*/{tool_dir}/agents/*.md"):
        pins.update(re.findall(r"(?m)^model: (\S+)$", agent.read_text()))
    for agent in HARNESS.glob(f"stacks/*/{tool_dir}/agents/*.md"):
        pins.update(re.findall(r"(?m)^model: (\S+)$", agent.read_text()))
    return pins


def vibe_pinned_models() -> set[str]:
    """Collect the model alias every harness Vibe agent pins as its active model."""
    pins = set()
    agents = [
        *HARNESS.glob("core/.vibe/agents/*.toml"),
        *HARNESS.glob("stacks/*/.vibe/agents/*.toml"),
    ]
    for agent in agents:
        with agent.open("rb") as handle:
            pins.add(tomllib.load(handle)["active_model"])
    return pins


class ShippedOpenWeightDefault(unittest.TestCase):
    """Each shipped policy with an [open-weight] table enables --ow, so its map must cover what its agents pin."""

    def table(self, command: str) -> c.OpenWeightConfig:
        table = c.load(TOOLS_DIR / f"{command}.toml", "/home/u").open_weight
        assert table is not None
        return table

    def test_the_default_peer_is_the_daemon_on_this_machine(self):
        for command in ("claude-dev", "opencode-dev", "vibe-dev"):
            with self.subTest(command=command):
                self.assertEqual(self.table(command).peer, c.OW_PEER_HOST)
                self.assertEqual(self.table(command).port, c.OW_DEFAULT_PORT)

    def test_the_claude_map_keys_are_exactly_the_pins_of_the_claude_agents(self):
        # A pin with no key reaches the peer unmapped and fails every dispatch.
        pins = pinned_models(".claude")
        self.assertTrue(pins)
        self.assertEqual({name for name, _ in self.table("claude-dev").models}, pins)

    def test_the_opencode_map_keys_are_exactly_the_pins_of_the_opencode_agents(self):
        prefix = f"{p.OPENCODE_PROVIDER}/{p.OPENCODE_MODEL_PREFIX}"
        pins = pinned_models(".opencode")
        self.assertTrue(pins)
        self.assertTrue(all(pin.startswith(prefix) for pin in pins), pins)
        self.assertEqual(
            {name for name, _ in self.table("opencode-dev").models},
            {pin.removeprefix(prefix) for pin in pins},
        )

    def test_both_tools_map_each_tier_to_the_same_tag(self):
        def by_tier(command: str) -> dict[int, str]:
            return {
                p.name_rank(name)[0]: tag for name, tag in self.table(command).models
            }

        self.assertEqual(by_tier("claude-dev"), by_tier("opencode-dev"))

    def test_the_vibe_map_keys_are_exactly_the_pins_of_the_vibe_agents(self):
        # A pin with no key still names Mistral's API, where the --ow session
        # holds no key, so every dispatch on it fails.
        pins = vibe_pinned_models()
        self.assertTrue(pins)
        self.assertEqual({name for name, _ in self.table("vibe-dev").models}, pins)

    def test_the_vibe_agents_pin_one_alias(self):
        self.assertEqual(len(vibe_pinned_models()), 1)

    def test_the_vibe_map_serves_its_one_alias_on_the_top_tiers_tag(self):
        # Vibe's alias is outside the Claude family, so parity is held on the
        # tag: the one alias is the root's, on the tag claude-dev maps its
        # top tier to. A tag bumped in two policies and not the third drifts.
        vibe = self.table("vibe-dev")
        top_tag = min(self.table("claude-dev").models, key=lambda m: p.name_rank(m[0]))[
            1
        ]
        self.assertEqual(vibe.models, ((vibe.model, top_tag),))

    def test_the_shipped_vibe_map_renders_every_pinned_alias_for_the_session(self):
        config = c.load(TOOLS_DIR / "vibe-dev.toml", "/home/u")
        text = p.vibe_session_settings(config, open_weight=True)
        variables = dict(line.split("=", 1) for line in text.split("\n"))
        models = json.loads(variables["VIBE_MODELS"])
        self.assertEqual(set(models), vibe_pinned_models())
        self.assertEqual(
            {alias: entry["name"] for alias, entry in models.items()},
            dict(self.table("vibe-dev").models),
        )

    def test_a_policy_carries_the_table_exactly_when_its_profile_admits_a_shape(self):
        # A table for a tool with no shape is refused at every launch, and a
        # tool with a shape and no table ships with --ow off.
        for name, profile in p.PROFILES.items():
            policy = c.load(TOOLS_DIR / f"{profile.command}.toml", "/home/u")
            with self.subTest(profile=name):
                self.assertEqual(
                    policy.open_weight is not None, bool(profile.inference_path_regex)
                )

    def test_the_root_session_runs_on_the_top_tier(self):
        for command in ("claude-dev", "opencode-dev"):
            with self.subTest(command=command):
                table = self.table(command)
                top = min((name for name, _ in table.models), key=p.name_rank)
                self.assertEqual(table.model, top)


class ImageAndInstaller(unittest.TestCase):
    """Each profile's image stage, labels and installer arm exist."""

    def test_every_profile_names_a_stage_the_dockerfile_defines(self):
        text = DOCKERFILE.read_text()
        for name, profile in p.PROFILES.items():
            with self.subTest(profile=name):
                self.assertRegex(
                    text, rf"(?m)^FROM base AS {re.escape(profile.image_target)}$"
                )

    def test_every_stage_declares_its_build_args_and_its_label(self):
        text = DOCKERFILE.read_text()
        for name, profile in p.PROFILES.items():
            stage = text.split(f"FROM base AS {profile.image_target}\n", 1)[1]
            stage = re.split(r"(?m)^FROM ", stage, maxsplit=1)[0]
            with self.subTest(profile=name):
                self.assertIn(f"ARG {profile.build_arg}=", stage)
                self.assertIn(f"ARG {profile.cache_bust_arg}=", stage)
                self.assertIn(f"{profile.command}.image=1", stage)
                self.assertIn("agent-dev.image=1", stage)

    def test_the_installer_has_an_arm_for_every_profile(self):
        text = INSTALLER.read_text()
        for name, profile in p.PROFILES.items():
            with self.subTest(profile=name):
                self.assertIn(f"CMD={profile.command}", text)
                self.assertIn(f"  {name})\n", text)

    def test_every_profile_ships_a_policy_the_reader_accepts(self):
        for name, profile in p.PROFILES.items():
            with self.subTest(profile=name):
                config = c.load(TOOLS_DIR / f"{profile.command}.toml", "/home/u")
                self.assertTrue(config.allow)

    def test_the_toolchain_hosts_are_the_same_in_every_shipped_policy(self):
        # The toolchains belong to the shared base image, not to a tool, so a
        # registry added for one policy and not the other would drift silently.
        shared = toolchain_hosts(p.CLAUDE.command)
        self.assertTrue(shared)
        for name, profile in p.PROFILES.items():
            with self.subTest(profile=name):
                self.assertEqual(toolchain_hosts(profile.command), shared)

    def test_a_stage_default_is_the_version_its_profile_names(self):
        # The engine always passes the build argument, so a stage default that
        # differed from the profile's would describe a build nobody runs.
        text = DOCKERFILE.read_text()
        for name, profile in p.PROFILES.items():
            with self.subTest(profile=name):
                self.assertIn(
                    f"ARG {profile.build_arg}={profile.default_version}\n", text
                )

    def test_the_help_of_every_command_states_the_default_version_of_its_profile(
        self,
    ):
        for name, profile in p.PROFILES.items():
            with self.subTest(profile=name):
                # The header may wrap between the two words.
                self.assertRegex(
                    (TOOLS_DIR / profile.command).read_text(),
                    rf"\(default[\s#]+{re.escape(profile.default_version)}\b",
                )

    def test_no_step_of_a_semicolon_list_is_skipped_by_a_failed_guard(self):
        # `sh -e` does not stop at the failing left side of an and-list, so
        # the step after the semicolon would run on a half-built layer.
        self.assertNotRegex(DOCKERFILE.read_text(), AND_LIST_IN_A_SEMICOLON_LIST)

    def test_the_version_variable_is_named_for_the_command_and_the_tool(self):
        for name, profile in p.PROFILES.items():
            with self.subTest(profile=name):
                expected = (
                    f"{profile.command.upper().replace('-', '_')}_"
                    f"{profile.binary.upper()}_VERSION"
                )
                self.assertEqual(profile.version_env, expected)


class ProfileLookup(unittest.TestCase):
    def test_every_profile_is_found_by_its_name(self):
        for name, profile in p.PROFILES.items():
            with self.subTest(profile=name):
                self.assertIs(p.profile_for(name), profile)
                self.assertEqual(profile.name, name)

    def test_an_unknown_tool_is_refused_naming_the_known_ones(self):
        with self.assertRaises(c.ConfigError) as caught:
            p.profile_for(UNKNOWN_TOOL)
        for name in p.PROFILES:
            self.assertIn(name, str(caught.exception))

    def test_the_claude_profile_delivers_its_settings_by_flag(self):
        # The sandbox-off declaration reaches the session only this way, and
        # the battery pins the same two facts.
        self.assertEqual(p.CLAUDE.settings_flag, "--settings")
        self.assertEqual(p.CLAUDE.settings_env, "")


class ProfileShape(unittest.TestCase):
    def test_a_profile_delivers_its_settings_one_way_only(self):
        for name, profile in p.PROFILES.items():
            ways = (profile.settings_flag, profile.settings_env, profile.settings_mount)
            with self.subTest(profile=name):
                self.assertEqual(len([way for way in ways if way]), 1, ways)

    def test_a_profile_declares_telemetry_one_way_at_most(self):
        # Both at once would declare it twice, and the policy's switch would
        # have to lift two declarations.
        for name, profile in p.PROFILES.items():
            with self.subTest(profile=name):
                self.assertFalse(
                    profile.telemetry_off and profile.telemetry_in_settings
                )

    def test_every_root_path_is_home_relative_and_inside_home(self):
        for name, profile in p.PROFILES.items():
            for root in profile.roots:
                with self.subTest(profile=name, root=root.path):
                    self.assertFalse(root.path.startswith("/"))
                    self.assertNotIn("..", root.path.split("/"))

    def test_every_protected_path_is_a_root_or_inside_one(self):
        # A protected path decides how the tool runs on the host; the engine
        # shares a root read-only or by enumerated list and hands the config
        # file over as a scrubbed replica, so a protected path outside both
        # would be one the session never sees.
        for name, profile in p.PROFILES.items():
            roots = [root.path for root in profile.roots]
            for protected in profile.protected:
                with self.subTest(profile=name, path=protected):
                    self.assertTrue(
                        protected == profile.replica
                        or any(
                            protected == r or protected.startswith(r + "/")
                            for r in roots
                        )
                    )

    def test_every_root_is_a_protected_path_or_inside_one(self):
        # The host's tool loads code or state from each of its roots, so a
        # root no fence names could be mounted writable by another session.
        for name, profile in p.PROFILES.items():
            for root in profile.roots:
                with self.subTest(profile=name, root=root.path):
                    self.assertTrue(
                        any(
                            root.path == protected
                            or root.path.startswith(protected + "/")
                            for protected in profile.protected
                        )
                    )

    def test_every_overlay_sits_under_a_read_only_share_of_its_root(self):
        for name, profile in p.PROFILES.items():
            for root in profile.roots:
                for overlay in root.overlays:
                    with self.subTest(profile=name, overlay=overlay.under):
                        self.assertIn(overlay.under, root.share_ro)


class ShellProfile(unittest.TestCase):
    def test_every_emitted_field_has_a_case_arm_in_the_launcher(self):
        for name, profile in p.PROFILES.items():
            with self.subTest(profile=name):
                self.assertLessEqual(emitted_keys(profile), loader_keys())

    def test_every_case_arm_in_the_launcher_is_emitted(self):
        # An arm nothing feeds is a field the launcher waits on forever.
        every = set().union(*(emitted_keys(profile) for profile in p.PROFILES.values()))
        self.assertLessEqual(loader_keys(), every)

    def test_the_command_is_emitted_so_the_launcher_can_cross_check_it(self):
        lines = p.shell_profile(p.CLAUDE).splitlines()
        self.assertIn(f"COMMAND={p.CLAUDE.command}", lines)

    def test_list_fields_are_repeated_one_per_line(self):
        lines = p.shell_profile(p.CLAUDE).splitlines()
        self.assertEqual(
            [line for line in lines if line.startswith("PERM_DEFAULT=")],
            ["PERM_DEFAULT=0|--permission-mode", "PERM_DEFAULT=0|auto"],
        )

    def test_each_permission_record_carries_the_index_of_its_choice(self):
        # A record without its index would drop both Codex defaults at once.
        lines = p.shell_profile(p.CODEX).splitlines()
        self.assertEqual(
            [line for line in lines if line.startswith("PERM_DEFAULT=")],
            [
                "PERM_DEFAULT=0|--sandbox",
                "PERM_DEFAULT=0|danger-full-access",
                "PERM_DEFAULT=1|--ask-for-approval",
                "PERM_DEFAULT=1|on-request",
            ],
        )
        self.assertIn("PERM_OVERRIDE=0|-s*", lines)
        self.assertIn("PERM_OVERRIDE=1|-a*", lines)
        self.assertNotIn("PERM_OVERRIDE=1|-s*", lines)

    def test_a_permission_value_carrying_the_separator_is_refused(self):
        # The launcher splits the record at the first separator.
        choice = p.PermissionDefault(flags=("--mode", "a|b"), overrides=())
        broken = dataclasses.replace(p.CLAUDE, permission_default=(choice,))
        with self.assertRaises(c.ConfigError):
            p.shell_profile(broken)

    def test_a_value_carrying_a_newline_is_refused(self):
        broken = dataclasses.replace(p.CLAUDE, login_hint="a\nb")
        with self.assertRaises(c.ConfigError):
            p.shell_profile(broken)

    def test_a_protected_path_carrying_the_separator_is_refused(self):
        # The launcher splits the record at the separator: the fence would
        # then guard a path nobody wrote.
        broken = dataclasses.replace(p.CLAUDE, protected=("a|b",))
        with self.assertRaises(c.ConfigError):
            p.shell_profile(broken)

    def test_a_settings_mount_path_the_engine_cannot_mount_is_refused(self):
        # A relative target reads as a volume name, and a ':' ends the target
        # early, so the document would land somewhere the tool never reads.
        for path in ("etc/codex/config.toml", "/etc/codex:ro/config.toml"):
            broken = dataclasses.replace(p.CODEX, settings_mount=path)
            with self.subTest(path=path), self.assertRaises(c.ConfigError):
                p.shell_profile(broken)

    def test_the_settings_mount_path_is_emitted_for_the_engine(self):
        lines = p.shell_profile(p.CODEX).splitlines()
        self.assertIn(f"SETTINGS_MOUNT={p.CODEX_SETTINGS_MOUNT}", lines)
        self.assertIn("SETTINGS_MOUNT=", p.shell_profile(p.CLAUDE).splitlines())

    def test_a_record_field_carrying_the_separator_is_refused(self):
        root = dataclasses.replace(p.CLAUDE.roots[0], share_ro=("a|b",))
        broken = dataclasses.replace(p.CLAUDE, roots=(root,))
        with self.assertRaises(c.ConfigError):
            p.shell_profile(broken)


class CommandContract(unittest.TestCase):
    """Each profile names a command script beside the engine, and the two agree."""

    def script(self, profile: p.Profile) -> str:
        return (TOOLS_DIR / profile.command).read_text()

    def test_every_profile_has_a_command_script(self):
        for name, profile in p.PROFILES.items():
            with self.subTest(profile=name):
                self.assertTrue((TOOLS_DIR / profile.command).is_file())

    def test_the_script_names_the_same_tool_and_command_as_the_profile(self):
        for name, profile in p.PROFILES.items():
            with self.subTest(profile=name):
                self.assertIn(
                    f"export AGENT_DEV_TOOL={profile.name} "
                    f"AGENT_DEV_CMD={profile.command} ",
                    self.script(profile),
                )

    def test_the_data_dir_variable_follows_the_installer_rule(self):
        # install.sh derives it as the upper-cased command plus _HOME.
        for name, profile in p.PROFILES.items():
            with self.subTest(profile=name):
                variable = profile.command.upper().replace("-", "_") + "_HOME"
                self.assertIn(
                    f'AGENT_DEV_HOME="${{{variable}:-$HOME/.config/{profile.command}}}"',
                    self.script(profile),
                )

    def test_the_help_documents_every_verb_and_flag_the_engine_accepts(self):
        for name, profile in p.PROFILES.items():
            header = "\n".join(
                line
                for line in self.script(profile).splitlines()
                if line.startswith("#")
            )
            wanted = [*VERBS, *ENGINE_FLAGS, *(["--ide"] if profile.ide else [])]
            for word in wanted:
                with self.subTest(profile=name, word=word):
                    self.assertIn(word, header)

    def test_the_help_does_not_offer_ide_where_the_profile_has_none(self):
        for name, profile in p.PROFILES.items():
            if profile.ide:
                continue
            with self.subTest(profile=name):
                self.assertNotIn("--ide", self.script(profile))

    def test_the_engine_flags_the_test_expects_are_the_ones_it_accepts(self):
        # Keep ENGINE_FLAGS honest: every option arm in the engine appears.
        arms = set()
        for group in re.findall(
            r"^\s+(--[a-z-]+(?:\|--[a-z-]+)*)\)", ENGINE.read_text(), re.MULTILINE
        ):
            arms.update(group.split("|"))
        self.assertEqual(arms - {"--ide"}, set(ENGINE_FLAGS))


# One table of names, written the same in harness/core/scripts/agent-team/tests/test_accounting.py:
# the two trees install apart, and the table holds their rule to one answer.
# The first name is the one Claude Code 2.1.353 wrote, observed 2026-12-20.
PROJECT_NAMES = (
    (
        "/private/tmp/claude-501/s/443286495173/scratchpad/b6/"
        + "long-path-segment-" * 8
        + "/m\u00fcller-\U0001f600-end",
        "-private-tmp-claude-501-s-443286495173-scratchpad-b6-"
        + "long-path-segment-" * 8
        + "-m--jp0g4",
    ),
    ("/" + "a" * 199, "-" + "a" * 199),
    ("/" + "a" * 200, "-" + "a" * 199 + "-b6ymvl"),
    ("/k/M\u00fcller", "-k-M-ller"),
    ("/k/\U0001f600x", "-k---x"),
    ("/k/\udcff", "-k--"),
    ("/" + "a" * 220 + "\udcff", "-" + "a" * 199 + "-ucoj9u"),
    ("/" + "a" * 220 + "\ufffd", "-" + "a" * 199 + "-ucoj9u"),
)


class ClaudeProjectKey(unittest.TestCase):
    """The key Claude Code names a project's directory by, under ~/.claude/projects."""

    def test_each_path_of_the_shared_table_gets_its_name(self):
        for path, name in PROJECT_NAMES:
            with self.subTest(path=path.encode("ascii", "backslashreplace")):
                self.assertEqual(p.claude_project_key(path), name)

    def test_every_ascii_character_but_a_letter_or_digit_becomes_a_dash(self):
        self.assertEqual(p.claude_project_key("/work/my.app_1"), "-work-my-app-1")

    def test_a_two_byte_letter_becomes_one_dash(self):
        self.assertEqual(p.claude_project_key("/k/M\u00fcller"), "-k-M-ller")

    def test_a_character_outside_the_basic_plane_becomes_two_dashes(self):
        # Claude Code replaces per UTF-16 unit, and such a character takes two.
        self.assertEqual(p.claude_project_key("/k/\U0001f600x"), "-k---x")

    def test_a_non_ascii_digit_is_no_digit(self):
        self.assertEqual(p.claude_project_key("/k/\u0663"), "-k--")

    def test_a_key_of_200_characters_is_kept_whole(self):
        path = "/" + "a" * 199
        self.assertEqual(p.claude_project_key(path), "-" + "a" * 199)

    def test_a_key_over_200_characters_is_cut_and_ends_in_a_hash_of_the_path(self):
        # The key Claude Code 2.1.353 wrote for this path, observed 2026-12-20.
        path = (
            "/private/tmp/claude-501/s/443286495173/scratchpad/b6/"
            + "long-path-segment-" * 8
            + "/m\u00fcller-\U0001f600-end"
        )
        expected = (
            "-private-tmp-claude-501-s-443286495173-scratchpad-b6-"
            + "long-path-segment-" * 8
            + "-m--jp0g4"
        )
        self.assertEqual(p.claude_project_key(path), expected)

    def test_a_byte_that_is_no_utf8_hashes_as_the_replacement_character(self):
        # Claude Code reads such a byte as U+FFFD; the launcher's interpreter
        # hands it over as a lone surrogate.
        stem = "/" + "a" * 220
        self.assertEqual(
            p.claude_project_key(stem + "\udcff"),
            p.claude_project_key(stem + "\ufffd"),
        )

    def test_only_the_claude_profile_names_a_key_rule(self):
        for name in ("opencode", "vibe", "codex"):
            with self.subTest(tool=name):
                self.assertIsNone(p.project_key_rule(p.profile_for(name)))
        rule = p.project_key_rule(p.profile_for("claude"))
        self.assertIs(rule, p.claude_project_key)


if __name__ == "__main__":
    unittest.main()
