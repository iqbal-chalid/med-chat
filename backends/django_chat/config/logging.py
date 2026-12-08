import logging

from colorama import Fore, Style, just_fix_windows_console

# Enable ANSI color support on Windows terminals.
just_fix_windows_console()


class ColoredFormatter(logging.Formatter):
    """Colorize Django console logs for easier diagnostics."""

    def format(self, record):
        formatted = super().format(record)

        # Errors and exceptions: red.
        if record.levelno >= logging.ERROR:
            return f"{Fore.RED}{Style.BRIGHT}{formatted}{Style.RESET_ALL}"

        # User questions: light blue.
        if "[CHAT] ------- Question :" in formatted:
            return f"{Fore.CYAN}{Style.BRIGHT}" f"{formatted}" f"{Style.RESET_ALL}"

        # NLU responses: green (label only).
        if "[CHAT] [NLU]" in formatted:
            return formatted.replace(
                "[NLU]",
                f"{Fore.GREEN}{Style.BRIGHT}[NLU]{Style.RESET_ALL}",
                1,
            )

        # AI responses: yellow (label only).
        if "[CHAT] [AI]" in formatted:
            return formatted.replace(
                "[AI]",
                f"{Fore.YELLOW}{Style.BRIGHT}[AI]{Style.RESET_ALL}",
                1,
            )

        # All other logs: default terminal color.
        return formatted
