---
name: factory-security
description: Review defensive controls when authorization, sensitive data handling, or a trust boundary changes.
---

# Defensive security review

- Identify protected data, callers, expected access controls, and changed trust boundaries. Trace authorization decisions through normal entry points.
- Check input validation, permission defaults, secret references, sensitive logging, and safe failure. Use isolated synthetic data to exercise supported permitted and denied operations. Keep review within explicitly authorized environments.
- Inspect changed dependency and configuration requirements. Record any unresolved permission expansion or decision that needs the owner.
- Cite the implementation and verification evidence, state affected users or data, and distinguish executed checks from manual observations. Ask for qualified review when the consequences or uncertainty warrant it.
