# Forma — Architecture

> **Status: repository audit required.** This is an audit checklist, not a verified architecture specification. Replace `NOT VERIFIED` fields only after inspecting the code. Do not invent filenames, database tables, endpoints or commands.

## Known deployment context (from prior project discussions)

- Application URL: `https://forma.oryvanta.xyz`.
- Deployment environment: personal Ubuntu server, Docker-based application.
- Earlier deployment directory: `/opt/oryvanta/forma-workout`.
- Earlier deployment identity: `forma-deploy`.
- Prior discussions referenced Python and FastAPI for the backend; verify this in the current code.
- Prior discussions mentioned GitHub Actions; inspect actual workflow files before describing triggers or permissions.

All of the above are **historical project context, not source-code verification**. Do not publish internal server addresses, tokens, database contents or credential values here.

## Repository map

**NOT VERIFIED.** Fill from the current repository tree, excluding generated artifacts and secret files.

| Responsibility | Actual path | Evidence |
|---|---|---|
| Frontend | NOT VERIFIED | |
| Backend/API | NOT VERIFIED | |
| Domain / business logic | NOT VERIFIED | |
| Persistence / models | NOT VERIFIED | |
| Database migrations | NOT VERIFIED | |
| Tests | NOT VERIFIED | |
| Containers and Compose | NOT VERIFIED | |
| GitHub Actions | NOT VERIFIED | |
| Assets | NOT VERIFIED | |

## Runtime and data flow

**NOT VERIFIED.** Document these paths based on imports, configuration names, entry points and code:

1. Browser or mobile web client to backend endpoints.
2. Authentication/session handling (if present).
3. Workout plans, completed sessions, exercises and set persistence.
4. Background jobs and external APIs (if present).
5. Development, staging and production configuration boundaries.

Do not include actual user records or environment variable **values**. Environment variable **names** may be documented if needed.

## Persistence

**NOT VERIFIED.** Determine:

- DB engine and client/ORM.
- Model definitions, primary keys and relationships.
- Migration mechanism and migration safety.
- Backup/restore responsibilities (avoid claiming backups are configured until checked).
- Handling of plan versus completed-workout data.

## Docker and deployment

**NOT VERIFIED.** From `Dockerfile*`, `compose*.yml`, deployment scripts and `.github/workflows/`, document:

- Build contexts, services and internal ports.
- Persistent volumes and shared networks.
- Healthcheck behaviour.
- Which branch deploys where and whether approval is required.
- Permissions available to a deployment identity.

The coding agent must **not** execute deployment commands, open production `.env` files, modify infrastructure, or access the Docker daemon for the purpose of this documentation task.

## Testing and CI

**NOT VERIFIED.** List actual commands and checks, with paths to their configuration. Never assume `pytest`, `npm test`, lint, typecheck or build targets exist without verifying them.

## Open architecture questions

- What frontend framework and package manager are currently used?
- Which persistence engine and schema migration strategy are in place?
- How are sessions, authorization and workout data isolated between users?
- Does the project already have a separate staging environment?
- Are CI checks and production deployment split into separate workflows?

Remove this section only when every answer has been verified against actual repository evidence.
