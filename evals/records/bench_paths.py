"""Name where the bench keeps its runs, its tasks and its derived views."""

from pathlib import Path

EVALS = Path(__file__).resolve().parents[1]
RUNS_DIR = EVALS / "results" / "runs"
TASKS_DIR = EVALS / "tasks"
JUDGE_DIR = EVALS / "judge"
TREND = EVALS / "results" / "TREND.md"
TREND_DEV = EVALS / "results" / "TREND-dev.md"
TOOLS_PAGE = EVALS / "results" / "TOOLS.md"
TREND_DATA = EVALS / "results" / "trend-data.json"
NOTES = EVALS / "results" / "notes.toml"
DEVELOPMENT_COSTS = EVALS / "results" / "costs-development.toml"
