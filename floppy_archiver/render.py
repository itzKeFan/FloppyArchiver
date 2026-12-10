import shutil

from .files import SIZE_WIDTH, fmt_size
from .state import destination_root, editable_indices, last_disk, last_disk_live, runtime, session, stats, ui
from .terminal import CLEAR_SCREEN, write
from .theme import (
    BLUE,
    BOLD,
    CYAN,
    DELETED_MARK,
    DIM,
    FILE_MARKS,
    GREEN,
    LEVEL_COLOR,
    LOGO,
    PART_MARKS,
    RED,
    RESET,
    REVERSE,
    RULE,
    STRIKE,
    YELLOW,
    key,
    keys_line,
)

GRID_INDENT = 4
GRID_GAP = 3


def list_window(n: int, focus: int, follow: bool, size: int = 10) -> tuple[int, int]:
    if n <= size:
        return 0, n
    start = min(max(0, focus - size // 2), n - size) if follow else n - size
    return start, start + size


def render_header(lines: list[str]) -> None:
    lines += [f"{CYAN}{BOLD}{row}{RESET}" for row in LOGO]
    if ui["reader"] == "ACTIVE":
        reader = f"{GREEN}{BOLD}ACTIVE (DISK INSIDE){RESET}"
    else:
        reader = f"{YELLOW}{BOLD}EMPTY{RESET}"
    errors = stats["errors"]
    lines += [
        RULE,
        f"  {BOLD}Reader:{RESET} {reader}    {BOLD}Current Disk:{RESET} {BLUE}{BOLD}#{ui['disk_num']:03d}{RESET}",
        f"  Disks: {BOLD}{stats['disks']}{RESET}  |  Files Copied: {GREEN}{BOLD}{max(0, stats['files'])}{RESET}  |  "
        f"Size: {BOLD}{fmt_size(max(0, stats['bytes']))}{RESET}  |  "
        f"Errors: {RED if errors else DIM}{BOLD}{errors}{RESET}",
        f"  {BOLD}Destination:{RESET} {CYAN}{destination_root()}{RESET}   {key('O', 'change')}   {key('H', 'help')}",
        RULE,
    ]


def selection_box(selected: bool) -> str:
    return f"{CYAN}{BOLD}[x]{RESET}" if selected else f"{DIM}[ ]{RESET}"


def render_picker(lines: list[str]) -> None:
    folders = session["picker"]
    lines.append(f"  {BOLD}Merge mode:{RESET} {GREEN}{BOLD}ON{RESET}  |  Load a session from {destination_root()}")
    lines.append(keys_line(("↑↓", "select"), ("Enter", "load"), ("Esc", "cancel")))
    lines.append("")
    start, end = list_window(len(folders), session["pick"], follow=True)
    for i in range(start, end):
        folder, count, size = folders[i]
        lines.append(
            f"  {selection_box(i == session['pick'])} {i + 1:>3}. {GREEN}{folder.name}{RESET} "
            f"{DIM}({count} part(s), {fmt_size(size)}){RESET}"
        )


def orig_note(part: dict) -> str:
    return f" ({part['orig']})" if part["name"] != part["orig"] else ""


def session_keys(parts: list[dict], merging: bool) -> str:
    if merging:
        return f"  {DIM}Merging, please wait...{RESET}"
    if session["edit"]:
        return keys_line(("↑↓", "select"), ("PgUp/PgDn", "move"), ("R", "rename"), ("D", "delete"),
                         ("E/Esc", "done"))
    pairs = [("F", "finish & merge"), ("E", "edit parts")]
    if not parts:
        pairs.append(("L", "load session"))
    pairs.append(("M", "turn off"))
    return keys_line(*pairs)


def part_line(i: int, part: dict, cursor: int, merging: bool, name_w: int) -> str:
    color = GREEN
    if merging:
        mark, color = PART_MARKS[part["state"]]
        box = f"{mark} "
    elif session["edit"]:
        box = selection_box(i == cursor)
    else:
        box = "   "
    source = f"Disk #{part['disk']:03d}" if part["disk"] else "loaded"
    note = orig_note(part)
    pad = " " * (name_w - len(part["name"]) - len(note))
    return (f"  {box} {color}{i + 1:>3}. {part['name']}{RESET}{DIM}{note}{RESET}{pad}  "
            f"{fmt_size(part['size']):>{SIZE_WIDTH}}  {DIM}({source}){RESET}")


def render_session(lines: list[str]) -> None:
    parts = session["parts"]
    merging = session["phase"] == "merging"
    size = sum(p["size"] for p in parts)
    done = sum(1 for p in parts if p["state"] == "merged")
    status = f"Merging {BOLD}{done}/{len(parts)}{RESET}" if merging else "Reading disks"
    lines.append(
        f"  {BOLD}Merge mode:{RESET} {GREEN}{BOLD}ON{RESET}  |  Parts: {BOLD}{len(parts)}{RESET}  |  "
        f"Size: {BOLD}{fmt_size(size)}{RESET}  |  Status: {status}"
    )
    lines.append(session_keys(parts, merging))
    lines.append(f"  {DIM}Folder: {session['folder']}{RESET}")
    lines.append("")
    if not parts:
        lines.append(f"  {DIM}No parts yet. Insert the first disk.{RESET}")
    cursor = min(session["cursor"], len(parts) - 1)
    if merging:
        focus = next((i for i, p in enumerate(parts) if p["state"] != "merged"), 0)
    else:
        focus = cursor
    start, end = list_window(len(parts), focus, follow=merging or session["edit"])
    name_w = max((len(p["name"] + orig_note(p)) for p in parts[start:end]), default=0)
    if start > 0:
        lines.append(f"        {DIM}... {start} earlier part(s){RESET}")
    for i in range(start, end):
        lines.append(part_line(i, parts[i], cursor, merging, name_w))
    if end < len(parts):
        lines.append(f"        {DIM}... {len(parts) - end} more part(s){RESET}")


def render_merge(lines: list[str]) -> None:
    if session["picker"] is not None:
        render_picker(lines)
    elif not session["active"]:
        lines.append(f"  {BOLD}Merge mode:{RESET} {RED}{BOLD}OFF{RESET}   {key('M', 'turn on')}")
    else:
        render_session(lines)
    if session["notice"]:
        lines.append(f"  {LEVEL_COLOR[session['notice_level']]}{session['notice']}{RESET}")
    lines.append(RULE)


def file_label(entry: dict, selected: bool) -> tuple[str, list[tuple[str, str]]]:
    mark, style = FILE_MARKS[entry["state"]]
    rec = entry.get("rec")
    if rec is None:
        return mark, [(entry["name"], style)]
    if rec["deleted"]:
        mark, style = DELETED_MARK, RED + STRIKE
    if selected:
        style += REVERSE + BOLD
    segs = [(str(rec["rel"]), style)]
    if rec["rel"] != rec["orig"]:
        segs.append((f" ({rec['orig'].name})", DIM))
    if rec["moved"] is not None:
        segs.append((f" (→ {rec['moved']})", DIM))
    if rec["deleted"]:
        segs.append((" (deleted)", RED))
    return mark, segs


def fit_segments(segs: list[tuple[str, str]], width: int) -> str:
    out, used = [], 0
    for text, style in segs:
        room = width - used
        if room <= 0:
            break
        if len(text) > room:
            text = text[: room - 1] + "…"
        out.append(f"{style}{text}{RESET}")
        used += len(text)
    return "".join(out) + " " * (width - used)


def render_disk_keys(lines: list[str]) -> None:
    part_keys_active = session["edit"] or session["picker"] is not None
    if runtime.copying or ui["prompt"] or part_keys_active:
        return
    label = last_disk["label"]
    if ui["edit"]:
        lines.append(f"  {BOLD}Editing files of {label}:{RESET}")
        lines.append(keys_line(("↑↓←→", "select"), ("R", "rename"), ("M", "move"), ("D", "delete"),
                               ("E/Esc", "done")))
    elif last_disk_live():
        if session["active"]:
            lines.append(keys_line(("D", f"delete parts of {label}")))
        else:
            pairs = [("D", f"delete all files of {label}"), ("V", "move all")]
            if editable_indices():
                pairs.append(("E", "edit files one by one"))
            lines.append(keys_line(*pairs))


def grid_shape(n: int, avail_rows: int, columns: int, col_w: int) -> tuple[int, int]:
    rows = min(n, avail_rows)
    cols = -(-n // rows)
    max_cols = max(1, (columns - GRID_INDENT + GRID_GAP - 1) // col_w)
    if cols > max_cols:
        cols = max_cols
        rows = -(-n // cols)
    return rows, cols


def file_cell(entry: dict, mark: str, segs: list[tuple[str, str]], max_name: int, size_w: int) -> str:
    name = fit_segments(segs, max_name)
    size = f"{DIM}{fmt_size(entry['size']):>{SIZE_WIDTH}}{RESET}"
    if entry["state"] == "reading":
        size += f" {YELLOW}{fmt_size(entry.get('done', 0)):<{SIZE_WIDTH}}{RESET}"
    elif size_w > SIZE_WIDTH + 2:
        size += " " * (SIZE_WIDTH + 1)
    return f"{mark}  {name}  {size}" + " " * GRID_GAP


def render_file_grid(lines: list[str], files: list[dict]) -> None:
    total = sum(e["size"] or 0 for e in files)
    lines.append(f"  {BOLD}Disk #{ui['disk_num']:03d} Files ({len(files)}, {fmt_size(total)}):{RESET}")
    term = shutil.get_terminal_size((120, 30))
    prompt_rows = ui["prompt"].count("\n") + 2 if ui["prompt"] else 0
    avail_rows = max(5, term.lines - len(lines) - prompt_rows - 1)
    size_w = SIZE_WIDTH + 2
    if any(e["state"] == "reading" for e in files):
        size_w += SIZE_WIDTH + 1
    labels = [file_label(e, ui["edit"] and i == ui["cursor"]) for i, e in enumerate(files)]
    max_name = min(max(sum(len(t) for t, _ in segs) for _, segs in labels),
                   max(10, term.columns - GRID_INDENT - 5 - size_w))
    col_w = 4 + max_name + size_w + GRID_GAP
    n = len(files)
    rows, cols = grid_shape(n, avail_rows, term.columns, col_w)
    ui["grid_rows"] = rows
    for r in range(rows):
        cells = []
        for c in range(cols):
            idx = c * rows + r
            if idx >= n:
                break
            mark, segs = labels[idx]
            cells.append(file_cell(files[idx], mark, segs, max_name, size_w))
        lines.append(" " * GRID_INDENT + "".join(cells).rstrip())


def render_disk(lines: list[str]) -> None:
    if ui["banner"]:
        lines.append(f"  {LEVEL_COLOR[ui['banner_level']]}{ui['banner']}{RESET}")
    if ui["notice"]:
        lines.append(f"  {LEVEL_COLOR[ui['notice_level']]}{ui['notice']}{RESET}")
    render_disk_keys(lines)
    lines.append("")
    files = ui["files"]
    if files is None:
        if ui["reader"] == "EMPTY":
            lines.append(f"  {DIM}No disk in the reader.{RESET}")
        return
    if not files:
        lines.append(f"  {DIM}No files on this disk.{RESET}")
        return
    render_file_grid(lines, files)


def render() -> None:
    lines: list[str] = []
    render_header(lines)
    render_merge(lines)
    render_disk(lines)
    if ui["prompt"]:
        lines += ["", ui["prompt"]]
    write(CLEAR_SCREEN + "\n".join(lines))
