# Tracker: A-003-v9-1-13-sync

- **Goal:** Sync personal `skills/agentflow/` fork to upstream `v9.1.13` preserving all personal ports, review the change with a 3-model council (`claude-opus-5-5`, `gpt-6.2-sol`, `gemini-4-neon`), close `A-002`, and migrate repo `ag.json` (v8 → schema 14).
- **Overall state:** complete (5 / 5 DONE)
- **Reason:** All accepted tasks verified; confirmed council defects repaired and re-tested; local commits ready for owner push decision.
- **Design:** [design.md](design.md)

## Tasks

- [DONE] T-1 — Three-way merge upstream `v9.1.10..v9.1.13` onto `skills/agentflow/`, resolve the 4 conflicts, and align personal fork guards/docs (`ux-prototype.md`, `slide-guides.md`, `design-sync.md`, `looper.md`, `FORK.md`, `CHANGELOG.md`, `README.md`, guides/cheatsheets).
  - Source: A-003
  - Paths: `skills/agentflow/`, `README.md`
  - Checks: AC-1, AC-2, INV-1, INV-2 — all 50 upstream v9.1.10..v9.1.13 changes applied, 4 conflicts resolved cleanly, personal guards/docs updated.

- [DONE] T-2 — Add focused OpenCode + `latest` selector regression test in `skills/agentflow/scripts/fork.test.js` and run full `npm test` in `skills/agentflow/`.
  - Source: A-003
  - Paths: `skills/agentflow/scripts/fork.test.js`
  - Checks: AC-3, INV-1, INV-3 — full `npm --prefix skills/agentflow test` passed (360 tests, 349 pass, 0 fail, 11 skips on Linux/Node).

- [DONE] T-3 — Dispatch independent 3-model council review (`claude-opus-5-5`, `gpt-6.2-sol`, `gemini-4-neon`) on the integrated diff, triage risk, and repair any confirmed defects with re-verification.
  - Source: A-003 ("ask a council of opus-5.5, gpt-6.2-sol, and gemini-4-neon to review the change")
  - Council handles & verdicts:
    - Claude Opus 5.5 (`claudeAgent`, `claude-opus-5-5`, `effort: high`): `node:delegated-task:command%3Amcp%3A84b34abf-6769-4a18-8ab5-a3b06e496e5f%3Adelegate-task%3Acouncil-review-opus-5-5-v9-1-13-r1` — **PASS**, risk `low` (independently rebuilt 3-way merge from HEAD v9.1.6 → v9.1.13, verified byte-identity of all 17 cleanly merged files).
    - GPT-6.2 Sol (`codex`, `gpt-6.2-sol`, `reasoningEffort: high`): `node:delegated-task:command%3Amcp%3A84b34abf-6769-4a18-8ab5-a3b06e496e5f%3Adelegate-task%3Acouncil-review-gpt-6-2-sol-v9-1-13-r1` — **REVISE**, risk `mid`.
    - Gemini 4 Neon (`antigravity`, `gemini-4-neon`, inherited `thought_level: high`): native subagent `df14a17b-4964-49a0-90f5-9cccb6e02c24` — **REVISE**, risk `mid`.
  - Reconciled risk: **`mid`** (retained higher plausible risk per `review.md#risk-triage`).
  - Confirmed defects fixed & re-verified:
    1. `scripts/feature-common.js:385`: removed leftover upstream Windows permanent-delete message branch.
    2. `references/spec-out-github.md:17`: qualified `gh` directive to prefer T3 native `pull_request_*` tools on T3 Code while preserving full pagination requirements.
    3. `references/ux-prototype.md:21`, `references/slide-guides.md:19`, `references/design-sync.md:9`: subordinated later visual defaults to the GPT visual-design guard and aligned guard wording.
    4. `references/t3.md:6`: added explicit `latest`-selector resolution rule against live `orchestrator_capabilities` before `delegate_task`.
    5. `FORK.md:34` (`Schema 13` → `14`), `references/review.md:175`, `docs/AG-GUIDE*.md`, `docs/CHEATSHEET*.md` (OpenCode consistency), `README.md:34` (base SHA `d6f5788`).
    6. `scripts/feature.test.js:461` (enabled v9.1.13 zh-TW `# 狀態` test on Linux) & `scripts/fork.test.js` (added `looper.select()` rejection/literal tests and `effort: 'default'` `--variant` omission test).
  - Post-fix verification: `node --test skills/agentflow/scripts/fork.test.js skills/agentflow/scripts/feature.test.js` — 38 tests, 34 pass (including new Linux zh-TW `# 狀態` test), 0 fail, 4 macOS-only skips.
  - Upstream hotspot noted for owner (not silently diverged): `scripts/feature-merge.js:87-96` passes `gpt-latest-*` literally to `codex exec` when resolving merge conflicts on default schema-14 template configs.

- [DONE] T-4 — Migrate repo `ag.json` (v8) → `.agentflow/ag.json` (schema 14) with private backup under `~/.aglite-backups/<UUID>` and verify zero lost settings and untouched `CLAUDE.md`.
  - Source: A-003
  - Backup: `/home/zup/.aglite-backups/eed58f8f-932e-4e13-b21d-9559efd1794c` (`orig_sha256: 1b77e2a0c2234567308f4173efd3a514a0a87ce0732057ef7d59a8ad4220d9dd`, `mapped_sha256: 93e8a5bcc33727627022c23535decfe7d905e5093cbe6f32c41cc9ce8a06487d`).
  - Verification: `skills/agentflow/scripts/feature-common.js` `discover()` validated `.agentflow/ag.json` at schema 14 (`canonical: true`); `CLAUDE.md` untouched.

- [DONE] T-5 — Close `A-003` in `.agentflow/devlog.md`, refresh `STATUS`, create clean local commits (no unasked push), and release `.devlog.md.owner` claim.
  - Source: A-003
  - Checks: AC-5, INV-2, INV-4

## Recovery

- **Last update:** 2026-11-23 13:40:00 +0800
- **Current item:** none
- **Last proven result:** Full suite 360 tests (349 pass, 0 fail, 11 skips) + post-council-fix targeted run 38 tests (34 pass, 0 fail, 4 macOS-only skips); `.agentflow/ag.json` schema 14 validated; local commits created; push awaiting owner confirmation.
- **Active blocker or running process:** None.
- **Expected paths:** `skills/agentflow/`, `README.md`, `ag.json` → `.agentflow/ag.json`, `.agentflow/devlog.md`, `.agentflow/artifacts/A-003-v9-1-13-sync/`.
- **Next safe action:** Await owner push confirmation and optional decision on upstream `feature-merge.js` `latest`-selector hotspot.
