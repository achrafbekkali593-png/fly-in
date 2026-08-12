from enum import Enum
from typing import Dict, Optional


class ZoneType(Enum):
    """Closed set: an unknown type is a parsing error."""

    RESTRICTED = "restricted"
    NORMAL = "normal"
    PRIORITY = "priority"
    BLOCKED = "blocked"


class Color:
    """Open set: any single word is accepted, only known ones are painted."""

    RESET = "\033[0m"
    CODES: Dict[str, str] = {
        "black": "\033[30m",
        "red": "\033[31m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "blue": "\033[34m",
        "magenta": "\033[35m",
        "purple": "\033[35m",
        "cyan": "\033[36m",
        "white": "\033[37m",
        "gray": "\033[90m",
        "grey": "\033[90m",
        "orange": "\033[38;5;208m",
        "pink": "\033[38;5;213m",
    }

    @staticmethod
    def paint(text: str, color: Optional[str]) -> str:
        if color not in Color.CODES:
            return text
        return Color.CODES[color] + text + Color.RESET
