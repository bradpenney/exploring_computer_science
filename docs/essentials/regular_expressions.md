---
date: "2026-02-27 08:27"
title: "Regular Expressions: The Complete Syntax Reference"
description: The complete practical reference for writing and reading regex in production code — character classes, quantifiers, groups, flags, and common pitfalls.
---
# Regular Expressions

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [Languages & Parsing](regular_expressions.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-file-tree: __Languages & Parsing__ — step 1 of 5

        ---

        ← *(first step)* · **you are here** · [Finite State Machines (FSMs)](../efficiency/finite_state_machines.md) →

        [Start the deep dive →](regular_expressions.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Regex gets copied from Stack Overflow constantly. `^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$` gets pasted into a validator without anyone reading it. IDE find-and-replace in regex mode raises the same recurring question: why does `.` suddenly match everything?

**This is the reference that makes those patterns readable.**

Regular expressions (regex) are a pattern language for matching, extracting, and transforming text. Using them and having a complete mental model of them are different things. This page builds that model in order: the building blocks, quantifiers, groups and backreferences, anchors, lookaround, flags in six languages, practical patterns, and the pitfalls that cause incidents.

!!! info "Learning Objectives"

    By the end of this article, you'll be able to:

    - Read and write regex patterns using literals, metacharacters, quantifiers, and groups
    - Use capturing groups and backreferences to extract and transform text
    - Apply flags to modify matching behavior across Python, JavaScript, Go, and other languages
    - Recognize the common pitfalls: catastrophic backtracking, missing anchors, and escaped characters
    - Know when regex is the right tool and when to reach for a parser instead

## Where You Might Have Seen This

Regex appears throughout a working engineer's day:

- **`grep` and command-line tools:** `grep -E 'ERROR|FATAL' app.log` is regex pattern matching
- **IDE (integrated development environment) find-and-replace:** VS Code and IntelliJ's regex mode use this syntax
- **Input validation:** email, phone, and postal code validators in web forms
- **Log parsing:** extracting timestamps, log levels, and messages from structured log output
- **URL routing:** Django, Express, and Rails compile route patterns into regexes or regex-like matchers
- **`sed`, `awk`, `perl -pe`:** transforming text on the command line
- **Database queries:** `WHERE column REGEXP 'pattern'` in MySQL; `~` in PostgreSQL

## Why This Matters for Production Code

Regex earns its place in four kinds of production work, and the fourth is a way it causes outages:

=== ":material-magnify: Log Analysis"

    Most incident investigations involve searching logs. The pattern `grep -E '\[ERROR\].*request_id=abc123' app.log` replaces 50 lines of string splitting and loop logic. Log shipping pipelines like Logstash and Fluentd use regex-based pattern matching to extract structured fields from unstructured log lines.

=== ":material-shield-check: Input Validation"

    Email addresses, phone numbers, postal codes: every input your API accepts needs format validation. Regex encodes such rules declaratively: `^(?=.*\d)(?=.*[a-zA-Z]).{8,}$` expresses a whole composition rule in one pattern. (It's a syntax example, not a recommendation: current guidance, [NIST SP 800-63B](https://pages.nist.gov/800-63-4/sp800-63b.html), favors a minimum length and a check against breached passwords over composition rules.)

    Use regex for *format* validation (does this look like an email?), not *semantic* validation (is this email address real?). Send a confirmation email for that.

=== ":material-transfer: Data Transformation"

    Extract-transform-load (ETL) pipelines, data migrations, and API normalization involve transforming text. Capturing groups extract structured data from unstructured input: timestamps from log entries, reformatted phone numbers, normalized addresses from multiple source formats.

=== ":material-alert: ReDoS Vulnerabilities"

    Patterns with nested quantifiers like `(a+)+` can trigger catastrophic backtracking: exponential runtime against adversarial input, the basis of regular expression denial of service (ReDoS). Backtracking regexes have caused real outages, including [Stack Overflow in 2016](https://stackstatus.tumblr.com/post/147710624694/outage-postmortem-july-20-2016) and [Cloudflare in 2019](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/).

    The practical fix: avoid nested quantifiers. For the theory of *why* this happens (how regex engines compile to automata, and where the explosion comes from), see [Regular Expressions: The Formal Model](../efficiency/regular_expressions.md).

## What is a Regular Expression?

A regular expression is a pattern that describes a set of strings. Instead of listing every valid string, you describe the *rules* for what makes a string valid.

```text title="Email Address Pattern" linenums="1"
^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$
```

That pattern matches most everyday email addresses (not every address the standard allows). The sections below build up everything needed to read it.

## Basic Building Blocks

Every pattern is built from four kinds of pieces: literals, metacharacters, character classes, and shorthand classes.

### Literal Characters

Most characters match themselves:

| Pattern | Matches |
|:--------|:--------|
| `cat` | "cat" |
| `hello` | "hello" |
| `123` | "123" |

### Metacharacters

Some characters have special meaning:

| Character | Meaning | Example | Matches |
|:----------|:--------|:--------|:--------|
| `.` | Any single character | `c.t` | "cat", "cot", "c9t" |
| `^` | Start of string | `^hello` | "hello world" (at start) |
| `$` | End of string | `world$` | "hello world" (at end) |
| `\` | Escape special char | `\.` | literal "." |

### Character Classes

Match one character from a set:

| Pattern | Meaning | Matches |
|:--------|:--------|:--------|
| `[aeiou]` | Any vowel | "a", "e", "i", "o", "u" |
| `[0-9]` | Any digit | "0" through "9" |
| `[a-zA-Z]` | Any letter | "a"–"z", "A"–"Z" |
| `[^0-9]` | NOT a digit | anything except "0"–"9" |

### Shorthand Classes

Common patterns have shortcuts:

| Shorthand | Equivalent | Meaning |
|:----------|:-----------|:--------|
| `\d` | `[0-9]` | Digit |
| `\D` | `[^0-9]` | Not a digit |
| `\w` | `[a-zA-Z0-9_]` | Word character |
| `\W` | `[^a-zA-Z0-9_]` | Not a word character |
| `\s` | `[ \t\n\r\f\v]` | Whitespace |
| `\S` | `[^ \t\n\r\f\v]` | Not whitespace |

The "Equivalent" column is the ASCII meaning. Engines differ once Unicode is involved, which the warning below covers.

??? warning "Unicode, `\w`, and `\d`"

    In JavaScript, Go, and Java (by default), `\w` and `\d` are ASCII-only: `\w` won't match "é", "ñ", or non-Latin scripts. In Python 3, `str` patterns are Unicode-aware by default, so `\w` matches "é" and `\d` matches digits from other scripts (such as Arabic-Indic "٣"), which can surprise code that then calls `int()`.

    - **JavaScript**: the `u` flag does *not* widen `\w`; use a Unicode property escape instead: `/\p{L}+/u` matches letters in any script
    - **Python**: pass `re.ASCII` for ASCII-only `\w` and `\d`; for "any letter", `[^\W\d_]` works (Python's built-in `re` has no `\p{...}`)
    - **Java**: `Pattern.UNICODE_CHARACTER_CLASS` makes `\w` and `\d` Unicode-aware

## Quantifiers: How Many?

A quantifier follows a character or group and says how many times it may repeat:

| Quantifier | Meaning | Example | Matches |
|:-----------|:--------|:--------|:--------|
| `*` | Zero or more | `ab*c` | "ac", "abc", "abbc"... |
| `+` | One or more | `ab+c` | "abc", "abbc"... (not "ac") |
| `?` | Zero or one | `colou?r` | "color", "colour" |
| `{n}` | Exactly n | `a{3}` | "aaa" |
| `{n,}` | n or more | `a{2,}` | "aa", "aaa"... |
| `{n,m}` | Between n and m | `a{2,4}` | "aa", "aaa", "aaaa" |

### Greedy vs Lazy

By default, quantifiers are *greedy*: they match as much as possible.

```text title="Greedy Matching" linenums="1"
Pattern: <.*>
String:  <div>hello</div>
Match:   <div>hello</div>  (the whole thing!)
```

Add `?` for *lazy* matching, which matches as little as possible:

```text title="Lazy Matching" linenums="1"
Pattern: <.*?>
String:  <div>hello</div>
Match:   <div>  (just the first tag)
```

## Grouping and Alternatives

Parentheses and the pipe let a pattern treat several characters as one unit, or accept one of several options.

### Groups: `( )`

Parentheses group patterns together:

```text title="Grouping Examples" linenums="1"
(ab)+     # One or more "ab": "ab", "abab", "ababab"
(cat|dog) # "cat" or "dog"
```

### Capturing Groups

Groups also *capture* what they match for later use:

```python title="Capturing Groups in Python" linenums="1"
import re

match = re.search(r'(\d{3})-(\d{4})', 'Call 555-1234')  # (1)!
print(match.group(0))  # (2)!
print(match.group(1))  # (3)!
print(match.group(2))  # "1234"
```

1. Two capturing groups: 3 digits, hyphen, 4 digits
2. Prints `555-1234`: group 0 is always the entire matched string
3. Prints `555`: groups 1, 2, 3... are numbered by their left parentheses, in order

**Practical use: reformatting phone numbers.**

```python title="Reformatting with Capture Groups" linenums="1"
import re

phone = "555-123-4567"
match = re.search(r'(\d{3})-(\d{3})-(\d{4})', phone)
formatted = f"({match.group(1)}) {match.group(2)}-{match.group(3)}"
print(formatted)  # (555) 123-4567
```

### Non-Capturing Groups: `(?: )`

When you need grouping but don't need to capture:

```text title="Non-Capturing Group" linenums="1"
(?:ab)+   # Groups "ab" for the quantifier without creating a capture
```

### Backreferences

Match *the same text again* that was captured by an earlier group:

```text title="Finding Duplicate Words" linenums="1"
(\w+)\s+\1   # Matches "the the", "is is", "error error"
```

`\1` matches exactly the text captured by Group 1. If Group 1 captured "the", then `\1` only matches "the" at that position, not any other word.

**Matching paired HTML tags:**

```text title="Matching Paired Tags" linenums="1"
<(\w+)>.*?</\1>   # Matches <div>content</div>, not <div>content</span>
```

??? tip "Backreferences and the Formal Model"

    Backreferences are powerful but step outside the regular language model. A finite state machine (FSM) has no memory beyond its current state, so it can't remember arbitrary captured text. This is why linear-time engines like RE2 (and Go's `regexp` and Rust's `regex` crate, which follow it) don't support `\1`. For the full explanation, see [Regular Expressions: The Formal Model](../efficiency/regular_expressions.md#backreferences-break-the-model).

## Anchors and Boundaries

Anchors match a position rather than a character:

| Anchor | Meaning |
|:-------|:--------|
| `^` | Start of string (or line with multiline flag) |
| `$` | End of string (or line with multiline flag) |
| `\b` | Word boundary |
| `\B` | Not a word boundary |

**Word boundaries** prevent partial matches:

```text title="Word Boundary Example" linenums="1"
Pattern: \bcat\b
Matches: "the cat sat" ✓
Doesn't match: "category" ✗, "bobcat" ✗
```

## Lookahead and Lookbehind

Lookaround assertions also match a position without consuming characters:

| Syntax | Name | Meaning |
|:-------|:-----|:--------|
| `(?=...)` | Positive lookahead | Followed by ... |
| `(?!...)` | Negative lookahead | NOT followed by ... |
| `(?<=...)` | Positive lookbehind | Preceded by ... |
| `(?<!...)` | Negative lookbehind | NOT preceded by ... |

**Example: a password that must contain a digit and a letter.**

```text title="Password Validation with Lookaheads" linenums="1"
^(?=.*\d)(?=.*[a-zA-Z]).{8,}$
```

- `(?=.*\d)`: somewhere ahead, there's a digit
- `(?=.*[a-zA-Z])`: somewhere ahead, there's a letter
- `.{8,}`: at least 8 characters total

Go's `regexp` and Rust's `regex` crate reject lookaround entirely (`regexp.Compile` returns an error), because it doesn't fit their linear-time design. In those languages, run two simpler checks in code instead.

## Flags and Modifiers

Flags change how the engine interprets your pattern:

| Flag | Name | What It Does |
|:-----|:-----|:-------------|
| `i` | Case insensitive | Match both uppercase and lowercase |
| `g` | Global | Find all matches (not just first) |
| `m` | Multiline | `^` and `$` match line starts/ends |
| `s` | Dotall | `.` matches newlines too |

=== ":material-language-python: Python"

    ```python title="Flags in Python" linenums="1"
    import re

    re.search(r'hello', text, re.IGNORECASE)                    # i
    re.findall(r'\d+', text)                                    # g (findall is global)
    re.search(r'^line', text, re.MULTILINE)                     # m
    re.search(r'Hello.World', text, re.DOTALL)                  # s
    re.search(r'hello', text, re.IGNORECASE | re.MULTILINE)     # combine with |
    ```

=== ":material-language-javascript: JavaScript"

    ```javascript title="Flags in JavaScript" linenums="1"
    /hello/i          // Case insensitive
    /\d+/g            // Global — find all matches
    /^line/m          // Multiline — ^ matches line starts
    /./s              // Dotall — . matches newlines
    /hello/gi         // Multiple flags
    ```

=== ":material-language-go: Go"

    ```go title="Flags in Go" linenums="1"
    import "regexp"

    // Go uses inline flags inside the pattern; MatchString returns (bool, error)
    regexp.MatchString(`(?i)hello`, text)                    // Case insensitive
    regexp.MustCompile(`\d+`).FindAllString(text, -1)        // Find all (-1 = no limit)
    regexp.MatchString(`(?m)^line`, text)                    // Multiline
    regexp.MatchString(`(?s)a.b`, text)                      // Dotall
    regexp.MatchString(`(?im)hello`, text)                   // Multiple flags
    ```

=== ":material-language-rust: Rust"

    ```rust title="Flags in Rust" linenums="1"
    use regex::Regex;

    // Rust uses inline flags inside the pattern
    let re = Regex::new(r"(?i)hello").unwrap();   // Case insensitive
    let re = Regex::new(r"(?m)^line").unwrap();   // Multiline
    let re = Regex::new(r"(?s).").unwrap();       // Dotall
    let re = Regex::new(r"(?im)hello").unwrap();  // Multiple flags
    ```

=== ":material-language-java: Java"

    ```java title="Flags in Java" linenums="1"
    import java.util.regex.*;

    Pattern.compile("hello", Pattern.CASE_INSENSITIVE);
    Pattern.compile("^line", Pattern.MULTILINE);
    Pattern.compile(".", Pattern.DOTALL);
    Pattern.compile("hello", Pattern.CASE_INSENSITIVE | Pattern.MULTILINE);
    ```

=== ":material-language-cpp: C++"

    ```cpp title="Flags in C++" linenums="1"
    #include <regex>

    std::regex ci("hello", std::regex::icase);
    std::regex ml("^line", std::regex::multiline);  // C++17, ECMAScript grammar
    // No dotall flag in C++: use [\s\S] instead of .
    std::regex both("hello", std::regex::icase | std::regex::multiline);
    ```

## Practical Patterns

Four patterns come up again and again; each tab breaks one down and names its limits.

=== ":material-email: Email Address"

    ```text title="Email Pattern" linenums="1"
    ^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$
    ```

    | Part | Meaning |
    |:-----|:--------|
    | `[a-zA-Z0-9._%+-]+` | Local part |
    | `@` | Literal @ |
    | `[a-zA-Z0-9.-]+` | Domain name |
    | `\.[a-zA-Z]{2,}` | Dot + TLD (2+ letters) |

    ??? warning "Email Validation Reality"

        This is a simplification. The actual specification ([RFC 5322](https://www.rfc-editor.org/rfc/rfc5322.html)) allows far more, including quoted local parts and comments. In practice: check for an `@`, and send a confirmation email.

=== ":material-phone: Phone Numbers"

    ```text title="US Phone Number" linenums="1"
    ^\(?(\d{3})\)?[-.\s]?(\d{3})[-.\s]?(\d{4})$
    ```

    Matches `5551234567`, `555-123-4567`, `(555) 123-4567`, `555.123.4567`.

    ??? warning "Mismatched Parentheses"

        This allows `(555-123-4567` (open paren, no close). Stricter version:

        ```text title="Strict Parentheses" linenums="1"
        ^(\(\d{3}\)|\d{3})[-.\s]?(\d{3})[-.\s]?(\d{4})$
        ```

=== ":material-ip-network: IP Address"

    ```text title="IPv4 Address" linenums="1"
    ^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$
    ```

    ??? warning "Not Fully Validated"

        This matches `999.999.999.999`. For true validation, parse the octets and check `0–255` in code.

=== ":material-file-document: Log Parsing"

    ```text title="Structured Log Pattern" linenums="1"
    ^\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\] \[(\w+)\] (.*)$
    ```

    For `[2024-03-15 14:30:45] [ERROR] Something went wrong`:

    - Group 1: `2024-03-15 14:30:45`
    - Group 2: `ERROR`
    - Group 3: `Something went wrong`

## Regex in Your Language

The same three operations (first match, all matches, replace) in each language:

=== ":material-language-python: Python"

    ```python title="Regex in Python" linenums="1"
    import re

    match = re.search(r'\d+', 'Order 12345')        # First match
    print(match.group())                             # "12345"

    matches = re.findall(r'\d+', 'Items: 5, 10, 15') # All matches
    print(matches)                                   # ['5', '10', '15']

    result = re.sub(r'\d+', 'X', 'Order 123')       # Replace
    print(result)                                    # "Order X"
    ```

=== ":material-language-javascript: JavaScript"

    ```javascript title="Regex in JavaScript" linenums="1"
    /\d+/.test('Order 12345')           // true (boolean test)
    'Order 12345'.match(/\d+/)          // ['12345'] (first match)
    'Order 12345'.match(/\d+/g)         // ['12345'] (all, with /g)
    'Order 123'.replace(/\d+/g, 'X')    // "Order X"
    ```

=== ":material-language-go: Go"

    ```go title="Regex in Go" linenums="1"
    package main

    import (
        "fmt"
        "regexp"
    )

    func main() {
        re := regexp.MustCompile(`\d+`)
        fmt.Println(re.FindString("Order 12345"))          // "12345"
        fmt.Println(re.FindAllString("5, 10, 15", -1))    // [5 10 15]
        fmt.Println(re.ReplaceAllString("Order 123", "X")) // "Order X"
    }
    ```

=== ":material-language-rust: Rust"

    ```rust title="Regex in Rust" linenums="1"
    use regex::Regex;  // Requires `regex` crate in Cargo.toml

    let re = Regex::new(r"\d+").unwrap();

    if let Some(m) = re.find("Order 12345") {
        println!("{}", m.as_str());  // "12345"
    }

    let all: Vec<&str> = re.find_iter("5, 10, 15").map(|m| m.as_str()).collect();
    println!("{:?}", all);  // ["5", "10", "15"]

    println!("{}", re.replace_all("Order 123", "X"));  // "Order X"
    ```

=== ":material-console: Command Line"

    ```bash title="Regex with grep" linenums="1"
    # Lines containing "error"
    grep -E 'error' logfile.txt

    # Lines starting with a date
    grep -E '^[0-9]{4}-[0-9]{2}-[0-9]{2}' logfile.txt

    # Extract matches only (not whole lines)
    grep -oE '[0-9]{1,3}(\.[0-9]{1,3}){3}' logfile.txt
    ```

    `grep -E` uses POSIX extended regex, which has no `\d`. GNU grep treats `\d` as a plain `d` (with a "stray \ before d" warning), so a pattern written with `\d` silently matches the wrong thing. Use `[0-9]`, or `grep -P` for Perl-compatible syntax where GNU grep supports it.

## Common Pitfalls

Three mistakes account for most regex bugs in production code.

### Catastrophic Backtracking

Patterns with nested quantifiers can cause exponential runtime against crafted input:

```text title="Dangerous Pattern" linenums="1"
(a+)+b    # Against "aaaaaaaaac", the engine tries every way to split the a's
```

In Python, each extra `a` roughly doubles the time: 18 characters take about 0.01 seconds, 22 take about 0.2, and 40 would take hours. This has caused real outages (Stack Overflow 2016, Cloudflare 2019). The fix: flatten to a single quantifier.

```text title="Safe Rewrite" linenums="1"
a+b   # One quantifier — no choice points to backtrack through
```

For the theory of why this happens, see [Regular Expressions: The Formal Model](../efficiency/regular_expressions.md).

### Forgetting Anchors

`\d{3}-\d{4}` matches "555-1234" anywhere in a string, including inside longer text. Add anchors when you need a full-string match:

```text title="With Anchors" linenums="1"
^\d{3}-\d{4}$
```

### Escaping Special Characters

To match literal special characters, escape them with `\`:

```text title="Escaping" linenums="1"
\.  \*  \+  \?  \[  \]  \(  \)  \{  \}  \^  \$  \|  \\
```

Inside a character class, most special characters are literal: `[.*+?]` matches `.`, `*`, `+`, or `?`.

## Technical Interview Context

Regex problems appear in interviews either as direct tasks ("write a pattern to extract all URLs") or as discussion topics in code review and security scenarios.

??? question "Write a regex to validate a phone number / extract all URLs from this text"

    You'll be expected to know `\d`, `\w`, `\s`, quantifiers (`+`, `*`, `?`, `{n,m}`), anchors (`^`, `$`), and groups `()`. The key technique: read a pattern aloud. "One or more digits, then a hyphen, then more digits" maps directly to `\d+-\d+`.

??? question "What's the difference between greedy and lazy matching?"

    Greedy (`.*`) matches as much as possible; lazy (`.*?`) matches as little as possible. On `<a>foo</b>`, `<.+>` matches the whole string; `<.+?>` matches just `<a>` and `</b>` separately.

??? question "Why shouldn't you parse HTML with regex?"

    HTML allows arbitrary nesting, which requires counting and memory beyond what finite automata provide. Any regex that looks like it handles nesting will fail on edge cases: malformed input, deeply nested tags, or attributes with angle brackets. Use a proper HTML parser.

??? question "What is catastrophic backtracking / ReDoS?"

    Certain patterns like `(a+)+` create exponential backtracking on adversarial input: 30 characters can trigger about a billion match attempts. Nested quantifiers on overlapping character classes are the warning sign.

## Practice Problems

??? question "Practice Problem 1: URL Validation"

    Write a regex that matches HTTP/HTTPS URLs:

    - `https://example.com`
    - `http://sub.domain.org/path`
    - `https://site.io/page?id=123`

    ??? tip "Solution"

        **Pattern**: `^https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(/[^\s]*)?$`

        - `^https?`: "http" or "https" (`s` is optional)
        - `://`: literal
        - `[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}`: domain and top-level domain (TLD)
        - `(/[^\s]*)?`: optional path (any non-whitespace after `/`)
        - `$`: end of string

??? question "Practice Problem 2: Date Validation"

    Match dates in YYYY-MM-DD format where month is 01–12 and day is 01–31.

    ??? tip "Solution"

        **Pattern**: `^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$`

        - `\d{4}`: four-digit year
        - `(0[1-9]|1[0-2])`: month 01–09 or 10–12
        - `(0[1-9]|[12]\d|3[01])`: day 01–09, 10–29, or 30–31

        Note: This rejects month 13 but accepts February 31. For calendar-valid dates, parse the numbers and validate in code.

??? question "Practice Problem 3: Find Duplicate Words"

    Write a regex that finds repeated consecutive words like "the the" or "is is".

    ??? tip "Solution"

        **Pattern**: `\b(\w+)\s+\1\b`

        - `\b`: word boundary (prevents matching partial words)
        - `(\w+)`: capture one or more word characters as Group 1
        - `\s+`: one or more whitespace characters
        - `\1`: backreference, which must match the exact text captured by Group 1
        - `\b`: closing word boundary

        Note: This uses a backreference, which steps outside the regular language model, because FSMs can't remember arbitrary captured text. See [Regular Expressions: The Formal Model](../efficiency/regular_expressions.md#backreferences-break-the-model) for why.

## Key Takeaways

| Concept | Syntax | Example |
|:--------|:-------|:--------|
| Any character | `.` | `a.c` matches "abc", "a1c" |
| Character class | `[...]` | `[aeiou]` matches vowels |
| Negated class | `[^...]` | `[^0-9]` matches non-digits |
| Zero or more | `*` | `a*` matches "", "a", "aaa" |
| One or more | `+` | `a+` matches "a", "aaa" |
| Optional | `?` | `colou?r` matches both spellings |
| Alternation | <code>&#124;</code> | <code>cat&#124;dog</code> matches either |
| Capture group | `(...)` | `(\d{3})` captures three digits |
| Non-capturing | `(?:...)` | `(?:ab)+` groups without capturing |
| Backreference | `\1` | `(\w+)\s+\1` finds repeated words |
| Word boundary | `\b` | `\bword\b` matches whole word |
| Lookahead | `(?=...)` | `(?=.*\d)` requires digit ahead |

## What's Next

- **[Finite State Machines (FSMs)](../efficiency/finite_state_machines.md)** — the formal model that explains why regex engines, lexers, and network protocols all work the way they do.

## Further Reading

**On This Site**

- [Regular Expressions: The Formal Model](../efficiency/regular_expressions.md) — How regex engines compile patterns to automata, why backtracking causes ReDoS, and what regex fundamentally cannot match
- [Finite State Machines](../efficiency/finite_state_machines.md) — The automaton theory underlying regex engines
- [How Parsers Work](../efficiency/how_parsers_work.md) — When regex isn't powerful enough

**External**

- [Regex101](https://regex101.com/) — Interactive regex tester with explanation, NFA visualizer, and step debugger
- [RFC 5322](https://www.rfc-editor.org/rfc/rfc5322.html) — The full email address specification (a useful reminder of when not to use regex)

---

Regular expressions look like line noise until suddenly they don't, and then they become a constant tool. Build patterns piece by piece, test at [Regex101](https://regex101.com/), and resist the urge to write everything in one inscrutable expression. Understanding the syntax is the first step; understanding the engine is what separates regex that works from regex that causes incidents.
