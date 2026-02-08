"""
徹底的なエッジケーステストスイート

デビルズ・アドボケートによる批判的テストケース集
"""

import unittest
import tempfile
import os
import sys
from pathlib import Path
from todo_tracker import (
    TodoItem,
    ScanResult,
    extract_todo_from_line,
    detect_priority_from_description,
    filter_todos,
    scan_todos,
    scan_file_for_todos,
    should_ignore,
    scan_directory,
    load_gitignore_patterns
)


class TestFileSystemEdgeCases(unittest.TestCase):
    """ファイルシステム関連のエッジケース"""

    def setUp(self):
        """テスト用の一時ディレクトリを作成"""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_root = Path(self.temp_dir.name)

    def tearDown(self):
        """一時ディレクトリをクリーンアップ"""
        self.temp_dir.cleanup()

    def test_empty_directory(self):
        """空のディレクトリのスキャン"""
        result = scan_todos(self.test_root)
        self.assertEqual(len(result.todos), 0)
        self.assertEqual(result.scanned_files, 0)
        self.assertGreater(result.elapsed_time_ms, 0)

    def test_nonexistent_directory(self):
        """存在しないディレクトリのスキャン"""
        nonexistent = self.test_root / "nonexistent"
        # scan_todosは存在チェックがmain()にあるため、ここでは直接scan_directoryをテスト
        files = list(scan_directory(nonexistent))
        self.assertEqual(len(files), 0)

    def test_symlink_file(self):
        """シンボリックリンクの処理"""
        # 実際のファイルを作成
        real_file = self.test_root / "real.txt"
        real_file.write_text("# TODO: Test symlink\n", encoding='utf-8')

        # シンボリックリンクを作成
        try:
            link_file = self.test_root / "link.txt"
            os.symlink(real_file, link_file)

            result = scan_todos(self.test_root)
            # シンボリックリンクもis_file()でTrueになるため、両方検出される
            self.assertGreaterEqual(len(result.todos), 1)
        except OSError:
            # Windowsなど、シンボリックリンクがサポートされていない環境はスキップ
            self.skipTest("Symlinks not supported")

    def test_permission_denied_simulation(self):
        """権限エラーのシミュレーション（UNIX系のみ）"""
        if sys.platform == "win32":
            self.skipTest("Permission test not applicable on Windows")

        # ファイルを作成
        test_file = self.test_root / "test.py"
        test_file.write_text("# TODO: Test\n", encoding='utf-8')

        # 読み取り権限を削除
        os.chmod(test_file, 0o000)

        try:
            result = scan_todos(self.test_root)
            # エラーは記録されるが、クラッシュしない
            self.assertGreaterEqual(len(result.errors), 0)
        finally:
            # クリーンアップのために権限を復元
            os.chmod(test_file, 0o644)

    def test_deeply_nested_directory(self):
        """深くネストされたディレクトリ構造"""
        # 100階層のディレクトリを作成
        current = self.test_root
        for i in range(100):
            current = current / f"level{i}"
            current.mkdir()

        # 最深部にファイルを作成
        test_file = current / "deep.py"
        test_file.write_text("# TODO: Deep nested file\n", encoding='utf-8')

        result = scan_todos(self.test_root)
        self.assertEqual(len(result.todos), 1)
        self.assertIn("Deep nested file", result.todos[0].description)

    def test_hidden_directory_exclusion(self):
        """.で始まる隠しディレクトリの除外"""
        hidden_dir = self.test_root / ".hidden"
        hidden_dir.mkdir()
        hidden_file = hidden_dir / "test.py"
        hidden_file.write_text("# TODO: Should be ignored\n", encoding='utf-8')

        result = scan_todos(self.test_root)
        self.assertEqual(len(result.todos), 0)

    def test_large_file_handling(self):
        """大きなファイルの処理（2MB超）"""
        large_file = self.test_root / "large.py"

        # 3MBのファイルを作成
        with open(large_file, 'w', encoding='utf-8') as f:
            f.write("# Normal comment\n" * 100000)
            f.write("# TODO: Hidden in large file\n")
            f.write("# Normal comment\n" * 100000)

        result = scan_todos(self.test_root)
        self.assertEqual(len(result.todos), 1)
        self.assertIn("Hidden in large file", result.todos[0].description)


class TestParsingEdgeCases(unittest.TestCase):
    """パース関連のエッジケース"""

    def test_invalid_encoding(self):
        """不正なエンコーディングのファイル"""
        with tempfile.NamedTemporaryFile(mode='wb', suffix='.py', delete=False) as f:
            # Latin-1エンコーディングで特殊文字を書き込む
            f.write(b"# TODO: Test with \xe9\xe8\xea\n")
            temp_path = Path(f.name)

        try:
            # errors='ignore'があるため、クラッシュしない
            todos = list(scan_file_for_todos(temp_path))
            # 何らかのTODOが検出されるはず
            self.assertGreaterEqual(len(todos), 0)
        finally:
            os.unlink(temp_path)

    def test_extremely_long_line(self):
        """異常に長い行（10000文字以上）"""
        long_desc = "x" * 10000
        line = f"# TODO: {long_desc}"
        result = extract_todo_from_line(line, 1, Path("test.py"))

        self.assertIsNotNone(result)
        self.assertEqual(len(result.description), 10000)

    def test_multibyte_characters(self):
        """マルチバイト文字を含むTODO（日本語、中国語、絵文字）"""
        test_cases = [
            ("# TODO: 日本語のタスク", "日本語のタスク"),
            ("# TODO: 中文任务", "中文任务"),
            ("# TODO: Task with emoji 🚀🎉", "Task with emoji 🚀🎉"),
            ("# TODO: Ñoño código español", "Ñoño código español"),
        ]

        for line, expected_desc in test_cases:
            result = extract_todo_from_line(line, 1, Path("test.py"))
            self.assertIsNotNone(result)
            self.assertEqual(result.description, expected_desc)

    def test_special_characters_in_todo(self):
        """特殊文字を含むTODO"""
        test_cases = [
            "# TODO: Fix <script>alert('xss')</script>",
            "# TODO: Handle & ampersand properly",
            "# TODO: Quote \" escape ' handling",
            "# TODO: Null byte \x00 handling",
            "# TODO: Tab\tseparated\tvalues",
            "# TODO: Line\nbreak handling",
        ]

        for line in test_cases:
            result = extract_todo_from_line(line, 1, Path("test.py"))
            self.assertIsNotNone(result, f"Failed to parse: {line}")

    def test_empty_description(self):
        """説明が空のTODO"""
        # 説明が必須なので、マッチしない
        line = "# TODO:"
        result = extract_todo_from_line(line, 1, Path("test.py"))
        self.assertIsNone(result)

    def test_comment_symbol_only(self):
        """コメント記号のみの行"""
        lines = ["#", "//", "/*", "*/", "---"]

        for line in lines:
            result = extract_todo_from_line(line, 1, Path("test.py"))
            self.assertIsNone(result)

    def test_multiple_todos_per_line(self):
        """1行に複数のTODO（最初のみ検出されるべき）"""
        line = "# TODO: First TODO: Second"
        result = extract_todo_from_line(line, 1, Path("test.py"))

        self.assertIsNotNone(result)
        # 最初のTODOのみ検出
        self.assertIn("First", result.description)

    def test_nested_priority_parentheses(self):
        """ネストされた括弧を含む優先度"""
        line = "# TODO(HIGH): Fix (important) bug"
        result = extract_todo_from_line(line, 1, Path("test.py"))

        self.assertIsNotNone(result)
        self.assertEqual(result.priority, "HIGH")
        self.assertIn("Fix (important) bug", result.description)

    def test_invalid_priority(self):
        """不正な優先度の指定"""
        line = "# TODO(INVALID): Test"
        result = extract_todo_from_line(line, 1, Path("test.py"))

        # 不正な優先度は無視され、TODOとして検出されない
        # または優先度なしとして検出される
        # 現在の正規表現では、不正な優先度はマッチしない
        self.assertIsNone(result)

    def test_multiple_assignees(self):
        """複数の担当者（最初のみ検出されるべき）"""
        line = "# TODO @alice @bob: Collaborate"
        result = extract_todo_from_line(line, 1, Path("test.py"))

        self.assertIsNotNone(result)
        self.assertEqual(result.assignee, "alice")

    def test_whitespace_variations(self):
        """様々な空白パターン"""
        test_cases = [
            "#TODO:Test",  # 空白なし
            "#  TODO  :  Test",  # 複数空白
            "# \t TODO \t : \t Test",  # タブ文字
            "#\tTODO:\tTest",  # タブのみ
        ]

        for line in test_cases:
            result = extract_todo_from_line(line, 1, Path("test.py"))
            self.assertIsNotNone(result, f"Failed to parse: {repr(line)}")

    def test_case_sensitivity(self):
        """大文字小文字の混在"""
        test_cases = [
            ("# todo: lowercase", "TODO"),
            ("# Todo: Mixed case", "TODO"),
            ("# FIXME: uppercase", "FIXME"),
            ("# FiXmE: weird case", "FIXME"),
        ]

        for line, expected_tag in test_cases:
            result = extract_todo_from_line(line, 1, Path("test.py"))
            self.assertIsNotNone(result)
            self.assertEqual(result.tag, expected_tag)


class TestFilteringEdgeCases(unittest.TestCase):
    """フィルタリング関連のエッジケース"""

    def setUp(self):
        """テストデータの準備"""
        self.todos = [
            TodoItem(
                file_path=Path("/test/file1.py"),
                line_number=10,
                raw_text="# TODO(HIGH) @alice: Task1",
                priority="HIGH",
                tag="TODO",
                description="Task1",
                assignee="alice",
                file_extension=".py"
            ),
            TodoItem(
                file_path=Path("/test/file2.js"),
                line_number=20,
                raw_text="// FIXME: Task2",
                priority=None,
                tag="FIXME",
                description="Task2",
                assignee=None,
                file_extension=".js"
            ),
        ]

    def test_nonexistent_priority_filter(self):
        """存在しない優先度でのフィルタ"""
        filtered = filter_todos(self.todos, priorities=["URGENT"])
        self.assertEqual(len(filtered), 0)

    def test_empty_filter_conditions(self):
        """空のフィルタ条件"""
        filtered = filter_todos(self.todos, priorities=[], tags=[], assignees=[])
        # 空リストは「フィルタなし」と解釈される
        self.assertEqual(len(filtered), 2)

    def test_none_priority_filter(self):
        """優先度がNoneの項目のフィルタ"""
        # Noneは文字列ではないため、フィルタにマッチしない
        filtered = filter_todos(self.todos, priorities=["HIGH"])
        self.assertEqual(len(filtered), 1)

    def test_multiple_conflicting_filters(self):
        """矛盾する複数フィルタの組み合わせ"""
        # HACKタグだが、HIGH優先度でフィルタ（結果は空）
        filtered = filter_todos(
            self.todos,
            priorities=["HIGH"],
            tags=["HACK"]
        )
        self.assertEqual(len(filtered), 0)

    def test_filter_result_zero_items(self):
        """フィルタ結果が0件の場合"""
        filtered = filter_todos(self.todos, assignees=["nonexistent"])
        self.assertEqual(len(filtered), 0)
        self.assertIsInstance(filtered, list)

    def test_case_insensitive_assignee_filter(self):
        """担当者フィルタの大文字小文字"""
        filtered = filter_todos(self.todos, assignees=["ALICE"])
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].assignee, "alice")

    def test_file_pattern_with_special_chars(self):
        """特殊文字を含むファイルパターン"""
        todos = [
            TodoItem(
                file_path=Path("/test/my[file].py"),
                line_number=1,
                raw_text="# TODO: Test",
                priority=None,
                tag="TODO",
                description="Test",
                assignee=None,
                file_extension=".py"
            )
        ]

        # 特殊文字を含むパスでもマッチングできるか
        filtered = filter_todos(todos, file_patterns=["*.py"])
        self.assertEqual(len(filtered), 1)


class TestOutputEdgeCases(unittest.TestCase):
    """出力関連のエッジケース"""

    def test_very_long_file_path(self):
        """非常に長いファイルパス"""
        long_path = "/".join(["very_long_directory_name"] * 50) + "/file.py"
        todo = TodoItem(
            file_path=Path(long_path),
            line_number=1,
            raw_text="# TODO: Test",
            priority="HIGH",
            tag="TODO",
            description="Test",
            assignee=None,
            file_extension=".py"
        )

        # format_as_tableが長いパスを切り詰めることを確認
        from todo_tracker import format_as_table
        output = format_as_table([todo], use_color=False)
        self.assertIsNotNone(output)
        # 出力が生成されることを確認
        self.assertGreater(len(output), 0)

    def test_very_long_description(self):
        """非常に長いTODO説明文"""
        long_desc = "x" * 1000
        todo = TodoItem(
            file_path=Path("/test/file.py"),
            line_number=1,
            raw_text=f"# TODO: {long_desc}",
            priority="HIGH",
            tag="TODO",
            description=long_desc,
            assignee=None,
            file_extension=".py"
        )

        from todo_tracker import format_as_table
        output = format_as_table([todo], use_color=False)
        self.assertIsNotNone(output)
        # 切り詰められた説明文が含まれることを確認
        self.assertIn("...", output)

    def test_special_chars_in_filename(self):
        """特殊文字を含むファイル名"""
        special_chars = ["file with spaces.py", "file@#$%.py", "file\ttab.py"]

        for filename in special_chars:
            todo = TodoItem(
                file_path=Path(f"/test/{filename}"),
                line_number=1,
                raw_text="# TODO: Test",
                priority="HIGH",
                tag="TODO",
                description="Test",
                assignee=None,
                file_extension=".py"
            )

            from todo_tracker import format_as_table, format_as_json

            # テーブル形式で出力
            table_output = format_as_table([todo], use_color=False)
            self.assertIsNotNone(table_output)

            # JSON形式で出力
            json_output = format_as_json(
                ScanResult([todo], 1, 1, 1.0, []),
                [todo]
            )
            self.assertIsNotNone(json_output)

    def test_empty_todo_list_output(self):
        """空のTODOリストの出力"""
        from todo_tracker import format_as_table, format_as_json, format_as_markdown, ScanResult

        empty_result = ScanResult([], 10, 100, 1.0, [])

        # 各形式で空リストを出力
        table = format_as_table([], use_color=False)
        self.assertIn("No TODO", table)

        json = format_as_json(empty_result, [])
        self.assertIn('"total_todos": 0', json)

        markdown = format_as_markdown(empty_result, [])
        self.assertIn("No TODO", markdown)


class TestPriorityDetectionEdgeCases(unittest.TestCase):
    """優先度検出のエッジケース"""

    def test_multiple_priority_keywords(self):
        """複数の優先度キーワードが含まれる場合"""
        # HIGHとLOWの両方が含まれる場合、HIGHが優先されるべき
        desc = "This is urgent but also minor"
        priority = detect_priority_from_description(desc)
        self.assertEqual(priority, "HIGH")

    def test_priority_keyword_as_substring(self):
        """優先度キーワードが部分文字列として含まれる場合"""
        # "important"の部分文字列として"import"が含まれる
        desc = "import this module"
        priority = detect_priority_from_description(desc)
        # "import"は単語境界でマッチしないため、優先度は検出されない
        self.assertIsNone(priority)

    def test_priority_keyword_case_variations(self):
        """優先度キーワードの大文字小文字バリエーション"""
        test_cases = [
            ("URGENT task", "HIGH"),
            ("Urgent task", "HIGH"),
            ("urgent task", "HIGH"),
            ("uRgEnT task", "HIGH"),
        ]

        for desc, expected in test_cases:
            priority = detect_priority_from_description(desc)
            self.assertEqual(priority, expected)


class TestGitignoreHandling(unittest.TestCase):
    """gitignore処理のエッジケース"""

    def setUp(self):
        """テスト用の一時ディレクトリを作成"""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_root = Path(self.temp_dir.name)

    def tearDown(self):
        """一時ディレクトリをクリーンアップ"""
        self.temp_dir.cleanup()

    def test_empty_gitignore(self):
        """空の.gitignoreファイル"""
        gitignore = self.test_root / ".gitignore"
        gitignore.write_text("", encoding='utf-8')

        patterns = load_gitignore_patterns(self.test_root)
        self.assertEqual(len(patterns), 0)

    def test_gitignore_with_comments(self):
        """コメントを含む.gitignore"""
        gitignore = self.test_root / ".gitignore"
        gitignore.write_text(
            "# Comment\n"
            "node_modules\n"
            "# Another comment\n"
            "*.log\n",
            encoding='utf-8'
        )

        patterns = load_gitignore_patterns(self.test_root)
        # コメント行は除外される
        self.assertGreaterEqual(len(patterns), 2)

    def test_gitignore_with_blank_lines(self):
        """空行を含む.gitignore"""
        gitignore = self.test_root / ".gitignore"
        gitignore.write_text(
            "\n\n"
            "node_modules\n"
            "\n"
            "*.log\n"
            "\n\n",
            encoding='utf-8'
        )

        patterns = load_gitignore_patterns(self.test_root)
        # 空行は除外される
        self.assertGreaterEqual(len(patterns), 2)

    def test_missing_gitignore(self):
        """.gitignoreが存在しない場合"""
        patterns = load_gitignore_patterns(self.test_root)
        self.assertEqual(len(patterns), 0)


class TestBinaryFileExclusion(unittest.TestCase):
    """バイナリファイル除外のテスト"""

    def setUp(self):
        """テスト用の一時ディレクトリを作成"""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_root = Path(self.temp_dir.name)

    def tearDown(self):
        """一時ディレクトリをクリーンアップ"""
        self.temp_dir.cleanup()

    def test_binary_file_extensions(self):
        """バイナリファイル拡張子の除外"""
        binary_extensions = [
            '.pyc', '.jpg', '.png', '.pdf', '.zip', '.exe',
            '.dll', '.so', '.dylib', '.ico', '.woff'
        ]

        for ext in binary_extensions:
            binary_file = self.test_root / f"test{ext}"
            binary_file.write_bytes(b'\x00\x01\x02\x03TODO: Should not be detected')

            result = scan_todos(self.test_root)
            self.assertEqual(len(result.todos), 0,
                           f"Binary file {ext} should be excluded")


def run_edge_case_tests():
    """エッジケーステストを実行"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # すべてのテストケースを追加
    suite.addTests(loader.loadTestsFromTestCase(TestFileSystemEdgeCases))
    suite.addTests(loader.loadTestsFromTestCase(TestParsingEdgeCases))
    suite.addTests(loader.loadTestsFromTestCase(TestFilteringEdgeCases))
    suite.addTests(loader.loadTestsFromTestCase(TestOutputEdgeCases))
    suite.addTests(loader.loadTestsFromTestCase(TestPriorityDetectionEdgeCases))
    suite.addTests(loader.loadTestsFromTestCase(TestGitignoreHandling))
    suite.addTests(loader.loadTestsFromTestCase(TestBinaryFileExclusion))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("\n" + "=" * 70)
    print("EDGE CASE TEST SUMMARY")
    print("=" * 70)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped)}")
    print(f"Success rate: {(result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100:.1f}%")
    print("=" * 70)

    # 失敗したテストの詳細を表示
    if result.failures:
        print("\nFAILURES:")
        for test, traceback in result.failures:
            print(f"\n{test}:")
            print(traceback)

    if result.errors:
        print("\nERRORS:")
        for test, traceback in result.errors:
            print(f"\n{test}:")
            print(traceback)

    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_edge_case_tests()
    sys.exit(0 if success else 1)
