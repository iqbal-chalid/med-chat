from pathlib import Path


class PromptBuilder:
    """
    Assemble system instructions and context for AI requests.

    The builder can use either:
    - A single system prompt string (legacy mode).
    - Multiple Markdown prompt modules loaded from a directory.

    It does not generate instructions or modify conversation history.
    """

    PROMPT_MODULES = (
        "core.md",
        "scope.md",
        "clarification.md",
        "language_style.md",
        "identity.md",
        "calendar.md",
        "safety.md",
        "priorities.md",
        "principles.md",
    )

    def __init__(
        self,
        core_prompt: str | None = None,
        prompt_directory: str | Path | None = None,
    ):
        if core_prompt is not None and prompt_directory is not None:
            raise ValueError(
                "Provide either a core prompt or a prompt directory, not both."
            )

        if core_prompt is not None:
            if not isinstance(core_prompt, str) or not core_prompt.strip():
                raise ValueError("The core prompt must be a non-empty string.")

            self.core_prompt = core_prompt.strip()

        else:
            if prompt_directory is None:
                project_directory = Path(__file__).resolve().parents[2]
                prompt_directory = project_directory / "config" / "prompts"

            self.core_prompt = self._load_prompt_modules(prompt_directory)

    def _load_prompt_modules(self, prompt_directory: str | Path) -> str:
        """Load and combine prompt modules in their defined order."""

        directory = Path(prompt_directory)

        if not directory.is_dir():
            raise FileNotFoundError(f"Prompt directory does not exist: {directory}")

        sections = []

        for filename in self.PROMPT_MODULES:
            file_path = directory / filename

            if not file_path.is_file():
                raise FileNotFoundError(
                    f"Required prompt module is missing: {file_path}"
                )

            content = file_path.read_text(encoding="utf-8").strip()

            if not content:
                raise ValueError(f"Prompt module is empty: {file_path}")

            sections.append(content)

        return "\n\n".join(sections)

    @staticmethod
    def _system_message(content: str) -> dict[str, str]:
        return {
            "role": "system",
            "content": content.strip(),
        }

    def build_messages(
        self,
        conversation_messages: list[dict[str, str]],
        dynamic_context: str | None = None,
        task_context: str | None = None,
    ) -> list[dict[str, str]]:
        """
        Build the final message list for an AI request.

        Order:
        1. Core system instructions (assembled prompt modules).
        2. Dynamic context, such as current date and time.
        3. Task context, such as verified healthcare results.
        4. Conversation history.
        """

        if not isinstance(conversation_messages, list):
            raise TypeError("Conversation messages must be a list.")

        messages = [
            self._system_message(self.core_prompt),
        ]

        if dynamic_context and dynamic_context.strip():
            messages.append(self._system_message(dynamic_context))

        if task_context and task_context.strip():
            messages.append(self._system_message(task_context))

        messages.extend(conversation_messages)

        return messages
