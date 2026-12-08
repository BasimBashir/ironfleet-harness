# Changelog

All notable changes to the IronFleet harness. Versions follow the zip name
(`IronFleet-harness-<version>-<os>.zip`) and `pyproject.toml` (`version`, the
single source — the drift test pins `harness.__version__` to it).

## [1.0.3] — unreleased

### Fixed
- Agents no longer load skills from the user's global skill folders
  (`OPENCODE_DISABLE_EXTERNAL_SKILLS=1`).
- Removed the company name from the nz-contract-reviewer skill.
- Removed the Cognee and Neo4j references from nz-memory-systems,
  nz-data-structure-protocol and nz-varlock.
- Skills whose tool is not built yet are no longer offered to agents (5 of 26 offered until
  the deferred tools are ported).
- Mounting a workspace now removes skills that are no longer offered or uploaded.
- Skill uploads are recorded with a sha256 of their content, and never go live without
  their audit entry.
- Ingesting while the local embedding model is down now returns a clear 503 telling you to
  start Ollama and pull bge-m3, instead of a server error; embedding and rerank failures say why.
- Agents asked for work whose tool is not built yet (a limitation date, an interest figure)
  now write `[TOOL UNAVAILABLE]` and say a lawyer must do it, instead of working it out
  themselves; this covers every stage and the moot gate's rounds.
- `/healthz` reports the release as `app_version`.
- The Audit tables show each row's inputs digest, so a skill upload's sha256 is visible.
- A failed skill upload says why beside the Upload button, and no longer leaves the previous
  "Uploaded …" line next to the error.

### Changed
- Brought the version label up to the release number, including the installer's own copy.

## [1.0.2] — 2026-11-27

### Added
- IronFleet.app packer and Darwin packaging fixes on macOS.

### Fixed
- Moot statutory-demand blocks.
- Honest provider errors.
- Verify timeout.

## [1.0.1] — 2026-11-18

### Fixed
- Ship `bin/`.
- Keep agents working after a refused read.
- Disk check.

## [1.0.0] — 2026-11-16

First tagged release of the harness platform (M12 plus the UX pass; M10 and
M11 are recorded under 0.2.0).

### Added
- Guided workspace UX-1…UX-7: matter-first command centre, run execution
  overview, dependency stepper, typed activity stream, evidence-first document
  viewer, shared polish, and end-to-end acceptance.
- Public signup with admin approval; collapsible run drawer; live worker leg
  with run-driven lifecycle advance; deadline register.
- Live streaming of every agent step and LLM call, with usage per model and per
  user.
- M12 Release A pack and weekly report.

### Fixed
- Agent workspaces no longer leak files across matters.
- Directory corpus sources account for every file.

### Changed
- Public README, all-rights-reserved licence, and ignored local case material.

## [0.2.0] — 2026-11-10

First packaged release of the platform layer (M1–M10). The engine (gate, trace,
scheduler, packaging, TUI, RAG, providers) shipped as 0.1.x.

### Added
- **M1** security hardening of the privileged store path.
- **M2** owner-rulings ledger (documented decisions with dates).
- **M3** substrate relocation (drive workspaces + mount under the installed package).
- **M4** durable execution: platform.db, executions/tasks/approvals/audit_events
  (append-only hash chain), worker with lease-claimed tasks.
- **M5** case lifecycle: cases, case_events, strategy_versions, proposals,
  predictions, outcomes, deadlines, flaws, facts, evidence tables.
- **M6** moot gate + hearing-prep stage (flaw ledger, max-4 rounds,
  `status: final` hook deny; /moot /hearing-pack /mock-hearing in the plugin).
- **M7** REST + SSE API (`python -m harness.api serve`, loopback-only, bearer
  auth, idempotency keys, roles/permissions).
- **M8** guided workspace: React client served at /, intake → matter → execution
  journey, swarm board, counsel chat, users/roles screens, observability (M10).
- **M9** enforcement / appeal / settlement post-judgment workflows.
- **M10** swarm orchestration, counsel chat, users & roles, build observability.
- **M11** reliability + deployment: store migrations (`harness migrate`,
  `PRAGMA user_version` + additive-only steps), cross-OS backup/restore drill
  (`scripts/restore_drill.py`), crash-log capture (local only), Linux
  install/verify scripts, help docs (firm + self-rep modes), terms/privacy/
  verification-disclosure drafts (pending R-1), the release runbook
  (`docs/enterprise/11-release-runbook.md`).

### Policy
- All inference stays local-first through the egress gate (127.0.0.1:7373);
  no telemetry, ever — asserted by a drift test.
- Installers ship unsigned + sha256-checksummed for this release (owner ruling
  2026-11-10); signing hooks are env-driven (`IRONFLEET_CODESIGN_ID`,
  `IRONFLEET_NOTARY_PROFILE` on macOS) for a future signed release.

## [0.1.0] — 2026-10-16

The engine: egress proxy + gate with provenance verification (CR-3), trace
store, scheduler caps + same-case queue, opencode mount (Path A), macOS
packaging recipe (S7g-W; the Mac build is S7g-M), R3 TUI research gate, RAG
connector (store-clean corpus), provider registry + keychain, R2 Windows
installer + PREREQUISITES + first-run drive smoke.
