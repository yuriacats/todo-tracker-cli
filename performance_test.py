"""
パフォーマンステストスイート

大量ファイルとメモリ使用量を検証
"""

import tempfile
import time
import os
import sys
from pathlib import Path
from todo_tracker import scan_todos

# psutilの代替（resource モジュールを使用）
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False
    try:
        import resource
        HAS_RESOURCE = True
    except ImportError:
        HAS_RESOURCE = False


def create_test_files(root: Path, num_files: int, lines_per_file: int):
    """テスト用ファイルを生成"""
    print(f"Creating {num_files} test files with {lines_per_file} lines each...")

    for i in range(num_files):
        subdir = root / f"dir{i // 100}"
        subdir.mkdir(exist_ok=True)

        file_path = subdir / f"test_{i}.py"
        with open(file_path, 'w', encoding='utf-8') as f:
            # 通常のコメント
            for j in range(lines_per_file - 3):
                f.write(f"# Normal comment {j}\n")

            # TODOコメントを挿入
            f.write(f"# TODO: Task {i}\n")
            f.write(f"# FIXME(HIGH): Bug {i}\n")
            f.write(f"# HACK @user{i % 10}: Workaround {i}\n")


def measure_memory():
    """現在のメモリ使用量を取得（MB）"""
    if HAS_PSUTIL:
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / 1024 / 1024
    elif HAS_RESOURCE:
        usage = resource.getrusage(resource.RUSAGE_SELF)
        # macOS: ru_maxrss is in bytes
        # Linux: ru_maxrss is in kilobytes
        if sys.platform == 'darwin':
            return usage.ru_maxrss / 1024 / 1024
        else:
            return usage.ru_maxrss / 1024
    else:
        return 0.0  # メモリ測定不可


def run_performance_test():
    """パフォーマンステストの実行"""
    print("=" * 70)
    print("PERFORMANCE TEST SUITE")
    print("=" * 70)

    results = []

    # テストケース: 小規模プロジェクト
    print("\n[Test 1] Small Project (100 files)")
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        create_test_files(root, 100, 100)

        mem_before = measure_memory()
        start_time = time.time()

        result = scan_todos(root)

        elapsed = (time.time() - start_time) * 1000
        mem_after = measure_memory()
        mem_used = mem_after - mem_before

        print(f"  Files scanned: {result.scanned_files}")
        print(f"  TODOs found: {len(result.todos)}")
        print(f"  Time: {elapsed:.2f}ms")
        print(f"  Memory used: {mem_used:.2f}MB")
        print(f"  Target: <500ms")
        print(f"  Status: {'PASS' if elapsed < 500 else 'FAIL'}")

        results.append({
            'name': 'Small Project',
            'files': 100,
            'elapsed_ms': elapsed,
            'memory_mb': mem_used,
            'target_ms': 500,
            'passed': elapsed < 500
        })

    # テストケース: 中規模プロジェクト
    print("\n[Test 2] Medium Project (500 files)")
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        create_test_files(root, 500, 100)

        mem_before = measure_memory()
        start_time = time.time()

        result = scan_todos(root)

        elapsed = (time.time() - start_time) * 1000
        mem_after = measure_memory()
        mem_used = mem_after - mem_before

        print(f"  Files scanned: {result.scanned_files}")
        print(f"  TODOs found: {len(result.todos)}")
        print(f"  Time: {elapsed:.2f}ms")
        print(f"  Memory used: {mem_used:.2f}MB")
        print(f"  Target: <2000ms")
        print(f"  Status: {'PASS' if elapsed < 2000 else 'FAIL'}")

        results.append({
            'name': 'Medium Project',
            'files': 500,
            'elapsed_ms': elapsed,
            'memory_mb': mem_used,
            'target_ms': 2000,
            'passed': elapsed < 2000
        })

    # テストケース: 大規模プロジェクト
    print("\n[Test 3] Large Project (1000 files)")
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        create_test_files(root, 1000, 100)

        mem_before = measure_memory()
        start_time = time.time()

        result = scan_todos(root)

        elapsed = (time.time() - start_time) * 1000
        mem_after = measure_memory()
        mem_used = mem_after - mem_before

        print(f"  Files scanned: {result.scanned_files}")
        print(f"  TODOs found: {len(result.todos)}")
        print(f"  Time: {elapsed:.2f}ms")
        print(f"  Memory used: {mem_used:.2f}MB")
        print(f"  Target: <10000ms")
        print(f"  Status: {'PASS' if elapsed < 10000 else 'FAIL'}")

        results.append({
            'name': 'Large Project',
            'files': 1000,
            'elapsed_ms': elapsed,
            'memory_mb': mem_used,
            'target_ms': 10000,
            'passed': elapsed < 10000
        })

    # メモリ制約のテスト
    print("\n[Test 4] Memory Constraint Test")
    max_memory_mb = 100
    all_passed = all(r['memory_mb'] < max_memory_mb for r in results)
    print(f"  Target: <{max_memory_mb}MB for all tests")
    print(f"  Status: {'PASS' if all_passed else 'FAIL'}")

    # サマリー
    print("\n" + "=" * 70)
    print("PERFORMANCE TEST SUMMARY")
    print("=" * 70)

    for r in results:
        status = "PASS" if r['passed'] else "FAIL"
        print(f"{r['name']:20} | {r['files']:4} files | "
              f"{r['elapsed_ms']:7.2f}ms / {r['target_ms']:5}ms | "
              f"{r['memory_mb']:6.2f}MB | {status}")

    all_tests_passed = all(r['passed'] for r in results) and all_passed
    print("=" * 70)
    print(f"Overall Status: {'ALL PASSED' if all_tests_passed else 'SOME FAILED'}")
    print("=" * 70)

    return all_tests_passed


if __name__ == '__main__':
    if not HAS_PSUTIL and not HAS_RESOURCE:
        print("Warning: Neither psutil nor resource module available")
        print("Memory measurements will be disabled")

    success = run_performance_test()
    sys.exit(0 if success else 1)
