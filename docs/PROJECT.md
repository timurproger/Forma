# Forma — Product Overview

> **Status: draft.** This file is based on previously discussed product requirements, **not** a review of the current repository. Before merging it, an agent must verify implementation status against source code and tests. Never infer that a feature is implemented because it is listed here.

## Purpose

Forma is a workout planning and tracking application. Its goal is to make it easy to schedule training sessions, log actual performance and review progress without adding friction to everyday use.

## Product principles

- Recording a workout should be fast and intuitive.
- Planned and completed sessions must be clearly distinguished.
- Suggestions must not silently overwrite a user's plans or logged results.
- The interface should be usable on mobile devices.
- New AI features should remain optional and must not interrupt the core workout flow.

## Requirements discussed with the product owner

These describe **intended behaviour**; the actual implementation status is **unverified** until a repository audit.

| Capability | Product requirement | Implementation |
|---|---|---|
| Exercise selection | Browse and select exercises | **To verify** |
| Workout logging | Record exercises, sets, repetitions and weights | **To verify** |
| Calendar | Schedule workouts by date | **To verify** |
| Completed workouts | Record what was actually performed | **To verify** |
| Weekly goal | Track progress towards four sessions per week | **To verify** |
| Appearance | Light theme with optional dark mode | **To verify** |
| Calendar export | Export planned sessions for iPhone calendar | **To verify** |
| Exercise media | Display useful exercise images | **To verify** |
| Progress analytics | Show training history and performance trends | **To verify** |

## Future ideas — not evidence of existing code

- Parse free-form workout descriptions into editable plans using an LLM.
- Compare planned and actual sets after a workout, with an opt-in review flow.
- Provide actionable training insights with AI assistance.
- Suggest rescheduling workouts while avoiding conflicts and excessive consecutive training days; users retain control.
- Explore subscription features around advanced coaching and analytics.

## Known follow-up topics from prior discussions

- Improve custom dropdown styling.
- Add or refine exercise images.
- Build or improve statistics screens.
- Investigate an unnecessary login prompt.

These are **backlog topics**, not confirmed bugs in the current checkout.

## Verification checklist for the repository reviewer

Before approving this document, link each implemented capability to its actual route, component, service, test or API endpoint. Identify the frontend technology, the persistence layer, authentication mechanism and deployment constraints from source files. If code and requirements differ, report the difference rather than silently changing either.
