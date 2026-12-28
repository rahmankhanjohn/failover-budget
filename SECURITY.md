# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| Latest release | ✅ |
| Previous release | ⚠️ Security fixes only |

## Reporting a Vulnerability

Please report security vulnerabilities to **security@rahmankhanjohn.dev** (PGP key available on GitHub profile).

Do **not** open public issues for security vulnerabilities.

### Response Timeline
- **Acknowledgment**: Within 48 hours
- **Initial Assessment**: Within 5 business days
- **Fix Timeline**: Critical: 7 days | High: 30 days | Medium: 90 days

### Disclosure Policy
- Coordinated disclosure preferred
- 90-day disclosure timeline after fix
- Credit given in release notes (unless anonymous requested)

## Security Features

### Supply Chain
- SLSA Level 2 provenance
- cosign keyless signing
- SBOM (SPDX) on every release
- Dependency pinning (Go modules / pip lockfiles)

### Runtime
- No hardcoded secrets
- Least privilege principles
- Input validation on all inputs
- Rate limiting on public endpoints

### Compliance
- TLS 1.3 only (PQC-hybrid where available)
- PQC-ready: ML-KEM-768, ML-DSA-65 roadmap
- SLSA Level 2 provenance
- cosign keyless signing
- SBOM (SPDX) on every release

## Security Contacts
- **Primary**: Rahman Khan (security@rahmankhanjohn.dev)
- **PGP**: Available on GitHub profile
- **Emergency**: GitHub Security Advisory (private)

## Acknowledgments
We thank the security community for responsible disclosure.
