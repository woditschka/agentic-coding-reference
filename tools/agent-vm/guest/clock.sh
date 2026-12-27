#!/usr/bin/env bash
# clock.sh: follow the VM's hardware clock, which Parallels keeps at the Mac's time.
# The system clock stands still while the Mac sleeps, or while the VM is paused.
set -euo pipefail
while :; do
  now=$(cat /sys/class/rtc/rtc0/since_epoch)
  behind=$((now - $(date +%s)))
  if [ "$behind" -gt 2 ]; then
    date -s "@$now" >/dev/null
    echo "The clock was $behind seconds behind."
  fi
  sleep 10
done
