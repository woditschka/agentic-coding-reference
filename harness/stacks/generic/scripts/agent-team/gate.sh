#!/usr/bin/env bash
# The former name of build-tool.sh. It hands every call on.
exec "$(dirname "$0")/build-tool.sh" "$@"
