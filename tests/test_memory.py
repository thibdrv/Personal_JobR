"""What the window remembers and the saved views (window/memory.py), in a temporary folder."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from window import memory


class Memory(unittest.TestCase):
    def setUp(self):
        folder = Path(tempfile.mkdtemp())
        patcher = mock.patch.multiple(memory, WINDOW_FILE=folder / ".cache" / "window.json",
                                      VIEWS_FILE=folder / "views.json")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_window_state_kept(self):
        self.assertEqual(memory.window_state(), {})  # nothing yet
        memory.save_window_state({"geometry": "1200x800+10+20", "tab": 2})
        self.assertEqual(memory.window_state()["tab"], 2)

    def test_views_saved_replaced_and_deleted(self):
        memory.save_view("Data à Limassol", {"category": "data", "text": "limassol"}, ["Score", True])
        memory.save_view("Télétravail", {"columns": {"Mode de travail": "Télétravail"}}, ["", False])
        memory.save_view("Data à Limassol", {"category": "data"}, ["Titre", False])  # same name: replaced
        self.assertEqual([view["name"] for view in memory.views()], ["Télétravail", "Data à Limassol"])
        self.assertEqual(memory.views()[1]["sort"], ["Titre", False])
        memory.delete_view("Télétravail")
        self.assertEqual([view["name"] for view in memory.views()], ["Data à Limassol"])

    def test_damaged_files_are_ignored(self):
        memory.VIEWS_FILE.write_text("{not json", encoding="utf-8")
        self.assertEqual(memory.views(), [])

    def test_window_put_back_on_the_screen(self):
        self.assertEqual(memory.place_on_screen("1200x800+100+50", 1920, 1080), "1200x800+100+50")
        self.assertEqual(memory.place_on_screen("1200x800+2500+50", 1920, 1080), "1200x800")  # monitor gone
        self.assertEqual(memory.place_on_screen("3000x2000+0+0", 1920, 1080), "1920x1080+0+0")
        self.assertIsNone(memory.place_on_screen("", 1920, 1080))
        self.assertIsNone(memory.place_on_screen("1x1+0+0", 1920, 1080))  # saved before the window was drawn


if __name__ == "__main__":
    unittest.main()
