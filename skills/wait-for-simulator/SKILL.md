---
name: wait-for-simulator
description: >
  Wait for a free Xcode simulator before using one, so parallel sessions don't overload the
  Mac or fight over the same device. A simulator is free once none has been used for 30
  minutes. Use whenever the user runs /wait-for-simulator, or says things like "wait for the
  simulator", "wait your turn for a simulator", "use the simulator when it's free", or
  "don't step on the other session's simulator".
---

# Wait for simulator

Until the wait script reports a free simulator, do nothing that uses one: no simulator
`attach`, `launch`, boot, `simctl` action, or `xcodebuild` with a simulator destination.

## 1. Wait

Run this with the Bash tool and `run_in_background: true`:

```bash
~/.claude/skills/wait-for-simulator/scripts/wait.sh
```

It checks once a minute and exits when a simulator is free, which wakes you. Don't poll it.
Meanwhile, carry on with work that needs no simulator. If there is none, tell the user you
are waiting and end the turn.

If it stops without printing "Free, and claimed", you have no claim. Run it again.

## 2. Use one simulator

The claim is yours, and it covers your subagents. Tell them so, and that they must not run
this skill. The script lists what is still booted, and those devices are idle:

- **The device you need is booted:** use it.
- **Another device is booted:** shut it down first (`xcrun simctl shutdown <udid>`).

The claim lapses after 30 minutes without simulator use. Taps and swipes may not count as
use, so run `wait.sh keep` about every 20 minutes while you hold the simulator without
building or testing. If you left it longer than 30 minutes, go back to step 1.

## 3. Finish

Shut down the simulator you used as soon as you are done with it. The next session's 30
minutes start then.
