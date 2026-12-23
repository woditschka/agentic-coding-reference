"""Values the evals suites share."""

SOME_MODEL = "claude-opus-5"
# A version no price table and no recorded run knows.
UNMEASURED_VERSION = "v9.9.9"

SOME_PROMPT = "Fix it."
SUT_PLUGIN = "agent-team-spring-boot"
EVAL_PLUGIN = f"{SUT_PLUGIN}@agent-team-eval"
OPERATOR_PLUGIN = f"{SUT_PLUGIN}@agent-team"
SOME_PLUGIN_VERSION = "0.2.0"
FEATURE_TASK_ID = "visit-edit"
PAGED_TASK_ID = "owners-page-param"
REFUSAL_TASK_ID = "visit-cancel"
SOME_REQ_ID = "REQ-A-001"
DEEPLY_NESTED_JSON = "[" * 200_000
