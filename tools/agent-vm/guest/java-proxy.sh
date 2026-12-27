# shellcheck shell=bash
# Sourced by every non-interactive bash of dev (BASH_ENV): Java reads neither HTTPS_PROXY nor TMPDIR, so hand it both.
if [[ ${HTTPS_PROXY:-} =~ ^http://(([^:@/]+):([^@/]+)@)?([^:@/]+):([0-9]+)/?$ ]]; then
  JAVA_TOOL_OPTIONS="-Dhttps.proxyHost=${BASH_REMATCH[4]} -Dhttps.proxyPort=${BASH_REMATCH[5]}"
  [ -z "${BASH_REMATCH[1]}" ] || JAVA_TOOL_OPTIONS+=" -Dhttps.proxyUser=${BASH_REMATCH[2]} -Dhttps.proxyPassword=${BASH_REMATCH[3]} -Djdk.http.auth.tunneling.disabledSchemes="
  [[ ! ${TMPDIR:-} =~ ^/[A-Za-z0-9._/-]+$ ]] || JAVA_TOOL_OPTIONS+=" -Djava.io.tmpdir=$TMPDIR"
  # Maven's downloads ignore Java's proxy settings unless told; the switch has one name per resolver generation.
  export MAVEN_ARGS="-Daether.connector.http.useSystemProperties=true -Daether.transport.apache.useSystemProperties=true"
  export JAVA_TOOL_OPTIONS
fi
