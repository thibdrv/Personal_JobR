"""What the window remembers from one use to the next, and the saved views of the Results tab.

- .cache/window.json: the size and place of the window, the tab open, the filters and the sort of the Results,
  the period and the sub-tab of Statistics. Written when the app closes, read when it opens.
- views.json (next to settings.json): the views you saved, each a name with its filters and its sort.

Filters are kept by their French names (the names the app works with inside), so they still apply after a change
of language. Standard library only.
"""
import json
from pathlib import Path

from settings import APP_DIR, write_safely

WINDOW_FILE = APP_DIR / ".cache" / "window.json"
VIEWS_FILE = APP_DIR / "views.json"


def _load(path: Path, empty):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, type(empty)) else empty
    except (OSError, ValueError):
        return empty


def _save(path: Path, data) -> None:
    try:
        write_safely(path, json.dumps(data, ensure_ascii=False, indent=1))
    except OSError:
        pass  # only not remembered


def window_state() -> dict:
    return _load(WINDOW_FILE, {})


def save_window_state(state: dict) -> None:
    _save(WINDOW_FILE, state)


def views() -> list[dict]:
    """The saved views, in the order they were saved: [{"name", "filters", "sort"}]."""
    return [view for view in _load(VIEWS_FILE, []) if isinstance(view, dict) and view.get("name")]


def save_view(name: str, filters: dict, sort: list) -> None:
    """Saves a view; one with the same name is replaced."""
    kept = [view for view in views() if view["name"] != name]
    _save(VIEWS_FILE, kept + [{"name": name, "filters": filters, "sort": sort}])


def delete_view(name: str) -> None:
    _save(VIEWS_FILE, [view for view in views() if view["name"] != name])


def place_on_screen(geometry: str, screen_width: int, screen_height: int) -> str | None:
    """The saved "WxH+X+Y", or only its size when that place is no longer on the screen (another monitor
    unplugged), or None when it can't be read."""
    import re
    match = re.fullmatch(r"(\d+)x(\d+)([+-]-?\d+)([+-]-?\d+)", geometry or "")
    if not match:
        return None
    width, height = min(int(match.group(1)), screen_width), min(int(match.group(2)), screen_height)
    if width < 600 or height < 400:  # not a real size ("1x1": the window not drawn yet when it was saved)
        return None
    x, y = int(match.group(3)), int(match.group(4))
    if -50 <= x <= screen_width - 150 and 0 <= y <= screen_height - 100:
        return f"{width}x{height}{x:+d}{y:+d}"
    return f"{width}x{height}"
