#!/usr/bin/env bash
# session-setup.sh: what the session account needs in its own home. Runs as that account, never as root.
set -euo pipefail
[ "$(id -u)" != 0 ] || { echo "session-setup.sh: this must not run as root." >&2; exit 1; }
LIB="$(cd "$(dirname "$0")" && pwd)"
cd "$HOME"
mkdir -p work .gradle/init.d .m2 .npm go .cache .claude
cp "$LIB/mockito-agent.gradle" .gradle/init.d/claude-vm-mockito.gradle
"$LIB/harness-stats/install.sh" apply >/dev/null
