"""Predefined task templates for scheduled execution."""

from __future__ import annotations

TASK_TEMPLATES = {
    "test_runner": {
        "name": "Run Tests",
        "prompt": "Run the project's test suite and report any failures. If tests fail, analyze the errors and suggest fixes.",
        "schedule": "*/30 * * * *",  # Every 30 minutes
    },
    "git_summary": {
        "name": "Git Summary",
        "prompt": "Summarize the git log since the last 24 hours. List all commits, files changed, and overall progress.",
        "schedule": "0 9 * * *",  # Daily at 9am
    },
    "code_review": {
        "name": "Code Review",
        "prompt": "Review any uncommitted changes in the working tree. Check for bugs, style issues, and potential improvements.",
        "schedule": "0 17 * * *",  # Daily at 5pm
    },
    "dependency_check": {
        "name": "Dependency Check",
        "prompt": "Check for outdated dependencies and security vulnerabilities. Report findings concisely.",
        "schedule": "0 10 * * 1",  # Weekly on Monday at 10am
    },
}
