#!/usr/bin/env python3
"""Figures for docs/efficiency/finite_state_machines.md.

Every machine is the one the article defines; every trace printed in a figure is
computed here by run_dfa, never typed by hand.

- divisible_by_3: state = remainder so far; reading bit b takes remainder r to
  (2r + b) mod 3, so S0 is the accepting state.
- nfa: S0 -a-> S0, S0 -a-> S1, S1 -b-> S2 (S2 accepting: the article's NFA
  accepts strings of a's ending in "ab"). The set of active states is
  simulated for "aab".
- tcp: RFC 9293 state names (FIN-WAIT-1, SYN-RECEIVED), written with
  underscores as Linux and the article do.

Usage:
    python3 illustrations/finite_state_machines.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cs_kit import (BLUE, FSM, PURPLE, TEAL, YELLOW, arrow, card, code,  # noqa: E402
                    run_dfa, trace_strip)
from style3d import AMBER_LIGHT, GREEN, MUTED, RED, TEXT, common_defs, panel, render_all, svg, text  # noqa: E402

OUT = HERE.parent / "docs" / "images" / "finite_state_machines"


def frame(w, h, title):
    return [common_defs(), panel(15, 15, w - 30, h - 30), text(w / 2, 48, title, 16, AMBER_LIGHT, weight="bold")]


def light_switch():
    w, h = 900, 300
    parts = frame(w, h, "Two states, one input: the whole machine fits in a sentence")
    m = FSM({"Off": (330, 170), "On": (570, 170)}, r=40, colors={"Off": "#718096", "On": YELLOW}, lit=("On",), size=16)
    parts += m.edge("Off", "On", "press", bend=-55)
    parts += m.edge("On", "Off", "press", bend=-55)
    parts += m.states()
    parts += m.start("Off", dx=-110)
    parts.append(text(w / 2, 262, "The machine remembers exactly one thing: which state it is in.", 12, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "A light switch as a state machine: two states, Off and On. Pressing in Off moves to On; pressing in "
               "On moves back to Off. The machine starts in Off and remembers exactly one thing: which state it is in.")


TURN = {("Locked", "coin"): "Unlocked", ("Locked", "push"): "Locked",
        ("Unlocked", "coin"): "Unlocked", ("Unlocked", "push"): "Locked"}


def turnstile():
    w, h = 900, 430
    parts = frame(w, h, "A turnstile: same input, different result, depending on the state")
    m = FSM({"Locked": (300, 200), "Unlocked": (600, 200)}, r=42, colors={"Locked": RED, "Unlocked": GREEN}, size=13)
    parts += m.edge("Locked", "Unlocked", "coin", bend=-50)
    parts += m.edge("Unlocked", "Locked", "push", bend=-50)
    parts += m.loop("Locked", "push", angle=-90)
    parts += m.loop("Unlocked", "coin", angle=-90)
    parts += m.states()
    parts += m.start("Locked", dx=-120)
    parts.append(text(300, 290, "push does nothing", 11, MUTED, italic=True))
    parts.append(text(600, 290, "an extra coin is wasted", 11, MUTED, italic=True))
    seq = ["coin", "push", "push", "coin", "coin", "push"]
    path = run_dfa(TURN, "Locked", seq)
    names = ["L" if q == "Locked" else "U" for q in path]
    parts.append(text(60, 352, "one run:", 12, TEXT, "start", weight="bold"))
    x = 150
    for i, q in enumerate(names):
        col = RED if q == "L" else GREEN
        parts.append(f'<circle cx="{x}" cy="348" r="16" fill="{col}" fill-opacity="0.25" stroke="{col}" stroke-width="2"/>')
        parts.append(code(x, 352, q, TEXT, 12, weight="bold"))
        if i < len(seq):
            parts.append(arrow(x + 18, 348, x + 92, 348, "#718096", wdt=2))
            parts.append(code(x + 55, 338, seq[i], AMBER_LIGHT, 11))
        x += 110
    parts.append(text(150, 388, "L = Locked, U = Unlocked: the two pushes in a row behave differently", 11, MUTED, "start",
                      italic=True))
    return svg(w, h, "\n".join(parts),
               "A turnstile with two states. In Locked, a coin moves to Unlocked and a push does nothing. In Unlocked, "
               "a push moves back to Locked and an extra coin is wasted. One run: starting Locked, the inputs coin, "
               "push, push, coin, coin, push visit Locked, Unlocked, Locked, Locked, Unlocked, Unlocked, Locked: the "
               "two pushes in a row behave differently because the state differs.")


DIV3 = {(f"S{r}", str(b)): f"S{(2 * r + b) % 3}" for r in range(3) for b in (0, 1)}


def divisible_by_3():
    w, h = 900, 500
    parts = frame(w, h, "Divisible by 3: each state is the remainder of the bits read so far")
    m = FSM({"S0": (220, 210), "S1": (450, 210), "S2": (680, 210)}, r=38, accepting=("S0",),
            colors={"S0": GREEN, "S1": BLUE, "S2": PURPLE}, size=15)
    for (q, b), q2 in DIV3.items():
        if q == q2:
            parts += m.loop(q, b, angle=-90)
    parts += m.edge("S0", "S1", "1", bend=-45)
    parts += m.edge("S1", "S0", "1", bend=-45)
    parts += m.edge("S1", "S2", "0", bend=-45)
    parts += m.edge("S2", "S1", "0", bend=-45)
    parts += m.states()
    parts += m.start("S0", dx=-110)
    for q, lab in (("S0", "remainder 0 · accept"), ("S1", "remainder 1"), ("S2", "remainder 2")):
        parts.append(text(m.p[q][0], 312, lab, 11, MUTED, italic=True))
    parts.append(code(450, 345, "reading bit b:  r → (2r + b) mod 3", AMBER_LIGHT, 13))
    for k, (bits, val) in enumerate((("110", 6), ("111", 7))):
        y = 400 + k * 48
        path = run_dfa(DIV3, "S0", bits)
        tparts, _ = trace_strip(250, y, list(bits), path, {"S0"}, cell=52)
        parts += tparts
        ok = path[-1] == "S0"
        parts.append(code(70, y + 4, f"{bits} = {val}", TEXT, 13, "start", weight="bold"))
        parts.append(text(640, y + 4, "accepted" if ok else "rejected: remainder 1", 12, GREEN if ok else RED, "start",
                          weight="bold"))
    return svg(w, h, "\n".join(parts),
               "A three-state machine that accepts binary numbers divisible by 3. Each state is the remainder of the "
               "bits read so far: S0 is remainder 0 and the accepting state, S1 remainder 1, S2 remainder 2. Reading "
               "bit b takes remainder r to (2r + b) mod 3: S0 stays on 0 and goes to S1 on 1; S1 goes to S2 on 0 and "
               "back to S0 on 1; S2 goes to S1 on 0 and stays on 1. Reading 110, which is 6, visits S0, S1, S0, S0 and "
               "is accepted; reading 111, which is 7, ends in S1 and is rejected.")


def nfa():
    w, h = 900, 470
    parts = frame(w, h, "Non-deterministic: on 'a', S0 may stay or move on, so follow every choice at once")
    m = FSM({"S0": (230, 190), "S1": (450, 190), "S2": (670, 190)}, r=36, accepting=("S2",),
            colors={"S0": BLUE, "S1": YELLOW, "S2": GREEN}, size=15)
    parts += m.loop("S0", "a", angle=-90)
    parts += m.edge("S0", "S1", "a", bend=0)
    parts += m.edge("S1", "S2", "b", bend=0)
    parts += m.states()
    parts += m.start("S0", dx=-110)
    parts.append(text(330, 255, "two arrows labelled a leave S0", 11, YELLOW, italic=True))
    # simulate set of active states on "aab"
    delta = {("S0", "a"): {"S0", "S1"}, ("S1", "b"): {"S2"}}
    active, rows = {"S0"}, [("", {"S0"})]
    for ch in "aab":
        active = set().union(*[delta.get((q, ch), set()) for q in active])
        rows.append((ch, active))
    parts.append(text(70, 320, "Reading aab, track the SET of states it could be in:", 12, TEXT, "start", weight="bold"))
    x = 120
    for i, (ch, st) in enumerate(rows):
        lab = "{" + ", ".join(sorted(st)) + "}"
        col = GREEN if (i == len(rows) - 1 and "S2" in st) else BLUE
        parts.append(card(x - 62, 350, 124, 38, col, 0.15, rx=19))
        parts.append(code(x, 374, lab, TEXT, 12, weight="bold"))
        if i < len(rows) - 1:
            parts.append(arrow(x + 64, 369, x + 128, 369, "#718096", wdt=2))
            parts.append(code(x + 96, 359, rows[i + 1][0], AMBER_LIGHT, 12, weight="bold"))
        x += 190
    parts.append(text(w / 2, 425, "Each set is one state of an equivalent DFA: that is the subset construction.",
                      12, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "An NFA with states S0, S1 and accepting S2. On a, S0 can stay in S0 or move to S1: two arrows with the "
               "same label. S1 moves to S2 on b. Reading aab, track the set of states it could be in: {S0}, then "
               "{S0, S1}, then {S0, S1}, then {S2}, which contains the accepting state, so aab is accepted. Each set is "
               "one state of an equivalent DFA: the subset construction.")


def cannot_count():
    w, h = 900, 330
    parts = frame(w, h, "To match aⁿbⁿ, a machine would need one state per count, forever")
    names = ["S0", "S1", "S2", "S3", "S4"]
    m = FSM({n: (110 + i * 150, 170) for i, n in enumerate(names)}, r=32, size=14,
            colors={n: BLUE for n in names})
    for a, b in zip(names, names[1:]):
        parts += m.edge(a, b, "a", bend=0)
    parts += m.states()
    parts += m.start("S0", dx=-70, label="")
    for i in range(4):
        op = 0.8 - i * 0.2
        parts.append(f'<circle cx="{805 + i * 22}" cy="170" r="6" fill="{BLUE}" fill-opacity="{op:.2f}"/>')
    parts.append(arrow(746, 170, 790, 170, "#718096", wdt=2))
    for i, n in enumerate(names):
        parts.append(text(110 + i * 150, 230, f"seen {i} a's", 11, MUTED, italic=True))
    parts.append(text(w / 2, 280, "A finite machine has a fixed number of states, so past that number it cannot tell "
                      "counts apart.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "A chain of states S0, S1, S2, S3, S4, each reached by reading one more a, labelled seen 0 a's through "
               "seen 4 a's, trailing off into dots. To match a to the n then b to the n, a machine would need one "
               "state per count, forever. A finite machine has a fixed number of states, so past that number it cannot "
               "tell counts apart.")


def traffic_light():
    w, h = 900, 380
    parts = frame(w, h, "A traffic light: a cycle driven by one input, the timer")
    m = FSM({"Green": (450, 115 + 15), "Yellow": (620, 285), "Red": (280, 285)}, r=40,
            colors={"Green": GREEN, "Yellow": YELLOW, "Red": RED}, lit=(), size=13)
    parts += m.edge("Green", "Yellow", "timer", bend=-40)
    parts += m.edge("Yellow", "Red", "timer", bend=-40)
    parts += m.edge("Red", "Green", "timer", bend=-40)
    parts += m.states()
    parts += m.start("Green", dx=-120, dy=0)
    return svg(w, h, "\n".join(parts),
               "A traffic light as a three-state cycle: Green moves to Yellow on the timer, Yellow to Red, and Red "
               "back to Green. It starts in Green.")


def game_ai():
    w, h = 900, 420
    parts = frame(w, h, "Enemy behaviour: each state is a mode, each event a reason to switch")
    m = FSM({"Patrol": (220, 280), "Chase": (450, 130), "Attack": (680, 280)}, r=42,
            colors={"Patrol": BLUE, "Chase": YELLOW, "Attack": RED}, size=13)
    parts += m.edge("Patrol", "Chase", "see_player", bend=-45)
    parts += m.edge("Chase", "Patrol", "lose_player", bend=-45)
    parts += m.edge("Chase", "Attack", "in_range", bend=-45)
    parts += m.edge("Attack", "Chase", "player_fled", bend=-45)
    parts += m.edge("Attack", "Patrol", "player_dead", bend=-40)
    parts += m.states()
    parts += m.start("Patrol", dx=-120)
    return svg(w, h, "\n".join(parts),
               "Enemy behaviour in a game as three states. Patrol moves to Chase on see_player. Chase moves to Attack "
               "on in_range, or back to Patrol on lose_player. Attack moves back to Chase on player_fled, or to Patrol "
               "on player_dead.")


def tcp():
    w, h = 900, 470
    parts = frame(w, h, "TCP opening and closing: every connection walks this graph")
    p = {"CLOSED": (100, 240), "LISTEN": (290, 120), "SYN_SENT": (290, 360), "SYN_RECEIVED": (480, 120),
         "ESTABLISHED": (560, 300), "FIN_WAIT_1": (770, 160), "CLOSE_WAIT": (770, 350)}
    cols = {"CLOSED": "#718096", "ESTABLISHED": GREEN, "FIN_WAIT_1": PURPLE, "CLOSE_WAIT": PURPLE}
    m = FSM(p, r=22, colors=cols, color=BLUE, size=12)
    parts.append(text(290, 170 - 100 + 15, "server side", 11, BLUE, italic=True))
    parts += m.edge("CLOSED", "LISTEN", "passive open", bend=-20, size=11)
    parts += m.edge("CLOSED", "SYN_SENT", "active open", bend=20, size=11)
    parts += m.edge("LISTEN", "SYN_RECEIVED", "recv SYN", bend=0, size=11)
    parts += m.edge("SYN_RECEIVED", "ESTABLISHED", "recv ACK", bend=-15, size=11)
    parts += m.edge("SYN_SENT", "ESTABLISHED", "recv SYN+ACK", bend=15, size=11)
    parts += m.edge("ESTABLISHED", "FIN_WAIT_1", "close", bend=-15, size=11)
    parts += m.edge("ESTABLISHED", "CLOSE_WAIT", "recv FIN", bend=15, size=11)
    parts += m.states()
    parts.append(text(290, 425, "client side", 11, BLUE, italic=True))
    parts.append(text(770, 415, "the rest of the close continues from here", 10, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "Part of the TCP state machine. From CLOSED, a passive open goes to LISTEN on the server side and an "
               "active open goes to SYN_SENT on the client side. LISTEN moves to SYN_RECEIVED on receiving a SYN, then "
               "to ESTABLISHED on receiving the ACK; SYN_SENT moves to ESTABLISHED on receiving SYN+ACK. From "
               "ESTABLISHED, closing goes to FIN_WAIT_1 and receiving a FIN goes to CLOSE_WAIT; the rest of the close "
               "continues from there.")


def recognizer(kind):
    w, h = 900, 330
    first, more, st = (("digit 0-9", "digit", "InNumber") if kind == "number"
                       else ("letter a-z", "letter or digit", "InIdentifier"))
    parts = frame(w, h, f"Recognizing {'a number' if kind == 'number' else 'an identifier'}: "
                        f"{'digits until something else' if kind == 'number' else 'a letter, then letters or digits'}")
    m = FSM({"Start": (200, 205), st: (470, 205)}, r=48, colors={"Start": "#718096", st: TEAL}, size=11)
    parts += m.edge("Start", st, first, bend=0)
    parts += m.loop(st, more, angle=-90)
    parts += m.states()
    parts += m.start("Start", dx=-110)
    parts.append(arrow(522, 205, 650, 205, GREEN))
    parts.append(code(586, 195, "space / operator", GREEN, 11))
    parts.append(card(660, 175, 170, 60, GREEN, 0.12))
    parts.append(text(745, 201, f"emit {'NUMBER' if kind == 'number' else 'IDENTIFIER'}", 13, GREEN, weight="bold"))
    parts.append(text(745, 220, "token ends here", 11, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               f"A two-state recognizer. From Start, a {first} moves to {st}; {st} stays put on each further {more}; "
               f"a space or operator ends the token and emits {'NUMBER' if kind == 'number' else 'IDENTIFIER'}.")


EVEN = {("S0", "a"): "S1", ("S1", "a"): "S0", ("S0", "b"): "S0", ("S1", "b"): "S1"}


def even_as():
    w, h = 900, 400
    parts = frame(w, h, "An even number of a's: two states are enough, because only parity matters")
    m = FSM({"S0": (330, 190), "S1": (570, 190)}, r=40, accepting=("S0",), colors={"S0": GREEN, "S1": BLUE}, size=15)
    parts += m.edge("S0", "S1", "a", bend=-50)
    parts += m.edge("S1", "S0", "a", bend=-50)
    parts += m.loop("S0", "b", angle=-90)
    parts += m.loop("S1", "b", angle=-90)
    parts += m.states()
    parts += m.start("S0", dx=-120)
    parts.append(text(330, 290, "even so far · accept", 11, MUTED, italic=True))
    parts.append(text(570, 290, "odd so far", 11, MUTED, italic=True))
    s = "abab"
    path = run_dfa(EVEN, "S0", s)
    tparts, _ = trace_strip(260, 345, list(s), path, {"S0"}, cell=50)
    parts += tparts
    parts.append(code(120, 349, s, TEXT, 13, "start", weight="bold"))
    parts.append(text(690, 349, "two a's: accepted", 12, GREEN, "start", weight="bold"))
    return svg(w, h, "\n".join(parts),
               "A machine accepting strings with an even number of a's. S0 means even so far and is accepting; S1 means "
               "odd so far. Reading a flips between them; reading b stays put. Reading abab visits S0, S1, S1, S0, S0: "
               "two a's, accepted.")


FIGURES = {
    "light_switch.svg": light_switch, "turnstile.svg": turnstile, "divisible_by_3.svg": divisible_by_3,
    "nfa.svg": nfa, "cannot_count.svg": cannot_count, "traffic_light.svg": traffic_light, "game_ai.svg": game_ai,
    "tcp.svg": tcp, "number_recognizer.svg": lambda: recognizer("number"),
    "identifier_recognizer.svg": lambda: recognizer("identifier"), "even_as.svg": even_as,
}

if __name__ == "__main__":
    render_all(FIGURES, OUT)
