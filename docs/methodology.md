# Methodology (SSOT)

## §1 Purpose
This document is the single source of truth for all process gates, schemas, and quality bars.
All AI-assisted sessions must follow this document without re-stating or duplicating its rules.

---

## §2 Project
**Name:** narrative-sync  
**Description:** Semantic video composition tool — automatically maps narration to source footage using multimodal embeddings, actor recognition, and scene understanding. Exports FCPXML/AAF timelines.

---

## §3 Session Workflow

1. Load context: `handoff.md` → `scope.md` → `design.md` → `tracker.md` → `todo.md`
2. Emit **Opening Brief** (template §12)
3. Pick the highest-priority `not-started` or `in-progress` task from `tracker.md`
4. Implement changes in small, verifiable increments
5. Run verification steps defined in the task's acceptance criteria
6. Update `tracker.md` task status
7. Emit **Closing Report** (template §12) and update `handoff.md`

---

## §4 Handoff Schema (8 required sections, exact headings)

```markdown
## Last Session Summary
## Active Branch
## Completed This Session
## In Progress (carry over)
## Blockers
## Next Recommended Task
## Environment Notes
## Open Decisions
```

---

## §5 Task Acceptance Criteria

Every task in `tracker.md` must have:
- **Given / When / Then** format, or numbered acceptance criteria
- At least one automated verification step (test, curl, UI smoke test)
- Clear definition of "done" — no ambiguous criteria

---

## §6 Definition of Done

A task is **Done** when:
- [ ] Code written and all acceptance criteria verified
- [ ] Tests added (unit where pure logic, integration where I/O is involved)
- [ ] No new linting errors (`ruff check`, `tsc --noEmit`)
- [ ] `docker compose up` still healthy
- [ ] `tracker.md` status set to `done`
- [ ] `handoff.md` updated

---

## §7 Testing & Coverage

- **Backend:** `pytest` with `pytest-asyncio`. Minimum coverage: 70% for service layer.
- **Frontend:** `vitest` for unit tests, no coverage gate initially.
- Use fixtures / dependency injection to isolate DB in tests.
- Tests live in `backend/tests/` and `frontend/src/__tests__/`.

---

## §8 Security & Secrets

- All secrets via environment variables (`.env`, never committed)
- `.env.example` documents all required variables without real values
- No hardcoded credentials anywhere in source
- `OPENAI_API_KEY` never logged

---

## §9 CI Expectations

- GitHub Actions CI runs on every PR to `main`
- Jobs: `lint` (ruff + eslint), `test` (pytest + vitest), `build` (docker compose build)
- All jobs must pass before merging

---

## §10 Branching & PRs

- `main` — stable, deployable
- `dev` — active development branch
- Feature branches: `feature/<task-id>-<short-description>`
- PRs require passing CI and a brief description of changes

---

## §11 Error Recovery

- If a migration is broken: roll back with `alembic downgrade -1`, fix, re-run
- If Docker build fails: check `docker compose logs <service>` first
- If embeddings are wrong dimensions: wipe the `shots`/`narration_segments` tables and re-process
- If a session is interrupted: write partial state to `handoff.md` before stopping

---

## §12 Templates

### Opening Brief
```markdown
## Opening Brief
**Context Summary:** [2-3 sentences from handoff.md]
**Active Task:** T-### [title] — Acceptance: [criteria from tracker.md]
**Plan for This Session:** [2-4 concrete steps]
**Questions/Assumptions:** [anything ambiguous or risky]
**Success Looks Like:** [specific artifacts + verification outputs]
```

### Closing Report
```markdown
## Closing Report
**Completed:** [T-### list]
**Verified By:** [commands run + outputs]
**What Changed:** [files modified/created]
**Carry Over:** [anything not finished]
**Next Session Start:** [recommended T-### and first action]
```
