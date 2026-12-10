from .keyboard import read_key
from .terminal import CLEAR_SCREEN, write
from .theme import BOLD, CYAN, DIM, RESET, RULE

HELP_KEYS = [
    ("Always", [
        ("H", "Show this help"),
        ("O", "Change the destination subfolder"),
        ("M", "Merge mode on / off (off keeps the session's folder and parts)"),
    ]),
    ("Normal mode (merge mode off)", [
        ("D", "Delete all files copied from the last disk"),
        ("V", "Move all files copied from the last disk to a folder"),
        ("E", "Edit the last disk's files one by one"),
    ]),
    ("Editing files one by one", [
        ("↑↓←→", "Select a file"),
        ("R", "Rename it (the list shows the new name, then the original one)"),
        ("M", "Move it on its own to a folder (the list shows where)"),
        ("D", "Delete it (the list shows it as deleted)"),
        ("E/Esc", "Done"),
    ]),
    ("Merge mode", [
        ("F", "Reading is done - join all parts, in list order, into one file"),
        ("E", "Edit parts"),
        ("L", "Load a session from a merge folder instead (before the first disk)"),
        ("D", "Delete the parts read from the last disk"),
    ]),
    ("Editing parts", [
        ("↑↓", "Select a part"),
        ("PgUp/PgDn", "Move it up / down in the list"),
        ("R", "Rename it"),
        ("D", "Delete it"),
        ("E/Esc", "Done"),
    ]),
]


def show_help() -> None:
    lines = [CLEAR_SCREEN, f"  {BOLD}Keybinds{RESET}", RULE]
    for section, pairs in HELP_KEYS:
        lines.append(f"  {BOLD}{section}{RESET}")
        lines += [f"    {CYAN}{BOLD}{k:<10}{RESET} {desc}" for k, desc in pairs]
    lines += [
        RULE,
        f"  {DIM}Keys work while waiting for a disk; while a disk is being read only H works.{RESET}",
        f"  {DIM}Press any key to return...{RESET}",
    ]
    write("\n".join(lines))
    read_key()
