#!/usr/bin/env bash
# Waits until no simulator has been used for 30 minutes, claims it, then exits 0.
#   wait.sh        wait, then claim
#   wait.sh keep   renew a claim you already hold
set -uo pipefail

quiet=1800   # seconds without use before a simulator counts as free
claim="$HOME/Library/Caches/wait-for-simulator.claim"
logs="$HOME/Library/Logs/CoreSimulator"
devices="$HOME/Library/Developer/CoreSimulator/Devices"

# Renews the claim by resetting its age to zero
if [[ "${1:-}" == keep ]]; then
  touch "$claim"
  exit
fi

# Re-runs this script under a lock, so one session watches at a time and the rest queue behind it
if [[ "${1:-}" != locked ]]; then
  echo "Waiting for a free simulator (30 minutes without use)."
  mkdir -p "$(dirname "$claim")"
  exec lockf -k "$claim.lock" "$BASH" "$0" locked
fi

# Prints the epoch time of the last simulator use, or 0 if there is no sign of any
last_use() {
  local now stamp used newest=0
  now=$(date +%s)

  # Counts a simulator build or test that is still running as use right now (grep -q would break the pipe and fail)
  if ps -axo command= | grep -E '^[^ ]*/xcodebuild .*[Ss]imulator' >/dev/null; then
    echo "$now"
    return
  fi

  # Reads the last request sent to a device (test, install, launch, simctl screenshot); listing devices logs none
  stamp=$(cat "$logs"/CoreSimulator{.prev,}.log 2>/dev/null | grep -a 'Received request for device' | tail -1 | cut -c1-15)
  if [[ -n "$stamp" ]]; then
    newest=$(date -j -f '%b %d %T' "$stamp" +%s)
    # Log dates have no year, so a date in the future belongs to last year
    ((newest > now)) && newest=$(date -j -v-1y -f '%b %d %T' "$stamp" +%s)
  fi

  # Takes the newest of that, each device's last boot or shutdown, and the current claim
  for used in $(stat -f %m "$devices"/*/device.plist "$claim" 2>/dev/null); do
    ((used > newest)) && newest=$used
  done
  echo "$newest"
}

# Checks once a minute until the last use is old enough, and quits if the wait was stopped
until (($(date +%s) - $(last_use) >= quiet)); do
  sleep 60
  kill -0 $PPID 2>/dev/null || exit 1
done

# Claims the simulator before the lock is released, so the next session in the queue sees it as used
touch "$claim" || exit 1
echo "Free, and claimed for this session. Booted now:"
xcrun simctl list devices booted
