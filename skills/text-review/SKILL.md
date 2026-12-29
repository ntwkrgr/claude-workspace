---
name: text-review
description: >
  Review every piece of user-visible text in an app, one at a time, so the user keeps or
  changes each. Use whenever the user runs /text-review, or says things like "review the app
  text", "check the copy", "go through the strings", "does any of this sound like AI", or
  wants AI-sounding wording or leaked build context out of the user-facing parts of an app.
argument-hint: "[folder or file to limit the review to]"
---

# /text-review

Find all the text a user of the app can see or hear, then ask about each piece, one question
at a time. The goal is to remove AI-sounding text and context leakage.

**Context leakage** is text that tells the user how the app was built, not how to use it:
issue or task numbers, plan names, "new design", "placeholder", notes to the developer, and
wording copied from a prompt or a spec.

Scope: `$ARGUMENTS`. If it is empty, review the whole app.

## 1. Load the voice skills

Invoke both with the Skill tool, once, before you draft anything:

- `chas-voice:chas-voice`
- `ste80-humanizer:ste80-humanizer`

If one is not available, tell the user which one and stop.

ste80-humanizer has the last word where the two disagree. Its rule against changing error
messages does not apply here: the app's messages are what you are reviewing.

## 2. List the text

Search the code and resource files. Put each piece in the list with its file, line, exact
text, and where the user meets it.

| In the list | Not in the list |
|-------------|-----------------|
| Labels, titles, buttons, placeholders, and empty states | Logs and `print` output |
| Alerts, errors, and confirmations | Code comments |
| Notifications, widgets, and emails the app sends | Tests and test data |
| Accessibility labels and hints | Keys and identifiers |
| Permission prompts, the app name, and store listing text | |
| Strings files and other localized text, in the base language | |
| Text a command-line tool prints for its user | Vendored, generated, and build folders |

Order the list the way a user meets the text: screen by screen, from the top of each screen
to the bottom, then system text such as permission prompts and notifications.

Tell the user how many pieces you found, what you left out, and that **Other** on any
question lets them type their own text. Use two or three lines. Then start the questions
without waiting.

## 3. Ask about each piece

For each piece, in order:

1. If the text has a problem, write your edit with chas-voice, then pass it through
   ste80-humanizer. Keep what the text has to say to the user. Keep variables and format
   markers as they are. If the best fix is to delete the text, your edit is **Remove**. If
   the text reads fine, write no edit.
2. Ask with AskUserQuestion. One piece for each call.
   - `header`: `Text 3/15`
   - `question`: where the text shows, the file and line, the current text in quotes, and
     in a few words what is wrong with it, or that it reads fine.
   - `options`: exactly two, each with a `description` of a few words. The tool adds
     "Other", where the user types their own text.
     - **Keep**: the text stays. `preview`: the current text, as it is in the source.
     - **Use your edit**: `preview`: your edit, exactly as it will be saved.
   - If the text reads fine, the options are **Keep (Recommended)** and **Remove**. If the
     text cannot be removed, such as the app name, the second option is **Use your edit**
     with your nearest other wording.
   - Put the one you recommend first, with "(Recommended)" in its label.
3. Apply the answer before you ask the next question:
   - **Keep**: change nothing.
   - **Use your edit**: save your edit.
   - **Remove**: delete the text and the element that shows it.
   - **Other**: save the user's text exactly as typed. Do not polish it. If the answer is
     plainly an instruction ("make it shorter"), follow it and ask about this piece again.
     If you cannot tell which it is, ask.

Change the text where it is defined. For localized text, that is the strings file. If a test
checks the old text, update the test in the same step.

If the user declines a question or says stop, stop. Leave the saved edits in place and ask
nothing more.

## 4. Finish

Show a table: old text, new text, and the decision (kept, your edit, or the user's text).
List the pieces not reviewed, if any. If you saw context leakage in code comments, name the
files in one line. Do not fix it unless asked.

If any text changed and the project can be built, build it and run its tests. Report the
real result.
