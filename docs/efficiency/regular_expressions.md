---
date: "2025-11-21 22:09"
title: "How Regex Engines Work: Backtracking, NFA & ReDoS"
description: How regex engines compile patterns to automata, why backtracking causes production outages, and what regular expressions fundamentally cannot match.
---
# Regular Expressions: The Formal Model

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [Languages & Parsing](../essentials/regular_expressions.md){: .pathway-pill } [Debugging With Nothing But a Terminal](https://bradpenney.io/pathways/nothing-but-a-terminal){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-file-tree: __Languages & Parsing__ — step 3 of 5

        ---

        ← [Finite State Machines (FSMs)](finite_state_machines.md) · **you are here** · [How Parsers Work](how_parsers_work.md) →

        [Start the deep dive →](../essentials/regular_expressions.md)

    -   :material-console: __Debugging With Nothing But a Terminal__ — step 6 of 19

        ---

        ← [Regular Expressions for SREs](https://tools.bradpenney.io/essentials/regex_for_sres/) · **you are here** · [Seeing API Traffic: `curl -v` and the Network Tab](https://tools.bradpenney.io/essentials/web/inspecting_http_traffic/) →

        [Start the pathway →](https://bradpenney.io/pathways/nothing-but-a-terminal)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Regex syntax is everyday knowledge: `\d+` matches digits and `.*` matches anything. Two questions it can't answer are "why did that regex take down the server?" and "why can't a regex match balanced parentheses?" No syntax guide answers either.

**This is the theory behind the tool.**

How regex engines work explains regular expression denial of service (ReDoS), why some engines are faster than others, why backreferences are controversial, and why a regex-based HTML parser is formally broken. This page follows a pattern from compilation to automaton, compares the two engine architectures, shows where backtracking explodes, and ends at the hard boundary where a parser takes over. It assumes regex syntax; for a refresher, start with [Regular Expressions](../essentials/regular_expressions.md).

!!! info "Learning Objectives"

    By the end of this article, you'll be able to:

    - Explain how Thompson's construction compiles a regex pattern into an NFA
    - Distinguish DFA engines (guaranteed $O(n)$) from NFA/backtracking engines and their practical tradeoffs
    - Identify patterns vulnerable to catastrophic backtracking and explain the mechanism (ReDoS)
    - Explain why backreferences make regex non-regular — and what that means for engine design
    - Know when regex cannot solve a problem and why a parser is the correct tool instead

## Where You Might Have Seen This

These are the situations where the formal model matters:

- **ReDoS advisories and outages:** vulnerability reports filed under CWE-1333 (inefficient regular expression complexity), and incidents like Cloudflare's 2019 outage, trace back to the backtracking model described here: the pattern's structure, combined with the engine's strategy, makes matching time explode
- **RE2 vs `re`:** Google's RE2 library guarantees matching in time linear in the input by running the pattern as an automaton; Python's `re` module uses backtracking and can be exponential on adversarial input
- **regex101's debugger:** for backtracking flavors, it counts and replays every step the engine takes, which makes catastrophic backtracking visible
- **"You can't parse HTML with regex":** a formal result about what regular languages can and cannot express
- **Database regex performance:** PostgreSQL's `~` operator and MySQL's `REGEXP` (ICU since MySQL 8.0) run on different engines with different performance characteristics

## Why This Matters for Production Code

Three production consequences follow from the formal model:

=== ":material-alert: The ReDoS Mechanism"

    In July 2019, a new rule in Cloudflare's web application firewall (WAF) contained a regex that drove CPU usage to 100% on machines across its network, and traffic dropped for 27 minutes. The pattern (containing `.*(?:.*=.*)`) backtracked excessively: its runtime grew polynomially with input length, which at Cloudflare's traffic was enough.

    The code running the regex had no bug; the cost came from the pattern's structure interacting with the backtracking engine. The same mechanism caused [Stack Overflow's 2016 outage](https://stackstatus.tumblr.com/post/147710624694/outage-postmortem-july-20-2016) and is tracked as a vulnerability class (CWE-1333).

=== ":material-speedometer: Engine Choice Has Consequences"

    Installing `google-re2` in Python or reaching for Rust's `regex` crate trades away backtracking features for a linear-time guarantee. That trade-off only makes sense with a picture of what the backtracking engine is doing, and when it becomes dangerous.

    High-traffic input validation (URL routing, request filtering, log parsing) benefits from automaton engines. Extraction that needs backreferences or lookaround requires a backtracking engine.

=== ":material-code-not-equal-variant: The Hard Limits Are Real"

    Balanced parentheses, matching XML tags at arbitrary nesting depth, a string with equal numbers of `a`s and `b`s: none of these are regular languages. No regular expression can handle them correctly for all inputs, and knowing why says when to stop reaching for regex and start reaching for a parser.

## From Pattern to Automaton

`re.compile(r'\d+')` doesn't make the engine interpret the pattern character by character at match time. It *compiles* the pattern to an internal program first, and in the automaton view that program is a state machine.

The compilation pipeline:

| Stage | Operation | Output |
|:------|:----------|:-------|
| 1 | Parse the regex | Syntax tree |
| 2 | Thompson's construction | NFA |
| 3 | Subset construction *(optional, often lazy)* | DFA |
| 4 | Execute against input | Match / No match |

**Thompson's construction** (Ken Thompson, 1968) converts a regex to an NFA systematically: each regex operator maps to a small NFA fragment, and the fragments compose into a larger machine:

| Regex | NFA structure |
|:------|:-------------|
| `a` | Two states, one transition labeled `a` |
| <code>a&#124;b</code> | Split state with two paths, both joining at end |
| `ab` | Chain: state for `a` → state for `b` |
| `a*` | Loop: `a` transition back to same state, epsilon path to exit |

The regex `ab*c` compiles to this automaton:

<figure markdown>
![The regex ab*c as an automaton: S0 moves to S1 on a, S1 loops on b zero or more times, and S1 moves to the accepting state S2 on c. Traces: ac visits S0, S1, S2 and matches; abbbc loops three times in S1 and matches; abd gets stuck in S1 because there is no arrow for d, so it does not match.](../images/regular_expressions/automaton.svg){ width="900" }
<figcaption>Every regex compiles to a machine like this. The star became a loop; a missing arrow means no match.</figcaption>
</figure>

- S0 → S1 on `a` (must see exactly one `a`)
- S1 → S1 on `b` (loop: zero or more `b`s)
- S1 → S2 on `c` (exit loop, accept)

Complex patterns are built by composing these fragments. Every regular expression in the formal sense has an equivalent state machine; the features that don't (backreferences) are the subject of a later section.

## Two Engine Architectures

[DFAs and NFAs differ](finite_state_machines.md#deterministic-vs-non-deterministic) in whether the machine has one possible next state or several. Real regex engines run the automaton in one of two ways, and the choice has concrete consequences for every regex in production.

### DFA Engines

DFA engines never backtrack. They either convert the NFA to a DFA (often lazily, building DFA states only as the input reaches them) or simulate the NFA by tracking the whole *set* of states it could be in. Either way, each input character is processed once: time is linear in the input, $O(m \cdot n)$ at worst for a pattern of size $m$ and input of length $n$, whatever the pattern. Strictly these are *automaton* engines, since several use NFA simulation, but "DFA engine" is the common name.

**Common DFA engines:** Google's RE2, Rust's `regex` crate, Go's `regexp` package, and GNU `grep` for patterns without backreferences (it falls back to backtracking when a pattern uses them)

| Property | Value |
|:---------|:------|
| Time complexity | Linear in the input, always |
| ReDoS vulnerable | No |
| Backreferences (`\1`) | Not supported |
| Lookahead and lookbehind | Not supported |

### NFA/Backtracking Engines

Backtracking engines explore the NFA one path at a time. When the engine reaches a choice point (<code>a&#124;b</code>, or a quantifier like `a+`), it tries one path; if that path fails, it backs up and tries the next.

**Common NFA/backtracking engines:** Python's `re`, JavaScript, Java, PHP (`preg_*`), Ruby, Perl, most "standard" regex engines

| Property | Value |
|:---------|:------|
| Time complexity | Usually linear in practice, exponential in the worst case |
| ReDoS vulnerable | Yes |
| Backreferences (`\1`) | Supported |
| Complex lookahead/lookbehind | Supported |

### Choosing an Engine in Practice

The engine is a library choice, not a language choice. Here's what each major language provides by default, and how to opt into linear-time matching when it matters:

=== ":material-language-python: Python"

    ```python title="NFA vs DFA Engine in Python" linenums="1"
    import re    # Built-in: NFA/backtracking engine
    import re2   # Alternative: DFA engine (pip install google-re2)

    # NFA engine — backreferences work, but can be exponential
    nfa = re.compile(r'(\w+) \1')          # matches "the the", "error error"
    # re.compile(r'(a+)+b')               # unsafe on adversarial input

    # DFA engine — guaranteed O(n), no ReDoS risk
    dfa = re2.compile(r'\w+')             # safe at any scale
    # re2.compile(r'(\w+) \1')            # raises error: backreferences unsupported
    ```

=== ":material-language-javascript: JavaScript"

    ```javascript title="NFA vs DFA Engine in JavaScript" linenums="1"
    // Built-in RegExp: NFA/backtracking engine
    const nfa = /(\w+) \1/;              // backreferences supported
    // /^(a+)+$/.test('aaaaaaaaac');      // dangerous — can hang

    // RE2 library: DFA engine (npm install re2)
    const RE2 = require('re2');
    const dfa = new RE2('\\w+');          // guaranteed O(n)
    // new RE2('(\\w+) \\1');             // throws: backreferences unsupported
    ```

=== ":material-language-go: Go"

    ```go title="DFA Engine in Go" linenums="1"
    package main

    import "regexp"

    func main() {
        // Go's regexp package is RE2-style by design: linear time guaranteed
        pattern := regexp.MustCompile(`\w+`)
        match := pattern.FindString("hello world")
        _ = match

        // Go intentionally excludes backreferences to eliminate ReDoS
        // regexp.MustCompile(`(\w+) \1`)  // syntax error: invalid escape sequence
    }
    ```

=== ":material-language-rust: Rust"

    ```rust title="DFA vs NFA Engine in Rust" linenums="1"
    use regex::Regex;            // Default: DFA-based, O(n) guaranteed
    // use fancy_regex::Regex;   // Alternative: backtracking, supports backreferences

    fn main() {
        // Linear-time engine: safe for high-volume or user-controlled input
        let dfa = Regex::new(r"\w+").unwrap();
        let found = dfa.find("hello world");

        // For backreferences, use fancy-regex (adds backtracking)
        // let nfa = fancy_regex::Regex::new(r"(\w+) \1").unwrap();
    }
    ```

=== ":material-language-java: Java"

    ```java title="NFA Engine in Java (and RE2/J Alternative)" linenums="1"
    import java.util.regex.*;
    // import com.google.re2j.*;  // RE2/J: DFA engine (add to build.gradle)

    public class RegexEngines {
        public static void main(String[] args) {
            // Built-in java.util.regex: NFA/backtracking — can be exponential
            Pattern nfa = Pattern.compile("\\w+");
            Matcher m = nfa.matcher("hello world");

            // RE2/J: DFA-based, O(n) guaranteed
            // com.google.re2j.Pattern dfa = com.google.re2j.Pattern.compile("\\w+");
        }
    }
    ```

=== ":material-language-cpp: C++"

    ```cpp title="NFA vs DFA Engine in C++" linenums="1"
    #include <regex>      // Standard library: NFA/backtracking
    #include <re2/re2.h>  // RE2 library: DFA engine (safer for production)

    int main() {
        // std::regex: NFA/backtracking — vulnerable to ReDoS on adversarial input
        std::regex nfa("\\w+");

        // RE2: DFA engine — O(n) guaranteed, no backreferences
        RE2 dfa("\\w+");
        bool matched = RE2::FullMatch("hello", dfa);
        return 0;
    }
    ```

## Backreferences Break the Model

A result that surprises many engineers: **backreferences make regex non-regular.**

Consider the pattern `(\w+) \1`: any word followed by a space and the same word. It matches "the the" and "error error" but not "the cat". The language it describes ("a word, a space, the same word") cannot be recognized by any finite automaton.

Why? To evaluate `\1`, the engine must remember the exact text captured by Group 1. That text could be any length. A finite state machine (FSM) has no memory beyond its current state: it can track which state it's in, but not what characters it previously matched. Backreferences require unbounded memory, which puts them outside the class of regular languages entirely.

This has practical implications:

- **DFA engines don't support `\1`:** supporting it would mean abandoning the linear-time architecture
- **Backtracking engines support `\1`,** but can be slow when patterns combine backreferences with quantifiers (in general, matching with backreferences is NP-hard)
- A pattern like `(\w+)\s+\1` uses a feature that makes the "regex" more than a regular expression

The same argument applies to any backreference: `\2`, `\3`, and named captures all step outside the formal regular language model.

## Why Backtracking Blows Up

Backtracking is the strategy that makes backreferences and lookaround possible, and it's also what exposes a pattern to exponential blowup on adversarial input.

The classic case is the pattern `(a+)+b` against `aaaaaaaaac` (many a's, ending in something that's not `b`):

The outer `+` can match 1, 2, 3, ... times. Each time, the inner `a+` can consume 1, 2, ... remaining a's. When the overall match fails on `c`, the engine backtracks through every possible way to partition the a's among the outer repetitions.

For $n$ a's, there are $2^{n-1}$ partitions to try (from the first starting position alone):

| Input | Backtracks attempted |
|:------|:---------------------|
| 5 a's + `c` | 16 |
| 10 a's + `c` | 512 |
| 20 a's + `c` | 524,288 |
| 30 a's + `c` | ~500 million |
| 40 a's + `c` | ~500 billion |

A request with 40 adversarial characters can pin a server thread for hours. (Measured with Python's `re`, each extra `a` roughly doubles the time.)

**Why the fix works:**

```text
(a+)+b    →    a+b
```

With a single `a+`, there's only one way to match the a's. The engine reaches `c`, sees the `b` doesn't match, and gives up on that starting position without any partitions to revisit.

**The general rule:** nested quantifiers over the same characters, and alternatives that can match the same text (<code>(a&#124;aa)+</code>), create exponentially many ways to match. Flatten them. Overlapping quantifiers that aren't nested, like `.*=.*`, cost polynomial time rather than exponential, which is still enough to cause an outage at scale.

## Lookahead and Lookbehind

Lookahead (`(?=...)`) and lookbehind (`(?<=...)`) are **zero-width assertions**: they check a condition at the current position without consuming input characters.

Unlike backreferences, lookaround doesn't take a pattern outside the regular languages in theory (regular languages are closed under the operations involved). In practice it requires the engine to run a second match at the assertion point, which doesn't fit the single-pass, linear-time design, so support splits along engine lines:

| Feature | DFA engines (RE2, Go, Rust `regex`) | Backtracking engines |
|:--------|:------------|:------------|
| Positive lookahead `(?=...)` | Not supported | Supported |
| Negative lookahead `(?!...)` | Not supported | Supported |
| Fixed-length lookbehind `(?<=abc)` | Not supported | Supported |
| Variable-length lookbehind `(?<=\w+)` | Not supported | Engine-specific |

Variable-length lookbehind varies most. JavaScript (since ES2018) and .NET allow any lookbehind; Java allows one with a bounded maximum length; Python's built-in `re` requires every lookbehind to be fixed-width (even `(?<=ab|c)` is rejected: "look-behind requires fixed-width pattern"), while the third-party [`regex`](https://pypi.org/project/regex/) module allows variable width.

## The Practical Boundary

The choice of tool follows from what the pattern needs:

| What you need to match | Right tool |
|:-----------------------|:-----------|
| Patterns on untrusted or high-volume input | DFA engine (RE2, Rust `regex`, Go `regexp`) |
| Capture groups, substitution | Either: RE2, Go, and Rust support both |
| Backreferences (`\1`), lookaround | Backtracking engine only |
| Balanced parentheses | Parser — regex cannot do this |
| Nested structures (HTML, XML) | Parser — regex cannot do this |
| Equal counts (`aⁿbⁿ`) | Parser — regex cannot do this |
| Programming language syntax | Parser — regex cannot do this |

The [FSM article](finite_state_machines.md#what-fsms-cannot-do) covers why FSMs, and therefore regular expressions, cannot handle nested or counting problems. When you hit that boundary, the tool you reach for is a [parser](how_parsers_work.md).

## Technical Interview Context

The formal model of regex engines is relevant in security-focused interviews and in systems discussions about high-throughput input processing.

??? question "What is ReDoS and how do you prevent it?"

    Regular expression denial of service exploits catastrophic backtracking in backtracking engines. Nested quantifiers over the same characters (like `(a+)+`) create exponential backtracking on adversarial input. Prevention: flatten nested quantifiers, switch to a linear-time engine (RE2, Rust's `regex` crate), cap input length, and, where the engine offers it, set a match timeout (.NET, and Java via an interruptible input wrapper).

??? question "Why is `re2` safer than Python's `re`?"

    RE2 runs patterns as automata, with matching time linear in the input regardless of the pattern. Python's `re` uses backtracking and can exhibit exponential runtime on crafted input, making it exploitable if the pattern accepts user-controlled input.

??? question "What's the difference between an NFA and a DFA?"

    Both are finite automata, and they recognize exactly the same languages. An NFA can be in several states at once; a DFA has exactly one state at each step, which makes it fast to run but can make it exponentially larger. Neither can express backreferences: engines that support `\1` do so by backtracking, which steps outside the automaton model, not because NFAs are more powerful.

??? question "Can regex match balanced parentheses?"

    Not with a regular expression in the formal sense. Balanced parentheses require counting to arbitrary depth, which requires unbounded memory, and finite automata have no memory beyond their current state, so the problem is outside the regular languages and calls for a parser. (PCRE's recursive patterns can match it, which shows they've stopped being regular expressions.)

## Practice Problems

??? question "Practice Problem 1: Engine Selection"

    You're building an API gateway that validates incoming URLs against an allow-list pattern: `^/api/v\d+/[a-z]+$`. The gateway handles 50,000 requests per second. You have two library choices: one using a DFA engine, one using backtracking.

    Which do you choose and why?

    ??? tip "Solution"

        **DFA engine.** The pattern contains no backreferences or lookaround, so both engines produce correct results. At 50,000 requests per second, the linear-time guarantee matters, and it removes the ReDoS risk if the pattern ever gets extended. The backtracking engine offers no benefit for this problem.

??? question "Practice Problem 2: Identify the ReDoS Risk"

    Which of these patterns is vulnerable to catastrophic backtracking? Why?

    a. `^\d+$`

    b. `^(a|aa)+$`

    c. `^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$`

    ??? tip "Solution"

        **b.** <code>^(a&#124;aa)+$</code> is vulnerable. At each position the engine can match `a` or `aa`, so a run of a's can be split in exponentially many ways (the count grows like the Fibonacci numbers). Against `aaaa...x` (many a's, ending in something that fails `$`), the engine tries every split; in Python, each two extra a's roughly multiply the time by 2.6.

        **a.** `^\d+$` is safe: a single quantifier, no choice points.

        **c.** The email regex is *not* exponential. Its quantified pieces are separated by literals (`@` and `\.`) that pin down most choices, and with the `^` anchor Python matches adversarial input in linear time. Its domain and top-level-domain pieces do overlap, so the cost is polynomial in bad cases: searched *without* the `^` anchor, an 8,000-character string with no `@` took about 0.12 seconds in Python, and each doubling of the length quadrupled the time. That's quadratic, not exponential, but quadratic was enough for Cloudflare.

??? question "Practice Problem 3: Regular or Not?"

    For each language, decide: regular (expressible by pure regex without backreferences), or not regular?

    a. "All strings where the number of `0`s is divisible by 3"

    b. "All strings of the form `ww` — a string followed by itself"

    c. "All valid IPv4 addresses (four octets 0–255)"

    ??? tip "Solution"

        **a. Regular.** The count of `0`s modulo 3 can be tracked with three states (remainder 0, 1, 2), the same remainder idea as the binary-divisibility machine in [Finite State Machines](finite_state_machines.md). No unbounded memory is needed.

        **b. Not regular.** Matching `ww` requires remembering the exact string `w`, which could be arbitrarily long. This is the same class of problem as backreferences, and no FSM can solve it.

        **c. Regular.** Every finite language is regular, and each octet is bounded (0–255), so a finite regex exists. Each octet is bounded (0–255), so you can write a finite regex for it. In practice, the pattern (`(?:25[0-5]|2[0-4]\d|[01]?\d\d?)` per octet) is complex enough that parsing and range-checking in code is more readable and maintainable.

## Key Takeaways

| Concept | What to Remember |
|:--------|:-----------------|
| Thompson's construction | Every regular expression compiles to an NFA; each operator maps to a small NFA fragment |
| DFA engines | Linear time always; no backreferences or lookaround (RE2, Rust `regex`, Go `regexp`) |
| Backtracking engines | Flexible, supports `\1` and lookaround; can be exponential (Python `re`, JS, Java) |
| Catastrophic backtracking | Nested quantifiers → exponential choice points → ReDoS |
| Backreferences are non-regular | `\1` requires unbounded memory; no DFA can support it |
| Lookahead/lookbehind | Zero-width assertions; variable-length lookbehind is engine-specific |
| The hard boundary | Nested structures and counting problems require a parser, not regex |

## What's Next

- **[How Parsers Work](how_parsers_work.md)** — the tool for everything past the regular-language boundary: grammars, the stack, and how nested structure becomes a tree.
- **[Seeing API Traffic: curl -v and the Network Tab](https://tools.bradpenney.io/essentials/web/inspecting_http_traffic/)** — back in the terminal: reading the actual request and response on the wire.

## Further Reading

**On This Site**

- [Regular Expressions](../essentials/regular_expressions.md) — Syntax reference: patterns, quantifiers, groups, flags, and practical patterns
- [Finite State Machines](finite_state_machines.md) — The automaton theory this article builds on
- [How Parsers Work](how_parsers_work.md) — The tool you reach for when regex isn't enough

**External**

- [*Regular Expression Matching Can Be Simple And Fast*](https://swtch.com/~rsc/regexp/regexp1.html) by Russ Cox — the technical argument for automaton engines and why RE2 exists
- [Cloudflare Outage Post-Mortem](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/) — the 2019 ReDoS incident, explained in detail by Cloudflare's engineering team

---

Regular expressions look like a simple text-processing tool, and they are, until a pattern meets the backtracking engine on adversarial input, or until the job requires counting or nesting. The backtracking model makes them dangerous in one direction; the regular language boundary makes them wrong in another. Knowing which category your problem falls into is what separates engineers who reach for regex reflexively from engineers who reach for it deliberately.
