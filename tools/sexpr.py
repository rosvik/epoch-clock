"""A minimal S-expression reader and writer for KiCad files.

A node is a list whose first item is its keyword. Atoms are kept as Sym (bare words
and numbers) or str (quoted strings), so writing a parsed file back keeps its quoting.
"""
import re


class Sym(str):
    """A bare atom: a keyword, a number or a word such as yes/no."""


_TOKEN = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))')


def parse(text):
    stack, cur = [], []
    pos, n = 0, len(text)
    while pos < n:
        m = _TOKEN.match(text, pos)
        if not m:
            if text[pos:].strip():
                raise ValueError(f'bad S-expression at {pos}')
            break
        pos = m.end()
        if m.group(1):
            stack.append(cur)
            cur = []
        elif m.group(2):
            done, cur = cur, stack.pop()
            cur.append(done)
        elif m.group(3) is not None:
            cur.append(re.sub(r'\\(.)', r'\1', m.group(3)))
        else:
            cur.append(Sym(m.group(4)))
    return cur[0]


def num(v):
    """Format a number the way KiCad does: no trailing zeros."""
    s = f'{v:.4f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def dump(node, indent=0):
    """Write a node. Plain strings are quoted; Sym, int and float are bare."""
    if not isinstance(node, list):
        if isinstance(node, Sym):
            return str(node)
        if isinstance(node, (int, float)):
            return num(node)
        return '"' + node.replace('\\', '\\\\').replace('"', '\\"') + '"'
    if all(not isinstance(x, list) for x in node):
        return '(' + ' '.join(dump(x) for x in node) + ')'
    pad = '\t' * (indent + 1)
    head = [dump(x) for x in node if not isinstance(x, list)]
    out = '(' + ' '.join(head)
    for x in node:
        if isinstance(x, list):
            out += '\n' + pad + dump(x, indent + 1)
    return out + '\n' + '\t' * indent + ')'


def find(node, key):
    """First child node with this keyword, or None."""
    for x in node:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None


def find_all(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]
