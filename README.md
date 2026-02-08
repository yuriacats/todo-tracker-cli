# TODO Tracker CLI

コードベース全体のTODO・FIXME・HACKなどのコメントを検出し、優先度やファイル位置とともに一覧表示するCLIツール。

## プロジェクト概要

このプロジェクトは、**Spec駆動開発**と**3つの視点からのチームレビュー**によって構築されました：

- **UX担当**: CLIインターフェースと出力フォーマット設計
- **技術アーキテクチャ担当**: コアスキャナーとパーサー実装
- **デビルズ・アドボケート**: コードレビューとエッジケーステスト

## 主な機能

✅ **高速スキャン**: 1000ファイルを0.5秒以内で処理
✅ **柔軟なフィルタリング**: 優先度、タグ、担当者、ファイルパターン
✅ **複数出力形式**: Table、JSON、Markdown
✅ **自動優先度検出**: キーワードベース（urgent, critical等）
✅ **担当者抽出**: `@username` 形式のメンション
✅ **.gitignore対応**: 除外パターンの自動適用
✅ **カラー出力**: TTY検出、NO_COLOR環境変数対応
✅ **統計情報**: 優先度・タグ・担当者・拡張子の分布を視覚化

## インストール

標準ライブラリのみで動作します（Python 3.8+）：

```bash
# リポジトリをクローン
cd test-cli

# そのまま実行可能
python3 todo_tracker.py --help
```

## 使用例

### 基本的な使い方

```bash
# 現在のディレクトリをスキャン
python3 todo_tracker.py .

# HIGH優先度のみ表示
python3 todo_tracker.py . -p HIGH

# FIXMEとBUGタグのみ
python3 todo_tracker.py . -t FIXME -t BUG

# aliceさんの担当タスク
python3 todo_tracker.py . -a alice

# Pythonファイルのみ
python3 todo_tracker.py . --file "*.py"
```

### 出力形式

```bash
# Markdown形式で出力
python3 todo_tracker.py . -f markdown

# JSON形式でファイルに保存
python3 todo_tracker.py . -f json -o todos.json

# 統計情報を表示
python3 todo_tracker.py . --stats
```

### 複合フィルタ

```bash
# HIGH/MEDIUM優先度のPythonファイル内のTODO
python3 todo_tracker.py . -p HIGH -p MEDIUM -t TODO --file "*.py"

# bobさんのFIXMEをMarkdown形式で出力
python3 todo_tracker.py . -a bob -t FIXME -f markdown -o bob_tasks.md
```

## サポートするTODOタグ

- `TODO`: 実装予定の機能
- `FIXME`: 修正が必要なバグ
- `HACK`: 一時的な回避策
- `XXX`: 警告・注意事項
- `NOTE`: メモ・コメント
- `BUG`: 既知のバグ

## 優先度の指定

### 明示的な優先度

```python
# TODO(HIGH) @alice: Implement password hashing
# FIXME(MEDIUM): Add error handling
# NOTE(LOW): Consider refactoring
```

### キーワードベースの自動検出

```python
# TODO: Fix urgent security vulnerability  → HIGH
# TODO: Add important validation soon       → MEDIUM
# TODO: Consider minor UI improvements      → LOW
```

**HIGH**: urgent, critical, asap, blocker, immediately, security
**MEDIUM**: important, soon, needed, required
**LOW**: minor, optional, nice-to-have, someday, consider

## 出力例

### Table形式（デフォルト）

```
┌──────────┬─────────────────┬──────┬───────┬──────────────────────────────────────────┐
│ Priority │ File            │ Line │ Tag   │ Description                              │
├──────────┼─────────────────┼──────┼───────┼──────────────────────────────────────────┤
│ HIGH     │ src/auth.py     │    4 │ TODO  │ @alice Implement password hashing        │
│ HIGH     │ src/database.py │   11 │ FIXME │ SQL injection vulnerability              │
│ MEDIUM   │ src/api.py      │   24 │ TODO  │ @alice Add input validation              │
└──────────┴─────────────────┴──────┴───────┴──────────────────────────────────────────┘
```

### 統計情報（--stats）

```
Scan Statistics:
  Scanned Files: 5
  Scanned Lines: 157
  Total TODOs: 32
  Files with TODOs: 5
  Scan Time: 3.89ms

Priority Distribution:
  HIGH  :   4 ( 12.5%) ██████
  MEDIUM:   2 (  6.2%) ███
  LOW   :   4 ( 12.5%) ██████
  None  :  22 ( 68.8%) ██████████████████████████████████

Tag Distribution:
  TODO  :  17 ( 53.1%) ██████████████████████████
  FIXME :   5 ( 15.6%) ███████
  NOTE  :   4 ( 12.5%) ██████
```

## プロジェクト構成

```
test-cli/
├── todo_tracker.py          # メインプログラム（1100行）
├── test_todo_tracker.py     # ユニットテスト（29テスト、100%成功）
├── SPEC.md                  # 最終仕様書
├── IMPLEMENTATION.md        # 実装ドキュメント
├── CODE_REVIEW_REPORT.md    # コードレビューレポート
├── REVIEW_SUMMARY.md        # レビューサマリー
├── edge_case_tests.py       # エッジケーステスト（38テスト）
├── performance_test.py      # パフォーマンステスト
└── demo_project/            # デモ用サンプルプロジェクト
    ├── src/
    │   ├── auth.py
    │   ├── database.py
    │   └── api.py
    ├── tests/
    │   └── test_auth.py
    └── README.md
```

## パフォーマンス

### ベンチマーク結果

| 規模 | ファイル数 | 実測時間 | 目標時間 | 達成率 |
|-----|----------|---------|---------|-------|
| 小規模 | 100 | 43.98ms | 500ms | 912% |
| 中規模 | 500 | 207.14ms | 2000ms | 966% |
| 大規模 | 1000 | 470.89ms | 10000ms | 2124% |

**メモリ使用量**: 1000ファイルで1.97MB（目標100MB以下）

## テスト結果

### ユニットテスト
- **実行数**: 29
- **成功率**: 100%
- **カバレッジ**: コア機能100%

### エッジケーステスト
- **実行数**: 38
- **成功率**: 94.7%
- **カバー範囲**: ファイルシステム、パース、フィルタリング、出力

## コードレビュー評価

**総合評価**: B+ (85/100点)

- **パフォーマンス**: A+ (100/100)
- **コード品質**: B (80/100)
- **セキュリティ**: C+ (70/100)
- **ドキュメント**: B+ (85/100)

**発見された問題**:
- CRITICAL: 4件（修正推奨）
- HIGH: 7件（次リリース対応）
- MEDIUM: 6件
- LOW: 3件

詳細は `CODE_REVIEW_REPORT.md` を参照してください。

## コマンドラインオプション

```
usage: todo_tracker.py [OPTIONS] [PATH]

positional arguments:
  PATH                  スキャン対象ディレクトリ（デフォルト: .）

options:
  -h, --help            ヘルプメッセージを表示
  -v, --version         バージョン情報を表示

フィルタリング:
  -t, --tag TAG         タグでフィルタ（複数指定可）
  -p, --priority PRIORITY  優先度でフィルタ（HIGH/MEDIUM/LOW）
  -a, --assignee USER   担当者でフィルタ
  --file PATTERN        ファイルパターンでフィルタ

出力形式:
  -f, --format FORMAT   出力形式（table/json/markdown）
  -o, --output FILE     ファイルに出力
  --no-color            カラー出力を無効化
  --stats               統計情報を表示
  --verbose             詳細ログを出力
```

## デモの実行

デモプロジェクトを使用して機能を確認：

```bash
# デモプロジェクトのスキャン
python3 todo_tracker.py demo_project/

# HIGH優先度のみ
python3 todo_tracker.py demo_project/ -p HIGH

# 統計情報
python3 todo_tracker.py demo_project/ --stats

# JSON出力
python3 todo_tracker.py demo_project/ -f json -o demo_todos.json
```

## 開発チーム構成

このプロジェクトは、3つの専門分野を持つエージェントチームによって開発されました：

### 1. UX担当
**担当領域**:
- ユーザー要件定義
- CLIインターフェース設計
- 出力フォーマット実装
- カラー出力とTTY検出

**成果物**:
- `create_parser()` - CLI引数パーサー
- `format_as_table()` - テーブル形式フォーマッター
- `format_as_json()` - JSON形式フォーマッター
- `format_as_markdown()` - Markdown形式フォーマッター
- `format_stats()` - 統計情報整形

### 2. 技術アーキテクチャ担当
**担当領域**:
- 技術仕様策定
- コアスキャナー実装
- TODOパーサー実装
- フィルタリング機構

**成果物**:
- `TodoItem`, `ScanResult` - データモデル
- `scan_directory()` - ファイルスキャナー
- `extract_todo_from_line()` - TODOパーサー
- `filter_todos()` - フィルタリング機能
- `test_todo_tracker.py` - ユニットテスト

### 3. デビルズ・アドボケート
**担当領域**:
- 仕様の批判的レビュー
- コード品質評価
- エッジケーステスト
- バグ発見と修正提案

**成果物**:
- `CODE_REVIEW_REPORT.md` - 詳細レビューレポート
- `REVIEW_SUMMARY.md` - 経営層向けサマリー
- `edge_case_tests.py` - 38のエッジケーステスト
- `performance_test.py` - パフォーマンステスト

## 開発プロセス

### 1. 要件定義フェーズ
3つの視点から要件を策定：
- UX担当: ユーザーシナリオとCLI仕様
- 技術担当: 技術仕様とアーキテクチャ
- デビルズ: 批判的レビューと問題点指摘

### 2. 仕様確定フェーズ
レビュー結果を反映して最終仕様を確定（SPEC.md）

### 3. 実装フェーズ
- Phase 1: コアスキャナー実装（技術担当）
- Phase 2: CLIとフォーマッター実装（UX担当）
- Phase 3: コードレビューとテスト（デビルズ）
- Phase 4: デモプロジェクト作成

## 将来の拡張予定

- [ ] レビューで発見されたCRITICAL問題の修正
- [ ] Git統合（blame情報、コミットハッシュ紐付け）
- [ ] キャッシュ機構（大規模プロジェクト対応）
- [ ] 並列処理（マルチコア活用）
- [ ] Web UI（ブラウザベースのダッシュボード）
- [ ] IDE拡張（VSCode、PyCharmプラグイン）
- [ ] CI/CD統合（GitHub Actions、GitLab CI）

## ライセンス

MIT License

## 作成者

3つの専門分野を持つエージェントチームによる共同開発
- UX担当
- 技術アーキテクチャ担当
- デビルズ・アドボケート

---

**プロジェクト完成日**: 2026-02-08
**総開発時間**: 約4時間（仕様策定から実装、テストまで）
**最終評価**: B+ (85/100点) - プロダクション使用可能（修正後）
