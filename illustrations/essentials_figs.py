#!/usr/bin/env python3
"""Figures for the published Essentials articles.

- cpu_and_machine_code.md: the fetch-decode-execute loop. Bytes 48 01 D8 are
  the real x86-64 encoding of `add rax, rbx` (REX.W prefix, opcode 01 /r,
  ModRM D8: mod=11, reg=rbx, r/m=rax). The PC advances by the instruction's
  length (3) unless a jump overwrites it.
- recursion.md: factorial(3)'s stack frames pushed, then unwound with return
  values computed here.
- stack_heap_virtual_memory.md: two processes using the same virtual address,
  mapped by the MMU and page tables to different physical addresses (the
  article's own example addresses).
- trees_basics.md: the article's trees, its search for 40, the expression
  2 + 3 * 4 (evaluated here), and the three depth-first orders (computed here).
- what_is_an_api.md: the menu, not the kitchen.

Usage:
    python3 illustrations/essentials_figs.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cs_kit import BLUE, PURPLE, TEAL, YELLOW, arrow, card, code, curve, node  # noqa: E402
from style3d import (AMBER, AMBER_LIGHT, GREEN, MUTED, RED, TEXT, box3d, common_defs,  # noqa: E402
                     panel, render_all, shade, svg, text)

IMG = HERE.parent / "docs" / "images"


def frame(w, h, title):
    return [common_defs(), panel(15, 15, w - 30, h - 30), text(w / 2, 48, title, 16, AMBER_LIGHT, weight="bold")]


# cpu_and_machine_code.md -----------------------------------------------------------------------------------------
def fetch_decode_execute():
    w, h = 900, 540
    parts = frame(w, h, "The only loop the CPU knows: fetch, decode, execute, advance")
    # memory strip
    parts.append(text(110, 95, "Memory", 13, TEXT, weight="bold"))
    rows = (("0x401000", "48 01 D8", True), ("0x401003", "48 39 C8", False), ("0x401006", "75 F8", False))
    for i, (addr, bytes_, cur) in enumerate(rows):
        y = 115 + i * 44
        parts.append(card(40, y, 170, 36, AMBER if cur else "#4a5568", 0.15 if cur else 0))
        parts.append(code(52, y + 23, addr, MUTED, 11, "start"))
        parts.append(code(198, y + 23, bytes_, AMBER_LIGHT if cur else TEXT, 12, "end", weight="bold"))
    parts.append(card(40, 265, 170, 44, BLUE, 0.15))
    parts.append(text(125, 284, "PC (program counter)", 11, BLUE, weight="bold"))
    parts.append(code(125, 301, "0x401000", TEXT, 12, weight="bold"))
    parts.append(curve("M40,287 C10,240 10,160 36,133", BLUE, wdt=2))
    # loop
    cx, cy, r = 540, 280, 125
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{AMBER}" stroke-opacity="0.2" stroke-width="18"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{AMBER}" stroke-width="3" stroke-dasharray="12 9"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="58" fill="url(#glow)"/>')
    parts += box3d(cx - 34, cy + 18, 68, 30, 34, "#4a5568", shadow=False)
    parts.append(text(cx + 6, cy - 4, "CPU", 13, TEXT, weight="bold"))
    stations = ((cx, cy - r, "1 · Fetch", "read the bytes at the PC", BLUE, "48 01 D8"),
                (cx + r, cy, "2 · Decode", "opcode 01 means add", PURPLE, "add rax, rbx"),
                (cx, cy + r, "3 · Execute", "the ALU adds; rax gets the sum", GREEN, "rax ← rax + rbx"),
                (cx - r, cy, "4 · Advance", "PC += 3, unless a jump", YELLOW, "PC = 0x401003"))
    for x, y, t, sub, col, ex in stations:
        parts.append(f'<circle cx="{x}" cy="{y}" r="20" fill="{shade(col, -0.4)}" stroke="{col}" stroke-width="3"/>')
        if x == cx:
            y0 = y - 66 if y < cy else y + 42
            parts.append(text(x, y0, t, 13, col, weight="bold"))
            parts.append(code(x, y0 + 16, ex, TEXT, 11))
            parts.append(text(x, y0 + 32, sub, 11, MUTED, italic=True))
        else:
            right = x > cx
            ax = x + (30 if right else -30)
            anc = "start" if right else "end"
            parts.append(text(ax, y - 12, t, 13, col, anc, weight="bold"))
            parts.append(code(ax, y + 6, ex, TEXT, 11, anc))
            parts.append(text(ax, y + 24, sub, 11, MUTED, anc, italic=True))
    parts.append(text(w / 2, 515, "Every language feature you use compiles down to a long sequence of turns of this loop.",
                      11, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "The fetch-decode-execute loop. Memory holds instruction bytes; the program counter holds 0x401000. "
               "Fetch reads the bytes at the PC, 48 01 D8. Decode works out that opcode 01 means add, on registers rax "
               "and rbx: add rax, rbx. Execute has the arithmetic unit add, so rax gets the sum. Advance moves the PC "
               "forward by the instruction's 3 bytes, to 0x401003, unless a jump sets it instead. Every language "
               "feature compiles down to a long sequence of turns of this loop.")


# recursion.md ----------------------------------------------------------------------------------------------------
def factorial_stack():
    w, h = 900, 470
    parts = frame(w, h, "factorial(3): frames pile up until the base case, then unwind with answers")
    vals = {0: 1}
    for n in (1, 2, 3):
        vals[n] = n * vals[n - 1]
    for i, n in enumerate((3, 2, 1, 0)):
        y = 380 - i * 70
        base = n == 0
        col = GREEN if base else BLUE
        parts += box3d(300, y, 300, 40, 22, shade(col, -0.45))
        label = "factorial(0): base case, return 1" if base else f"factorial({n}): waiting on factorial({n - 1})"
        parts.append(code(462, y - 4, label, TEXT, 12, weight="bold"))
        # winding (left)
        if n != 0:
            parts.append(arrow(260, y - 10, 260, y - 62, BLUE, wdt=2.5))
            parts.append(code(250, y - 32, f"call {n - 1}", BLUE, 11, "end"))
        # unwinding (right)
        if n != 3:
            parts.append(arrow(650, y - 12, 650, y + 46, GREEN, wdt=2.5))
            parts.append(code(662, y + 22, f"returns {vals[n]}", GREEN, 11, "start", weight="bold"))
            parts.append(code(662, y + 38, f"→ {n + 1} × {vals[n]} = {vals[n + 1]}", MUTED, 11, "start"))
    parts.append(text(200, 410, "push: one frame", 12, BLUE, "middle", weight="bold"))
    parts.append(text(200, 426, "per call", 12, BLUE, "middle", weight="bold"))
    parts.append(text(770, 140, "pop: each frame", 12, GREEN, "middle", weight="bold"))
    parts.append(text(770, 156, "finishes its multiply", 12, GREEN, "middle", weight="bold"))
    parts.append(code(462, 438, f"factorial(3) = {vals[3]}", AMBER_LIGHT, 14, weight="bold"))
    return svg(w, h, "\n".join(parts),
               "The call stack during factorial(3). Frames are pushed one per call: factorial(3) waits on "
               "factorial(2), which waits on factorial(1), which waits on factorial(0), the base case, which returns 1. "
               "Then the stack unwinds: factorial(1) returns 1 times 1 = 1, factorial(2) returns 2 times 1 = 2, and "
               "factorial(3) returns 3 times 2 = 6.")


# stack_heap_virtual_memory.md ----------------------------------------------------------------------------------
def virtual_memory():
    w, h = 900, 470
    parts = frame(w, h, "Same virtual address, two processes, two different places in RAM")
    for k, (name, col, phys_y, phys) in enumerate((("Process A", BLUE, 165, "0x7F2A0000"),
                                                  ("Process B", PURPLE, 330, "0x91C40000"))):
        y = 110 + k * 165
        parts.append(f'<rect x="50" y="{y}" width="200" height="130" rx="12" fill="{col}" fill-opacity="0.08" '
                     f'stroke="{col}" stroke-width="2"/>')
        parts.append(text(150, y + 22, name, 13, col, weight="bold"))
        parts.append(text(150, y + 40, "its own address space", 11, MUTED, italic=True))
        parts.append(card(75, y + 58, 150, 34, col, 0.25))
        parts.append(code(150, y + 80, "0x1000", TEXT, 13, weight="bold"))
        parts.append(text(150, y + 114, "reads address 0x1000", 11, MUTED, italic=True))
        parts.append(arrow(228, y + 75, 365, 245 + (k * 2 - 1) * 18, col, wdt=2.5))
        parts.append(arrow(535, 245 + (k * 2 - 1) * 18, 640, phys_y + 10, col, wdt=2.5))
    # MMU
    parts.append(f'<circle cx="450" cy="245" r="80" fill="url(#glow)"/>')
    parts += box3d(375, 270, 150, 60, 40, "#4a5568")
    parts.append(text(460, 232, "MMU", 15, TEXT, weight="bold"))
    parts.append(text(460, 250, "+ page tables", 11, MUTED))
    parts.append(text(450, 320, "one table per process", 11, MUTED, italic=True))
    # RAM
    parts.append(f'<rect x="650" y="90" width="200" height="330" rx="10" fill="#1a202c" stroke="#a0aec0" stroke-width="2"/>')
    parts.append(text(750, 112, "Physical RAM", 13, TEXT, weight="bold"))
    for i in range(9):
        yy = 125 + i * 32
        parts.append(f'<rect x="665" y="{yy}" width="170" height="26" rx="4" fill="#2d3748" fill-opacity="0.6"/>')
    for col, py, phys in ((BLUE, 157, "0x7F2A0000"), (PURPLE, 317, "0x91C40000")):
        parts.append(f'<rect x="665" y="{py}" width="170" height="26" rx="4" fill="{shade(col, -0.4)}" stroke="{col}"/>')
        parts.append(code(750, py + 18, phys, TEXT, 12, weight="bold"))
    parts.append(text(w / 2, 448, "Neither process can even name the other's memory: isolation comes free with the "
                      "translation.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "Process A and Process B each read virtual address 0x1000 in their own address space. The MMU, using a "
               "page table per process, translates A's 0x1000 to physical address 0x7F2A0000 and B's 0x1000 to "
               "0x91C40000. Neither process can even name the other's memory: isolation comes free with the "
               "translation.")


# trees_basics.md -------------------------------------------------------------------------------------------------
POS = {0: (450, 120), 1: (270, 230), 2: (630, 230), 3: (180, 340), 4: (360, 340), 5: (540, 340), 6: (720, 340)}


def draw_tree(labels, colors=None, edge_cols=None, r=26, size=15):
    colors = colors or {}
    edge_cols = edge_cols or {}
    out = []
    for p, c in ((0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6)):
        (x1, y1), (x2, y2) = POS[p], POS[c]
        col = edge_cols.get((p, c), "#718096")
        out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" '
                   f'stroke-width="{4 if col != "#718096" else 2.5}"/>')
    for i, lab in labels.items():
        out += node(*POS[i], r, colors.get(i, BLUE), lab, size, lit=colors.get(i) == AMBER)
    return out


def tree_anatomy():
    w, h = 900, 440
    parts = frame(w, h, "Every node has one parent, except the root; nodes with no children are leaves")
    cols = {0: AMBER, 1: BLUE, 2: BLUE, 3: GREEN, 4: GREEN, 5: GREEN, 6: GREEN}
    parts += draw_tree({i: "" for i in range(7)}, cols)
    parts.append(text(450, 82, "root", 13, AMBER_LIGHT, weight="bold"))
    parts.append(text(270, 280, "child", 12, BLUE, weight="bold"))
    parts.append(text(630, 280, "child", 12, BLUE, weight="bold"))
    for i in (3, 4, 5, 6):
        parts.append(text(POS[i][0], 392, "leaf", 12, GREEN, weight="bold"))
    for y, lab in ((120, "depth 0"), (230, "depth 1"), (340, "depth 2")):
        parts.append(text(60, y + 4, lab, 11, MUTED, "start", italic=True))
        parts.append(f'<line x1="120" y1="{y}" x2="140" y2="{y}" stroke="#4a5568" stroke-dasharray="3 3"/>')
    parts.append(text(800, 230, "a parent", 11, MUTED, italic=True))
    parts.append(text(800, 246, "and its subtree", 11, MUTED, italic=True))
    parts.append(f'<rect x="490" y="195" width="280" height="180" rx="14" fill="none" stroke="{TEAL}" '
                 f'stroke-dasharray="6 5"/>')
    return svg(w, h, "\n".join(parts),
               "A tree with a root at depth 0, two children at depth 1, and four leaves at depth 2. Every node has "
               "exactly one parent except the root, and the leaves have no children. One child and everything below "
               "it is outlined as a subtree.")


def bst_search():
    w, h = 900, 440
    parts = frame(w, h, "Search for 40: one comparison per level, half the tree gone each time")
    labels = {0: "50", 1: "30", 2: "70", 3: "20", 4: "40", 5: "60", 6: "80"}
    cols = {0: YELLOW, 1: YELLOW, 4: GREEN, 2: "#4a5568", 5: "#4a5568", 6: "#4a5568", 3: "#4a5568"}
    parts += draw_tree(labels, cols, {(0, 1): AMBER, (1, 4): AMBER})
    parts.append(code(170, 125, "40 < 50: go left", AMBER_LIGHT, 12))
    parts.append(code(150, 235, "40 > 30: go right", AMBER_LIGHT, 12))
    parts.append(code(360, 392, "found, 3 comparisons", GREEN, 12, weight="bold"))
    parts.append(text(630, 400, "never looked at", 11, MUTED, italic=True))
    parts.append(f'<rect x="490" y="195" width="280" height="180" rx="14" fill="#000" fill-opacity="0.25"/>')
    parts.append(text(450, 84, "left: smaller · right: larger, at every node", 12, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "A binary search tree with root 50, children 30 and 70, and leaves 20, 40, 60 and 80. At every node, "
               "smaller values are on the left and larger on the right. Searching for 40: 40 is less than 50, go left; "
               "40 is greater than 30, go right; found 40 in 3 comparisons. The whole right subtree, 70, 60 and 80, is "
               "never looked at.")


def expression_tree():
    w, h = 900, 420
    parts = frame(w, h, "2 + 3 * 4 as a tree: evaluate from the leaves up")
    p = {"+": (450, 120), "2": (300, 230), "*": (600, 230), "3": (510, 340), "4": (690, 340)}
    for a, b in (("+", "2"), ("+", "*"), ("*", "3"), ("*", "4")):
        (x1, y1), (x2, y2) = p[a], p[b]
        parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#718096" stroke-width="2.5"/>')
    for lab, (x, y) in p.items():
        parts += node(x, y, 26, PURPLE if lab in "+*" else TEAL, lab, 16)
    parts.append(code(680, 225, f"= {3 * 4}", GREEN, 15, "start", weight="bold"))
    parts.append(code(510, 115, f"= {2 + 3 * 4}", GREEN, 16, "start", weight="bold"))
    parts.append(text(200, 360, "Precedence is not a rule the evaluator", 12, MUTED, "middle", italic=True))
    parts.append(text(200, 376, "checks: * is lower in the tree, so it", 12, MUTED, "middle", italic=True))
    parts.append(text(200, 392, "simply happens first.", 12, MUTED, "middle", italic=True))
    return svg(w, h, "\n".join(parts),
               "The expression 2 + 3 * 4 as a tree: + at the root with children 2 and *; * with children 3 and 4. "
               "Evaluating from the leaves up, 3 * 4 = 12, then 2 + 12 = 14. Precedence is not a rule the evaluator "
               "checks: * is lower in the tree, so it simply happens first.")


def traversals():
    w, h = 900, 470
    parts = frame(w, h, "One tree, three orders: only the moment you visit the node changes")
    labels = {0: "4", 1: "2", 2: "6", 3: "1", 4: "3", 5: "5", 6: "7"}
    kids = {0: (1, 2), 1: (3, 4), 2: (5, 6)}

    def walk(i, order):
        if i is None:
            return []
        l, r = kids.get(i, (None, None))
        me = [labels[i]]
        if order == "pre":
            return me + walk(l, order) + walk(r, order)
        if order == "in":
            return walk(l, order) + me + walk(r, order)
        return walk(l, order) + walk(r, order) + me
    shifted = {}
    for i, (x, y) in POS.items():
        shifted[i] = (x * 0.62 + 30, y * 0.85 + 5)
    saved = dict(POS)
    POS.update(shifted)
    parts += draw_tree(labels, {i: BLUE for i in range(7)}, r=22, size=14)
    POS.update(saved)
    rows = (("Pre-order", "root, left, right", "pre", YELLOW), ("In-order", "left, root, right", "in", GREEN),
            ("Post-order", "left, right, root", "post", PURPLE))
    for k, (name, rule, o, col) in enumerate(rows):
        y = 130 + k * 95
        seq = walk(0, o)
        parts.append(text(620, y - 18, name, 14, col, "start", weight="bold"))
        parts.append(text(735, y - 18, rule, 11, MUTED, "start", italic=True))
        for j, v in enumerate(seq):
            x = 632 + j * 33
            parts.append(f'<rect x="{x - 14}" y="{y - 6}" width="28" height="28" rx="6" fill="{shade(col, -0.55)}" '
                         f'stroke="{col}"/>')
            parts.append(code(x, y + 13, v, TEXT, 13, weight="bold"))
    parts.append(text(735, 420, "in-order on a BST comes out sorted", 12, GREEN, "middle", weight="bold"))
    return svg(w, h, "\n".join(parts),
               "A binary search tree with root 4, children 2 and 6, and leaves 1, 3, 5 and 7, walked three ways. "
               "Pre-order, root then left then right: 4, 2, 1, 3, 6, 5, 7. In-order, left then root then right: 1, 2, "
               "3, 4, 5, 6, 7. Post-order, left then right then root: 1, 3, 2, 5, 7, 6, 4. In-order on a BST comes out "
               "sorted.")


# what_is_an_api.md -----------------------------------------------------------------------------------------------
def menu_not_kitchen():
    w, h = 900, 440
    parts = frame(w, h, "The API is the menu: callers see the contract, never the kitchen")
    parts.append(f'<circle cx="130" cy="230" r="30" fill="url(#eball)"/>')
    parts.append(text(130, 290, "Caller", 13, TEXT, weight="bold"))
    parts.append(code(130, 308, "'I want user 42'", MUTED, 11))
    # contract panel
    parts.append(f'<rect x="330" y="95" width="150" height="280" rx="12" fill="{AMBER}" fill-opacity="0.12" '
                 f'stroke="{AMBER}" stroke-width="3"/>')
    parts.append(text(405, 122, "The API", 14, AMBER_LIGHT, weight="bold"))
    parts.append(text(405, 140, "the contract", 11, MUTED, italic=True))
    for k, s in enumerate(("GET /users/{id}", "→ 200 { id, name }", "→ 404 if absent")):
        parts.append(code(405, 190 + k * 30, s, TEXT, 11))
    parts.append(arrow(165, 215, 322, 215))
    parts.append(text(245, 205, "request", 11, AMBER_LIGHT))
    parts.append(arrow(326, 255, 168, 255, GREEN))
    parts.append(text(245, 275, "JSON back", 11, GREEN))
    # kitchen
    parts.append(f'<rect x="530" y="80" width="330" height="310" rx="14" fill="#000" fill-opacity="0.35" '
                 f'stroke="#4a5568" stroke-dasharray="7 5"/>')
    parts.append(text(695, 105, "The kitchen: hidden", 13, MUTED, weight="bold"))
    items = (("code", 610, 170, BLUE), ("database", 780, 170, PURPLE), ("servers", 610, 300, TEAL),
             ("caches", 780, 300, YELLOW))
    for lab, x, y, col in items:
        parts += box3d(x - 50, y + 10, 100, 34, 26, shade(col, -0.6))
        parts.append(text(x + 8, y - 6, lab, 12, MUTED, weight="bold"))
    parts.append(arrow(484, 235, 545, 235, "#718096", "5 4", 2))
    parts.append(text(695, 372, "rebuild all of this overnight; callers never notice", 11, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "A caller asks for user 42 through the API, which is the contract: GET /users/{id} returns 200 with id "
               "and name, or 404 if absent, and the caller gets JSON back. Behind the API sits the hidden kitchen: "
               "code, database, servers and caches. All of it can be rebuilt overnight and callers never notice, as "
               "long as the contract holds.")


FIGURES = {
    "cpu_and_machine_code": {"fetch_decode_execute.svg": fetch_decode_execute},
    "recursion": {"factorial_stack.svg": factorial_stack},
    "stack_heap_virtual_memory": {"virtual_memory.svg": virtual_memory},
    "trees_basics": {"anatomy.svg": tree_anatomy, "bst_search.svg": bst_search, "expression.svg": expression_tree,
                     "traversals.svg": traversals},
    "what_is_an_api": {"menu_not_kitchen.svg": menu_not_kitchen},
}

if __name__ == "__main__":
    for folder, figs in FIGURES.items():
        render_all(figs, IMG / folder)
