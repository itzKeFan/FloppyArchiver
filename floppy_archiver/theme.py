RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BLUE = "\033[94m"
STRIKE = "\033[9m"
REVERSE = "\033[7m"

RULE = f"{DIM}{'─' * 62}{RESET}"
LEVEL_COLOR = {"ok": GREEN, "info": YELLOW, "error": RED}

LOGO = [
    r"    ___              __    _          ",
    r"   /   |  __________/ /_  (_)   _____  _____",
    r"  / /| | / ___/ ___/ __ \/ / | / / _ \/ ___/",
    r" / ___ |/ /  / /__/ / / / /| |/ /  __/ /    ",
    r"/_/  |_/_/   \___/_/ /_/_/ |___/\___/_/     ",
]

FILE_MARKS = {
    "waiting": ("⏳", DIM),
    "reading": ("🔄", YELLOW),
    "copied": ("✅", GREEN),
    "exists": ("⚪", DIM),
    "failed": ("❌", RED),
    "skipped": ("⛔", DIM),
}
DELETED_MARK = "🚫"
PART_MARKS = {"waiting": ("⏳", DIM), "merging": ("🔄", YELLOW), "merged": ("✅", GREEN)}


def key(k: str, label: str) -> str:
    return f"{CYAN}{BOLD}[{k}]{RESET} {label}"


def keys_line(*pairs: tuple[str, str]) -> str:
    return "  " + "   ".join(key(k, label) for k, label in pairs)
