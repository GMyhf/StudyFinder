import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.library import Library
from core.tools import add_task, edit_task, tasks, update_task
from core.workspace import filter_bookmarks, preview_html, recent_searches, remember_search


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.lib = Library(Path(self.temp.name) / "data/library.sqlite")

    def test_history_scope_limit_and_persistence(self):
        for i in range(10):
            remember_search(self.lib, "A", f"query{i}", "all", "", 30)
        remember_search(self.lib, "B", "另一资料库", "any", ".md", 10)
        reopened = Library(self.lib.path)
        self.assertEqual(len(recent_searches(reopened, "A")), 8)
        self.assertEqual(recent_searches(reopened, "A")[0]["query"], "query9")
        self.assertEqual(recent_searches(reopened, "B")[0]["suffix"], ".md")
        self.assertEqual(recent_searches(reopened, "C"), [])

    def test_history_repeated_search_moves_to_front(self):
        remember_search(self.lib, "A", "图", "all", "", 10)
        remember_search(self.lib, "A", "树", "all", "", 10)
        remember_search(self.lib, "A", "图", "all", "", 60)
        history = recent_searches(self.lib, "A")
        self.assertEqual([h["query"] for h in history], ["图", "树"])
        self.assertEqual(history[0]["limit"], 60)

    def test_preview_escapes_html_and_regex(self):
        result = preview_html('<script>alert(1)</script> C++ & <b>hi</b>', ["C++"])
        self.assertNotIn("<script>", result)
        self.assertIn("&lt;script&gt;", result)
        self.assertIn("<mark>C++</mark>", result)
        self.assertIn("&amp;", result)

    def test_preview_centers_on_late_hit(self):
        result = preview_html("a" * 500 + "归并排序" + "b" * 500, ["归并"], 120)
        self.assertIn("<mark>归并</mark>", result)
        self.assertTrue(result.startswith("… "))
        self.assertTrue(result.endswith(" …"))
        self.assertLess(len(result), 160)

    def test_bookmark_filter_matches_all_words_in_content_and_path(self):
        rows = [{"title": "排序", "path": "notes/algorithm.md", "text": "MERGE 稳定"},
                {"title": "图", "path": "graph.md", "text": "BFS"}]
        self.assertEqual(filter_bookmarks(rows, "merge notes"), rows[:1])
        self.assertEqual(filter_bookmarks(rows, "merge BFS"), [])
        self.assertEqual(filter_bookmarks(rows, ""), rows)

    def test_task_edit_preserves_done_and_rejects_invalid_changes(self):
        add_task(self.lib, "旧标题", "2027-01-01", 60, 2)
        task_id = tasks(self.lib)[0]["id"]
        update_task(self.lib, task_id, done=True)
        edit_task(self.lib, task_id, "新标题", "2027-01-03", 20, 3, "graph.md")
        saved = tasks(self.lib)[0]
        self.assertEqual((saved["title"], saved["minutes"], saved["done"]), ("新标题", 20, 1))
        self.assertEqual((saved["priority"], saved["source"]), (3, "graph.md"))
        with self.assertRaises(ValueError):
            edit_task(self.lib, task_id, "", "2027-01-03", 30)
        self.assertEqual(tasks(self.lib)[0]["title"], "新标题")
        with self.assertRaises(ValueError):
            edit_task(self.lib, 999999, "无效", "2027-01-03", 30)
