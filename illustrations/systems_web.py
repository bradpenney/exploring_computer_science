#!/usr/bin/env python3
"""Figures for the published systems, web and security articles (efficiency/).

- operating_system_basics.md: a write() system call crossing ring 3 -> ring 0
  and back.
- os_scheduler.md: CFS picks the lowest vruntime; the run adds to it and the
  thread is reinserted in order. Values are illustrative; the update is
  vruntime += runtime for a nice-0 thread (docs.kernel.org, sched-design-CFS).
- processes_and_threads.md: a timer interrupt, the kernel saving A's registers
  and PC and loading B's.
- x86_arm_risc.md: a = a + b with both in memory. No x86-64 instruction takes
  two memory operands, so x86 needs two (mov, then a read-modify-write add);
  ARM64 needs four (ldr, ldr, add, str). Addresses are written symbolically:
  real ARM64 code first puts each address in a register.
- anatomy_of_request_response.md: the article's raw request and response,
  verbatim.
- authentication_vs_authorization.md: two gates, 401 then 403.
- client_server_request_response.md: the article's trace, where your API is a
  server to the browser and a client to the payments service.
- http_statelessness.md: sessions (shared store, a lookup per request, easy to
  revoke) vs tokens (signature checked locally with the issuer's public key,
  hard to revoke).
- public_key_cryptography.md: Diffie-Hellman with the article's toy numbers,
  computed here with pow().

Usage:
    python3 illustrations/systems_web.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cs_kit import BLUE, PURPLE, TEAL, YELLOW, arrow, card, code, curve  # noqa: E402
from style3d import (AMBER, AMBER_LIGHT, GREEN, MUTED, RED, TEXT, box3d, common_defs,  # noqa: E402
                     panel, render_all, shade, svg, text)

IMG = HERE.parent / "docs" / "images"


def frame(w, h, title):
    return [common_defs(), panel(15, 15, w - 30, h - 30), text(w / 2, 48, title, 16, AMBER_LIGHT, weight="bold")]


# operating_system_basics.md --------------------------------------------------------------------------------------
def syscall():
    w, h = 900, 480
    parts = frame(w, h, "A system call is the only door from your process into the kernel")
    bands = ((75, 120, "Ring 3 · your process", BLUE), (205, 135, "Ring 0 · the kernel", PURPLE),
             (350, 85, "Hardware", "#718096"))
    for y, hh, lab, col in bands:
        parts.append(f'<rect x="40" y="{y}" width="820" height="{hh}" rx="10" fill="{col}" fill-opacity="0.08" '
                     f'stroke="{col}" stroke-opacity="0.4"/>')
        parts.append(text(56, y + 20, lab, 12, col, "start", weight="bold"))
    parts.append(f'<rect x="40" y="197" width="820" height="6" fill="{RED}" fill-opacity="0.6"/>')
    parts.append(text(850, 192, "the CPU enforces this wall", 11, RED, "end", italic=True))
    pts = [(110, 150), (250, 150), (290, 255), (420, 255), (470, 395), (560, 395), (610, 285), (650, 255),
           (700, 150), (840, 150)]
    d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    parts.append(curve(d, AMBER, wdt=3.5))
    notes = ((180, 140, "running your code", TEXT), (120, 175, "write(fd, buf, n)", AMBER_LIGHT),
             (300, 226, "syscall: switch to ring 0", AMBER_LIGHT), (355, 280, "does this process own fd?", TEXT),
             (515, 385, "the actual write", TEXT), (700, 300, "result ready", TEXT),
             (720, 226, "return to ring 3", AMBER_LIGHT), (770, 140, "continues with the result", TEXT))
    for x, y, s, col in notes:
        if s.startswith("write") or s.startswith("syscall") or s.startswith("return"):
            parts.append(code(x, y, s, col, 11, "start"))
        else:
            parts.append(text(x, y, s, 11, col, "middle", italic=True))
    for x, y in ((250, 150), (420, 255), (560, 395), (700, 150)):
        parts.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{AMBER_LIGHT}"/>')
    parts.append(text(w / 2, 458, "Your code never touches the disk: it asks, the kernel checks, the kernel does it.",
                      12, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "Three bands: ring 3, your process; ring 0, the kernel; and hardware, with a wall between rings 3 and 0 "
               "that the CPU enforces. Your process runs, calls write(fd, buf, n), and the syscall instruction makes "
               "the CPU switch to ring 0. The kernel checks whether the process owns that file descriptor, performs "
               "the actual write on the hardware, and when the result is ready the CPU switches back to ring 3 and "
               "your code continues with the result. Your code never touches the disk.")


# os_scheduler.md -------------------------------------------------------------------------------------------------
def cfs_pick():
    w, h = 900, 450
    parts = frame(w, h, "CFS: run the thread with the least vruntime, then put it back in order")
    lo, hi, x0, x1 = 110, 170, 140, 820

    def X(v):
        return x0 + (v - lo) / (hi - lo) * (x1 - x0)
    before = {"A": 120, "B": 135, "C": 160}
    slice_ms = 20
    after = dict(before, A=before["A"] + slice_ms)
    rows = ((150, "1 · pick the leftmost", before, "A"), (330, "2 · A ran 20 ms; reinsert it", after, "B"))
    cols = {"A": AMBER, "B": BLUE, "C": PURPLE}
    for y, lab, vals, nxt in rows:
        parts.append(text(40, y - 50, lab, 13, TEXT, "start", weight="bold"))
        parts.append(f'<line x1="{x0}" y1="{y + 30}" x2="{x1}" y2="{y + 30}" stroke="#4a5568" stroke-width="2"/>')
        for v in range(lo, hi + 1, 10):
            parts.append(f'<line x1="{X(v)}" y1="{y + 26}" x2="{X(v)}" y2="{y + 34}" stroke="#4a5568"/>')
            parts.append(code(X(v), y + 50, f"{v}", MUTED, 10))
        for name, v in vals.items():
            col = cols[name]
            lit = name == nxt
            if lit:
                parts.append(f'<circle cx="{X(v)}" cy="{y}" r="40" fill="url(#glow)"/>')
            parts.append(f'<circle cx="{X(v)}" cy="{y}" r="20" fill="{shade(col, -0.35)}" stroke="{col}" stroke-width="3"/>')
            parts.append(code(X(v), y + 5, name, TEXT, 13, weight="bold"))
            parts.append(code(X(v), y - 28, f"{v}", col, 11))
        parts.append(code(x1, y + 68, "vruntime (ms)", MUTED, 10, "end"))
    parts.append(curve(f"M{X(120)},{175} C{X(120)},{280} {X(140) - 70},{330} {X(140) - 26},{330}", AMBER, dash="6 5"))
    parts.append(code(X(130) + 30, 240, f"+{slice_ms} ms", AMBER_LIGHT, 12, "start", weight="bold"))
    parts.append(text(w / 2, 418, "Kept in a red-black tree, so finding the leftmost is cheap. Values are illustrative.",
                      11, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "Two snapshots of runnable threads on a vruntime axis. First, A at 120 ms, B at 135 and C at 160: the "
               "scheduler picks the leftmost, A. A runs for 20 ms, so its vruntime rises to 140 and it is reinserted "
               "after B, which now has the least and runs next. The threads are kept in a red-black tree, so finding "
               "the leftmost is cheap. The values are illustrative.")


# processes_and_threads.md ----------------------------------------------------------------------------------------
def context_switch():
    w, h = 900, 470
    parts = frame(w, h, "A context switch: the kernel swaps one thread's registers for another's")
    lanes = ((110, "Thread A", BLUE), (200, "Kernel", PURPLE), (290, "Thread B", GREEN))
    for y, lab, col in lanes:
        parts.append(text(40, y + 5, lab, 13, col, "start", weight="bold"))
        parts.append(f'<line x1="140" y1="{y}" x2="860" y2="{y}" stroke="#4a5568" stroke-dasharray="3 5"/>')
    parts.append(f'<rect x="140" y="96" width="270" height="28" rx="6" fill="{BLUE}" fill-opacity="0.8"/>')
    parts.append(text(275, 115, "running", 12, "#0b1a2e", weight="bold"))
    parts.append(f'<rect x="410" y="96" width="450" height="28" rx="6" fill="none" stroke="{BLUE}" stroke-dasharray="5 4"/>')
    parts.append(text(635, 115, "paused: unaware any time has passed", 11, BLUE, italic=True))
    parts.append(f'<path d="M410,70 l-10,20 h12 l-8,22" fill="none" stroke="{YELLOW}" stroke-width="3"/>')
    parts.append(text(420, 80, "timer interrupt", 11, YELLOW, "start", weight="bold"))
    parts.append(arrow(412, 126, 412, 182, YELLOW, wdt=2.5))
    parts.append(f'<rect x="415" y="186" width="160" height="28" rx="6" fill="{PURPLE}" fill-opacity="0.85"/>')
    parts.append(text(495, 205, "switch", 12, "#1a1033", weight="bold"))
    parts.append(arrow(578, 214, 578, 270, GREEN, wdt=2.5))
    parts.append(f'<rect x="140" y="276" width="436" height="28" rx="6" fill="none" stroke="{GREEN}" stroke-dasharray="5 4"/>')
    parts.append(text(358, 295, "waiting", 11, GREEN, italic=True))
    parts.append(f'<rect x="580" y="276" width="280" height="28" rx="6" fill="{GREEN}" fill-opacity="0.8"/>')
    parts.append(text(720, 295, "running", 12, "#0b2414", weight="bold"))
    # saved contexts
    for x, name, col, act in ((220, "A's saved context", BLUE, "save into"), (600, "B's saved context", GREEN, "load from")):
        parts.append(card(x, 345, 230, 90, col, 0.1))
        parts.append(text(x + 115, 366, name, 12, col, weight="bold"))
        parts.append(code(x + 115, 390, "registers: rax rbx rsp …", TEXT, 11))
        parts.append(code(x + 115, 410, "PC: where it stopped", TEXT, 11))
    parts.append(arrow(450, 216, 380, 340, BLUE, wdt=2.5))
    parts.append(text(380, 268, "save", 11, BLUE, "end", weight="bold"))
    parts.append(arrow(650, 340, 560, 216, GREEN, wdt=2.5))
    parts.append(text(640, 268, "load", 11, GREEN, "start", weight="bold"))
    return svg(w, h, "\n".join(parts),
               "Three lanes over time: Thread A, the kernel and Thread B. Thread A is running when a timer interrupt "
               "fires; the kernel takes over, saves A's registers and program counter into A's saved context, loads "
               "B's registers and program counter from B's saved context, and returns, so Thread B resumes running. "
               "Thread A is paused, unaware that any time has passed.")


# x86_arm_risc.md -------------------------------------------------------------------------------------------------
def cisc_risc():
    w, h = 900, 470
    parts = [common_defs(), panel(15, 15, 430, h - 30), panel(455, 15, 430, h - 30)]
    parts.append(code(450, 15 + 0, "", TEXT))
    for x0, title, col, sub, rows, foot in (
            (15, "x86-64 (CISC): 2 instructions", BLUE, "arithmetic may read and write memory",
             (("mov rax, [b]", "load b", True), ("add [a], rax", "read a, add, write a", True)),
             "no x86 instruction takes two memory operands,"),
            (455, "ARM64 (RISC): 4 instructions", GREEN, "only load and store touch memory",
             (("ldr x0, [a]", "load a", True), ("ldr x1, [b]", "load b", True), ("add x0, x0, x1", "registers only", False),
              ("str x0, [a]", "store a", True)), "fixed 4-byte instructions, simple to decode")):
        cx = x0 + 215
        parts.append(text(cx, 50, title, 15, col, weight="bold"))
        parts.append(text(cx, 70, sub, 11, MUTED, italic=True))
        for i, (ins, what, mem) in enumerate(rows):
            y = 110 + i * 62
            parts.append(card(x0 + 30, y, 230, 42, col, 0.12))
            parts.append(code(x0 + 45, y + 26, ins, TEXT, 13, "start", weight="bold"))
            parts.append(text(x0 + 275, y + 18, what, 11, MUTED, "start", italic=True))
            if mem:
                parts.append(f'<rect x="{x0 + 275}" y="{y + 25}" width="62" height="16" rx="4" fill="{YELLOW}" '
                             f'fill-opacity="0.25" stroke="{YELLOW}"/>')
                parts.append(text(x0 + 306, y + 37, "memory", 10, YELLOW, weight="bold"))
        parts.append(text(cx, 380, foot, 11, MUTED, italic=True))
        if x0 == 15:
            parts.append(text(cx, 396, "so even CISC needs a load first", 11, MUTED, italic=True))
    parts.append(code(450, 430, "a = a + b, both in memory · addresses written symbolically", AMBER_LIGHT, 12))
    return svg(w, h, "\n".join(parts),
               "The same job, a = a + b with both values in memory, on two architectures. x86-64, a CISC design, takes "
               "2 instructions: mov rax, [b] loads b, then add [a], rax reads a, adds and writes a back, because "
               "arithmetic may read and write memory; even so it needs the load first, since no x86 instruction takes "
               "two memory operands. ARM64, a RISC design, takes 4: ldr x0, [a] and ldr x1, [b] load the values, add "
               "x0, x0, x1 works on registers only, and str x0, [a] stores the result; only load and store touch "
               "memory, and every instruction is a fixed 4 bytes. Addresses are written symbolically.")


# anatomy_of_request_response.md ---------------------------------------------------------------------------------
REQ = ("POST /orders HTTP/1.1", "Host: api.example.com", "Authorization: Bearer abc123",
       "Content-Type: application/json", "", '{"product_id": 7, "quantity": 2}')
RES = ("HTTP/1.1 201 Created", "Content-Type: application/json", "Location: /orders/88", "",
       '{"id": 88, "product_id": 7,', ' "quantity": 2, "status": "pending"}')


def message(x, y, lines, parts_spec, col, title):
    out = [text(x + 175, y - 14, title, 14, col, weight="bold")]
    out.append(card(x, y, 350, 30 + len(lines) * 26, col, 0.08))
    for i, s in enumerate(lines):
        out.append(code(x + 16, y + 30 + i * 26, s, TEXT if i else AMBER_LIGHT, 12, "start", weight="bold" if i == 0 else "normal"))
    for a, b, lab, c in parts_spec:
        ya, yb = y + 14 + a * 26, y + 20 + b * 26
        out.append(f'<path d="M{x - 8},{ya} h-8 V{yb} h8" fill="none" stroke="{c}" stroke-width="2"/>')
        out.append(text(x - 24, (ya + yb) / 2 + 4, lab, 11, c, "end", weight="bold"))
    return out


def http_messages():
    w, h = 900, 560
    parts = frame(w, h, "Request and response share one shape: a start line, headers, a blank line, a body")
    parts += message(140, 95, REQ, ((0, 1, "method + path", AMBER_LIGHT), (1, 4, "headers", BLUE),
                                    (5, 6, "body", GREEN)), BLUE, "Request")
    parts += message(140, 345, RES, ((0, 1, "status", AMBER_LIGHT), (1, 3, "headers", BLUE), (4, 6, "body", GREEN)),
                     PURPLE, "Response")
    parts.append(text(505, 95 + 30 + 4 * 26 + 4, "← blank line: headers end here", 11, MUTED, "start", italic=True))
    parts.append(arrow(560, 170, 760, 170, BLUE))
    parts.append(arrow(760, 420, 560, 420, PURPLE))
    parts.append(f'<circle cx="790" cy="295" r="50" fill="url(#glow)"/>')
    parts += box3d(755, 320, 70, 30, 40, "#4a5568", shadow=False)
    parts.append(text(797, 365, "server", 12, TEXT, weight="bold"))
    return svg(w, h, "\n".join(parts),
               "A raw HTTP request and response, side by side with a server. The request: POST /orders HTTP/1.1 is the "
               "method and path; Host: api.example.com, Authorization: Bearer abc123 and Content-Type: "
               "application/json are headers; a blank line ends the headers; the body is {\"product_id\": 7, "
               "\"quantity\": 2}. The response has the same shape: HTTP/1.1 201 Created is the status; Content-Type: "
               "application/json and Location: /orders/88 are headers; then a blank line and the body {\"id\": 88, "
               "\"product_id\": 7, \"quantity\": 2, \"status\": \"pending\"}.")


# authentication_vs_authorization.md -----------------------------------------------------------------------------
def two_gates():
    w, h = 900, 400
    parts = frame(w, h, "Two gates in order: who are you, then may you do this")
    parts.append(f'<circle cx="90" cy="180" r="24" fill="url(#eball)"/>')
    parts.append(text(90, 228, "request with", 11, TEXT))
    parts.append(text(90, 243, "a credential", 11, TEXT))
    for x, t, q, fail, failcol in ((300, "Authentication", "Who are you?", "401 Unauthorized", YELLOW),
                                   (560, "Authorization", "May you do this?", "403 Forbidden", RED)):
        parts.append(f'<rect x="{x - 14}" y="95" width="28" height="170" rx="6" fill="{shade(BLUE, -0.4)}" stroke="{BLUE}" '
                     f'stroke-width="2"/>')
        parts.append(f'<rect x="{x - 14}" y="95" width="28" height="170" rx="6" fill="url(#gloss)"/>')
        parts.append(text(x, 82, t, 13, BLUE, weight="bold"))
        parts.append(text(x + 24, 160, q, 11, MUTED, "start", italic=True))
        parts.append(arrow(x, 268, x, 312, failcol))
        parts.append(card(x - 80, 318, 160, 38, failcol, 0.15))
        parts.append(code(x, 342, fail, failcol, 12, weight="bold"))
    parts.append(text(300, 375, "no or bad credential", 11, MUTED, italic=True))
    parts.append(text(560, 375, "known, but not allowed", 11, MUTED, italic=True))
    parts.append(arrow(118, 180, 280, 180, GREEN))
    parts.append(arrow(318, 180, 540, 180, GREEN))
    parts.append(arrow(578, 180, 720, 180, GREEN))
    parts.append(card(730, 155, 130, 50, GREEN, 0.15))
    parts.append(text(795, 177, "do the work", 12, GREEN, weight="bold"))
    parts.append(code(795, 195, "200 / 201", GREEN, 11))
    return svg(w, h, "\n".join(parts),
               "A request with a credential passes two gates in order. Authentication asks who are you: with no or a "
               "bad credential it stops with 401 Unauthorized. Authorization asks may you do this: a known caller who "
               "is not allowed stops with 403 Forbidden. Past both gates, the server does the work and answers 200 or "
               "201.")


# client_server_request_response.md -------------------------------------------------------------------------------
def roles_trace():
    w, h = 900, 500
    parts = frame(w, h, "Client and server are roles, not machines: your API plays both in one request")
    cols = ((120, "Browser", BLUE), (360, "Your API", AMBER), (600, "Database", PURPLE), (790, "Payments service", TEAL))
    for x, name, col in cols:
        parts.append(card(x - 80, 75, 160, 40, col, 0.15))
        parts.append(text(x, 100, name, 13, col, weight="bold"))
        parts.append(f'<line x1="{x}" y1="117" x2="{x}" y2="455" stroke="{col}" stroke-opacity="0.4" stroke-dasharray="4 5"/>')
    steps = ((120, 360, 150, "1 · GET /orders/88", AMBER, ""), (360, 600, 210, "2 · query order 88", PURPLE, ""),
             (600, 360, 245, "3 · order row", PURPLE, "6 5"), (360, 790, 305, "4 · GET /charges/xyz", TEAL, ""),
             (790, 360, 340, "5 · charge status", TEAL, "6 5"), (360, 120, 400, "6 · 200 OK + JSON", GREEN, "6 5"))
    for xa, xb, y, lab, col, dash in steps:
        parts.append(arrow(xa + (6 if xb > xa else -6), y, xb + (-8 if xb > xa else 8), y, col, dash, 2.5))
        parts.append(code((xa + xb) / 2, y - 8, lab, TEXT, 11))
    parts.append(card(195, 165, 150, 28, AMBER, 0.12))
    parts.append(text(270, 184, "SERVER to the browser", 10, AMBER_LIGHT, weight="bold"))
    parts.append(card(205, 288, 140, 28, TEAL, 0.12))
    parts.append(text(275, 307, "CLIENT to payments", 10, TEAL, weight="bold"))
    parts.append(text(360, 180 - 10, "", 10, MUTED))
    parts.append(text(120, 430, "render the order", 11, MUTED, italic=True))
    parts.append(text(372, 180, "authenticate, authorize", 11, MUTED, "start", italic=True))
    return svg(w, h, "\n".join(parts),
               "One request traced across four actors: the browser, your API, the database and a payments service. "
               "1, the browser sends GET /orders/88 to your API, which authenticates and authorizes it: your API is the "
               "server to the browser. 2 and 3, your API queries the database for order 88 and gets the row. 4 and 5, "
               "your API calls GET /charges/xyz on the payments service and gets the charge status: now your API is the "
               "client. 6, your API answers the browser with 200 OK and JSON, and the browser renders the order.")


# http_statelessness.md -------------------------------------------------------------------------------------------
def servers(parts, y=230):
    for x, lab in ((470, "Server 1"), (690, "Server 2")):
        parts += box3d(x - 55, y + 25, 110, 34, 38, "#4a5568")
        parts.append(text(x + 8, y - 8, lab, 12, TEXT, weight="bold"))


def sessions():
    w, h = 900, 460
    parts = frame(w, h, "Sessions: the server side keeps the memory, in a store every server shares")
    parts.append(f'<circle cx="110" cy="230" r="26" fill="url(#eball)"/>')
    parts.append(text(110, 280, "Client", 13, TEXT, weight="bold"))
    parts.append(code(110, 298, "cookie: sid=7f3a…", AMBER_LIGHT, 11))
    servers(parts)
    parts += box3d(530, 410, 100, 34, 30, shade(PURPLE, -0.4))
    parts.append(text(520, 400, "Session store", 12, PURPLE, "end", weight="bold"))
    parts.append(code(588, 432, "7f3a… → user 42", TEXT, 11))
    parts.append(arrow(140, 205, 405, 205, BLUE, wdt=2.5))
    parts.append(code(270, 196, "1 · POST /login", BLUE, 11))
    parts.append(arrow(470, 262, 560, 372, BLUE, wdt=2.5))
    parts.append(text(470, 330, "2 · store the session", 11, BLUE, "end", italic=True))
    parts.append(curve("M405,245 C300,270 200,262 140,248", BLUE, wdt=2.5))
    parts.append(code(270, 282, "3 · Set-Cookie: sid", BLUE, 11))
    parts.append(curve("M130,200 C250,90 600,90 680,185", GREEN, wdt=2.5))
    parts.append(code(420, 112, "4 · GET /orders + cookie (lands on another server)", GREEN, 11))
    parts.append(arrow(690, 262, 620, 372, GREEN, wdt=2.5))
    parts.append(text(700, 330, "5 · look it up", 11, GREEN, "start", weight="bold"))
    parts.append(text(700, 346, "every request, every server", 11, MUTED, "start", italic=True))
    parts.append(text(780, 420, "revoke: delete the record", 11, GREEN, weight="bold"))
    return svg(w, h, "\n".join(parts),
               "Sessions. 1, the client posts to /login on Server 1. 2, the server stores a session record in a shared "
               "session store, mapping 7f3a… to user 42. 3, the client receives a cookie with the session ID. 4, its "
               "next request, GET /orders with the cookie, lands on Server 2. 5, that server looks the session up in "
               "the shared store: a lookup on every request, at every server. Revoking access means deleting the "
               "record.")


def tokens():
    w, h = 900, 460
    parts = frame(w, h, "Tokens: the client carries the memory, signed so it can't be forged")
    parts.append(f'<circle cx="110" cy="230" r="26" fill="url(#eball)"/>')
    parts.append(text(110, 280, "Client", 13, TEXT, weight="bold"))
    parts.append(code(110, 298, "token: {user 42} + signature", AMBER_LIGHT, 11))
    servers(parts)
    parts.append(arrow(140, 205, 405, 205, BLUE, wdt=2.5))
    parts.append(code(270, 196, "1 · POST /login", BLUE, 11))
    parts.append(text(470, 300, "2 · signs with the", 11, BLUE, italic=True))
    parts.append(text(470, 316, "private key", 11, BLUE, weight="bold"))
    parts.append(curve("M405,245 C300,270 200,262 140,248", BLUE, wdt=2.5))
    parts.append(code(270, 282, "3 · token", BLUE, 11))
    parts.append(curve("M130,200 C250,90 600,90 680,185", GREEN, wdt=2.5))
    parts.append(code(420, 112, "4 · GET /orders + token (lands on another server)", GREEN, 11))
    parts.append(text(690, 300, "5 · checks the signature", 11, GREEN, weight="bold"))
    parts.append(text(690, 316, "with the public key", 11, GREEN, weight="bold"))
    parts.append(text(690, 332, "(fetched once from JWKS)", 11, MUTED, italic=True))
    parts.append(f'<rect x="480" y="372" width="300" height="56" rx="10" fill="none" stroke="#4a5568" stroke-dasharray="6 5"/>')
    parts.append(text(630, 395, "no store, no lookup", 12, MUTED, weight="bold"))
    parts.append(text(630, 414, "but revoking before expiry needs a blocklist", 11, RED, italic=True))
    return svg(w, h, "\n".join(parts),
               "Tokens. 1, the client posts to /login on Server 1. 2, the server signs a token containing the user's "
               "identity with its private key. 3, the client stores the token. 4, its next request, GET /orders with "
               "the token, lands on Server 2. 5, that server checks the signature with the issuer's public key, "
               "fetched once from a JWKS endpoint, with no store and no lookup. The catch: revoking a token before it "
               "expires needs a blocklist.")


# public_key_cryptography.md --------------------------------------------------------------------------------------
def diffie_hellman():
    p, g, a, b = 23, 5, 6, 15
    A, B = pow(g, a, p), pow(g, b, p)
    sa, sb = pow(B, a, p), pow(A, b, p)
    assert sa == sb
    w, h = 900, 500
    parts = frame(w, h, "Diffie-Hellman: a shared secret built in public, with Eve watching every message")
    for x, name, col in ((150, "Alice", BLUE), (450, "In public (Eve sees this)", RED), (750, "Bob", GREEN)):
        parts.append(text(x, 92, name, 14, col, weight="bold"))
    parts.append(f'<rect x="330" y="105" width="240" height="330" rx="12" fill="{RED}" fill-opacity="0.06" '
                 f'stroke="{RED}" stroke-opacity="0.5" stroke-dasharray="6 5"/>')
    parts.append(code(450, 135, f"p = {p}, g = {g}", TEXT, 13, weight="bold"))
    parts.append(text(450, 153, "agreed openly", 11, MUTED, italic=True))
    for x, who, sec, pub, col in ((150, "a", a, A, BLUE), (750, "b", b, B, GREEN)):
        parts.append(card(x - 110, 115, 220, 60, YELLOW, 0.12))
        parts.append(text(x, 136, "secret, never sent", 11, YELLOW, italic=True))
        parts.append(code(x, 160, f"{who} = {sec}", YELLOW, 15, weight="bold"))
        parts.append(code(x, 215, f"{g}^{sec} mod {p} = {pub}", TEXT, 13))
    parts.append(arrow(240, 225, 400, 245, BLUE, wdt=2.5))
    parts.append(code(450, 250, f"A = {A}", BLUE, 14, weight="bold"))
    parts.append(arrow(660, 225, 500, 285, GREEN, wdt=2.5))
    parts.append(code(450, 290, f"B = {B}", GREEN, 14, weight="bold"))
    parts.append(arrow(405, 290, 240, 330, GREEN, "5 4", 2))
    parts.append(arrow(495, 250, 660, 330, BLUE, "5 4", 2))
    parts.append(code(150, 345, f"{B}^{a} mod {p} = {sa}", TEXT, 13))
    parts.append(code(750, 345, f"{A}^{b} mod {p} = {sb}", TEXT, 13))
    for x in (150, 750):
        parts.append(f'<circle cx="{x}" cy="400" r="34" fill="url(#glow)"/>')
        parts.append(card(x - 80, 380, 160, 40, AMBER, 0.2))
        parts.append(code(x, 406, f"shared: {sa}", AMBER_LIGHT, 15, weight="bold"))
    parts.append(text(450, 340, "Eve has p, g, 8 and 19.", 11, TEXT))
    parts.append(text(450, 360, "To get a she must solve", 11, TEXT))
    parts.append(code(450, 380, f"{g}^a mod {p} = {A}", RED, 12, weight="bold"))
    parts.append(text(450, 400, "the discrete log: easy here,", 11, MUTED, italic=True))
    parts.append(text(450, 416, "hopeless at 2048 bits", 11, MUTED, italic=True))
    parts.append(text(w / 2, 470, "Both sides land on the same number, because (gᵇ)ᵃ = (gᵃ)ᵇ.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               f"Diffie-Hellman with toy numbers. Alice and Bob openly agree p = {p} and g = {g}. Alice picks the secret "
               f"a = {a} and sends A = {g} to the {a} mod {p} = {A}; Bob picks the secret b = {b} and sends B = {g} to "
               f"the {b} mod {p} = {B}. Alice computes {B} to the {a} mod {p} = {sa}; Bob computes {A} to the {b} mod "
               f"{p} = {sb}: both hold the shared secret {sa}, because g to the b to the a equals g to the a to the b. "
               f"Eve sees p, g, {A} and {B}; to get a she must solve {g} to the a mod {p} = {A}, the discrete "
               f"logarithm, easy at this size and hopeless at 2048 bits.")


FIGURES = {
    "operating_system_basics": {"syscall.svg": syscall},
    "os_scheduler": {"cfs_pick.svg": cfs_pick},
    "processes_and_threads": {"context_switch.svg": context_switch},
    "x86_arm_risc": {"cisc_risc.svg": cisc_risc},
    "anatomy_of_request_response": {"messages.svg": http_messages},
    "authentication_vs_authorization": {"two_gates.svg": two_gates},
    "client_server_request_response": {"roles_trace.svg": roles_trace},
    "http_statelessness": {"sessions.svg": sessions, "tokens.svg": tokens},
    "public_key_cryptography": {"diffie_hellman.svg": diffie_hellman},
}

if __name__ == "__main__":
    for folder, figs in FIGURES.items():
        render_all(figs, IMG / folder)
