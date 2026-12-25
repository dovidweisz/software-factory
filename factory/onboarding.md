# Project onboarding

1. Work in the authorized checkout. Read project instructions and current standards. Locate entry points, build and test commands, boundaries, dependencies, data ownership, and relevant design artifacts. Record the revision and exact evidence paths.
2. Copy [the project template](templates/project.md) to `.factory/project.md` for a project without a baseline. Review existing baselines before changes. For a new project, propose only the decisions needed for the current scope.
3. For a legacy project, use the observation table to capture an explicit decision, strong convention, ambiguous variant, or likely historical accident. Include representative examples and counterexamples, their scope and recency, and the trade-offs of keeping each pattern. Frequency is one input. A repeated defect stays a defect.
4. Reproduce project behavior with its existing checks. Add characterization coverage before changing a poorly understood path when practical. Record observed failures, inaccessible tooling, and missing design evidence as such.
5. Propose the smallest coherent forward-looking baseline. Have an independent explorer or reviewer verify the evidence. Record consequential changes with [a decision](templates/decision.md) for owner review.
6. Apply the approved baseline to new and materially modified code. Record debt with a concrete example, expected impact, and trigger for revisiting it. Limit cleanup to the current scope and preserve behavior. Use a separate decision and rollout for migrations across the project.
