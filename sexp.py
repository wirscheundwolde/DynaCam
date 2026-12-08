"""Tiny s-expression helpers for KiCad files."""
import re

TOK = re.compile(r'\s*(\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+)')


def parse(text):
    stack, cur = [], []
    for m in TOK.finditer(text):
        t = m.group(1)
        if t == "(":
            stack.append(cur); cur = []
        elif t == ")":
            done = cur; cur = stack.pop(); cur.append(done)
        else:
            cur.append(t)
    return cur[0]


def dump(x, ind=0):
    if not isinstance(x, list):
        return x
    if all(not isinstance(e, list) for e in x):
        return "(" + " ".join(x) + ")"
    out = "(" + " ".join(e for e in x[:1])
    for e in x[1:]:
        out += "\n" + "\t" * (ind + 1) + dump(e, ind + 1) if isinstance(e, list) else " " + e
    return out + ")"


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def unq(s):
    return s[1:-1].replace('\\"', '"') if s.startswith('"') else s


def find_symbol(lib_path, name):
    tree = parse(open(lib_path).read())
    for e in tree[1:]:
        if isinstance(e, list) and e[0] == "symbol" and unq(e[1]) == name:
            return e
    raise KeyError(name)


def pins(sym):
    """Return list of (number, name, x, y, angle, length, type) for all pins in a symbol (all sub-units)."""
    res = []

    def walk(n):
        for e in n:
            if isinstance(e, list):
                if e[0] == "pin":
                    at = next(a for a in e if isinstance(a, list) and a[0] == "at")
                    num = next(a for a in e if isinstance(a, list) and a[0] == "number")
                    nm = next(a for a in e if isinstance(a, list) and a[0] == "name")
                    ln = next((a for a in e if isinstance(a, list) and a[0] == "length"), ["length", "2.54"])
                    res.append((unq(num[1]), unq(nm[1]), float(at[1]), float(at[2]),
                                float(at[3]) if len(at) > 3 else 0.0, float(ln[1]), e[1]))
                else:
                    walk(e)
    walk(sym)
    return res
