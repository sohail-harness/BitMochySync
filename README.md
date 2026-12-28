# BitMochySync

**An open-source project to make BitChord and Mochy show the same listening history and statistics.**

> **Project status: early planning.** The repository is set up; implementation has not started.

## Goal

BitMochySync first aims to transfer listening statistics between BitChord and Mochy. Matching native Stats screens is a secondary goal: we will pursue it where the apps' data formats and supported integration points allow it.

A shared statistics view is an acceptable first milestone; Last.fm-only sync is not the goal.

## Important technical requirement

Matching statistics inside each app requires a supported way to import or write listening-history records in **both** apps. A normal Mochy module may not have permission to modify Mochy's private listening database. We will verify the available interfaces before choosing an implementation. If Mochy needs a core change, we will prepare that as a separate, reviewable contribution rather than bypassing app protections.

## Planned approach

1. Inspect the export and import formats of both apps.
2. Define a neutral, documented listening-history format.
3. Build safe import/export and duplicate-detection logic.
4. Integrate with each app through supported interfaces.
5. Test on copied sample data before touching a user's real library.

## Design principles

- Local-first: no account or cloud server required for basic transfers.
- No destructive edits to source backups.
- Duplicate-aware and repeatable imports.
- Transparent reports of imported, skipped, and unmatched records.
- User-controlled backups and confirmation before writing data.

## Current milestone

**Milestone 0 — discovery:** document the formats and find supported native integration points.

See [the architecture notes](docs/architecture.md) and [the data model](docs/data-model.md).

## Contributions

See [CONTRIBUTING.md](CONTRIBUTING.md). Early help with format research and testing is welcome.
