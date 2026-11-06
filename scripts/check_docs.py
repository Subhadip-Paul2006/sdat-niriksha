from pathlib import Path
import re
import sys

docs = list(Path('docs').rglob('*.md'))
link_regex = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')
errors = 0
for f in docs:
    text = f.read_text(encoding='utf-8')
    for m in link_regex.finditer(text):
        target = m.group(2).split('#')[0]
        if not target or target.startswith(('http://', 'https://', 'mailto:')):
            continue
        dest = (f.parent / target).resolve()
        if not dest.exists():
            print(f'Broken link in {f}: {target} -> {dest}')
            errors += 1
if errors:
    print(f'Link check failed: {errors} broken links found.')
else:
    print('All documentation relative links successfully resolved.')
