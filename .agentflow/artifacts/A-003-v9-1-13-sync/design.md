# Design: Sync personal Agentflow fork to upstream v9.1.13

## Overview

This repository maintains a personal fork of `agfnow/agentflow` under `skills/agentflow/` for personal installation via `bunx skills add xup60521/skills --skill agentflow`, without pushing or opening PRs upstream. The fork sits on an uncommitted `v9.1.10` integration (`39331e3`) over committed `v9.1.6` (`8551665`), with 35 customized or local-only files covering T3 Code native routing, OpenCode CLI support, `.env.local`/`.env.production` worktree links, Linux/Windows recoverable disposal, Linux test enablement, `@xup60521/agentflow` identity, and the repository's GPT visual-design rule.

Syncing to upstream `v9.1.13` (`d6f5788`) brings in `spec-out`, `go-hunt`, `ux-prototype`, `verification`, `design-sync`, `slide-guides`, schema 14 (`save-evidence: on|off`), inline owner comment pickup, and opt-in `latest` model selectors (`gpt-latest-*`, `claude-latest-*`), while keeping every retained personal behavior intact and verifying the complete change with a three-model review council (`claude-opus-5-5`, `gpt-6.2-sol`, `gemini-4-neon`).

## Authority, Scope, and Exclusions

- **Original Ask (`A-003`):** Pull and compare latest `agfnow/agentflow` against `skills/agentflow/`, maintain the personal fork on track without merging upstream, then proceed with syncing to `v9.1.13`, following Agentflow procedures and reviewing the change with a council of `opus-5.5`, `gpt-6.2-sol`, and `gemini-4-neon`.
- **In scope:**
  - Three-way merge of upstream `v9.1.10..v9.1.13` onto the current `skills/agentflow/` tree, preserving all personal ports in `skills/agentflow/FORK.md`.
  - Add GPT visual-design and T3 native browser/HTML routing guards to new visual-design references (`references/ux-prototype.md`, `references/slide-guides.md`, and check `references/design-sync.md`).
  - Document OpenCode literal-pair boundary alongside upstream's `latest` selectors in `references/looper.md` and `FORK.md`, and add focused OpenCode regression tests in `scripts/fork.test.js`.
  - Update `skills/agentflow/CHANGELOG.md` (exact upstream `v9.1.13` changelog), `skills/agentflow/FORK.md`, `skills/agentflow/package.json` (`@xup60521/agentflow` `9.1.13`), guides/cheatsheets, and root `README.md`.
  - Run full `npm test` in `skills/agentflow/`.
  - Dispatch independent fresh-context council review to `claude-opus-5-5` (Claude), `gpt-6.2-sol` (Codex), and `gemini-4-neon` (Antigravity); repair any confirmed defects and re-verify.
  - Close out `A-002` cleanly, migrate root `ag.json` (v8) → `.agentflow/ag.json` (schema 14) with a private backup under `~/.aglite-backups/<UUID>`, and record `A-003` completion in `.agentflow/devlog.md`.
- **Exclusions:**
  - Never push to `agfnow/agentflow` or open an upstream PR.
  - Do not push to `origin/main` without explicit push authorization.
  - Preserve pre-existing untracked `CLAUDE.md` untouched (unrelated owner file).
  - Do not touch unrelated skills (`skills/html-summary/`).

## Approach

1. **Three-way merge (`v9.1.10 → v9.1.13`):** Apply exact upstream file additions/deletions/modifications using `v9.1.10` (`39331e3`) as the merge base and `v9.1.13` (`d6f5788`) as the incoming target. Resolve the 4 expected single-hunk textual conflicts (`SKILL.md`, `package.json`, `references/looper.md`, `docs/AG-GUIDE.tw.md`) manually to retain both fork rules and upstream updates.
2. **Fork semantic alignment:**
   - Guard visual-design references (`ux-prototype.md`, `slide-guides.md`, `design-sync.md`) with the repository's GPT visual-design rule and T3 HTML/browser routing (`references/t3.md`).
   - Verify `scripts/looper-agent.js` (`resolve_latest`) leaves OpenCode `provider/model/variant` literal pairs untouched and fails closed if a `latest` selector is paired with OpenCode; add red-first/focused test coverage in `scripts/fork.test.js`.
   - Update `CHANGELOG.md`, `FORK.md`, `docs/AG-GUIDE*.md`, `docs/CHEATSHEET*.md`, and `README.md`.
3. **Verification & Council Review:**
   - Run full `npm test` inside `skills/agentflow/`.
   - Dispatch parallel fresh-context read-only reviews to `claude-opus-5-5` (`effort: high`), `gpt-6.2-sol` (`reasoningEffort: high`), and `gemini-4-neon` (`thought_level: high`) covering outcome, intent/decisions, minimality, fork boundaries, risk triage (`low | mid | high`), and deep-review checks.
   - Address confirmed defects, re-run affected/full checks, and record risk disposition and human handoff.
4. **Repository Agentflow v8 → Schema 14 Migration & Local Commit:**
   - Back up root `ag.json` to `~/.aglite-backups/<UUID>` before moving and converting to `.agentflow/ag.json` (schema 14), preserving all owner settings and documenting retired v8 keys.
   - Commit the verified changes locally in clean, scoped commits while leaving `CLAUDE.md` untracked and remote pushes for owner approval.

## Invariants

- **INV-1 (Personal fork boundaries):** Starting from the personal `xup60521/skills` fork, every retained personal behavior in `FORK.md` (T3 routing, OpenCode CLI/variant/JSON parsing, `.env.local`/`.env.production` worktree links, Linux/Windows recoverable disposal, Linux tests, Claude `settings.local.json` hook inspection, `@xup60521/agentflow` identity, GPT visual-design rule) must remain intact after sync. Violation: any upstream file overwrites a personal port, drops `@xup60521/agentflow`, or omits the GPT visual-design guard on visual workflows.
- **INV-2 (No upstream leakage or unauthorized remote mutation):** Starting from local Git state, all upstream access stays read-only and no push/PR occurs to `agfnow` or unapproved remotes. Violation: any remote write or upstream contribution.
- **INV-3 (Schema 14 and OpenCode safety):** Starting from `v9.1.13` schema 14 validation and `latest` model selectors, `ag.json` requires `save-evidence: on|off` and `saving-mode: on|off`, OpenCode literal `provider/model/variant` pairs continue working unchanged, and unsupported `latest` + `opencode` pairs fail closed without substitution. Violation: OpenCode model strings misclassified as `latest` selectors or silently substituted.
- **INV-4 (Safe v8 config migration & foreign-file preservation):** Starting from root `ag.json` (v8) and untracked `CLAUDE.md`, an exact original backup exists outside the repo before relocation to `.agentflow/ag.json` (schema 14), all non-retired owner settings survive accurately, historical devlog bytes remain intact, and `CLAUDE.md` is untouched. Violation: lost owner setting, missing backup, rewritten history, or unintended edit to `CLAUDE.md`.

*(System invariants note: no checkout-root `.agentflow/sys-invariants.md` exists; no new durable system invariant file is created unless explicitly authorized.)*

## Acceptance Criteria

- **AC-1 (Upstream parity + fork preservation):** `skills/agentflow/` incorporates all 50 upstream `v9.1.10..v9.1.13` file changes (including all 7 new reference files and schema 14 template), `SKILL.md` and `package.json` report `9.1.13` with `@xup60521/agentflow`, `CHANGELOG.md` matches upstream `v9.1.13`, and `FORK.md` / `README.md` record base `d6f5788`. Proving check: file diff audit against upstream `v9.1.13` + `FORK.md` inventory.
- **AC-2 (Visual-design & T3 guards):** `references/ux-prototype.md` and `references/slide-guides.md` (and `design-sync.md` if applicable) explicitly enforce the GPT visual-design rule and T3 native HTML/browser routing consistent with `references/eli5.md` and `AGENTS.md`. Proving check: direct file inspection + council review.
- **AC-3 (Executable test suite & OpenCode boundary):** Full `npm test` in `skills/agentflow/` passes on Linux with 0 failures (platform skips like macOS Trash / missing zsh permitted), including new focused test coverage for OpenCode + `latest_selector` / `resolve_latest` behavior. Proving check: observed `npm test` output on Linux/Node.
- **AC-4 (Three-model council review):** Independent reviews from `claude-opus-5-5`, `gpt-6.2-sol`, and `gemini-4-neon` complete on the exact integrated diff; every confirmed defect is fixed and re-tested; risk disposition and any dissent/limits are reported honestly. Proving check: recorded council handles, findings, dispositions, and post-fix test pass.
- **AC-5 (Repo v8 migration & clean local delivery):** Root `ag.json` backed up outside repo and migrated to `.agentflow/ag.json` (schema 14); `A-002` closed and `A-003` recorded in `.agentflow/devlog.md`; `CLAUDE.md` remains untouched; local Git commits are clean and nothing is pushed unasked. Proving check: backup verification, parsed `.agentflow/ag.json`, `git status`, `git log`.

## Validation

- Exact diff audit of `skills/agentflow/` against upstream `v9.1.13` (`d6f5788`) verifying all 50 upstream changes and all 35 personal-delta paths.
- Focused OpenCode + `latest` test run (`node --test scripts/fork.test.js`) and full suite (`npm --prefix skills/agentflow test`) on Linux/Node.
- Independent 3-model council review (`claude-opus-5-5`, `gpt-6.2-sol`, `gemini-4-neon`) on the integrated working tree/commit, plus re-verification after any fixes.
- **Known proof limits:** No native Windows or macOS Trash execution on this Linux host; no live paid Codex/Claude/OpenCode CLI dispatch during fixture tests.

## Minimality Check

Applying `simple-check.md#check`:
- **Adequacy & scope:** Three-way merge from `v9.1.10` directly imports upstream `v9.1.13` without rewriting personal ports or adding custom scripts/tooling.
- **T3 native comparison:** Uses T3 `delegate_task` for cross-provider council members (`claude-opus-5-5`, `gpt-6.2-sol`) and native `invoke_subagent` for same-provider `gemini-4-neon`, rather than building any custom review runner or looper queue.
- **Subtraction:** Folding the uncommitted `v9.1.10` work and `v9.1.13` sync cleanly avoids unnecessary churn; keeping `skills/agentflow/` self-contained with zero new runtime dependencies minimizes maintenance burden.
