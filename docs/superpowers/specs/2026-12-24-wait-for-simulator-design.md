# Wait for a free simulator

## Why

Parallel Claude sessions overload the Mac or use the same simulator at once. On 2026-12-24 two sessions were running tests on one iPhone simulator at the same time.

## Design

- `/wait-for-simulator` runs `scripts/wait.sh` in the background. It checks once a minute and exits when a simulator is free, which wakes the session.
- Free means 30 minutes without use. Use is a running simulator `xcodebuild`, a device request in `CoreSimulator.log`, a device boot or shutdown, or a claim.
- Waiting sessions queue on a lock. The first one through claims the simulator, and the claim lapses after 30 minutes without use, so a dead session can't block the rest.
- The session uses one simulator and shuts it down when finished.

## Approaches

- **Idle but booted counts as free (picked):** simulators often stay booted for hours, so waiting for a shutdown could take forever. Cost: a session may take over one left open on purpose.
- **Booted always means busy:** never touches a booted simulator, but one forgotten simulator blocks everyone.

## Limits

- Sessions that don't use the skill make no claim. They are seen only through their simulator activity.
- Taps and swipes may not show up as use, so a session that holds the simulator renews its claim.
