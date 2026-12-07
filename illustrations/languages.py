#!/usr/bin/env python3
"""Figures for the language-theory articles (efficiency/).

- regular_expressions.md: the automaton for ab*c, with traces computed by run_dfa.
- how_parsers_work.md: one pipeline carrying a real input, x = 2 + 3 * 4,
  through tokens and an AST to its value (computed here); and the article's
  lexer FSM (Start, InNumber, InIdent, emitting NUMBER, IDENTIFIER, PLUS,
  STAR, EQUALS).
- compilers_vs_interpreters.md: one route map of the three execution models
  the article describes (ahead-of-time compiler, tree-walking interpreter,
  bytecode + VM), drawn three times with the section's route lit. The
  structure it shows is where each model crosses from build time to run time.
- lists_recursive_structure.md: box-and-pointer cons cells for (1 2 3), and a
  list of lists walked by two levels of recursion.

Usage:
    python3 illustrations/languages.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cs_kit import (BLUE, FSM, PURPLE, TEAL, YELLOW, arrow, card, code, curve,  # noqa: E402
                    node, run_dfa, trace_strip)
from style3d import (AMBER, AMBER_LIGHT, GREEN, MUTED, RED, TEXT, common_defs, panel,  # noqa: E402
                     render_all, shade, svg, text)

IMG = HERE.parent / "docs" / "images"


def frame(w, h, title):
    return [common_defs(), panel(15, 15, w - 30, h - 30), text(w / 2, 48, title, 16, AMBER_LIGHT, weight="bold")]


# regular_expressions.md -----------------------------------------------------------------------------------------
ABC = {("S0", "a"): "S1", ("S1", "b"): "S1", ("S1", "c"): "S2"}


def regex_automaton():
    w, h = 900, 470
    parts = frame(w, h, "ab*c as a machine: the star became a loop")
    m = FSM({"S0": (230, 190), "S1": (450, 190), "S2": (670, 190)}, r=38, accepting=("S2",),
            colors={"S0": BLUE, "S1": YELLOW, "S2": GREEN}, size=15)
    parts += m.edge("S0", "S1", "a")
    parts += m.loop("S1", "b*  (zero or more)", angle=-90)
    parts += m.edge("S1", "S2", "c")
    parts += m.states()
    parts += m.start("S0", dx=-110)
    for k, s in enumerate(("ac", "abbbc", "abd")):
        y = 320 + k * 46
        path = run_dfa(ABC, "S0", s)
        tparts, _ = trace_strip(230, y, list(s), path, {"S2"}, cell=52)
        parts += tparts
        ok = path[-1] == "S2"
        parts.append(code(80, y + 4, f'"{s}"', TEXT, 13, "start", weight="bold"))
        verdict = "match" if ok else "no match: no arrow for d"
        parts.append(text(820, y + 4, verdict, 12, GREEN if ok else RED, "end", weight="bold"))
    return svg(w, h, "\n".join(parts),
               "The regex ab*c as an automaton: S0 moves to S1 on a, S1 loops on b zero or more times, and S1 moves "
               "to the accepting state S2 on c. Traces: ac visits S0, S1, S2 and matches; abbbc loops three times in S1 "
               "and matches; abd gets stuck in S1 because there is no arrow for d, so it does not match.")


# how_parsers_work.md -------------------------------------------------------------------------------------------
TOKENS = [("IDENTIFIER", "x"), ("EQUALS", "="), ("NUMBER", "2"), ("PLUS", "+"), ("NUMBER", "3"), ("STAR", "*"),
          ("NUMBER", "4")]


def parser_pipeline():
    w, h = 900, 500
    parts = frame(w, h, "One line of code through all three stages")
    value = 2 + 3 * 4
    cols = ((105, "Source code", MUTED), (330, "Tokens", BLUE), (550, "Parse tree / AST", PURPLE),
            (835, "Result", GREEN))
    for x, t, col in cols:
        parts.append(text(x, 100, t, 14, col, weight="bold"))
    # source
    parts.append(card(30, 205, 150, 50, "#718096"))
    parts.append(code(105, 236, "x = 2 + 3 * 4", TEXT, 13, weight="bold"))
    parts.append(text(105, 280, "just characters", 11, MUTED, italic=True))
    parts.append(arrow(184, 230, 248, 230))
    parts.append(text(216, 212, "1 · Lexer", 11, AMBER, weight="bold"))
    # tokens
    for i, (kind, lex) in enumerate(TOKENS):
        y = 150 + i * 42
        parts.append(f'<rect x="255" y="{y}" width="150" height="32" rx="8" fill="{shade(BLUE, -0.55)}" '
                     f'stroke="{BLUE}"/>')
        parts.append(code(265, y + 21, kind, TEXT, 11, "start"))
        parts.append(code(395, y + 21, lex, AMBER_LIGHT, 13, "end", weight="bold"))
    parts.append(text(330, 462, "flat: no structure yet", 11, MUTED, italic=True))
    parts.append(arrow(410, 300, 462, 300))
    parts.append(text(436, 282, "2 · Parser", 11, AMBER, weight="bold"))
    # AST
    nodes = {"=": (550, 170), "x": (485, 250), "+": (615, 250), "2": (560, 330), "*": (670, 330), "3": (625, 410),
             "4": (715, 410)}
    for a, b in (("=", "x"), ("=", "+"), ("+", "2"), ("+", "*"), ("*", "3"), ("*", "4")):
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{PURPLE}" stroke-width="2.5"/>')
    for lab, (x, y) in nodes.items():
        col = PURPLE if lab in "=+*" else TEAL
        parts += node(x, y, 20, col, lab, 14)
    parts.append(text(600, 462, "* sits deeper than +, so it runs first", 11, MUTED, italic=True))
    parts.append(arrow(722, 300, 782, 300))
    parts.append(text(752, 282, "3 · Run", 11, AMBER, weight="bold"))
    parts.append(card(790, 275, 90, 50, GREEN, 0.12))
    parts.append(code(835, 306, f"x = {value}", GREEN, 15, weight="bold"))
    parts.append(text(835, 350, "3 * 4 first,", 11, MUTED, italic=True))
    parts.append(text(835, 366, "then 2 +", 11, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "One line of code, x = 2 + 3 * 4, through all three stages. The lexer turns the characters into a flat "
               "list of tokens: IDENTIFIER x, EQUALS, NUMBER 2, PLUS, NUMBER 3, STAR, NUMBER 4. The parser turns the "
               "tokens into a tree: = at the root with x and +; + with 2 and *; * with 3 and 4. Because * sits deeper "
               "than +, it is evaluated first, and the interpreter produces x = 14.")


def lexer_fsm():
    w, h = 900, 500
    parts = frame(w, h, "The lexer is a state machine that emits a token each time a word ends")
    m = FSM({"Start": (270, 270), "InNumber": (650, 135), "InIdent": (650, 405)}, r=46,
            colors={"Start": "#718096", "InNumber": BLUE, "InIdent": TEAL}, size=12)
    parts += m.edge("Start", "InNumber", "digit", bend=25)
    parts += m.edge("InNumber", "Start", "whitespace: emit NUMBER", bend=70, lab_color=GREEN)
    parts += m.edge("Start", "InIdent", "letter", bend=-25)
    parts += m.edge("InIdent", "Start", "whitespace: emit IDENTIFIER", bend=-70, lab_color=GREEN)
    parts += m.loop("InNumber", "digit", angle=0)
    parts += m.loop("InIdent", "letter / digit", angle=0)
    parts += m.loop("Start", "+ * =  emit PLUS / STAR / EQUALS", angle=-90, lab_color=GREEN)
    parts += m.loop("Start", "whitespace: skip", angle=90)
    parts += m.states()
    parts += m.start("Start", dx=-140)
    return svg(w, h, "\n".join(parts),
               "The lexer as a state machine. From Start, a digit moves to InNumber, which loops on digits and returns "
               "to Start on whitespace, emitting NUMBER. A letter moves to InIdent, which loops on letters and digits "
               "and returns to Start on whitespace, emitting IDENTIFIER. In Start, the operators +, * and = emit PLUS, "
               "STAR and EQUALS, and whitespace is skipped.")


# compilers_vs_interpreters.md -----------------------------------------------------------------------------------
LANES = (
    ("compiler", "Ahead-of-time compiler", "Go, Rust, C",
     (("Source", 85), ("Lexer", 175), ("Parser · AST", 270), ("Semantic", 365), ("Codegen", 455),
      ("Machine code", 620), ("CPU runs it", 790)), "the compiler is gone before the program runs"),
    ("interpreter", "Tree-walking interpreter", "the simplest model",
     (("Source", 85), ("Parse to AST", 620), ("Walk AST, executing", 790)), "parsing happens every time it runs"),
    ("bytecode", "Bytecode + virtual machine", "Python, Java",
     (("Source", 85), ("Bytecode compiler", 270), ("Bytecode", 455), ("Virtual machine", 620), ("Execution", 790)),
     "javac runs at build time; CPython compiles on import and caches .pyc"),
)


def route_map(lit):
    w, h = 900, 470
    parts = frame(w, h, "Where each model crosses from build time to run time")
    bx = 540
    parts.append(f'<rect x="{bx}" y="70" width="{885 - 15 - bx}" height="375" fill="{GREEN}" fill-opacity="0.05"/>')
    parts.append(f'<line x1="{bx}" y1="70" x2="{bx}" y2="445" stroke="{GREEN}" stroke-dasharray="8 6"/>')
    parts.append(text(bx - 12, 88, "before it runs", 12, MUTED, "end", italic=True))
    parts.append(text(bx + 12, 88, "while it runs", 12, GREEN, "start", italic=True))
    for k, (key, title, eg, steps, note) in enumerate(LANES):
        y = 150 + k * 110
        on = key == lit
        col = AMBER if on else "#4a5568"
        tcol = TEXT if on else MUTED
        parts.append(text(40, y - 34, title, 14, AMBER_LIGHT if on else MUTED, "start", weight="bold"))
        parts.append(text(40 + len(title) * 8.4 + 12, y - 34, eg, 11, MUTED, "start", italic=True))
        for i, (lab, x) in enumerate(steps):
            wd = max(78, len(lab) * 7.2 + 18)
            if i:
                px = steps[i - 1][1] + max(78, len(steps[i - 1][0]) * 7.2 + 18) / 2
                parts.append(arrow(px + 2, y, x - wd / 2 - 4, y, col, wdt=2.5 if on else 1.5))
            art = lab in ("Machine code", "Bytecode")
            fill = shade(YELLOW if art else (BLUE if x < bx else GREEN), -0.5) if on else "#1a202c"
            parts.append(f'<rect x="{x - wd / 2:.1f}" y="{y - 17}" width="{wd:.1f}" height="34" rx="{4 if art else 17}" '
                         f'fill="{fill}" stroke="{col if not on else (YELLOW if art else (BLUE if x < bx else GREEN))}" '
                         f'stroke-width="2"/>')
            parts.append(text(x, y + 5, lab, 11, tcol, weight="bold"))
        parts.append(text(40, y + 36, note, 11, AMBER_LIGHT if on else "#718096", "start", italic=True))
    parts.append(text(w / 2, 448 - 6, "Square boxes are artifacts you can ship; round ones are work being done.", 11,
                      MUTED, italic=True))
    names = {"compiler": "ahead-of-time compiler", "interpreter": "tree-walking interpreter",
             "bytecode": "bytecode and virtual machine"}
    return svg(w, h, "\n".join(parts),
               f"Three execution models on one map, split into before the program runs and while it runs, with the "
               f"{names[lit]} route highlighted. Ahead-of-time compiler (Go, Rust, C): source, lexer, parser, semantic "
               f"analysis and code generation all happen before it runs, producing machine code that the CPU runs; the "
               f"compiler is gone by then. Tree-walking interpreter: the source is parsed to an AST and walked, "
               f"executing, every time it runs. Bytecode and virtual machine (Python, Java): a bytecode compiler "
               f"produces bytecode, which a virtual machine executes; javac runs at build time, while CPython compiles "
               f"on import and caches .pyc files.")


# lists_recursive_structure.md -----------------------------------------------------------------------------------
def cell(x, y, val, last=False, color=BLUE, w=110, h=44, nil="null"):
    out = [f'<ellipse cx="{x + w / 2}" cy="{y + h + 8}" rx="{w / 2}" ry="6" fill="#000" fill-opacity="0.3"/>',
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{shade(color, -0.5)}" stroke="{color}" '
           f'stroke-width="2"/>',
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="url(#gloss)" fill-opacity="0.6"/>',
           f'<line x1="{x + w / 2}" y1="{y}" x2="{x + w / 2}" y2="{y + h}" stroke="{color}" stroke-width="2"/>']
    if val is not None:
        out.append(code(x + w / 4, y + h / 2 + 5, str(val), TEXT, 15, weight="bold"))
    if last:
        out.append(f'<line x1="{x + w / 2 + 6}" y1="{y + h - 6}" x2="{x + w - 6}" y2="{y + 6}" stroke="{MUTED}" '
                   f'stroke-width="2"/>')
    else:
        out.append(f'<circle cx="{x + 3 * w / 4}" cy="{y + h / 2}" r="4" fill="{AMBER}"/>')
    return out


def cons_cells():
    w, h = 900, 360
    parts = frame(w, h, "A list is a chain of pairs: a first value, and the rest of the list")
    xs = (110, 330, 550)
    for i, (x, v) in enumerate(zip(xs, (1, 2, 3))):
        parts += cell(x, 140, v, last=i == 2, color=BLUE if i else AMBER)
        parts.append(code(x + 55, 125, f"cons({v}, …)", AMBER_LIGHT if i == 0 else MUTED, 12))
        if i < 2:
            parts.append(arrow(x + 3 * 110 / 4, 162, xs[i + 1] - 6, 162, AMBER))
    parts.append(arrow(633, 162, 740, 162, MUTED, "5 4", 2))
    parts.append(code(770, 167, "null", MUTED, 14, weight="bold"))
    parts.append(f'<path d="M110,205 v10 h55 v-10" fill="none" stroke="{AMBER}" stroke-width="2"/>')
    parts.append(text(137, 235, "car / head / first", 12, AMBER_LIGHT, weight="bold"))
    parts.append(f'<path d="M165,205 v22 h500 v-22" fill="none" stroke="{TEAL}" stroke-width="2"/>')
    parts.append(text(420, 248, "cdr / tail / rest: itself a list", 12, TEAL, weight="bold"))
    parts.append(code(w / 2, 300, "[1, 2, 3]  =  cons(1, cons(2, cons(3, null)))", TEXT, 14))
    return svg(w, h, "\n".join(parts),
               "The list [1, 2, 3] as three linked pairs. Each pair holds a value on the left and a pointer to the rest "
               "of the list on the right: cons(1, …) points to cons(2, …), which points to cons(3, …), whose rest is "
               "null. The first value is called car, head or first; the rest is called cdr, tail or rest, and it is "
               "itself a list. So [1, 2, 3] equals cons(1, cons(2, cons(3, null))).")


def nested_lists():
    w, h = 900, 520
    parts = frame(w, h, "A list of lists: one recursion walks the spine, another walks each list it holds")
    xs = (130, 370, 610)
    for i, x in enumerate(xs):
        parts += cell(x, 95, None, last=i == 2, color=AMBER)
        parts.append(f'<circle cx="{x + 27}" cy="117" r="4" fill="{AMBER}"/>')
        if i < 2:
            parts.append(arrow(x + 82, 117, xs[i + 1] - 6, 117, AMBER))
        parts.append(arrow(x + 27, 122, x + 27, 178, BLUE, wdt=2.5))
        for j in range(3):
            v = i * 3 + j + 1
            y = 185 + j * 95
            parts += cell(x - 28, y, v, last=j == 2, color=BLUE)
            if j < 2:
                parts.append(f'<path d="M{x + 54.5},{y + 22} C{x + 110},{y + 50} {x + 110},{y + 80} {x + 40},{y + 92}" '
                             f'fill="none" stroke="{BLUE}" stroke-width="2.5" marker-end="url(#arrow)"/>')
    parts.append(arrow(720, 117, 800, 117, MUTED, "5 4", 2))
    parts.append(code(828, 122, "null", MUTED, 13))
    parts.append(text(130, 80, "outer list: the spine", 12, AMBER_LIGHT, "start", weight="bold"))
    parts.append(text(800, 300, "each car points to", 11, BLUE, "middle", italic=True))
    parts.append(text(800, 316, "a whole inner list", 11, BLUE, "middle", italic=True))
    parts.append(text(w / 2, 488, "Outer recursion: one call per inner list. Inner recursion: one call per number.",
                      12, TEXT))
    return svg(w, h, "\n".join(parts),
               "The list [[1, 2, 3], [4, 5, 6], [7, 8, 9]] as pairs. The outer list is a spine of three pairs ending in "
               "null; each pair's first value points down to a whole inner list of three pairs: 1, 2, 3; then 4, 5, 6; "
               "then 7, 8, 9. Processing it takes two levels of recursion: the outer recursion makes one call per "
               "inner list, and the inner recursion makes one call per number.")


FIGURES = {
    "regular_expressions": {"automaton.svg": regex_automaton},
    "how_parsers_work": {"pipeline.svg": parser_pipeline, "lexer_fsm.svg": lexer_fsm},
    "compilers_vs_interpreters": {"compiler.svg": lambda: route_map("compiler"),
                                  "interpreter.svg": lambda: route_map("interpreter"),
                                  "bytecode.svg": lambda: route_map("bytecode")},
    "lists_recursive_structure": {"cons_cells.svg": cons_cells, "nested.svg": nested_lists},
}

if __name__ == "__main__":
    for folder, figs in FIGURES.items():
        render_all(figs, IMG / folder)
