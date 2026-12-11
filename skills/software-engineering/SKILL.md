# Software Engineering Skill
DESC: Plan, implement, test, secure, and document code changes.

## Workflow
1. Inspect repository, current behavior, tests, constraints, and user intent before editing.
2. Write a small implementation plan and identify risky interfaces.
3. Make focused changes; preserve backward compatibility unless asked otherwise.
4. Add tests for success, failure, boundary, and security behavior.
5. Run formatter, linter, unit tests, and package/build checks.
6. Inspect final diff for secrets, generated files, unrelated changes, and regressions.
7. Update docs, changelog, version, and setup instructions.
8. Report exactly what changed, what passed, and what remains untested.

## Guardrails
Never claim a live integration works based only on unit tests. Never commit secrets, local browser profiles, credentials, or user data.
