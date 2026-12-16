#!/usr/bin/env python3
"""
Печата редовете с кирилица в HTML фрагмент, без коментарите (<!-- -->, // , /* */).
Помага при превода: показва какво още е на български в en/ копието.

    python cyr_lines.py static/pages/en/login.html          # всички редове
    python cyr_lines.py static/pages/en/login.html -c       # само броя
"""
import sys, re

CYR = re.compile('[Ѐ-ӿ]')


def strip_comments(src):
    # HTML коментари → празни редове (пазим номерата на редовете)
    src = re.sub(r'<!--.*?-->', lambda m: re.sub(r'[^\n]', ' ', m.group(0)), src, flags=re.S)
    # /* ... */ — но не „image/*“ (accept="image/*" иначе отваря „коментар“ до следващото */)
    src = re.sub(r'(?<![\w"\'])/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group(0)), src, flags=re.S)
    out = []
    for line in src.split('\n'):
        # // коментар: само ако // не е в низ и не е част от URL (://)
        res, q, i = [], None, 0
        while i < len(line):
            c = line[i]
            if q:
                if c == '\\':
                    res.append(line[i:i + 2]); i += 2; continue
                if c == q:
                    q = None
            elif c in '\'"`':
                q = c
            elif line.startswith('//', i) and (i == 0 or line[i - 1] != ':'):
                break
            res.append(c); i += 1
        out.append(''.join(res))
    return out


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    path = sys.argv[1]
    lines = strip_comments(open(path, encoding='utf-8').read())
    hits = [(i + 1, l) for i, l in enumerate(lines) if CYR.search(l)]
    if '-c' in sys.argv:
        print(len(hits))
        return
    for n, l in hits:
        print('%5d: %s' % (n, l.strip()[:400]))


if __name__ == '__main__':
    main()
