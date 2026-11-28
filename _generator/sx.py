# minimal s-expression parser / writer for KiCad files
import re


class Sym(str):
    pass


_tok = re.compile(r'\s*(?:(\()|(\))|("(?:[^"\\]|\\.)*")|([^\s()"]+))', re.S)
_unesc = {'n': '\n', '\\': '\\', '"': '"'}


def parse(t):
    stack = [[]]
    pos = 0
    n = len(t)
    while pos < n:
        m = _tok.match(t, pos)
        if not m:
            if t[pos:].strip() == '':
                break
            raise ValueError('parse error at %d' % pos)
        pos = m.end()
        if m.group(1):
            stack.append([])
        elif m.group(2):
            x = stack.pop()
            stack[-1].append(x)
        elif m.group(3) is not None:
            s = m.group(3)[1:-1]
            s = re.sub(r'\\(.)', lambda mm: _unesc.get(mm.group(1), mm.group(1)), s)
            stack[-1].append(s)
        else:
            stack[-1].append(Sym(m.group(4)))
    return stack[0][0]


def q(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def atom(x):
    if isinstance(x, Sym):
        return str(x)
    if isinstance(x, bool):
        return 'yes' if x else 'no'
    if isinstance(x, float):
        s = ('%.4f' % x).rstrip('0').rstrip('.')
        return '0' if s in ('-0', '') else s
    if isinstance(x, int):
        return str(x)
    return q(x)


def dump(e, ind=0):
    if not isinstance(e, list):
        return atom(e)
    if not e:
        return '()'
    if not any(isinstance(x, list) for x in e):
        return '(' + ' '.join(atom(x) for x in e) + ')'
    out = '(' + atom(e[0])
    for x in e[1:]:
        if isinstance(x, list):
            out += '\n' + '\t' * (ind + 1) + dump(x, ind + 1)
        else:
            out += ' ' + atom(x)
    return out + '\n' + '\t' * ind + ')'


def find(e, key):
    return [x for x in e if isinstance(x, list) and x and x[0] == key]


def find1(e, key):
    r = find(e, key)
    return r[0] if r else None
