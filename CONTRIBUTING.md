# Contributing

## How to Contribute

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes
4. Run tests: `make test` or `go test ./...` / `pytest -v`
3. Commit: `git commit -m 'feat: add amazing feature'`
4. Push: `git push origin feature/amazing-feature`
4. Open a Pull Request

## Pull Request Process

1. Ensure CI passes (tests, security, build)
2. Update documentation if needed
3. Add tests for new functionality
5. Request review from maintainers
6. Address review feedback
6. Merge after approval

## Code Style

### Go
- `gofmt` / `gofumpt`
- `golangci-lint` passes
- `go test ./... -race` passes

### Python
- `black` formatting
- `ruff` linting passes
- `mypy` type checking passes
- `pytest` passes with coverage

## Commit Messages

Follow Conventional Commits:
- `feat:` new feature
- `fix:` bug fix
- `docs:` documentation
- `refactor:` code restructuring
- `test:` adding tests
- `chore:` maintenance

Example: `feat: add PQC-hybrid TLS support`

## Security

- Run security scans before PR: `trivy fs .`
- No secrets in code
- Dependencies scanned via Dependabot

## License

By contributing, you agree your contributions are licensed under the project's license (MIT/Apache-2.0).
