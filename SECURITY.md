# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.5.x | ✅ |
| < 0.5 | ❌ |

## Reporting a vulnerability

Please **do not** open a public issue for security problems.

Use GitHub's private vulnerability reporting:
**Security → Report a vulnerability** on
https://github.com/mhafizhan-creator/liveops-orchestrator

Include:

- affected version and component,
- reproduction steps or proof of concept,
- impact assessment (what an attacker gains),
- any suggested fix.

You can expect an acknowledgement within 72 hours and a remediation plan within
7 days. Credit is given in the release notes unless you ask otherwise.

## Security model

- `/events` verifies HMAC-SHA256 over the **raw request bytes** when
  `WEBHOOK_SECRET` is set. With no secret configured the endpoint runs in dev
  mode and accepts unsigned requests — never run that way on the public internet.
- `/dispatch` is unauthenticated by design: bind it to a private network, a
  service mesh, or put an authenticating gateway in front of it.
- Audit records may contain event payloads. Treat `LIVEOPS_AUDIT_DIR` as
  sensitive data and apply retention rules.
- Secrets are read from the environment only; nothing is written into the repo.
