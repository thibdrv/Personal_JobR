"""Coloured badges in the cells of the Results table: Zone, Contract, Work mode and Score.

A ttk.Treeview can only colour whole rows, so the badges are small labels laid over the visible cells, drawn
again when the table scrolls, changes size or shows other offers. A click, a right-click or the wheel on a badge
goes to the table under it, as if the badge weren't there.
"""
import tkinter as tk

# (background, text) of each value, light then dark theme; values are the French ones of jobs.xlsx
_BLUE = (("#dcebfb", "#174a87"), ("#1f3a5c", "#d6e7ff"))
_PURPLE = (("#efe0fa", "#5b2186"), ("#3d2a55", "#ead9ff"))
_RED = (("#fde3e1", "#8f1d16"), ("#552624", "#ffd6d2"))
_INDIGO = (("#e3e7fb", "#283593"), ("#2a3060", "#dde2ff"))
_ORANGE = (("#fde8d7", "#8a3b00"), ("#553218", "#ffe0c7"))
_GREEN = (("#daf2e6", "#145c3a"), ("#1f4535", "#d0f5e1"))
_AMBER = (("#fff0cc", "#6b4500"), ("#4d3a10", "#ffe6a8"))
_SLATE = (("#e6e9ef", "#37415a"), ("#333a48", "#dfe4ee"))
_TEAL = (("#d8f1f1", "#0f5156"), ("#1d4446", "#cdf1f2"))
_STEEL = (("#e1ecf7", "#1d4466"), ("#263a4d", "#d5e6f7"))
_GREY = (("#ecebe6", "#4a4a4a"), ("#3a3a37", "#dcdcd6"))

COLORS = {
    "Zone": {"Chypre": _BLUE, "Andorre": _PURPLE, "États-Unis": _RED, "France": _INDIGO, "Royaume-Uni": _ORANGE,
             "Europe / monde": _GREEN},
    "Mode de travail": {"Télétravail": _GREEN, "Hybride": _AMBER, "Sur place": _SLATE},
    "Contrat": {"Temps plein": _STEEL, "Temps partiel": _AMBER, "Stage": _PURPLE, "Contrat / freelance": _TEAL},
}
# The Score, by how close it is to the best Score of the offers: high, middle, low
SCORE_COLORS = {"high": (("#2e7d32", "#ffffff"), ("#4caf50", "#0d1f0e")),
                "middle": (("#c8e6c9", "#1b5e20"), ("#2e5a31", "#d7f5d9")),
                "low": (("#eceff1", "#455a64"), ("#37474f", "#cfd8dc"))}
COLUMNS = ("Score", "Zone", "Contrat", "Mode de travail")


def badge_colors(column: str, text: str, dark: bool) -> tuple[str, str] | None:
    """(background, text) of a badge; None when the cell has nothing to show."""
    if not text:
        return None
    return COLORS.get(column, {}).get(text, _GREY)[dark]


def reference_score(scores: list) -> int:
    """What a top Score is among these offers: the one only 5 % of them pass (one offer with 10 points
    while the others have 1 to 5 must not make all of them look low)."""
    points = sorted(int(score) for score in scores if str(score).isdigit() and int(score) > 0)
    return points[int(0.95 * (len(points) - 1))] if points else 0


def score_level(score: str, best: int) -> str | None:
    """"high", "middle" or "low" compared with best (reference_score); None for a Score of 0 (no badge)."""
    try:
        points = int(score)
    except (TypeError, ValueError):
        return None
    if points <= 0:
        return None
    ratio = points / max(best, 1)
    return "high" if ratio >= 0.66 else "middle" if ratio >= 0.33 else "low"


class CellBadges:
    """The badges over a table. badge(iid, column) gives (text, background, foreground), or None."""

    def __init__(self, tree: tk.Widget, columns, badge, on_double):
        self.tree, self.columns, self.badge, self.on_double = tree, list(columns), badge, on_double
        self.labels: list[tk.Label] = []
        self.waiting = False
        for sequence in ("<Configure>", "<B1-Motion>", "<ButtonRelease-1>"):  # resized, or a column dragged
            tree.bind(sequence, lambda event: self.refresh(), add="+")

    def refresh(self) -> None:
        """Draws the badges again once the window is idle (many calls in a row: one drawing)."""
        if not self.waiting:
            self.waiting = True
            self.tree.after_idle(self._draw)

    def _draw(self) -> None:
        self.waiting = False
        if not self.tree.winfo_exists():
            return
        used = 0
        rows = self.tree.get_children()
        if rows:
            first = max(0, int(self.tree.yview()[0] * len(rows)) - 1)  # all rows have the same height
            seen = False
            for iid in rows[first:]:
                boxes = [(column, self.tree.bbox(iid, column)) for column in self.columns]
                if not any(box for _column, box in boxes):
                    if seen:
                        break  # below the visible rows
                    continue
                seen = True
                for column, box in boxes:
                    shown = self.badge(iid, column) if box else None
                    if not shown or box[2] < 24:
                        continue
                    x, y, width, height = box
                    label = self._label(used)
                    used += 1
                    label.configure(text=shown[0], background=shown[1], foreground=shown[2])
                    label_width = min(label.winfo_reqwidth(), width - 8)
                    label_height = min(label.winfo_reqheight(), height - 4)
                    if str(self.tree.column(column, "anchor")) == "center":  # the Score: in the middle
                        x += (width - label_width) // 2 - 4
                    label.place(x=x + 4, y=y + (height - label_height) // 2, width=label_width, height=label_height)
        for label in self.labels[used:]:
            label.place_forget()

    def _label(self, index: int) -> tk.Label:
        if index < len(self.labels):
            return self.labels[index]
        label = tk.Label(self.tree, font="RJBadge", padx=6, pady=1, borderwidth=0)
        for sequence in ("<Button-1>", "<Button-3>", "<MouseWheel>"):
            label.bind(sequence, lambda event, s=sequence: self._forward(event, s))
        label.bind("<Double-Button-1>", lambda event: self.on_double())
        self.labels.append(label)
        return label

    def _forward(self, event, sequence: str) -> str:
        """The click (with Ctrl or Shift), right-click or wheel goes to the table, at the same place."""
        options = {"x": event.x_root - self.tree.winfo_rootx(), "y": event.y_root - self.tree.winfo_rooty(),
                   "rootx": event.x_root, "rooty": event.y_root, "state": event.state}
        if sequence == "<MouseWheel>":
            options["delta"] = event.delta
        else:
            self.tree.focus_set()
        self.tree.event_generate(sequence, **options)
        return "break"
