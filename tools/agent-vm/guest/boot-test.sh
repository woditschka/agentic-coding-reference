#!/usr/bin/env bash
# boot-test.sh arm|result: does this machine stay offline when its firewall does not load? Runs as root.
# "arm" breaks the rules file for one start. That start records what gets out, repairs the file and restarts.
set -uo pipefail
STATE=/var/lib/claude-vm-boot-test
UNIT=claude-vm-boot-test.service
BROKEN='this is not a rule'
OUTSIDE='exec 3<>/dev/tcp/1.1.1.1/443'

pass(){ echo "PASS $1"; }
fail(){ echo "FAIL $*"; }
gets_out(){ timeout 4 setpriv --reuid "$1" --regid "$1" --clear-groups bash --noprofile --norc -c "$OUTSIDE" 2>/dev/null; }

arm(){
  set -e
  # An interrupted test left its broken line, and the good rules beside it.
  if grep -qxF "$BROKEN" /etc/nftables.conf && [ -s "$STATE/good" ]; then cp -p "$STATE/good" /etc/nftables.conf; fi
  nft -c -f /etc/nftables.conf || { echo "FAIL boot-test-needs-working-rules"; exit 1; }
  rm -rf "$STATE"; install -d -m 700 "$STATE"
  cp -p /etc/nftables.conf "$STATE/good"
  install -m 700 "$0" "$STATE/run"
  printf '[Unit]\nDescription=claude-vm: start without a firewall\n[Service]\nType=oneshot\nExecStart=/bin/bash %s/run record\n[Install]\nWantedBy=multi-user.target\n' "$STATE" > "/etc/systemd/system/$UNIT"
  systemctl daemon-reload
  systemctl enable --quiet "$UNIT"
  echo "$BROKEN" > /etc/nftables.conf
}

record(){
  local addresses
  sleep 12
  {
    if [ "$(systemctl is-failed nftables)" = failed ] && [ -z "$(nft list ruleset)" ]; then pass boot-test-broke-the-firewall; else fail boot-test-broke-the-firewall; fi
    if [ "$(systemctl is-active systemd-networkd)" = active ]; then fail boot-without-firewall-stops-network; else pass boot-without-firewall-stops-network; fi
    addresses=$(ip -o addr show scope global | awk '$2!="lo"{print $2, $4}')
    if [ -n "$addresses" ]; then fail boot-without-firewall-has-no-address "$addresses"; else pass boot-without-firewall-has-no-address; fi
    if gets_out "$(id -u dev)"; then fail boot-without-firewall-session-offline; else pass boot-without-firewall-session-offline; fi
    if gets_out 0; then fail boot-without-firewall-root-offline; else pass boot-without-firewall-root-offline; fi
  } > "$STATE/result"
  repair
  sync
  systemctl reboot
}

repair(){
  cp -p "$STATE/good" /etc/nftables.conf
  systemctl disable --quiet "$UNIT"
  rm -f "/etc/systemd/system/$UNIT"
}

result(){
  [ -s "$STATE/result" ] || { echo "FAIL boot-test-left-no-result"; exit 1; }
  cat "$STATE/result"
  local code=0
  if grep -q ^FAIL "$STATE/result"; then code=1; fi
  rm -rf "$STATE"
  exit "$code"
}

case "${1:-}" in
  arm|record|result) "$1";;
  *) echo "usage: boot-test.sh arm|result" >&2; exit 2;;
esac
