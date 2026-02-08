# TODO Tracker CLI - 最終仕様書

**バージョン**: 1.0.0
**最終更新**: 2026-02-08
**ステータス**: Final - 実装準備完了

---

## プロジェクト概要

コードベース内のTODO・FIXME・HACKなどのコメントを検出し、優先度やファイル位置とともに一覧表示するCLIツール。

### プロトタイプのスコープ

**含む**:
- ファイルスキャン（再帰的、.gitignore対応）
- TODO/FIXME/HACKコメントの検出
- 優先度の自動検出（HIGH/MEDIUM/LOW）
- 担当者の抽出（@username）
- フィルタリング（優先度、タグ、ファイルパターン）
- 複数出力形式（Table, JSON, Markdown）

**含まない**（将来対応）:
- キャッシュ機構
- Git統合（blame情報）
- Web UI
- 外部ツール連携（Jira, GitHub Issues等）

---

## 技術スタック

- **言語**: Python 3.8+
- **依存**: 標準ライブラリのみ（argparse, pathlib, re, json, dataclasses）
- **オプション**: colorama（カラー出力、Windowsサポート）

---

## データ構造

```python
@dataclass(frozen=True)
class TodoItem:
    file_path: Path          # 絶対パス
    line_number: int         # 1始まり
    raw_text: str            # 元のコメント全文
    priority: Optional[str]  # "HIGH" | "MEDIUM" | "LOW" | None
    tag: str                 # "TODO" | "FIXME" | "HACK" | "XXX" | "NOTE"
    description: str         # タグ以降のテキスト
    assignee: Optional[str]  # @username or None
    file_extension: str      # ".py", ".js" etc.
```

---

## 正規表現パターン

```python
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
```

### 優先度検出ルール

1. 明示的な優先度: `TODO(HIGH)`, `FIXME(MEDIUM)`
2. キーワード検出:
   - HIGH: `urgent`, `critical`, `asap`, `blocker`
   - MEDIUM: `important`, `soon`, `needed`
   - LOW: `minor`, `optional`, `nice-to-have`
3. デフォルト: None

---

## CLI仕様

### 基本コマンド

```bash
python todo_tracker.py [OPTIONS] [PATH]
```

### オプション

| オプション | 短縮形 | 説明 |
|-----------|--------|------|
| `PATH` | - | スキャン対象ディレクトリ（デフォルト: `.`） |
| `--tag TAG` | `-t` | タグでフィルタ（複数指定可） |
| `--priority PRIORITY` | `-p` | 優先度でフィルタ（HIGH/MEDIUM/LOW） |
| `--assignee USER` | `-a` | 担当者でフィルタ |
| `--file PATTERN` | - | ファイルパターンでフィルタ |
| `--format FORMAT` | `-f` | 出力形式（table/json/markdown、デフォルト: table） |
| `--output FILE` | `-o` | ファイルに出力 |
| `--no-color` | - | カラー出力を無効化 |
| `--stats` | - | 統計情報を表示 |
| `--verbose` | `-v` | 詳細ログを出力 |

### 使用例

```bash
# 基本的な使い方
python todo_tracker.py .

# 高優先度のTODOのみ抽出
python todo_tracker.py --priority HIGH --tag TODO

# JSON形式でファイル出力
python todo_tracker.py -f json -o todos.json

# Pythonファイルのみスキャン
python todo_tracker.py --file "**/*.py"
```

---

## 出力フォーマット

### Table形式（デフォルト）

```
Found 12 TODOs in 8 files (scanned 156 files in 1.2s)

┌──────────┬────────────────────────┬──────┬────────┬───────────────────────────────┐
│ Priority │ File                   │ Line │ Tag    │ Description                   │
├──────────┼────────────────────────┼──────┼────────┼───────────────────────────────┤
│ HIGH     │ src/auth.py            │   45 │ FIXME  │ SQL injection vulnerability   │
│ HIGH     │ src/api.py             │  123 │ TODO   │ Add rate limiting @bob        │
│ MEDIUM   │ tests/test_db.py       │   67 │ TODO   │ Add transaction rollback test │
│ LOW      │ README.md              │   12 │ NOTE   │ Update installation guide     │
└──────────┴────────────────────────┴──────┴────────┴───────────────────────────────┘
```

### JSON形式

```json
{
  "scan_result": {
    "total_todos": 12,
    "scanned_files": 156,
    "files_with_todos": 8,
    "elapsed_time_ms": 1234.5
  },
  "todos": [
    {
      "file_path": "/path/to/src/auth.py",
      "line_number": 45,
      "priority": "HIGH",
      "tag": "FIXME",
      "description": "SQL injection vulnerability",
      "assignee": null
    }
  ]
}
```

### Markdown形式

```markdown
# TODO Scan Results

**Scanned**: 156 files in 1.2s
**Found**: 12 TODOs in 8 files

## High Priority

- [ ] **FIXME** `src/auth.py:45` - SQL injection vulnerability
- [ ] **TODO** `src/api.py:123` - Add rate limiting (@bob)

## Medium Priority

- [ ] **TODO** `tests/test_db.py:67` - Add transaction rollback test
```

---

## デフォルト除外パターン

```python
DEFAULT_IGNORE_PATTERNS = [
    "**/.git/**",
    "**/node_modules/**",
    "**/__pycache__/**",
    "**/*.min.js",
    "**/dist/**",
    "**/build/**",
    "**/.venv/**",
    "**/venv/**",
]
```

---

## パフォーマンス要件

| プロジェクト規模 | ファイル数 | 目標時間 |
|---------------|----------|---------|
| 小規模 | ~100 | <0.5秒 |
| 中規模 | ~1,000 | <2秒 |
| 大規模 | ~10,000 | <10秒 |

**メモリ使用量**: 100MB以下

---

## エラーハンドリング

### 終了コード

- `0`: 正常終了
- `1`: エラー終了（ファイル読み込み失敗、不正な引数等）
- `130`: ユーザー中断（Ctrl+C）

### エラーメッセージ形式

```
[ERROR] {エラー種別}: {詳細メッセージ}
  File: {ファイルパス}
  Hint: {解決方法の提案}
```

---

## 実装優先順位

### Phase 1: MVP（最小実装）
1. 基本的なファイルスキャン
2. TODO/FIXME検出（正規表現ベース）
3. テーブル形式の出力
4. CLI引数パース

### Phase 2: フィルタリング
5. タグフィルタ
6. 優先度検出
7. ファイルパターンフィルタ

### Phase 3: 出力形式
8. JSON出力
9. Markdown出力
10. カラー出力対応

### Phase 4: 最適化
11. .gitignore自動読み込み
12. パフォーマンスチューニング
13. エラーハンドリング強化

---

## デビルズ・アドボケートのレビュー反映事項

### MUST FIX（対応済み）

1. **データ永続化**: プロトタイプではスキャン時のみ（キャッシュなし）
2. **同時書き込み**: 読み取り専用のため対象外
3. **TODO ID**: 発見順の連番（1始まり）
4. **日時表示**: ISO8601 UTC形式で統一
5. **削除確認**: 読み取り専用のため対象外

### SHOULD FIX（一部対応）

1. **ページネーション**: プロトタイプでは全件表示（将来対応）
2. **設定ファイル**: シンプル化のため環境変数のみ
3. **カラー出力**: TTY検出 + NO_COLOR環境変数対応
4. **国際化**: UTF-8前提、文字幅計算対応

---

## 成功基準

1. ✓ 100ファイルのプロジェクトを1秒以内でスキャン
2. ✓ 優先度と担当者を正しく抽出
3. ✓ Table/JSON/Markdown形式で出力可能
4. ✓ エラー発生時も適切なメッセージ表示
5. ✓ 標準ライブラリのみで動作

---

**次のステップ**: この仕様に基づき実装フェーズに進みます
