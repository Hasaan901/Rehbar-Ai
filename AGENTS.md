# Local Evidence and Independent Review Protocol

Effective immediately, routine ZIP archive generation and manual uploads are no longer required.

The user authorizes Codex to read project source files, tests, documentation, Git history and QA evidence directly from:

`/Users/hasaanahmed/Desktop/lums-Hack`

## Implementation Agent

- Implement only the currently authorized milestone.
- Execute all mandatory acceptance and regression tests.
- Maintain complete local QA evidence.
- Commit only authorized changes.
- Never self-approve a milestone.

## Independent Reviewer

Use a separate Codex session or independent reviewer agent that did not implement the changes.

The reviewer must:

- Read source files directly from the local repository.
- Inspect Git diffs and commit history.
- Independently execute mandatory tests.
- Design additional adversarial tests.
- Verify previously reported defects.
- Inspect privacy, security, correctness and architectural compliance.
- Identify unsupported implementation claims.
- Avoid modifying production code.
- Report findings with exact file paths and line numbers.
- Assign a justified score out of 100.
- Return an APPROVE or REJECT recommendation.

## Evidence Management

Maintain local evidence under:

`docs/evidence/[MODULE]/`

and `docs/reports/`.

Include:

- Implementation report.
- Independent review report.
- Test execution logs.
- Acceptance criteria matrix.
- Git commit and working-tree metadata.
- Confirmed defects and residual limitations.
- Final reviewer recommendation.

Generate ZIP archives only when explicitly requested by the user or required for external submission.

## Approval Gate

- Minimum score: 90/100.
- Mandatory blockers: zero.
- All mandatory acceptance criteria must pass.
- No subsequent milestone may begin without explicit authorization.
- Independent reviewer recommendations must be returned to ChatGPT for final architectural approval.

## Security

Local access authorization is restricted to the project repository and necessary execution resources.

Do not access unrelated personal files, credentials, SSH keys, browser data or private system information.

Do not weaken sandbox restrictions unnecessarily.

Apply this protocol to M07-A-R4 and all subsequent milestones.

Preserve all other existing project instructions.
