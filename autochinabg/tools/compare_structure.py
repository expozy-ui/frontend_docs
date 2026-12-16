#!/usr/bin/env python3
"""
Сравнява структурата на bg и en копие на една страница (en_version.md, т. 3.9).

    python compare_structure.py static/pages/bg/login.html static/pages/en/login.html
    python compare_structure.py --all <корен на autochinabg>   # всички файлове в en/

Какво се сравнява:
  * последователността на HTML таговете и имената на атрибутите им;
  * стойностите на атрибутите — точно (след подмяна /bg/ → /en/), освен ако
    българската стойност съдържа кирилица или атрибутът е от „текстовите“
    (placeholder, title, alt, aria-label, data-confirm, content, value);
  * JavaScript в <script> и в Alpine атрибутите (x-data, x-text, @click, :class …) —
    токен по токен. Низовете (литерали) могат да се различават само ако
    българският низ съдържа кирилица; иначе трябва да са еднакви (кодове като
    'exterior', ключове, класове). Шаблонните низове `...${x}...` се сравняват по
    части: изразите вътре трябва да са същите.
  * редовете: всеки съвпаднал токен трябва да е на същия ред (правилото „ред за ред“).

Не се сравняват: текстовите възли (само наличието им), коментарите в HTML и JS.

Ако английският словоред иска друг ред на частите, пази броя на частите с празен
низ:  'Остават ' + n + ' дни'  →  '' + n + ' days left'.

Изход: 0 = структурата е еднаква; 1 = има разминавания (печатат се първите N).
"""
import sys, re, os, difflib, argparse
from html.parser import HTMLParser

CYR = re.compile('[Ѐ-ӿ]')
TEXT_ATTRS = {'placeholder', 'title', 'alt', 'aria-label', 'data-confirm', 'content', 'value'}
JS_ATTRS = {'x-data', 'x-init', 'x-show', 'x-if', 'x-for', 'x-text', 'x-html', 'x-model',
            'x-effect', 'x-modelable', 'x-id', 'x-teleport'}


def is_js_attr(name):
    return (name.startswith('@') or name.startswith(':') or name.startswith('x-on:')
            or name.startswith('x-bind:') or name.split('.')[0] in JS_ATTRS
            or name.startswith('x-model') or re.match(r'^on[a-z]+$', name) is not None)


def norm_url(s):
    """bg стойност → каква трябва да е в en копието (езиковият префикс в адресите)."""
    if s == '/bg':
        return '/en'
    if s == 'bg-BG':          # локал за думите в датите (месеци, дни) — т. 3.2
        return 'en-GB'
    if s == '/':              # href="/" (началото на bg) → href="/en/"
        return '/en/'
    # Външни сайтове: езикът им не е нашият префикс. Известните варианти се изреждат тук.
    if s.startswith('http') and 'autochina.bg' not in s:
        return s.replace('youronlinechoices.com/bg/', 'youronlinechoices.com/uk/')
    return (s.replace('/bg/', '/en/').replace("'/bg'", "'/en'").replace('"/bg"', '"/en"')
            .replace(r'\/bg\/', r'\/en\/').replace('/bg?', '/en?').replace('/bg#', '/en#'))


# ---------------------------------------------------------------- JS tokenizer
PUNCT_BEFORE_REGEX = set('(,=:[!&|?{};+-*%<>~^')
KEYWORDS_BEFORE_REGEX = {'return', 'typeof', 'case', 'do', 'else', 'in', 'of', 'new', 'delete', 'void', 'throw', 'yield', 'await'}


class Tok:
    __slots__ = ('key', 'val', 'line')

    def __init__(self, key, val, line):
        self.key, self.val, self.line = key, val, line


def js_tokens(src, line0, out):
    """Добавя токените на src в out. line0 = номерът на първия ред на src."""
    i, n, line = 0, len(src), line0
    prev = None  # последен значим токен (текст)

    def emit(key, val=None):
        nonlocal prev
        out.append(Tok(key, val, line))
        prev = key

    def read_template(i):
        """i сочи след отварящия `. Връща нов индекс; емитва TPL, части, изрази."""
        nonlocal line
        emit('`')
        part = []
        while i < n:
            c = src[i]
            if c == '\\':
                part.append(src[i:i + 2]); i += 2; continue
            if c == '`':
                emit('TPLPART', ''.join(part)); emit('`/')
                return i + 1
            if c == '$' and i + 1 < n and src[i + 1] == '{':
                emit('TPLPART', ''.join(part)); part = []
                emit('${')
                i = read_expr(i + 2, '}')
                emit('}$')
                continue
            if c == '\n':
                line += 1
            part.append(c); i += 1
        return i

    def read_expr(i, closer):
        """Чете JS до балансиран closer; връща индекса след него."""
        nonlocal line, prev
        depth = 0
        while i < n:
            c = src[i]
            if c == '\n':
                line += 1; i += 1; continue
            if c in ' \t\r\f\v':
                i += 1; continue
            if src.startswith('//', i):
                # коментар до края на реда
                j = src.find('\n', i)
                i = n if j < 0 else j
                continue
            if src.startswith('/*', i):
                j = src.find('*/', i + 2)
                j = n if j < 0 else j + 2
                line += src.count('\n', i, j)
                i = j
                continue
            if c in '\'"':
                j = i + 1
                while j < n and src[j] != c:
                    if src[j] == '\\':
                        j += 1
                    elif src[j] == '\n':
                        break
                    j += 1
                emit('STR', src[i + 1:j])
                i = j + 1
                continue
            if c == '`':
                i = read_template(i + 1)
                continue
            if c == '/' and (prev is None or prev in PUNCT_BEFORE_REGEX or prev in KEYWORDS_BEFORE_REGEX):
                j, in_cls = i + 1, False
                while j < n:
                    d = src[j]
                    if d == '\\':
                        j += 2; continue
                    if d == '\n':
                        break
                    if d == '[':
                        in_cls = True
                    elif d == ']':
                        in_cls = False
                    elif d == '/' and not in_cls:
                        break
                    j += 1
                j += 1
                while j < n and (src[j].isalnum()):
                    j += 1
                emit('RE:' + norm_url(src[i:j]).replace(r'^\/bg(', r'^\/en('))
                i = j
                continue
            m = re.compile(r'[A-Za-z_$\u0080-￿][\w$\u0080-￿]*|\d[\w.]*').match(src, i)
            if m:
                emit(m.group(0))
                i = m.end()
                continue
            if closer and c == closer and depth == 0:
                return i + 1
            if c in '([{':
                depth += 1
            elif c in ')]}':
                depth -= 1
            emit(c)
            i += 1
        return i

    read_expr(0, None)


# ---------------------------------------------------------------- HTML
class Collector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.toks = []
        self.in_raw = None

    def handle_starttag(self, tag, attrs):
        line = self.getpos()[0]
        self.toks.append(Tok('<' + tag, None, line))
        for name, val in attrs:
            self.toks.append(Tok('@' + name, None, line))
            if val is None:
                continue
            if is_js_attr(name):
                self.toks.append(Tok('{js', None, line))
                js_tokens(val, line, self.toks)
                self.toks.append(Tok('js}', None, line))
            else:
                self.toks.append(Tok('VAL', (name, val), line))
        self.toks.append(Tok('>', None, line))
        if tag in ('script', 'style'):
            self.in_raw = tag

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.in_raw = None

    def handle_endtag(self, tag):
        self.in_raw = None
        self.toks.append(Tok('</' + tag, None, self.getpos()[0]))

    def handle_data(self, data):
        line = self.getpos()[0]
        if self.in_raw == 'script':
            js_tokens(data, line, self.toks)
        elif self.in_raw == 'style':
            self.toks.append(Tok('CSS', data, line))
        elif data.strip():
            self.toks.append(Tok('TEXT', None, line))


def tokenize(path):
    with open(path, encoding='utf-8') as f:
        src = f.read()
    c = Collector()
    c.feed(src)
    c.close()
    return c.toks, src.count('\n') + 1


def value_problem(a, b):
    """a = bg токен, b = en токен със същия ключ. Връща описание или None."""
    if a.key == 'VAL':
        name, va = a.val
        vb = b.val[1]
        if b.val[0] != name:
            return 'атрибут %s ≠ %s' % (name, b.val[0])
        if name in TEXT_ATTRS or CYR.search(va):
            return None
        if norm_url(va) != vb:
            return 'стойност на %s: bg=%r en=%r' % (name, va[:80], vb[:80])
        return None
    if a.key in ('STR', 'TPLPART'):
        if CYR.search(a.val):
            return None
        if norm_url(a.val) != b.val and a.val != b.val:
            return 'низ без кирилица е различен: bg=%r en=%r' % (a.val[:80], b.val[:80])
        return None
    if a.key == 'CSS':
        if a.val.strip() != b.val.strip() and not CYR.search(a.val):
            return 'различен <style>'
    return None


def compare(bg_path, en_path, limit=15):
    A, la = tokenize(bg_path)
    B, lb = tokenize(en_path)
    problems = []
    if la != lb:
        problems.append((0, 0, 'броят редове е различен: bg=%d en=%d' % (la, lb)))
    ka = [t.key for t in A]
    kb = [t.key for t in B]
    sm = difflib.SequenceMatcher(None, ka, kb, autojunk=False)
    drift_reported = False
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal':
            for k in range(i2 - i1):
                a, b = A[i1 + k], B[j1 + k]
                p = value_problem(a, b)
                if p:
                    problems.append((a.line, b.line, p))
                if a.line != b.line and not drift_reported:
                    problems.append((a.line, b.line, 'редът се е изместил (bg ред %d = en ред %d)' % (a.line, b.line)))
                    drift_reported = True
        else:
            la_ = A[i1].line if i1 < len(A) else (A[-1].line if A else 0)
            lb_ = B[j1].line if j1 < len(B) else (B[-1].line if B else 0)
            sa = ' '.join(ka[i1:i2][:12])
            sb = ' '.join(kb[j1:j2][:12])
            problems.append((la_, lb_, '%s: bg[%s] en[%s]' % (op, sa, sb)))
        if len(problems) >= limit:
            break
    return problems


def report(bg_path, en_path, limit):
    probs = compare(bg_path, en_path, limit)
    name = os.path.basename(en_path)
    if not probs:
        print('OK   %s' % name)
        return 0
    print('DIFF %s' % name)
    for la, lb, msg in probs[:limit]:
        print('     bg:%-5s en:%-5s %s' % (la, lb, msg))
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('paths', nargs='*')
    ap.add_argument('--all', metavar='ROOT', help='корен на autochinabg: сравнява всеки файл в static/pages/en/')
    ap.add_argument('-n', type=int, default=15, help='колко разминавания да се печатат')
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    rc = 0
    if args.all:
        en_dir = os.path.join(args.all, 'static', 'pages', 'en')
        bg_dir = os.path.join(args.all, 'static', 'pages', 'bg')
        for f in sorted(os.listdir(en_dir)):
            if f.endswith('.html'):
                rc |= report(os.path.join(bg_dir, f), os.path.join(en_dir, f), args.n)
    elif len(args.paths) == 2:
        rc = report(args.paths[0], args.paths[1], args.n)
    else:
        ap.print_help()
        return 2
    return rc


if __name__ == '__main__':
    sys.exit(main())
