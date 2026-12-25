# Initial Codex implementation assignment — milestone 1

Build the minimum usable Codex-native software factory described in SPECIFICATION.md. Read the complete specification, then work in a branch and present a proposed change. This is a bootstrap assignment, not an authorization to deploy or operate on other repositories.

## Deliverables

1. Keep root AGENTS.md short. Implement a small core constitution, an owner preference profile, a project-standard schema/template, and a catalog of available roles/skills with triggers. Preserve the founding specification as the source of intent. Avoid duplicating long instructions or hardcoding technology.
2. Verify current official Codex docs and the actual Cloud/CLI feature surface: .codex/agents/*.toml (custom roles; name, description, developer_instructions), skill discovery and SKILL.md format, repository-scoped instructions and configuration, native delegation, and any constraints on external project access. Use supported locations rather than guessing. Provide a documented, repeatable target-repo bootstrap mechanism; do not require another private repository to be accessible in the first task.
3. Configure a lead workflow and independent roles for exploration, implementation, code cohesion, verification, UX/visual/usability, database/backend and security as appropriate. Keep instructions role-specific; only load skills based on impact/risk. Demonstrate native subagent delegation if available. If Cloud lacks a necessary feature, document the limitation and a supported manual/CLI fallback, not a simulated claim of delegation.
4. Implement onboarding templates and a workflow for inconsistent legacy codebases. Capture explicit vs inferred conventions, evidence, known debt, forward-looking standards, and incremental ratchet cleanup. Provide decision/exception records, risk routing, retry limits and explicit escalation.
5. Implement a minimal executable verification interface with pluggable project commands and machine-readable pass/fail/skipped/blocked results. Do not use arbitrary untrusted command strings blindly; run authorized project-specific checks within isolated fixtures. Provide a concise evidence report with risk, required checks, actual results, independent reviews, exceptions and residual uncertainty. Critical checks must be capable of failing a CI run independently of agent assertions. Do not enable paid CI or workflows that automatically consume quota without approval. Document how to configure required checks on an eligible repository.
6. Add on-demand frontend/UX and SQL/backend verification guidance. Include Figma approval and comment workflow as an optional adapter/interface with explicit owner approval markers and a manual fallback. Do not connect external accounts, use secrets, require a paid Figma plan, or build a persistent polling service for this milestone.
7. Build small self-contained contrasting examples/fixtures (prefer a TypeScript frontend and Python/SQLite backend, or justify simpler alternatives if tools are unavailable). Include an intentional failing check, a pattern inconsistency, a legitimate exception, and a low-risk task. Test routing decisions and missing tooling, verification results and reporting, failure behavior, and independence of review. Demonstrate that a UI-only low-risk change does not load SQL-specific instructions, and a risky schema change does. No real user data.
8. Document how to use the factory on a new/existing repository from Cloud and CLI, including setup assumptions, how to run checks, how to review results and stop conditions. Document future architecture and deferred tasks without developing an orchestration service yet.

## Acceptance criteria

- Clean clone has clear instructions and reproducible local fixture checks without paid services or external credentials.
- Small always-loaded instructions and on-demand specialists, with explicit native delegation where supported.
- Factory, owner and project standards live in distinct places; local patterns are evidence-backed and can evolve through recorded decisions.
- A failed mandatory check cannot produce a passing report; skipped/unavailable checks are visible.
- No test claims without actual execution; any missing runtime capability is documented.
- Exception process demands independent review and leaves narrowly scoped, auditable records. Significant decisions require owner approval.
- Quality report is understandable to a product owner who is not an SQL/backend expert.
- UX review examines actual behavior/visuals when tools permit and respects established design patterns.
- Demonstrate two contrasting fixture workflows and report limitations, repetition, cost/time overhead where observable, and what still needs human oversight.
- No deployment, automatic merge, real database access, paid API, new subscriptions, or changes to unrelated repos.

## Working method

First inspect the repository and make a short implementation plan. Use native subagents for independent exploration and review where supported; avoid shared-file conflicts. Implement the smallest coherent solution first, run tests, fix findings, and independently re-review relevant changes before reporting. Do not overengineer. If a requirement cannot be safely satisfied, report the precise blocker. Submit your proposed changes for review, including commands/results and unresolved issues. Do not rewrite the founding specification without proposing a decision to the owner.
