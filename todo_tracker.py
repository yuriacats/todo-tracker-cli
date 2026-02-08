"""
TODO Tracker CLI - Core Module

コードベース内のTODO・FIXME・HACKなどのコメントを検出・解析するコア機能を提供します。

Version: 1.0.0
"""

import re
import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import List, Optional, Iterator, Set
import time


# =============================================================================
# データモデル
# =============================================================================

@dataclass(frozen=True)
class TodoItem:
    """TODO項目を表すイミュータブルなデータクラス"""
    file_path: Path          # 絶対パス
    line_number: int         # 1始まり
    raw_text: str            # 元のコメント全文
    priority: Optional[str]  # "HIGH" | "MEDIUM" | "LOW" | None
    tag: str                 # "TODO" | "FIXME" | "HACK" | "XXX" | "NOTE" | "BUG"
    description: str         # タグ以降のテキスト
    assignee: Optional[str]  # @username or None
    file_extension: str      # ".py", ".js" etc.

    def to_dict(self) -> dict:
        """辞書形式に変換（JSON出力用）"""
        result = asdict(self)
        result['file_path'] = str(self.file_path)
        return result


@dataclass
class ScanResult:
    """スキャン結果を格納するデータクラス"""
    todos: List[TodoItem]
    scanned_files: int
    scanned_lines: int
    elapsed_time_ms: float
    errors: List[str]

    def to_dict(self) -> dict:
        """辞書形式に変換（JSON出力用）"""
        return {
            'scan_result': {
                'total_todos': len(self.todos),
                'scanned_files': self.scanned_files,
                'scanned_lines': self.scanned_lines,
                'files_with_todos': len(set(todo.file_path for todo in self.todos)),
                'elapsed_time_ms': self.elapsed_time_ms
            },
            'todos': [todo.to_dict() for todo in self.todos],
            'errors': self.errors
        }


# =============================================================================
# 定数・正規表現パターン
# =============================================================================

# デフォルト除外パターン
DEFAULT_IGNORE_PATTERNS = [
    "**/.git/**",
    "**/node_modules/**",
    "**/__pycache__/**",
    "**/*.min.js",
    "**/dist/**",
    "**/build/**",
    "**/.venv/**",
    "**/venv/**",
    "**/.pytest_cache/**",
    "**/coverage/**",
    "**/*.egg-info/**",
]

# TODO検出用正規表現
TODO_REGEX = re.compile(
    r'''
    (?P<comment_start>[#/\*-]{1,3})  # コメント記号
    \s*
    (?P<tag>TODO|FIXME|HACK|XXX|NOTE|BUG)
    \s*
    (?:\((?P<priority>HIGH|MEDIUM|LOW)\))?  # 優先度（オプション）
    \s*
    (?:@(?P<assignee>\w+))?                 # 担当者（オプション）
    \s*
    [:：]?
    \s*
    (?P<description>.+)
    ''',
    re.VERBOSE | re.IGNORECASE
)

# 優先度検出用キーワード
PRIORITY_KEYWORDS = {
    'HIGH': ['urgent', 'critical', 'asap', 'blocker', 'immediately', 'security'],
    'MEDIUM': ['important', 'soon', 'needed', 'required'],
    'LOW': ['minor', 'optional', 'nice-to-have', 'someday', 'consider']
}


# =============================================================================
# ファイルスキャナー
# =============================================================================

def load_gitignore_patterns(root: Path) -> Set[str]:
    """
    .gitignoreファイルからパターンを読み込む

    Args:
        root: ルートディレクトリ

    Returns:
        Set[str]: 除外パターンのセット
    """
    gitignore_path = root / '.gitignore'
    patterns = set()

    if not gitignore_path.exists():
        return patterns

    try:
        with open(gitignore_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                # 空行とコメントをスキップ
                if line and not line.startswith('#'):
                    # globパターンに変換
                    if not line.startswith('*'):
                        patterns.add(f"**/{line}/**")
                        patterns.add(f"**/{line}")
                    else:
                        patterns.add(line)
    except Exception as e:
        # エラーは無視して続行
        pass

    return patterns


def should_ignore(file_path: Path, root: Path, ignore_patterns: Set[str]) -> bool:
    """
    ファイルが除外パターンにマッチするかチェック

    Args:
        file_path: チェック対象のファイルパス
        root: ルートディレクトリ
        ignore_patterns: 除外パターンのセット

    Returns:
        bool: 除外すべき場合True
    """
    # 隠しファイル・ディレクトリをチェック
    for part in file_path.parts:
        if part.startswith('.') and part not in ['.', '..']:
            return True

    # 相対パスを取得
    try:
        relative_path = file_path.relative_to(root)
    except ValueError:
        return False

    # 各パターンとマッチング
    for pattern in ignore_patterns:
        # シンプルなglobマッチング実装
        if pattern.startswith('**/'):
            # ディレクトリパターン
            pattern_part = pattern[3:].rstrip('/**')
            if pattern_part in str(relative_path):
                return True
            if pattern.endswith('/**') and pattern_part in relative_path.parts:
                return True
        elif pattern.startswith('*.'):
            # 拡張子パターン
            if str(relative_path).endswith(pattern[1:]):
                return True

    return False


def scan_directory(root: Path, ignore_patterns: Optional[List[str]] = None) -> Iterator[Path]:
    """
    ディレクトリを再帰的にスキャンしてファイルパスを返す

    Args:
        root: スキャンするルートディレクトリ
        ignore_patterns: 除外パターンのリスト（オプション）

    Yields:
        Path: スキャン対象のファイルパス
    """
    # デフォルトパターンとマージ
    patterns = set(DEFAULT_IGNORE_PATTERNS)
    if ignore_patterns:
        patterns.update(ignore_patterns)

    # .gitignoreからパターンを読み込み
    gitignore_patterns = load_gitignore_patterns(root)
    patterns.update(gitignore_patterns)

    # ディレクトリを再帰的に走査
    try:
        for item in root.rglob('*'):
            if item.is_file() and not should_ignore(item, root, patterns):
                yield item
    except PermissionError:
        # アクセス権限がない場合はスキップ
        pass


# =============================================================================
# TODOパーサー
# =============================================================================

def detect_priority_from_description(description: str) -> Optional[str]:
    """
    説明文からキーワードベースで優先度を検出

    Args:
        description: TODO項目の説明文

    Returns:
        Optional[str]: 検出された優先度（HIGH/MEDIUM/LOW）またはNone
    """
    description_lower = description.lower()

    # 単語境界を考慮した正規表現パターンを使用
    def keyword_matches(text: str, keyword: str) -> bool:
        """キーワードが単語として含まれるかチェック"""
        pattern = re.compile(r'\b' + re.escape(keyword) + r'\b', re.IGNORECASE)
        return pattern.search(text) is not None

    # HIGHキーワードをチェック（最優先）
    for keyword in PRIORITY_KEYWORDS['HIGH']:
        if keyword_matches(description_lower, keyword):
            return 'HIGH'

    # LOWキーワードをチェック（MEDIUMより先に）
    # LOWの特定的なキーワードは、MEDIUMの一般的なキーワードより優先する
    for keyword in PRIORITY_KEYWORDS['LOW']:
        if keyword_matches(description_lower, keyword):
            return 'LOW'

    # MEDIUMキーワードをチェック（最後に）
    for keyword in PRIORITY_KEYWORDS['MEDIUM']:
        if keyword_matches(description_lower, keyword):
            return 'MEDIUM'

    return None


def extract_todo_from_line(line: str, line_num: int, file_path: Path) -> Optional[TodoItem]:
    """
    行からTODO項目を抽出

    Args:
        line: 解析対象の行
        line_num: 行番号（1始まり）
        file_path: ファイルパス

    Returns:
        Optional[TodoItem]: 抽出されたTODO項目、または検出されなかった場合None
    """
    match = TODO_REGEX.search(line)
    if not match:
        return None

    tag = match.group('tag').upper()
    priority = match.group('priority')
    if priority:
        priority = priority.upper()
    assignee = match.group('assignee')
    description = match.group('description').strip()

    # 優先度が明示されていない場合、キーワードから検出
    if not priority:
        priority = detect_priority_from_description(description)

    return TodoItem(
        file_path=file_path.absolute(),
        line_number=line_num,
        raw_text=line.strip(),
        priority=priority,
        tag=tag,
        description=description,
        assignee=assignee,
        file_extension=file_path.suffix
    )


def scan_file_for_todos(file_path: Path) -> Iterator[TodoItem]:
    """
    ファイルをスキャンしてTODO項目を抽出（ストリーミング処理）

    Args:
        file_path: スキャン対象のファイルパス

    Yields:
        TodoItem: 検出されたTODO項目

    Raises:
        各種例外（呼び出し側でハンドリング必要）
    """
    # バイナリファイルを除外
    binary_extensions = {'.pyc', '.so', '.dylib', '.dll', '.exe', '.bin',
                        '.jpg', '.jpeg', '.png', '.gif', '.pdf', '.zip',
                        '.tar', '.gz', '.ico', '.woff', '.woff2', '.ttf', '.eot'}

    if file_path.suffix.lower() in binary_extensions:
        return

    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line_num, line in enumerate(f, start=1):
                todo = extract_todo_from_line(line, line_num, file_path)
                if todo:
                    yield todo
    except Exception:
        # エラーは呼び出し側でハンドリング
        raise


# =============================================================================
# フィルター機能
# =============================================================================

def filter_todos(
    todos: List[TodoItem],
    priorities: Optional[List[str]] = None,
    tags: Optional[List[str]] = None,
    assignees: Optional[List[str]] = None,
    file_patterns: Optional[List[str]] = None
) -> List[TodoItem]:
    """
    TODO項目をフィルタリング

    Args:
        todos: フィルタリング対象のTODO項目リスト
        priorities: 優先度フィルタ（例: ["HIGH", "MEDIUM"]）
        tags: タグフィルタ（例: ["TODO", "FIXME"]）
        assignees: 担当者フィルタ（例: ["alice", "bob"]）
        file_patterns: ファイルパターンフィルタ（例: ["*.py", "src/**"]）

    Returns:
        List[TodoItem]: フィルタリング後のTODO項目リスト
    """
    filtered = todos

    # 優先度フィルタ
    if priorities:
        priorities_upper = [p.upper() for p in priorities]
        filtered = [t for t in filtered if t.priority in priorities_upper]

    # タグフィルタ
    if tags:
        tags_upper = [tag.upper() for tag in tags]
        filtered = [t for t in filtered if t.tag in tags_upper]

    # 担当者フィルタ
    if assignees:
        assignees_lower = [a.lower() for a in assignees]
        filtered = [t for t in filtered
                   if t.assignee and t.assignee.lower() in assignees_lower]

    # ファイルパターンフィルタ
    if file_patterns:
        def matches_pattern(file_path: Path, patterns: List[str]) -> bool:
            file_str = str(file_path)
            for pattern in patterns:
                if pattern.startswith('*.'):
                    # 拡張子パターン
                    if file_str.endswith(pattern[1:]):
                        return True
                elif '**' in pattern:
                    # ディレクトリパターン（簡易実装）
                    pattern_part = pattern.replace('**/', '').replace('/**', '')
                    if pattern_part in file_str:
                        return True
                else:
                    # 直接マッチング
                    if pattern in file_str:
                        return True
            return False

        filtered = [t for t in filtered if matches_pattern(t.file_path, file_patterns)]

    return filtered


# =============================================================================
# メインスキャン機能
# =============================================================================

def scan_todos(
    root: Path,
    ignore_patterns: Optional[List[str]] = None,
    priorities: Optional[List[str]] = None,
    tags: Optional[List[str]] = None,
    assignees: Optional[List[str]] = None,
    file_patterns: Optional[List[str]] = None,
    verbose: bool = False
) -> ScanResult:
    """
    ディレクトリをスキャンしてTODO項目を収集

    Args:
        root: スキャンするルートディレクトリ
        ignore_patterns: 除外パターンのリスト
        priorities: 優先度フィルタ
        tags: タグフィルタ
        assignees: 担当者フィルタ
        file_patterns: ファイルパターンフィルタ
        verbose: 詳細ログを出力するか

    Returns:
        ScanResult: スキャン結果
    """
    start_time = time.time()
    todos: List[TodoItem] = []
    errors: List[str] = []
    scanned_files = 0
    scanned_lines = 0

    # ディレクトリをスキャン
    for file_path in scan_directory(root, ignore_patterns):
        scanned_files += 1

        try:
            line_count = 0
            for todo in scan_file_for_todos(file_path):
                todos.append(todo)
                line_count += 1

            # 行数をカウント（概算）
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    scanned_lines += sum(1 for _ in f)
            except Exception:
                pass

        except Exception as e:
            error_msg = f"Error scanning {file_path}: {str(e)}"
            errors.append(error_msg)
            if verbose:
                print(f"[WARNING] {error_msg}")

    # フィルタリング
    filtered_todos = filter_todos(
        todos,
        priorities=priorities,
        tags=tags,
        assignees=assignees,
        file_patterns=file_patterns
    )

    elapsed_time_ms = (time.time() - start_time) * 1000

    return ScanResult(
        todos=filtered_todos,
        scanned_files=scanned_files,
        scanned_lines=scanned_lines,
        elapsed_time_ms=elapsed_time_ms,
        errors=errors
    )


# =============================================================================
# カラー出力サポート
# =============================================================================

def supports_color() -> bool:
    """
    TTY検出とNO_COLOR環境変数チェック

    Returns:
        bool: カラー出力がサポートされている場合True
    """
    import sys
    import os

    # NO_COLOR環境変数がセットされている場合は無効
    if os.environ.get('NO_COLOR'):
        return False

    # 標準出力がTTYでない場合は無効
    if not hasattr(sys.stdout, 'isatty') or not sys.stdout.isatty():
        return False

    return True


def colorize(text: str, color: str, use_color: bool = True) -> str:
    """
    ANSIカラーコードを適用

    Args:
        text: 装飾するテキスト
        color: カラー名（red/yellow/green/cyan/blue/bold/reset）
        use_color: カラー出力を有効にするか

    Returns:
        str: カラーコード付きテキスト
    """
    if not use_color:
        return text

    colors = {
        'red': '\033[91m',
        'yellow': '\033[93m',
        'green': '\033[92m',
        'cyan': '\033[96m',
        'blue': '\033[94m',
        'bold': '\033[1m',
        'reset': '\033[0m',
        'dim': '\033[2m',
    }

    color_code = colors.get(color, '')
    reset_code = colors['reset']

    return f"{color_code}{text}{reset_code}"


def get_priority_color(priority: Optional[str]) -> str:
    """
    優先度に応じたカラー名を取得

    Args:
        priority: 優先度（HIGH/MEDIUM/LOW/None）

    Returns:
        str: カラー名
    """
    if priority == 'HIGH':
        return 'red'
    elif priority == 'MEDIUM':
        return 'yellow'
    elif priority == 'LOW':
        return 'green'
    else:
        return 'dim'


# =============================================================================
# 出力フォーマッター
# =============================================================================

def format_as_table(todos: List[TodoItem], use_color: bool = True, relative_to: Optional[Path] = None) -> str:
    """
    テーブル形式で整形

    Args:
        todos: TODO項目のリスト
        use_color: カラー出力を有効にするか
        relative_to: 相対パス表示のベースディレクトリ（Noneの場合は絶対パス）

    Returns:
        str: テーブル形式のテキスト
    """
    if not todos:
        return colorize("No TODO items found.", 'dim', use_color)

    # ヘッダー
    headers = ['Priority', 'File', 'Line', 'Tag', 'Description']

    # データ準備
    rows = []
    for todo in todos:
        # ファイルパスを相対パスに変換
        file_str = str(todo.file_path)
        if relative_to:
            try:
                file_str = str(todo.file_path.relative_to(relative_to))
            except ValueError:
                pass

        priority_str = todo.priority if todo.priority else '---'

        # 説明文に担当者を含める
        desc = todo.description
        if todo.assignee:
            desc = f"@{todo.assignee} {desc}"

        rows.append([
            priority_str,
            file_str,
            str(todo.line_number),
            todo.tag,
            desc
        ])

    # 列幅を計算
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(cell))

    # 最大幅を制限（特にファイルパスと説明文）
    col_widths[1] = min(col_widths[1], 40)  # File
    col_widths[4] = min(col_widths[4], 60)  # Description

    # テーブル描画
    output = []

    # トップボーダー
    top_border = '┌' + '┬'.join('─' * (w + 2) for w in col_widths) + '┐'
    output.append(top_border)

    # ヘッダー行
    header_row = '│'
    for i, header in enumerate(headers):
        header_row += ' ' + colorize(header.ljust(col_widths[i]), 'bold', use_color) + ' │'
    output.append(header_row)

    # ヘッダーセパレーター
    mid_border = '├' + '┼'.join('─' * (w + 2) for w in col_widths) + '┤'
    output.append(mid_border)

    # データ行
    for idx, row in enumerate(rows):
        todo = todos[idx]
        line = '│'

        for i, cell in enumerate(row):
            # セルの切り詰め
            if len(cell) > col_widths[i]:
                cell = cell[:col_widths[i]-3] + '...'

            # カラー適用
            if i == 0:  # Priority
                cell = colorize(cell.ljust(col_widths[i]), get_priority_color(todo.priority), use_color)
            elif i == 1:  # File
                cell = colorize(cell.ljust(col_widths[i]), 'blue', use_color)
            elif i == 2:  # Line
                cell = colorize(cell.rjust(col_widths[i]), 'dim', use_color)
            elif i == 3:  # Tag
                cell = colorize(cell.ljust(col_widths[i]), 'cyan', use_color)
            else:
                cell = cell.ljust(col_widths[i])

            line += ' ' + cell + ' │'

        output.append(line)

    # ボトムボーダー
    bottom_border = '└' + '┴'.join('─' * (w + 2) for w in col_widths) + '┘'
    output.append(bottom_border)

    return '\n'.join(output)


def format_as_json(result: ScanResult, todos: List[TodoItem]) -> str:
    """
    JSON形式で出力（機械可読）

    Args:
        result: スキャン結果
        todos: TODO項目のリスト

    Returns:
        str: JSON形式のテキスト
    """
    output_data = {
        'scan_result': {
            'total_todos': len(todos),
            'scanned_files': result.scanned_files,
            'scanned_lines': result.scanned_lines,
            'files_with_todos': len(set(todo.file_path for todo in todos)),
            'elapsed_time_ms': round(result.elapsed_time_ms, 2)
        },
        'todos': [todo.to_dict() for todo in todos],
        'errors': result.errors
    }

    return json.dumps(output_data, indent=2, ensure_ascii=False)


def format_as_markdown(result: ScanResult, todos: List[TodoItem], relative_to: Optional[Path] = None) -> str:
    """
    Markdown形式で出力

    Args:
        result: スキャン結果
        todos: TODO項目のリスト
        relative_to: 相対パス表示のベースディレクトリ

    Returns:
        str: Markdown形式のテキスト
    """
    output = []

    # タイトル
    output.append("# TODO Tracker Report\n")

    # サマリー
    output.append("## Summary\n")
    output.append(f"- **Total TODOs**: {len(todos)}")
    output.append(f"- **Files Scanned**: {result.scanned_files}")
    output.append(f"- **Lines Scanned**: {result.scanned_lines:,}")
    output.append(f"- **Files with TODOs**: {len(set(todo.file_path for todo in todos))}")
    output.append(f"- **Scan Time**: {result.elapsed_time_ms:.2f}ms\n")

    if not todos:
        output.append("No TODO items found.\n")
        return '\n'.join(output)

    # 優先度別にグループ化
    priority_groups = {'HIGH': [], 'MEDIUM': [], 'LOW': [], 'NONE': []}
    for todo in todos:
        priority = todo.priority if todo.priority else 'NONE'
        priority_groups[priority].append(todo)

    # 優先度別に出力
    for priority in ['HIGH', 'MEDIUM', 'LOW', 'NONE']:
        items = priority_groups[priority]
        if not items:
            continue

        priority_label = f"{priority} Priority" if priority != 'NONE' else "No Priority"
        output.append(f"## {priority_label}\n")

        for todo in items:
            # ファイルパスを相対パスに変換
            file_str = str(todo.file_path)
            if relative_to:
                try:
                    file_str = str(todo.file_path.relative_to(relative_to))
                except ValueError:
                    pass

            # チェックボックス形式
            assignee_str = f" (@{todo.assignee})" if todo.assignee else ""
            output.append(f"- [ ] **{todo.tag}** `{file_str}:{todo.line_number}`{assignee_str}")
            output.append(f"  {todo.description}\n")

    return '\n'.join(output)


def format_stats(result: ScanResult, todos: List[TodoItem], use_color: bool = True) -> str:
    """
    統計情報を整形

    Args:
        result: スキャン結果
        todos: TODO項目のリスト
        use_color: カラー出力を有効にするか

    Returns:
        str: 統計情報のテキスト
    """
    output = []

    # スキャン統計
    output.append(colorize("Scan Statistics:", 'bold', use_color))
    output.append(f"  Scanned Files: {result.scanned_files:,}")
    output.append(f"  Scanned Lines: {result.scanned_lines:,}")
    output.append(f"  Total TODOs: {len(todos):,}")
    output.append(f"  Files with TODOs: {len(set(todo.file_path for todo in todos)):,}")
    output.append(f"  Scan Time: {result.elapsed_time_ms:.2f}ms")
    output.append("")

    if not todos:
        return '\n'.join(output)

    # 優先度分布
    priority_counts = {'HIGH': 0, 'MEDIUM': 0, 'LOW': 0, 'None': 0}
    for todo in todos:
        priority = todo.priority if todo.priority else 'None'
        priority_counts[priority] += 1

    output.append(colorize("Priority Distribution:", 'bold', use_color))
    total = len(todos)
    for priority in ['HIGH', 'MEDIUM', 'LOW', 'None']:
        count = priority_counts[priority]
        if count > 0:
            percentage = (count / total) * 100
            color = get_priority_color(priority if priority != 'None' else None)
            bar = '█' * int(percentage / 2)  # 50文字が100%
            output.append(f"  {colorize(f'{priority:6}', color, use_color)}: {count:3} ({percentage:5.1f}%) {bar}")
    output.append("")

    # タグ分布
    tag_counts = {}
    for todo in todos:
        tag_counts[todo.tag] = tag_counts.get(todo.tag, 0) + 1

    output.append(colorize("Tag Distribution:", 'bold', use_color))
    for tag, count in sorted(tag_counts.items(), key=lambda x: x[1], reverse=True):
        percentage = (count / total) * 100
        bar = '█' * int(percentage / 2)
        output.append(f"  {colorize(f'{tag:6}', 'cyan', use_color)}: {count:3} ({percentage:5.1f}%) {bar}")
    output.append("")

    # 担当者分布（担当者が設定されている場合のみ）
    assignee_counts = {}
    for todo in todos:
        if todo.assignee:
            assignee_counts[todo.assignee] = assignee_counts.get(todo.assignee, 0) + 1

    if assignee_counts:
        output.append(colorize("Assignee Distribution:", 'bold', use_color))
        for assignee, count in sorted(assignee_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
            percentage = (count / total) * 100
            bar = '█' * int(percentage / 2)
            output.append(f"  {colorize(f'@{assignee:10}', 'green', use_color)}: {count:3} ({percentage:5.1f}%) {bar}")
        output.append("")

    # ファイル拡張子分布
    ext_counts = {}
    for todo in todos:
        ext = todo.file_extension if todo.file_extension else '.txt'
        ext_counts[ext] = ext_counts.get(ext, 0) + 1

    output.append(colorize("File Extension Distribution:", 'bold', use_color))
    for ext, count in sorted(ext_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
        percentage = (count / total) * 100
        bar = '█' * int(percentage / 2)
        output.append(f"  {colorize(f'{ext:10}', 'blue', use_color)}: {count:3} ({percentage:5.1f}%) {bar}")

    return '\n'.join(output)


# =============================================================================
# CLI引数パーサー
# =============================================================================

def create_parser():
    """
    CLI引数パーサーを作成

    Returns:
        argparse.ArgumentParser: 設定済みのパーサー
    """
    import argparse

    parser = argparse.ArgumentParser(
        prog='todo-tracker',
        description='Scan codebase for TODO, FIXME, HACK, and other code comments',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scan current directory
  %(prog)s

  # Scan specific directory
  %(prog)s /path/to/project

  # Filter by tag and priority
  %(prog)s -t TODO -t FIXME -p HIGH

  # Output to file in JSON format
  %(prog)s -f json -o todos.json

  # Show statistics
  %(prog)s --stats

  # Filter by assignee and output markdown
  %(prog)s -a alice -f markdown -o report.md
        """
    )

    # 位置引数
    parser.add_argument(
        'path',
        nargs='?',
        default='.',
        type=str,
        help='Directory to scan (default: current directory)'
    )

    # フィルターオプション
    filter_group = parser.add_argument_group('Filter Options')
    filter_group.add_argument(
        '-t', '--tag',
        action='append',
        dest='tags',
        metavar='TAG',
        help='Filter by tag (can be specified multiple times: TODO, FIXME, HACK, etc.)'
    )
    filter_group.add_argument(
        '-p', '--priority',
        action='append',
        dest='priorities',
        metavar='PRIORITY',
        choices=['HIGH', 'MEDIUM', 'LOW', 'high', 'medium', 'low'],
        help='Filter by priority (HIGH/MEDIUM/LOW, can be specified multiple times)'
    )
    filter_group.add_argument(
        '-a', '--assignee',
        action='append',
        dest='assignees',
        metavar='USER',
        help='Filter by assignee (can be specified multiple times)'
    )
    filter_group.add_argument(
        '--file',
        action='append',
        dest='file_patterns',
        metavar='PATTERN',
        help='Filter by file pattern (e.g., *.py, src/**, can be specified multiple times)'
    )

    # 出力オプション
    output_group = parser.add_argument_group('Output Options')
    output_group.add_argument(
        '-f', '--format',
        choices=['table', 'json', 'markdown'],
        default='table',
        help='Output format (default: table)'
    )
    output_group.add_argument(
        '-o', '--output',
        type=str,
        metavar='FILE',
        help='Write output to file instead of stdout'
    )
    output_group.add_argument(
        '--no-color',
        action='store_true',
        help='Disable color output'
    )
    output_group.add_argument(
        '--stats',
        action='store_true',
        help='Show statistics instead of TODO items'
    )

    # その他のオプション
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )
    parser.add_argument(
        '--ignore',
        action='append',
        dest='ignore_patterns',
        metavar='PATTERN',
        help='Additional ignore patterns (can be specified multiple times)'
    )

    return parser


# =============================================================================
# メイン関数
# =============================================================================

def main():
    """
    CLIエントリーポイント

    1. 引数パース
    2. スキャン実行
    3. フィルタリング
    4. フォーマット
    5. 出力
    """
    import sys

    # 引数パース
    parser = create_parser()
    args = parser.parse_args()

    # スキャン対象ディレクトリを検証
    root_path = Path(args.path).absolute()
    if not root_path.exists():
        print(f"Error: Directory not found: {root_path}", file=sys.stderr)
        sys.exit(1)

    if not root_path.is_dir():
        print(f"Error: Not a directory: {root_path}", file=sys.stderr)
        sys.exit(1)

    # カラー出力の設定
    use_color = supports_color() and not args.no_color
    if args.output:
        # ファイル出力の場合はカラーを無効化
        use_color = False

    # 詳細ログ
    if args.verbose:
        print(f"Scanning directory: {root_path}", file=sys.stderr)
        if args.tags:
            print(f"Tag filter: {', '.join(args.tags)}", file=sys.stderr)
        if args.priorities:
            print(f"Priority filter: {', '.join(args.priorities)}", file=sys.stderr)
        if args.assignees:
            print(f"Assignee filter: {', '.join(args.assignees)}", file=sys.stderr)
        if args.file_patterns:
            print(f"File pattern filter: {', '.join(args.file_patterns)}", file=sys.stderr)
        print(file=sys.stderr)

    # スキャン実行
    try:
        result = scan_todos(
            root=root_path,
            ignore_patterns=args.ignore_patterns,
            priorities=args.priorities,
            tags=args.tags,
            assignees=args.assignees,
            file_patterns=args.file_patterns,
            verbose=args.verbose
        )
    except Exception as e:
        print(f"Error during scan: {str(e)}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)

    # 結果が空の場合のメッセージ
    if not result.todos and not args.stats:
        message = colorize("✓ No TODO items found.", 'green', use_color)
        if args.tags or args.priorities or args.assignees or args.file_patterns:
            message += "\n" + colorize("Tip: Try removing some filters to see more results.", 'dim', use_color)
        print(message)
        sys.exit(0)

    # フォーマット
    if args.stats:
        output = format_stats(result, result.todos, use_color)
    elif args.format == 'json':
        output = format_as_json(result, result.todos)
    elif args.format == 'markdown':
        output = format_as_markdown(result, result.todos, relative_to=root_path)
    else:  # table
        output = format_as_table(result.todos, use_color, relative_to=root_path)

    # 出力
    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
                f.write('\n')
            print(f"Output written to: {args.output}", file=sys.stderr)
        except Exception as e:
            print(f"Error writing output file: {str(e)}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)

    # エラーがあれば表示
    if result.errors and args.verbose:
        print(f"\n{colorize('Warnings:', 'yellow', use_color)}", file=sys.stderr)
        for error in result.errors[:10]:
            print(f"  {error}", file=sys.stderr)
        if len(result.errors) > 10:
            print(f"  ... and {len(result.errors) - 10} more warnings", file=sys.stderr)


if __name__ == '__main__':
    main()
