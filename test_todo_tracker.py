"""
Unit tests for todo_tracker.py

使用方法:
    python3 test_todo_tracker.py
"""

import unittest
from pathlib import Path
from todo_tracker import (
    TodoItem,
    ScanResult,
    extract_todo_from_line,
    detect_priority_from_description,
    filter_todos,
    scan_todos
)


class TestTodoItemExtraction(unittest.TestCase):
    """TODO項目抽出のテスト"""

    def test_basic_todo(self):
        """基本的なTODOコメントの抽出"""
        line = "# TODO: Fix this bug"
        result = extract_todo_from_line(line, 10, Path("test.py"))

        self.assertIsNotNone(result)
        self.assertEqual(result.tag, "TODO")
        self.assertEqual(result.description, "Fix this bug")
        self.assertEqual(result.line_number, 10)
        self.assertIsNone(result.priority)
        self.assertIsNone(result.assignee)

    def test_todo_with_explicit_priority(self):
        """明示的な優先度を持つTODO"""
        line = "// TODO(HIGH): Critical security fix"
        result = extract_todo_from_line(line, 5, Path("test.js"))

        self.assertIsNotNone(result)
        self.assertEqual(result.priority, "HIGH")
        self.assertEqual(result.description, "Critical security fix")

    def test_todo_with_assignee(self):
        """担当者指定のあるTODO"""
        line = "# FIXME @alice: Refactor this code"
        result = extract_todo_from_line(line, 20, Path("test.py"))

        self.assertIsNotNone(result)
        self.assertEqual(result.tag, "FIXME")
        self.assertEqual(result.assignee, "alice")
        self.assertEqual(result.description, "Refactor this code")

    def test_todo_with_priority_and_assignee(self):
        """優先度と担当者の両方を持つTODO"""
        line = "// TODO(MEDIUM) @bob: Add unit tests"
        result = extract_todo_from_line(line, 15, Path("test.js"))

        self.assertIsNotNone(result)
        self.assertEqual(result.priority, "MEDIUM")
        self.assertEqual(result.assignee, "bob")
        self.assertEqual(result.description, "Add unit tests")

    def test_fixme_tag(self):
        """FIXMEタグの検出"""
        line = "/* FIXME: Memory leak here */"
        result = extract_todo_from_line(line, 42, Path("test.c"))

        self.assertIsNotNone(result)
        self.assertEqual(result.tag, "FIXME")

    def test_hack_tag(self):
        """HACKタグの検出"""
        line = "# HACK: Temporary workaround"
        result = extract_todo_from_line(line, 100, Path("test.py"))

        self.assertIsNotNone(result)
        self.assertEqual(result.tag, "HACK")

    def test_xxx_tag(self):
        """XXXタグの検出"""
        line = "// XXX: This needs complete rewrite"
        result = extract_todo_from_line(line, 7, Path("test.js"))

        self.assertIsNotNone(result)
        self.assertEqual(result.tag, "XXX")

    def test_note_tag(self):
        """NOTEタグの検出"""
        line = "# NOTE: Consider using async here"
        result = extract_todo_from_line(line, 55, Path("test.py"))

        self.assertIsNotNone(result)
        self.assertEqual(result.tag, "NOTE")

    def test_bug_tag(self):
        """BUGタグの検出"""
        line = "// BUG: Crashes on null input"
        result = extract_todo_from_line(line, 88, Path("test.js"))

        self.assertIsNotNone(result)
        self.assertEqual(result.tag, "BUG")

    def test_no_todo(self):
        """TODO含まない行"""
        line = "# This is just a regular comment"
        result = extract_todo_from_line(line, 1, Path("test.py"))

        self.assertIsNone(result)

    def test_case_insensitive(self):
        """大文字小文字の区別なし"""
        line = "# todo: lowercase todo"
        result = extract_todo_from_line(line, 1, Path("test.py"))

        self.assertIsNotNone(result)
        self.assertEqual(result.tag, "TODO")

    def test_japanese_colon(self):
        """日本語コロンの対応"""
        line = "# TODO: Fix this bug"
        result = extract_todo_from_line(line, 1, Path("test.py"))

        self.assertIsNotNone(result)
        self.assertEqual(result.description, "Fix this bug")


class TestPriorityDetection(unittest.TestCase):
    """優先度検出のテスト"""

    def test_high_priority_urgent(self):
        """'urgent'キーワードでHIGH優先度"""
        priority = detect_priority_from_description("This is urgent and needs immediate attention")
        self.assertEqual(priority, "HIGH")

    def test_high_priority_critical(self):
        """'critical'キーワードでHIGH優先度"""
        priority = detect_priority_from_description("Critical bug in production")
        self.assertEqual(priority, "HIGH")

    def test_high_priority_asap(self):
        """'asap'キーワードでHIGH優先度"""
        priority = detect_priority_from_description("Fix this asap")
        self.assertEqual(priority, "HIGH")

    def test_medium_priority_important(self):
        """'important'キーワードでMEDIUM優先度"""
        priority = detect_priority_from_description("This is important for the release")
        self.assertEqual(priority, "MEDIUM")

    def test_medium_priority_soon(self):
        """'soon'キーワードでMEDIUM優先度"""
        priority = detect_priority_from_description("Should be done soon")
        self.assertEqual(priority, "MEDIUM")

    def test_low_priority_minor(self):
        """'minor'キーワードでLOW優先度"""
        priority = detect_priority_from_description("Minor improvement needed")
        self.assertEqual(priority, "LOW")

    def test_low_priority_optional(self):
        """'optional'キーワードでLOW優先度"""
        priority = detect_priority_from_description("Optional feature - nice to have")
        self.assertEqual(priority, "LOW")

    def test_no_priority_keywords(self):
        """優先度キーワードなし"""
        priority = detect_priority_from_description("Just a regular todo")
        self.assertIsNone(priority)


class TestFiltering(unittest.TestCase):
    """フィルタリング機能のテスト"""

    def setUp(self):
        """テストデータの準備"""
        self.todos = [
            TodoItem(
                file_path=Path("/test/file1.py"),
                line_number=10,
                raw_text="# TODO(HIGH) @alice: Fix bug",
                priority="HIGH",
                tag="TODO",
                description="Fix bug",
                assignee="alice",
                file_extension=".py"
            ),
            TodoItem(
                file_path=Path("/test/file2.js"),
                line_number=20,
                raw_text="// FIXME(MEDIUM) @bob: Refactor",
                priority="MEDIUM",
                tag="FIXME",
                description="Refactor",
                assignee="bob",
                file_extension=".js"
            ),
            TodoItem(
                file_path=Path("/test/file3.py"),
                line_number=30,
                raw_text="# HACK: Workaround",
                priority=None,
                tag="HACK",
                description="Workaround",
                assignee=None,
                file_extension=".py"
            ),
        ]

    def test_filter_by_priority(self):
        """優先度フィルタ"""
        filtered = filter_todos(self.todos, priorities=["HIGH"])
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].priority, "HIGH")

    def test_filter_by_tag(self):
        """タグフィルタ"""
        filtered = filter_todos(self.todos, tags=["TODO", "FIXME"])
        self.assertEqual(len(filtered), 2)
        self.assertIn(filtered[0].tag, ["TODO", "FIXME"])

    def test_filter_by_assignee(self):
        """担当者フィルタ"""
        filtered = filter_todos(self.todos, assignees=["alice"])
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].assignee, "alice")

    def test_filter_by_file_pattern(self):
        """ファイルパターンフィルタ"""
        filtered = filter_todos(self.todos, file_patterns=["*.py"])
        self.assertEqual(len(filtered), 2)
        for todo in filtered:
            self.assertEqual(todo.file_extension, ".py")

    def test_multiple_filters(self):
        """複数フィルタの組み合わせ"""
        filtered = filter_todos(
            self.todos,
            priorities=["HIGH", "MEDIUM"],
            tags=["TODO", "FIXME"]
        )
        self.assertEqual(len(filtered), 2)

    def test_no_filters(self):
        """フィルタなし"""
        filtered = filter_todos(self.todos)
        self.assertEqual(len(filtered), 3)


class TestScanResult(unittest.TestCase):
    """ScanResultのテスト"""

    def test_to_dict(self):
        """辞書変換のテスト"""
        todo = TodoItem(
            file_path=Path("/test/file.py"),
            line_number=10,
            raw_text="# TODO: Test",
            priority="HIGH",
            tag="TODO",
            description="Test",
            assignee="alice",
            file_extension=".py"
        )

        result = ScanResult(
            todos=[todo],
            scanned_files=10,
            scanned_lines=100,
            elapsed_time_ms=123.45,
            errors=[]
        )

        data = result.to_dict()

        self.assertEqual(data['scan_result']['total_todos'], 1)
        self.assertEqual(data['scan_result']['scanned_files'], 10)
        self.assertEqual(data['scan_result']['scanned_lines'], 100)
        self.assertEqual(len(data['todos']), 1)


class TestIntegration(unittest.TestCase):
    """統合テスト"""

    def test_scan_current_directory(self):
        """カレントディレクトリのスキャン"""
        result = scan_todos(Path.cwd())

        self.assertIsInstance(result, ScanResult)
        self.assertGreaterEqual(result.scanned_files, 0)
        self.assertGreaterEqual(len(result.todos), 0)
        self.assertGreater(result.elapsed_time_ms, 0)

    def test_scan_with_filters(self):
        """フィルタ付きスキャン"""
        result = scan_todos(
            Path.cwd(),
            priorities=["HIGH"],
            tags=["TODO", "FIXME"]
        )

        self.assertIsInstance(result, ScanResult)
        # フィルタが適用されたことを確認
        for todo in result.todos:
            self.assertEqual(todo.priority, "HIGH")
            self.assertIn(todo.tag, ["TODO", "FIXME"])


def run_tests():
    """テストを実行"""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(__import__(__name__))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("\n" + "=" * 70)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {(result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100:.1f}%")
    print("=" * 70)

    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    exit(0 if success else 1)
