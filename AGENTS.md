---
description: Workspace rules and persistent project knowledge protocol for Life Maxxing.
---

# AGENTS.md — Life Maxxing

## Project Knowledge

The persistent project knowledge base for **Life Maxxing** lives in:

- Repository location: `project-knowledge/` (`/Users/jameseyo/Code/life-maxxing/project-knowledge/`)
  - `project-knowledge/overview.md` — Product vision, architecture, and data integration specifications
  - `project-knowledge/status.md` — Current project phase, module planning/build readiness, and repo audit
  - `project-knowledge/decisions.md` — Material product and architecture decisions with rationale
  - `project-knowledge/progress.md` — Timestamped log of completed milestones, research, and verification results

*(If an external Obsidian vault mirror is added later, keep both locations synced identically.)*

### Reading Protocol
Before planning work, answering project-history questions, or making product or architecture decisions, read the relevant notes from `project-knowledge/`:
1. Start with `project-knowledge/overview.md` and `project-knowledge/status.md`.
2. Consult `project-knowledge/decisions.md` and `project-knowledge/progress.md` when the task needs historical context, prior technical investigations, or decision rationale.
3. Read only notes relevant to the current task.

### Source of Truth & Conflict Resolution
- Treat the **repository code** as the source of truth for the current implementation.
- Treat the **`project-knowledge/` notes** as the source of truth for product intent, decisions, research findings, terminology, and historical context.
- If repository code and `project-knowledge/` notes conflict, call out the conflict explicitly and ask the user before changing behavior based on stale or ambiguous information.

### Continuous Maintenance Protocol
As project changes and decisions happen, keep `project-knowledge/` current **without requiring a separate user request**:
- `project-knowledge/status.md`: Update the current project state after verified changes or newly locked-in planning milestones.
- `project-knowledge/decisions.md`: Record material product, UX, or architecture decisions and their rationale.
- `project-knowledge/progress.md`: Record meaningful completed work, technical verifications, and timestamps (`Asia/Manila`, `UTC+08:00`).
- `project-knowledge/overview.md`: Update when core system architecture or module scope changes.

Update only information affected by the current task. Preserve existing useful content, and **never claim unverified work as complete**. Never copy secrets, API keys, broker passwords, or private credentials into `project-knowledge/` or the repository.

---

## Workflow & Planning Guardrails

- **Planning Before Coding**: When the project or a feature is in planning/discussion mode, **do not create or modify application code** until the user explicitly gives the green light to build.
- **Zero Glazing**: Give straight, technically accurate assessments of platform constraints (iOS sandboxing, API limits, scraping caveats) rather than overpromising automation that an OS or vendor blocks.
