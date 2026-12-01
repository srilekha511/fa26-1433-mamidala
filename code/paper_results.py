"""Write the numbers and tables the paper reads from output/.

The paper inserts output/<name>.txt with \\stat{name} and output/<name>.tex with \\tbl{name}{title}. Each
analysis script calls these helpers for the results it computes, so every run overwrites what the paper shows.
Text is LaTeX: a stat file holds only the formatted value, and a table file holds a bare tabular with no caption.
"""

from reddit_subreddits import ROOT

OUTPUT = ROOT / "output"


def stat(name, text):
    """output/<name>.txt, containing only the formatted value."""
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / f"{name}.txt").write_text(str(text), encoding="utf-8")


def stats(values):
    for name, text in values.items():
        stat(name, text)


def wrap(width):
    """A column spec for a left-aligned column that wraps at width (e.g. '5cm')."""
    return rf">{{\raggedright\arraybackslash}}p{{{width}}}"


def tabular(name, colspec, header, rows, midrules=(), size=None):
    """output/<name>.tex: a booktabs tabular. header and each row are lists of LaTeX cells; a \\midrule goes before
    every row index in midrules. size (e.g. "small") sets the font size for a wide table."""
    OUTPUT.mkdir(exist_ok=True)
    lines = [rf"\{size}"] if size else []
    lines += [rf"\begin{{tabular}}{{{colspec}}}", r"\toprule", " & ".join(header) + r" \\", r"\midrule"]
    for i, row in enumerate(rows):
        if i in midrules:
            lines.append(r"\midrule")
        lines.append(" & ".join(str(c) for c in row) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (OUTPUT / f"{name}.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


# Formats. The minus sign is typeset as math so it is a real minus, not a hyphen.

def num(x, d=1, sign=False):
    """A number with d decimals and thousands separators; sign=True adds + to positive values."""
    s = f"{x:+,.{d}f}" if sign else f"{x:,.{d}f}"
    if s.startswith("-"):
        s = "$-$" + s[1:]
    return s


def count(n):
    return f"{int(round(n)):,}"


def pct(x, d=1, sign=False):
    """x is already in percent: 12.45 -> '+12.5\\%'."""
    return num(x, d, sign) + r"\%"


def ci(lo, hi, d=1):
    return f"[{num(lo, d)}, {num(hi, d)}]"


def p_value(p):
    """For tables: '$<$0.001', three decimals below 0.01, two otherwise."""
    if p < 0.001:
        return "$<$0.001"
    return f"{p:.3f}" if p < 0.01 else f"{p:.2f}"


def p_text(p):
    """For sentences, with its relation sign so the sentence reads 'p \\stat{...}': '= 0.009' or '$<$ 0.001'."""
    return "$<$ 0.001" if p < 0.001 else f"= {p_value(p)}"
