
# Forma — Codex Instructions

## Project
Forma is a workout planning and tracking web application.
Backend: Python, FastAPI.
Deployment: Docker Compose.
Production: forma.oryvanta.xyz.

## Context
- Read docs/PROJECT.md for product requirements.
- Read docs/ARCHITECTURE.md for architecture.
- Inspect actual code before assuming implementation details.
- Existing working behavior must be preserved.

## Development workflow
- Use develop as the base branch.
- Create a separate feature/* or fix/* branch per task.
- Never push directly to main or develop.
- Keep changes focused on the requested task.
- Do not refactor unrelated modules.
- Reuse existing project patterns and dependencies.
- Add or update relevant tests.
- Run relevant checks before proposing a PR.

## Security
- Never commit credentials, tokens or .env files.
- Never modify production data.
- Never execute production deployments.
- Do not modify CI/CD or infrastructure unless requested.
- Ask before destructive operations or database migrations.

## Efficiency
- Inspect only relevant files first.
- Avoid repeatedly scanning the entire repository.
- Prefer targeted tests over full suites during iteration.
- Keep responses concise.

## Completion
Report:
1. What changed.
2. What was tested and the results.
3. Any unresolved risks.
4. The branch and PR details, if created.