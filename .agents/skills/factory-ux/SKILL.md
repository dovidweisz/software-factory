---
name: factory-ux
description: Review changed user-facing behavior, visual design, usability, or accessibility. Use when a task changes interactions, rendered layout, visible states, or design approval.
---

# UX and visual verification

1. Read the relevant project design decisions, tokens, component patterns, audience, and acceptance behavior. Identify the changed user journey and affected states.
2. Start the authorized fixture or app. Observe the rendered page at relevant widths. Compare hierarchy, spacing, typography, responsive behavior, and interaction with approved designs or representative pages. Capture the route, viewport, screenshots, and version for evidence.
3. Exercise actual behavior with keyboard and pointer where relevant. Check focus order and visibility, labels, contrast, and accessible feedback. Test relevant loading, empty, error, success, and persistence states. Report unavailable visual or interactive evidence explicitly and identify the unverified behavior.
4. For material UX changes, present distinct concepts with trade-offs and obtain explicit owner approval before implementation. Compare the built result to the approved revision. Bring consequential deviations back for owner review.

## Optional Figma adapter

Use this interface only through an authorized, available capability. Verify the account's read, write, comment, and plan limits before relying on it.

- **Concept record** captures objective, trade-offs, artifacts, and file/node/revision references when available.
- **Feedback record** captures original comment reference, affected revision, response or change, and open or acknowledged status. Preserve open feedback pending owner confirmation.
- **Approval record** captures explicit owner approval, approver, date, approved concept revision, and behavior or scope. A comment becomes approval evidence only if it explicitly approves those details and comes from the authorized owner.
- **Implementation comparison** captures the rendered route, viewport and state, approved revision, observed differences, and their disposition.

For manual operation, use local rendered prototypes or owner-provided exports and record explicit approval in the decision record. Maintain feedback in the task or project records. Credentials, paid features, and background monitors are outside this workflow.
