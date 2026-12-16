#!/usr/bin/env python3
"""
Две помощни действия за превода на static/pages/bg → static/pages/en (en_version.md, т. 3.1).

1) Копие с механичните замени на езиковия префикс (извън коментарите):
       python make_en.py copy <корен на autochinabg> login header footer
   /bg/ → /en/, '/bg' → '/en', "/bg" → "/en", \\/bg\\/ → \\/en\\/, /bg? → /en?
   Отказва, ако en файлът вече съществува (освен с --force).

2) Прилагане на преводи от файл с двойки:
       python make_en.py apply static/pages/en/login.html pairs.txt
   Форматът на pairs.txt — блокове, разделени с ред от '===':
       <<<
       стар текст (точно както е във файла, може на няколко реда)
       >>>
       нов текст
       ===
   Всеки стар текст трябва да се среща поне веднъж; заменят се всички срещания.
   Печата колко пъти е заменен всеки блок и кои не са намерени (тогава файлът не се пипа).
"""
import sys, os, re

COMMENT_RE = re.compile(r'<!--.*?-->|/\*.*?\*/|(?<![:\'"\\])//[^\n]*', re.S)


def mech(src):
    """Замени на префикса извън коментарите."""
    out, last = [], 0

    def fix(code):
        # /bg/ след име на чужд домейн (https://site.com/bg/) не е нашият префикс
        code = re.sub(r'(?<![\w.-])/bg/|(?<=autochina\.bg)/bg/', '/en/', code)
        code = code.replace('youronlinechoices.com/bg/', 'youronlinechoices.com/uk/')
        code = code.replace("'/bg'", "'/en'").replace('"/bg"', '"/en"').replace('`/bg`', '`/en`')
        code = code.replace('\\/bg\\/', '\\/en\\/')
        code = code.replace('/bg?', '/en?').replace('/bg#', '/en#')
        code = code.replace(r'/^\/bg(', r'/^\/en(')
        code = code.replace('href="/"', 'href="/en/"')
        return code

    for m in COMMENT_RE.finditer(src):
        # // в низ/URL (https://) не е коментар — грубо: ако преди // на същия ред има
        # нечетен брой кавички, пропускаме.
        if m.group(0).startswith('//'):
            line_start = src.rfind('\n', 0, m.start()) + 1
            before = src[line_start:m.start()]
            if before.count("'") % 2 or before.count('"') % 2 or before.count('`') % 2:
                continue
        out.append(fix(src[last:m.start()]))
        out.append(m.group(0))
        last = m.end()
    out.append(fix(src[last:]))
    return ''.join(out)


def copy(root, names, force=False):
    for n in names:
        n = n[:-5] if n.endswith('.html') else n
        a = os.path.join(root, 'static', 'pages', 'bg', n + '.html')
        b = os.path.join(root, 'static', 'pages', 'en', n + '.html')
        if os.path.exists(b) and not force:
            print('SKIP %s (вече съществува)' % b)
            continue
        os.makedirs(os.path.dirname(b), exist_ok=True)
        with open(a, encoding='utf-8', newline='') as f:
            src = f.read()
        dst = mech(src)
        with open(b, 'w', encoding='utf-8', newline='') as f:
            f.write(dst)
        print('COPY %s  (/bg замени: %d)' % (n, src.count('/bg') - dst.count('/bg')))


def parse_pairs(text):
    text = text.replace('\r\n', '\n')
    pairs = []
    for block in re.split(r'^===\s*$', text, flags=re.M):
        if '<<<' not in block:
            continue
        m = re.search(r'^<<<(line)?\n(.*?)\n>>>\n(.*)$', block.strip('\n') + '\n', re.S | re.M)
        if not m:
            raise SystemExit('Лош блок:\n' + block[:200])
        old, new = m.group(2), m.group(3)
        if new.endswith('\n'):
            new = new[:-1]
        if m.group(1):
            # „<<<line“: цял ред със същото съдържание (без отстъпа) → нов текст, отстъпът се пази
            pairs.append(('\0line', old.strip(), new.strip()))
        else:
            pairs.append((old, new))
    return pairs


def apply(path, pairs_path):
    with open(path, encoding='utf-8', newline='') as f:
        src = f.read()
    crlf = '\r\n' in src
    with open(pairs_path, encoding='utf-8') as f:
        pairs = parse_pairs(f.read())
    missing = []
    for pair in pairs:
        if pair[0] == '\0line':
            rx = re.compile(r'^([ \t]*)' + re.escape(pair[1]) + r'[ \t]*(\r?)$', re.M)
            src, c = rx.subn(lambda m: m.group(1) + pair[2] + m.group(2), src)
            if c == 0:
                missing.append('(ред) ' + pair[1])
            continue
        old, new = pair
        o = old.replace('\n', '\r\n') if crlf else old
        nn = new.replace('\n', '\r\n') if crlf else new
        c = src.count(o)
        if c == 0 and '\n' in old:
            # Многоредов блок с различен отстъп: редовете се търсят с произволен
            # отстъп, а в новия текст се слагат отстъпите от файла.
            parts = re.split(r'\n[ \t]*', old)
            rx = re.compile(r'(\r?\n[ \t]*)'.join(re.escape(p) for p in parts))
            new_parts = re.split(r'\n[ \t]*', new)

            def rep(m):
                if len(new_parts) != len(parts):
                    return nn
                seps = [m.group(i + 1) for i in range(len(parts) - 1)]
                return ''.join(p + (seps[i] if i < len(seps) else '') for i, p in enumerate(new_parts))
            src, c = rx.subn(rep, src)
        if c == 0:
            missing.append(old)
            continue
        if c == src.count(o):
            src = src.replace(o, nn)
    if missing:
        print('НЕ СА НАМЕРЕНИ %d блока — файлът НЕ е променен:' % len(missing))
        for m in missing:
            print('  ---\n  ' + m[:300].replace('\n', '\n  '))
        return 1
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(src)
    print('OK: приложени %d блока' % len(pairs))
    return 0


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    if len(sys.argv) >= 4 and sys.argv[1] == 'copy':
        force = '--force' in sys.argv
        copy(sys.argv[2], [a for a in sys.argv[3:] if a != '--force'], force)
    elif len(sys.argv) == 4 and sys.argv[1] == 'apply':
        sys.exit(apply(sys.argv[2], sys.argv[3]))
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == '__main__':
    main()
