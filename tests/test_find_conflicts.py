import os


def test_find_conflict_markers():
    conflicts = []
    marker = '<' * 7
    for root, dirs, files in os.walk('.'):
        if any(skip in root for skip in ['.git', '.venv', '__pycache__', '.mypy_cache', '.pytest_cache']):
            continue
        for file in files:
            if file == 'test_find_conflicts.py':
                continue
            path = os.path.join(root, file)
            try:
                with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    if marker in content or ('=' * 7 in content and '>>>>>>>' in content):
                        conflicts.append(path)
            except Exception:
                pass
    assert conflicts == [], f'Found conflict markers in: {conflicts}'
