# M10 scope and preservation record

- M10 code change: pinned local Playwright dependency moved from development requirements into runtime requirements; the M05 runtime scope check was extended to allow exactly those two requirement-file changes while retaining the complete baseline comparison.
- M10 documentation/evidence changes: README, demo guide, feature matrix, development status, M10 report, test logs, evaluator evidence, acceptance/status records and curated screenshots.
- No M02-M06 calculation engine or historical climate snapshot was modified by the M10 diff.
- Pre-existing M05/M06 working-tree modifications were recorded in a separate commit `79eb11166ac3d120332b1296f2851bcc64884704` during task execution. The M10 implementation commit `d8b46ffca8bed66f0a08b9e25f75513219b2070d` and follow-up documentation commit `a2b8c2317a1307b7447e1f7107b41ec3aef88c2e` have only M10 paths.
- Additional local M10 browser captures and logs remain on disk, uncommitted. The release archive includes a curated subset and excludes temporary databases, virtual environments, model weights, credentials, `.git`, historical evidence bundles and Playwright browser traces.
