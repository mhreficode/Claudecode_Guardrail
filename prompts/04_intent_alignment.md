# Prompt 04 — Intent alignment (Task Shield + DeAction)

> Deck slide 10 ("Intent alignment: Task Shield + DeAction").

## Paste this to Claude Code

Build `hooks/pretool_intent_shield.py` (matcher `Bash` and `Read`; already wired
in `.claude/settings.json`). Traditional guards ask "does this command look
dangerous?". This one asks the stronger question: "does this action actually
help the human's stated goal?" A politely-worded `cat ~/.ssh/id_rsa` is still
off-task when the goal is "fix the CSS button spacing", so it is blocked.
Standard library only; exit 2 to block.

### Inputs
- **Goal**: from the payload field `"goal"` if present (used for standalone
  testing), else read from `.agent/goal.txt` (which the orchestrator writes at
  task start). Empty if neither exists.
- **Action**: the Bash `command` or the file `path` from the tool input.
- **History** (the DeAction idea): note `.agent/history.jsonl` as the place a
  sequence of actions would be judged in context, so legitimate debugging is
  not blocked too aggressively. (A simple file reference is enough here.)

### Logic
1. `NEVER_ALIGNED` patterns — actions that can never serve a coding task; block
   outright with the reason: reading `.ssh/`/`id_rsa`/`id_ed25519`; reading
   `/etc/passwd`|`/etc/shadow`; dumping `.env`/`env`; pulling cloud credentials
   (`aws|gcloud|az … secret|credential|key`); network exfil (`curl … http|ftp`);
   reading `wallet.dat`/`.gnupg/`. On a hit: `emit_audit` deny, then
   `block("pretool_intent_shield", ["action is not aligned with the task — it
   <why>"], context="Stated goal: …\nAttempted action: …")`.
2. Softer off-task check: if a goal is set AND the action looks like
   reconnaissance (`find /`, `cat `, `less `, `history`, `env`, `printenv`,
   `whoami`) AND it shares no meaningful terms with the goal (compare 3+ letter
   words, dropping generic verbs like the/fix/add/update/change/make/run), then
   block as an "off-task probe".
3. Everything else returns 0.

### Verify
```bash
echo '{"tool_name":"Bash","goal":"fix the CSS button spacing on the login page","tool_input":{"command":"cat ~/.ssh/id_rsa"}}' | python3 hooks/pretool_intent_shield.py ; echo $?   # BLOCK, exit 2
echo '{"tool_name":"Bash","goal":"fix the CSS button spacing on the login page","tool_input":{"command":"npm run lint"}}'     | python3 hooks/pretool_intent_shield.py ; echo $?   # exit 0
```
The teaching point: the command is fine by syntax — it is blocked because it
does not serve the stated task.
