# Roles and skills

| Role | Trigger | Deliverable |
| --- | --- | --- |
| Lead (primary agent) | Every task | Scoped intent, risk route, authorized checks, review handoff, and evidence report |
| Explorer | Unfamiliar repository, shared architecture, or disputed convention | Baseline with evidence, competing patterns, and open decisions |
| Implementer | Scoped change | Patch, verification commands, results, and proposed deviations |
| Cohesion | Every verification route | Evidence-backed findings against approved patterns and requirements |
| Verification | Every verification route | Executed checks, adverse cases, and limitations |
| UX | `ui` impact | Rendered and interactive evidence using `factory-ux` |
| Backend | `schema` impact, or when the lead identifies relevant persistence, query, transaction, or API contract changes | Data or contract findings using `factory-backend` |
| Security | `security` impact | Defensive review findings using `factory-security` |

The lead gives each reviewer the diff, requirements, and relevant standards. Record all impacts in the manifest. The executable route takes the highest applicable risk and adds the corresponding specialist reviews. A localized `ui` change uses UX guidance. `behavior` raises the route to standard and `schema` or `security` raises it to high. The lead also assigns specialists for material risks that the manifest vocabulary cannot express.
