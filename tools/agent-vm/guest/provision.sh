#!/usr/bin/env bash
# provision.sh <step>...: bring this machine to the state claude-vm describes. Runs as root, on Ubuntu 26.04.
# Every step may run again. A line starting with ">> " says what happens next; claude-vm shows it on the Mac.
set -euo pipefail
cd "$(dirname "$0")"
SRC=$PWD
LIB="/usr/local/lib/claude-vm"
ETC="/etc/claude-vm"
ADMIN=sysadmin
SESSION=dev
PROXY_UNIT=/etc/systemd/system/squid.service.d/90-claude-vm.conf
export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l LC_ALL=C.UTF-8
unset HTTPS_PROXY https_proxy HTTP_PROXY http_proxy JAVA_TOOL_OPTIONS BASH_ENV ENV
umask 022

say(){ echo ">> $*"; }
stop(){ echo "provision.sh: $*" >&2; exit 1; }
# Ubuntu updates itself at times of its own, so each lock is waited for. apt waits
# for the package lock alone; flock waits for the one of the package lists.
apt_get(){ apt-get -qq -y -o DPkg::Lock::Timeout=600 -o Dpkg::Options::=--force-confold -o Dpkg::Use-Pty=0 "$@" >/dev/null; }
apt_update(){ flock --fcntl -w 600 /var/lib/apt/lists/lock true; apt_get update --error-on=any; }
put(){ install -D -o root -g root -m "$1" "$2" "$3"; }  # <mode> <source> <target>

[ "$(id -u)" = 0 ] || stop "this needs root."
# shellcheck disable=SC1091
. /etc/os-release
[ "${VERSION_ID:-}" = 26.04 ] || stop "this machine runs ${PRETTY_NAME:-an unknown system}; Ubuntu 26.04 is needed."
# shellcheck source=/dev/null
. "$SRC/versions.env"

step_files(){
  say "Installing claude-vm's own files, readable for all and writable for root alone"
  rm -rf "$LIB.new"
  install -d -m 755 "$LIB.new"
  cp -R --no-preserve=all "$SRC/." "$LIB.new/"
  # The ID says that all of it is installed and tested, so the step record writes it.
  mv "$LIB.new/bundle-id" "$LIB.new/bundle-id.new"
  chmod -R u=rwX,go=rX "$LIB.new"
  chmod 755 "$LIB.new/harness-stats/"*.sh
  rm -rf "$LIB"; mv "$LIB.new" "$LIB"
  put 644 "$SRC/claude-vm.toml" "$ETC/claude-vm.toml"
  put 644 "$SRC/java-proxy.sh" "$ETC/java-proxy.sh"
}

step_clock(){
  say "Setting the clock right after each sleep of the computer it runs on"
  put 644 "$SRC/units/chrony.conf" /etc/chrony/conf.d/90-claude-vm.conf
  put 644 "$SRC/units/clock.service" /etc/systemd/system/claude-vm-clock.service
  systemctl daemon-reload
  systemctl enable --quiet claude-vm-clock
  systemctl restart claude-vm-clock
  # Another time service corrects large gaps by itself.
  if systemctl --quiet is-active chrony; then systemctl restart chrony; fi
}

step_system(){
  say "Installing the current Ubuntu updates"
  apt_update
  apt_get full-upgrade
  say "Installing the proxy, the firewall and the checks' tools"
  # Before the proxy step has put claude-vm's configuration in place, the
  # service would start with Ubuntu's own open one.
  [ -e "$PROXY_UNIT" ] || systemctl mask --quiet squid.service
  apt_get install squid nftables tcpdump libcap2-bin unattended-upgrades
}

step_accounts(){
  say "Creating the account $SESSION, without any way to administrator rights"
  id "$SESSION" >/dev/null 2>&1 || useradd --create-home --shell /bin/bash "$SESSION"
  [ "$(id -nG "$SESSION")" = "$SESSION" ] || usermod -G "" "$SESSION"
  passwd -q -l "$SESSION" >/dev/null
  chmod 750 "/home/$SESSION" "/home/$ADMIN"
  if grep -qw lxd <<<"$(id -nG "$ADMIN")"; then gpasswd -d "$ADMIN" lxd >/dev/null; fi
  say "Accepting the two keys of claude-vm and nothing else at login"
  # The keys lie outside the homes: a session cannot let another key in.
  put 644 "$SRC/dev.pub" "/etc/ssh/claude-vm-keys/$SESSION"
  put 644 "$SRC/admin.pub" "/etc/ssh/claude-vm-keys/$ADMIN"
  put 644 "$SRC/sshd.conf" "/etc/ssh/sshd_config.d/10-claude-vm.conf"
  sshd -t
  systemctl reload "ssh"
}

upstream_dns(){ # the resolver the network offers, or the one already in use
  { sed -n 's/^DNS=//p' /run/systemd/netif/leases/* 2>/dev/null; awk '/^nameserver/{print $2}' /run/systemd/resolve/resolv.conf 2>/dev/null; awk '/^nameserver/{print $2}' /etc/resolv.conf; } \
    | tr ' ' '\n' | grep -vE '^(127\.|$)' | head -1
}

step_dns(){
  say "Turning off the name service that would look names up for $SESSION"
  local server units
  server=$(upstream_dns) || true
  [ -n "$server" ] || stop "no name server was found on this network."
  units=$(systemctl list-unit-files 'systemd-resolved*' --no-legend | awk '{print $1}')
  # shellcheck disable=SC2086
  systemctl mask --quiet --now $units 2>/dev/null
  rm -f /etc/resolv.conf
  echo "nameserver $server" > /etc/resolv.conf
  put 644 "$SRC/units/wait-online.conf" /etc/systemd/system/systemd-networkd-wait-online.service.d/90-claude-vm.conf
  systemctl daemon-reload
  getent hosts ubuntu.com >/dev/null || stop "the name server $server does not answer."
}

step_proxy(){
  say "Starting the proxy with the allow-list, under its own account"
  put 644 "$SRC/allowlist.txt" "$ETC/allowlist.txt"
  put 644 "$SRC/squid.conf" "$ETC/squid.conf"
  put 644 "$SRC/units/squid.conf" "$PROXY_UNIT"
  put 644 "$SRC/units/squid-logrotate" /etc/logrotate.d/squid
  install -d -o proxy -g proxy -m 750 /var/log/squid
  systemctl unmask --quiet squid.service
  systemctl daemon-reload
  squid -k parse -f "$ETC/squid.conf" >/dev/null 2>"$ETC/squid-parse.log" || { cat "$ETC/squid-parse.log" >&2; stop "the proxy refuses its configuration."; }
  systemctl enable --quiet squid
  systemctl restart squid
  local n
  for n in $(seq 40); do
    if grep -qF ' 127.0.0.1:3128 ' <<<"$(ss -ltnH)"; then return 0; fi
    sleep 0.25
  done
  stop "the proxy does not listen after $((n / 4)) seconds: $(systemctl is-active squid)"
}

allowed_uids(){ # the accounts whose own traffic may leave this machine
  local account uid list=
  for account in root _apt proxy _chrony systemd-timesync systemd-network "$ADMIN"; do
    uid=$(id -u "$account" 2>/dev/null) && list="${list:+$list, }$uid"
  done
  echo "$list"
}

ssh_port(){ sshd -T | awk '$1=="port"{print $2}'; }

step_firewall(){
  say "Closing the network for every account but the system's own"
  local new=/etc/nftables.conf.claude-vm port
  port=$(ssh_port)
  [[ $port =~ ^[0-9]+$ ]] || stop "SSH has to listen on exactly one port, and it names: ${port//$'\n'/ }"
  sed "s/@UIDS@/$(allowed_uids)/; s/@SSH@/$port/" "$SRC/nftables.conf" > "$new"
  chmod 755 "$new"
  nft -c -f "$new"
  # A mistake must not lock the Mac out for good: the rules leave again unless
  # claude-vm confirms them over a new connection.
  systemctl stop claude-vm-undo.timer 2>/dev/null || true
  if ! nft list table inet claude_vm >/dev/null 2>&1; then
    systemd-run --quiet --on-active=180 --unit=claude-vm-undo /usr/sbin/nft flush ruleset
  fi
  mv "$new" /etc/nftables.conf
  nft -f /etc/nftables.conf
}

step_keep_firewall(){
  systemctl stop claude-vm-undo.timer 2>/dev/null || true
  grep -q 'policy drop' <<<"$(nft list chain inet claude_vm output)" || nft -f /etc/nftables.conf
  systemctl enable --quiet nftables
  say "Tying the network to the firewall: without its rules the machine stays offline"
  put 644 "$SRC/units/offline.service" /etc/systemd/system/claude-vm-offline.service
  put 644 "$SRC/units/nftables.conf" /etc/systemd/system/nftables.service.d/90-claude-vm.conf
  put 644 "$SRC/units/networkd.conf" /etc/systemd/system/systemd-networkd.service.d/90-claude-vm.conf
  systemctl daemon-reload
  systemctl restart nftables
  say "Taking the network out of the startup system, which runs before the firewall"
  put 644 "$SRC/units/dracut.conf" /etc/dracut.conf.d/90-claude-vm-no-network.conf
  update-initramfs -u -k all >/dev/null 2>&1
  local listing
  listing=$(lsinitramfs "/boot/initrd.img-$(uname -r)")
  [ -n "$listing" ] || stop "the startup system could not be read."
  if grep -q 'systemd-networkd.service$' <<<"$listing"; then stop "the startup system still has a network service."; fi
}

signed_source(){ # <name> <key url> <source line behind signed-by> [fingerprint]
  local ring="/usr/share/keyrings/$1.gpg" work
  work=$(mktemp -d)
  python3 -I "$SRC/fetch.py" file "$2" "$work/key.asc"
  if [ -n "${4:-}" ]; then
    GNUPGHOME=$work gpg --batch --show-keys --with-colons "$work/key.asc" > "$work/info" 2>/dev/null
    { [ "$(grep -c '^pub:' "$work/info")" = 1 ] && [ "$(awk -F: '$1=="fpr"{print $10; exit}' "$work/info")" = "$4" ]; } \
      || stop "the signing key of $1 is not the expected one, so nothing from it was installed."
  fi
  GNUPGHOME=$work gpg --batch --yes --dearmor -o "$work/key.gpg" "$work/key.asc" 2>/dev/null
  put 644 "$work/key.gpg" "$ring"
  echo "deb [signed-by=$ring] $3" > "/etc/apt/sources.list.d/$1.list"
  rm -rf "$work"
}

step_claude(){
  say "Checking the signing key of Claude Code"
  signed_source claude-code https://downloads.claude.ai/keys/claude-code.asc \
    "https://downloads.claude.ai/claude-code/apt/latest latest main" "$CLAUDE_KEY"
  signed_source corretto https://apt.corretto.aws/corretto.key "https://apt.corretto.aws stable main"
  say "Installing Claude Code, its sandbox, git and Java $JAVA_MAJOR"
  apt_update
  apt_get install claude-code bubblewrap socat git jq "java-$JAVA_MAJOR-amazon-corretto-jdk"
}

step_rules(){
  say "Writing the rules Claude Code cannot change"
  put 644 "$SRC/managed-settings.json" /etc/claude-code/managed-settings.json
  say "Letting Claude Code's sandbox start its inner protection step"
  put 644 "$SRC/bwrap.apparmor" /etc/apparmor.d/bwrap
  local own=/etc/apparmor.d/bwrap-userns-restrict
  if [ -f "$own" ]; then
    install -d /etc/apparmor.d/disable
    ln -sf "$own" /etc/apparmor.d/disable/
    apparmor_parser -R "$own" 2>/dev/null || true
  fi
  apparmor_parser -r /etc/apparmor.d/bwrap
  say "Showing $SESSION's tools the way to the proxy"
  put 644 "$SRC/sshd-dev.conf" "/etc/ssh/sshd_config.d/20-claude-vm-dev.conf"
  sshd -t
  systemctl reload "ssh"
}

node_tool(){
  local work=$1 base="https://nodejs.org/dist/latest-v$NODE_MAJOR.x" arch
  arch=$(dpkg --print-architecture); [ "$arch" = amd64 ] && arch=x64
  python3 -I "$SRC/fetch.py" listed "$base/SHASUMS256.txt" "linux-$arch.tar.xz" "$work/node.tar.xz"
  rm -rf /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/corepack
  tar -C /usr/local --no-same-owner --strip-components=1 -xJf "$work/node.tar.xz"
}
go_tool(){
  python3 -I "$SRC/fetch.py" go "$(dpkg --print-architecture)" "$1/go.tar.gz"
  rm -rf /usr/local/go
  tar -C /usr/local --no-same-owner -xzf "$1/go.tar.gz"
  ln -sf /usr/local/go/bin/go /usr/local/go/bin/gofmt /usr/local/bin/
}
lint_tool(){
  local version=${GOLANGCI#v} name
  local base="https://github.com/golangci/golangci-lint/releases/download/$GOLANGCI"
  name="golangci-lint-$version-linux-$(dpkg --print-architecture)"
  python3 -I "$SRC/fetch.py" listed "$base/golangci-lint-$version-checksums.txt" "$name.tar.gz" "$1/lint.tar.gz"
  tar -C /usr/local/bin --no-same-owner --strip-components=1 -xzf "$1/lint.tar.gz" "$name/golangci-lint"
}
python_tool(){
  python3 -m venv --clear /opt/claude-vm-python
  /opt/claude-vm-python/bin/pip install -q --no-cache-dir --only-binary=:all: "ruff==$RUFF" "mypy==$MYPY" "bandit==$BANDIT"
  ln -sf /opt/claude-vm-python/bin/ruff /opt/claude-vm-python/bin/mypy /opt/claude-vm-python/bin/bandit /usr/local/bin/
}

step_toolchains(){
  say "Installing the build tools from Ubuntu"
  apt_update
  apt_get install build-essential ripgrep less unzip zip xz-utils procps shellcheck shfmt python3-pip python3-venv
  say "Downloading Node $NODE_MAJOR, Go, golangci-lint $GOLANGCI and the Python linters"
  local work tool pids=() failed=
  work=$(mktemp -d)
  for tool in node go lint python; do
    install -d "$work/$tool"
    # No && here: behind it a failing command inside the function goes unnoticed.
    { "${tool}_tool" "$work/$tool"; say "$tool is installed, waiting for the rest"; } &
    pids+=("$!:$tool")
  done
  for tool in "${pids[@]}"; do wait "${tool%%:*}" || failed="$failed ${tool#*:}"; done
  rm -rf "$work"
  [ -z "$failed" ] || stop "these tools were not installed:$failed"
}

over(){ # <group> <mode> <path>: recorded with dpkg, so a package update keeps it
  [ -f "$3" ] || return 0
  if dpkg-statoverride --list "$3" >/dev/null; then dpkg-statoverride --remove "$3" >/dev/null; fi
  dpkg-statoverride --update --add root "$1" "$2" "$3"
}

step_harden(){
  local path
  say "Removing services that act as root for whoever asks"
  for path in snapd packagekit fwupd udisks2 modemmanager apport whoopsie lxd-installer; do
    if grep -q 'ok installed' <<<"$(dpkg-query -W -f '${Status}' "$path" 2>/dev/null)"; then apt_get purge "$path"; fi
  done
  rm -f /run/snapd.socket /run/snapd-snap.socket
  put 644 "$SRC/polkit.rules" /etc/polkit-1/rules.d/00-claude-vm.rules
  say "Leaving sudo and su to the administrator"
  for path in /usr/lib/cargo/bin/sudo /usr/lib/cargo/bin/su /usr/bin/su /usr/bin/sudo.ws /usr/bin/passwd; do over sudo 4750 "$path"; done
  say "Taking root's rights from every other program"
  # Root's own files alone, and names that end at a zero byte: the session
  # names files as it likes, and a line break in one would read as another path.
  local found
  found=$(mktemp)
  find / -xdev -user root -perm -4001 -type f -print0 > "$found" 2>/dev/null || true
  while IFS= read -r -d '' path; do over root 0755 "$path"; done < "$found"
  { getcap -r /usr /opt 2>/dev/null | grep -E 'cap_(net_admin|net_raw|sys_admin|setuid|setgid|dac_|sys_ptrace)' | cut -d' ' -f1; } > "$found" || true
  while IFS= read -r path; do over root 0750 "$path"; done < "$found"
  rm -f "$found"
  say "Closing kernel interfaces a session does not need"
  put 644 "$SRC/units/sysctl.conf" /etc/sysctl.d/90-claude-vm.conf
  sysctl -q -p /etc/sysctl.d/90-claude-vm.conf
}

step_session(){
  say "Setting up $SESSION's home, the status line and Java's build settings"
  runuser -u "$SESSION" -- env -i HOME="/home/$SESSION" PATH=/usr/local/bin:/usr/bin:/bin bash --noprofile --norc "$LIB/session-setup.sh"
}

step_record(){
  if [ -e "$LIB/bundle-id.new" ]; then mv "$LIB/bundle-id.new" "$LIB/bundle-id"; fi
}

step_seal(){
  say "Asking for the administrator's password from now on"
  passwd -S "$ADMIN" | awk '{exit $2 != "P"}' || stop "$ADMIN has no password yet, so sudo stays open."
  rm -f /etc/sudoers.d/90-claude-vm-create
  if runuser -u "$ADMIN" -- sudo -k -n true 2>/dev/null; then stop "another rule in /etc/sudoers.d still lets $ADMIN use sudo without a password."; fi
}

[ $# -gt 0 ] || stop "name at least one step."
for name in "$@"; do
  declare -F "step_$name" >/dev/null || stop "there is no step $name."
done
for name in "$@"; do "step_$name"; done
