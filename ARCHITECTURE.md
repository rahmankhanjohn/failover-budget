# Architecture: failover-budget

## Overview
DNS/GSLB failover measurement; resolver cache hold analysis

## System Diagram
```mermaid
graph TD
    A[Client] --> B[API Gateway]
    B --> C[Service]
    C --> D[(Database)]
    C --> E[Cache]
```

## Components
| Component | Technology | Purpose |
|-----------|------------|---------|
| API | Go/Python | HTTP/gRPC |
| Storage | PostgreSQL/Redis | Persistence |
| Cache | Redis | Caching |

## Data Flow
1. Request enters via API
2. Validation & auth
3. Business logic
4. Persistence
5. Response

## Security Boundaries
- TLS 1.3 everywhere
- PQC-hybrid where available
- mTLS between services

## Deployment
- Container: Docker
- Orchestration: Kubernetes
- CI/CD: GitHub Actions
