# Forma — Development Workflow

> **Status: proposed team workflow.** Branch names and review rules below are intended policy; confirm that GitHub branch protection, environments and CI are actually configured before calling them enforced.

## Branching model

- `main`: stable production release branch. Never commit directly.
- `develop`: integration branch for reviewed features. Never commit directly.
- `feature/<short-name>`: new functionality, branched from up-to-date `develop`.
- `fix/<short-name>`: focused bug fix, branched from up-to-date `develop`.
- Each developer and Codex task uses an independent branch and PR.

Create a task branch locally:

```bash
git fetch origin
git switch develop
git pull --ff-only origin develop
git switch -c feature/describe-task
```

The `develop` branch must already exist; do not recreate or force-update it.

## Pull request process

1. Inspect root `AGENTS.md`, the closest relevant docs and the target module before editing.
2. Change only the requested behaviour; avoid unrelated refactors.
3. Add or adjust relevant tests and documentation.
4. Run **actual repository-supported** targeted checks and record the results.
5. Open a PR against `develop`; explain scope, test results, risks and any migration impact.
6. Require human review before merging. Don't self-merge from Codex.
7. Merge `develop` into `main` through a separately reviewed release PR, after verification.

Example (only if GitHub CLI is installed and authenticated):

```bash
git push -u origin feature/describe-task
gh pr create --base develop --head feature/describe-task --fill
```

## GitHub settings to verify

- Protect `main` and `develop` with PR-only merges (when supported by the repository plan).
- Prevent force pushes/deletion of protected branches.
- Require relevant status checks *after discovering real CI job names*.
- Require at least one reviewer who did not author the change, where supported.
- Limit write access and use least-privilege GitHub Actions permissions.
- Keep production deployment secrets out of task execution environments.

## Codex task conventions

- Start every task from the latest `develop`; create one new branch per task.
- Use root `AGENTS.md` as the authoritative agent instructions.
- Review only relevant files before broad searches to reduce token use.
- Never read, print or edit secrets, `.env` values or private user data.
- Do not edit deployment, CI, dependency locks or migrations without explicit task scope.
- Run targeted tests; report skipped tests honestly.
- End with a short summary: changes, checks, risks, branch and PR.

## Local setup and test commands

**NOT VERIFIED.** A repository-aware reviewer must fill this section from real lockfiles, scripts, Docker files and test configs. Do not invent package manager commands.

## Environment safety

Development, staging and production should have separate data and deployment permissions. A code-writing agent should not have broad SSH, root, Docker socket or production database access. GitHub Actions deployment credentials should be tightly scoped and available only to the intended deployment jobs/environments.

## Documentation-only audit task

When preparing the first documentation PR, include only `docs/PROJECT.md`, `docs/ARCHITECTURE.md`, and `docs/DEVELOPMENT.md` (plus `AGENTS.md` only if its existing content needs explicitly requested changes). Do not change code, tests, migrations, dependencies, CI/CD or infrastructure.

For every statement about the existing application, cite the concrete repository path in the PR description. If it cannot be verified, keep it explicitly `NOT VERIFIED` or remove it. The PR must target `develop`.
