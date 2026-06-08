"""Smart routing — architect/editor pattern for complex tasks."""

from __future__ import annotations

from typing import Any


class SmartRouter:
    """Routes tasks through different pipelines based on complexity.

    Simple tasks → direct single-model execution
    Complex tasks → architect (plan) then editor (execute)
    """

    def __init__(self):
        self._complexity_keywords = {
            "complex": [
                "refactor", "redesign", "migrate", "architect", "implement",
                "build", "create a full", "rewrite", "overhaul",
            ],
            "multi_file": [
                "across all files", "every file", "entire project",
                "all components", "multiple files", "throughout the codebase",
            ],
        }

    def assess_complexity(self, task: str) -> str:
        """Assess task complexity: 'simple', 'complex', or 'multi_file'."""
        task_lower = task.lower()

        for keyword in self._complexity_keywords["multi_file"]:
            if keyword in task_lower:
                return "multi_file"

        for keyword in self._complexity_keywords["complex"]:
            if keyword in task_lower:
                return "complex"

        # Long tasks are likely complex
        if len(task) > 500:
            return "complex"

        return "simple"

    def get_system_prompt_prefix(self, complexity: str) -> str:
        """Get additional system prompt instructions based on complexity."""
        if complexity == "complex":
            return (
                "\n## Task Approach\n"
                "This is a complex task. Before making changes:\n"
                "1. First, read and understand all relevant files\n"
                "2. Create a plan outlining what needs to change\n"
                "3. Present the plan to the user for confirmation\n"
                "4. Execute changes step by step\n"
                "5. Verify each change works before moving to the next\n"
            )
        elif complexity == "multi_file":
            return (
                "\n## Task Approach\n"
                "This task involves multiple files. Follow this strategy:\n"
                "1. Use grep/glob to identify all affected files\n"
                "2. Create a complete list of required changes\n"
                "3. Present the plan to the user\n"
                "4. Make changes file by file, verifying each\n"
                "5. Run tests after all changes are complete\n"
            )
        return ""
