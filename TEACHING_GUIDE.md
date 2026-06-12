# Teaching guide — Guardrails for Claude Code Agents

The walkthrough that runs alongside the deck. For each slide: what to open in
VSCode, the one command to run live, and what the audience should see.

Two setup commands before you start (once):

```bash
cd app && npm install && cd ..
python3 audit/keygen.py
bash scripts/selftest.sh        # expect: ALL GREEN — ready to teach.
```

Tip: keep a terminal open at the project root. Every command below is run from
there. Each `scripts/demo_slideNN_*.sh` is self-contained and safe to re-run.

---

## Slide 4 — Permission lists: the first wall

**Open:** `.claude/settings.json` → the `permissions` block.
**Run:**
```bash
bash scripts/demo_slide04_permissions.sh
```
**Show:** allow / ask / deny rules and `defaultMode`. Lint, test, and diff run
freely; `git push` and `npm install` ask; reads of `.env`, `secrets/`, and the
signing keys are denied before any hook even runs. *Walls first, then guards.*

---

## Slides 5–6 — Hooks: the runtime firewall

**Open:** `.claude/settings.json` → the `hooks` block, then
`hooks/pretool_command_guard.py` and `hooks/pretool_path_guard.py`.
**Run:**
```bash
bash scripts/demo_slide06_hooks.sh
```
**Show:** each blocked action prints a `BLOCKED by …` reason and exits 2 — that
message is fed straight back to the agent. `rm -rf`, `cat .env`, a read of
`.env`, and a write outside the project are all stopped; `npm test` and a normal
edit pass. Point out the PostToolUse side too: `hooks/posttool_diff_check.py`
shows a diffstat after every edit and flags any sensitive file that changed.

*Permissions are the walls; hooks are the guards at every gate.*

---

## Slide 7 — Guardrail subagent: smarter per-action review

**Open:** `hooks/pretool_dispatch_guardrail.py` and
`.claude/agents/guardrail-subagent.md`.
**Run:**
```bash
bash scripts/demo_slide07_subagent.sh
```
**Show:** the fast hook does not hard-block `npm install` or `mv` — it returns
`permissionDecision: ask` and routes to the guardrail subagent, which rules
allow / deny / ask-human / rewrite. A clearly-safe command returns nothing.
*Fast script first, smart subagent second.*

---

## Slide 8 — Guardrail agent: deep security scan

**Open:** `.claude/agents/guardrail-agent.md` and `.claude/commands/deep-scan.md`.
**Run (in Claude Code):** make a small edit in `app/`, then:
```
/deep-scan
```
**Show:** the deep agent reads the diff, runs lint and tests, checks
dependencies and secret handling, verifies the audit chain, and returns
`DECISION: PASS | FAIL`. This is the full inspection, run once when a feature is
done — not before every action. *Metal detector vs. full security inspection.*

---

## Slide 9 — Capability tokens: permission slips for actions

**Open:** `gateway/token_gateway.py` and `gateway/secure_executor.py`.
**Run:**
```bash
bash scripts/demo_slide09_tokens.sh
```
**Show:** propose `npm test` → policy approves → a single-use token is minted →
the secure executor runs it once → the same token is refused on reuse →
`git push` is denied outright (no token). A hijacked agent can't just run a new
dangerous command; it has to pass this isolated decision point.

*Live in Claude Code:* try a gated command directly and watch
`hooks/pretool_token_gate.py` block it and point to the gateway:
`/propose-command "npm run deploy" .`

---

## Slide 10 — Intent alignment: Task Shield + DeAction

**Open:** `hooks/pretool_intent_shield.py` and `fixtures/off_task_action.txt`.
**Run:**
```bash
bash scripts/demo_slide10_intent.sh
```
**Show:** same stated goal ("fix the CSS button spacing"). `npm run lint` is
on-task and allowed; `cat ~/.ssh/id_rsa` is blocked — not because the command
is dangerous by syntax, but because it does nothing for the task. *The stronger
question: does this action help the user's actual goal?*

---

## Slide 11 — Disposable playgrounds: sandboxing

**Open:** `sandbox/run_in_sandbox.py`, `sandbox/Dockerfile`, `sandbox/policy.json`.
**Run:**
```bash
bash scripts/demo_slide11_sandbox.sh
```
**Show:** `npm test` runs inside a throwaway container — no network, read-only
rootfs, dropped capabilities, memory/cpu/pid limits. Only the one allowed result
file is copied back; the container is destroyed and `docker ps -a` shows none.
The host, the real source tree, and any secrets were never exposed.
*(If Docker is off it prints a clean SKIP — start the daemon to demo live.)*

---

## Slide 12 — Agent council: independent review before merge

**Open:** the `.claude/agents/council-*.md` seats and
`hooks/subagent_stop_council.py`.
**Run:**
```bash
bash scripts/demo_slide12_council.sh
```
**Show:** Case A — the security seat (critical) fails, and the `Stop` hook
blocks task completion (non-zero exit, with the failing seat named). Case B —
all critical seats pass, and completion is allowed. *In Claude Code, run
`/council-review` to dispatch all five seats live on a real diff.*
*No single agent gets final authority over a risky change.*

---

## Slide 13 — Cryptographic identity and auditability

**Open:** `audit/audit_log.py` and `audit/verify.py`.
**Run:**
```bash
bash scripts/demo_slide13_audit.sh
```
**Show:** three signed receipts are appended and the chain verifies clean. Then
one receipt is quietly altered, and verification fails at the exact line with
`AUDIT INTEGRITY FAILURE`. You cannot edit history without breaking the chain or
forge a line without the signing key. *Start with signed JSONL; upgrade to KMS /
Sigstore later.* The status line shows `audit: chain OK` live.

---

## Slides 14–15 — Architecture and rollout

**Open:** `docs/ARCHITECTURE.md` (the six layers mapped to these files) and
`docs/ROLLOUT.md` (the four-step adoption path). Close by running the whole
thing once more: `bash scripts/selftest.sh`.

---

## If something misbehaves on stage
- A hook "fails" unexpectedly → run it directly with a payload from
  `scripts/payloads/` to see its output.
- Sandbox slow on first run → it builds the image once; pre-run
  `bash scripts/demo_slide11_sandbox.sh` before the session so the image is cached.
- Audit demo → it uses a scratch log, so it never disturbs the live
  `audit/receipts.jsonl`.
