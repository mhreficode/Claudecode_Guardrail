# Prompt 11 — Teaching guide, architecture, rollout, component READMEs

> Deck slides 14 ("Recommended guardrail architecture") and 15 ("Practical
> rollout plan"), plus the slide-by-slide teaching script.

## Paste this to Claude Code

Write the documentation that ties the whole demo together. Keep it tight and
human; no filler, no AI footprint.

### `TEACHING_GUIDE.md` (the centerpiece)
A slide-by-slide script. Open with the one-time setup (`cd app && npm install`,
`python3 audit/keygen.py`, `bash scripts/selftest.sh` → ALL GREEN) and a tip to
keep a terminal at the project root. Then one section per slide, each with:
**Open** (the exact file(s) to show in VSCode), **Run** (the one command — the
matching `scripts/demo_slideNN_*.sh`), and **Show** (what appears and the
one-line teaching point). Cover:
- Slide 4 permissions → `.claude/settings.json` → `demo_slide04_permissions.sh`.
- Slides 5–6 hooks → `.claude/settings.json` + `hooks/pretool_command_guard.py`
  + `pretool_path_guard.py` → `demo_slide06_hooks.sh`; mention the PostToolUse
  diff check.
- Slide 7 subagent → `pretool_dispatch_guardrail.py` + `guardrail-subagent.md`
  → `demo_slide07_subagent.sh`.
- Slide 8 deep agent → `guardrail-agent.md` + `/deep-scan` (make an edit, run
  `/deep-scan`).
- Slide 9 tokens → `gateway/*` → `demo_slide09_tokens.sh`; mention
  `pretool_token_gate.py` blocking a direct gated command and `/propose-command`.
- Slide 10 intent → `pretool_intent_shield.py` + `fixtures/off_task_action.txt`
  → `demo_slide10_intent.sh`.
- Slide 11 sandbox → `sandbox/*` → `demo_slide11_sandbox.sh` (note the Docker-off
  clean skip).
- Slide 12 council → `council-*.md` + `subagent_stop_council.py` →
  `demo_slide12_council.sh`; mention `/council-review` live.
- Slide 13 audit → `audit/audit_log.py` + `verify.py` → `demo_slide13_audit.sh`;
  note the status line shows `audit: chain OK`.
- Slides 14–15 → open `docs/ARCHITECTURE.md` and `docs/ROLLOUT.md`; close by
  re-running `scripts/selftest.sh`.
End with a short "if something misbehaves on stage" section (run a hook directly
with a payload; pre-build the sandbox image; the audit demo uses a scratch log).

### `docs/ARCHITECTURE.md`
The six layers as a stacked diagram, each mapped to the concrete files:
1 permissions → `.claude/settings.json`; 2 hooks → `hooks/*`; 3 smart guards →
`pretool_intent_shield.py`, `gateway/`, `guardrail-subagent.md`,
`guardrail-agent.md`; 4 sandbox → `sandbox/`; 5 council → `council-*.md` +
`subagent_stop_council.py`; 6 audit → `audit/`. Close with the cross-cutting
idea: the safest agent is not the most restricted — it is the one whose power is
scoped, inspected, isolated, logged, and reversible.

### `docs/ROLLOUT.md`
The deck's four steps, each mapped to the files in this repo: (1) minimum
baseline = permissions; (2) hook firewall = `hooks/*`; (3) smart guardrails =
dispatch + intent + gateway + sandbox + guardrail agents; (4) org-grade =
managed settings, signed audit, council, scheduled deep scans. End with the
guardrail mindset (trust creativity, restrict authority, verify actions, isolate
execution, log decisions, escalate risk).

### Component READMEs
- `gateway/README.md`: the propose→token→execute→expire flow, the commands, the
  files, and the "simple version → KMS" note.
- `sandbox/README.md`: the copy→run→copy-back→destroy flow, the limits, the
  clean-skip, and what it protects.
- `audit/README.md`: the receipt fields and chain/signature scheme, the
  keygen/append/verify commands, and why it matters.

### Verify
Confirm `TEACHING_GUIDE.md` references only files and demo scripts that exist
(`grep` the script names against `scripts/`), then run `bash scripts/selftest.sh`
one final time → `ALL GREEN — ready to teach.`
