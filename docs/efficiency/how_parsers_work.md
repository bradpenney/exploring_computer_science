---
date: "2025-12-22 22:21"
title: How Parsers Work - From Raw Text to Meaning
description: "How parsers turn raw text into trees: lexing, grammars, recursive descent, ASTs, and why the parse boundary matters for SQL injection."
---
# How Parsers Work

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [Languages & Parsing](../essentials/regular_expressions.md){: .pathway-pill } [Debugging With Nothing But a Terminal](https://bradpenney.io/pathways/nothing-but-a-terminal){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-file-tree: __Languages & Parsing__ — step 4 of 5

        ---

        ← [Regular Expressions: The Formal Model](regular_expressions.md) · **you are here** · [Compilers vs. Interpreters](compilers_vs_interpreters.md) →

        [Start the deep dive →](../essentials/regular_expressions.md)

    -   :material-console: __Debugging With Nothing But a Terminal__ — step 8 of 20

        ---

        ← [Seeing API Traffic: `curl -v` and the Network Tab](https://tools.bradpenney.io/essentials/web/inspecting_http_traffic/) · **you are here** · [`jq`: Parsing JSON](https://tools.bradpenney.io/essentials/jq_parsing_json/) →

        [Start the pathway →](https://bradpenney.io/pathways/nothing-but-a-terminal)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Every time you call `json.loads()`, `yaml.safe_load()`, or `JSON.parse()`, a parser runs. Every time Python reports `SyntaxError: unexpected indent` or Go says `syntax error: unexpected {`, a parser has analyzed your code and found the exact point where it stopped making sense. Every SQL query you write is parsed before it touches a database.

**Parsers are everywhere in a production stack, and every tool built on one is easier to use once the parser is understood.**

Parsing is the process of analyzing text according to a formal grammar. It's how Python knows that `print("hello")` is valid but `print("hello` isn't, how browsers turn HTML into a DOM (Document Object Model) tree, and how config files become data structures. This page follows text through the two stages, lexing and parsing, builds a working recursive descent parser, and then looks at ambiguity, parsing strategies, and the parsers in everyday tools.

!!! info "Learning Objectives"

    By the end of this article, you'll be able to:

    - Explain the two-phase pipeline: lexing (tokenizing raw text) then parsing (building a tree)
    - Read a grammar rule and trace how a recursive descent parser uses it to process input
    - Distinguish a concrete syntax tree from an abstract syntax tree (AST)
    - Implement a simple recursive descent parser for arithmetic expressions
    - Explain how operator precedence is encoded in grammar structure rather than special-case logic

## Where You Might Have Seen This

Parsers run behind the scenes in everyday engineering work:

- **Language runtimes:** Python, Go, Node.js, and the Java compiler all parse source code before anything runs
- **JSON and YAML:** `json.loads()`, `yaml.safe_load()`, `JSON.parse()` are all parser calls
- **SQL:** every query goes through a parser before the query planner optimizes it
- **HTML and the DOM:** browsers parse HTML into a tree structure; `BeautifulSoup` wraps a parser
- **Template engines:** Jinja2, Handlebars, and Go's `text/template` all parse template syntax
- **Config formats:** Docker Compose files, Kubernetes manifests, Terraform's HCL (HashiCorp Configuration Language), `.toml` files
- **GraphQL:** every incoming query is parsed, then validated against the schema
- **Editors and IDEs:** syntax highlighting, autocomplete, and linting all use parsers in real time

## Why This Matters for Production Code

Four parts of a production stack sit directly on a parser:

=== ":material-code-braces: Language Runtimes"

    Every `SyntaxError: unexpected indent` or `unexpected token` message comes from a parser. The line and column numbers pinpoint where the parser was in the input stream when it failed. Run `python -m ast your_file.py` (Python 3.9+) to print the abstract syntax tree for any Python file, the structure CPython compiles to bytecode.

    Knowing what the parser was doing is what makes those error messages readable.

=== ":material-file-cog: Config File Formats"

    YAML, JSON, TOML, HCL, XML: every configuration format in an infrastructure stack is parsed on every deployment. Docker Compose files, Kubernetes manifests, and Terraform configurations all go through parsers before they do anything. When `kubectl` rejects a manifest with a YAML parsing error, the file has broken the grammar, and the error's line and column say where.

=== ":material-database: Query Languages"

    Every SQL query is parsed before it touches a database. The query planner that decides whether to use an index or a full table scan operates on the parsed AST. GraphQL servers parse every incoming query against the schema grammar. ORMs generate SQL strings that get parsed again on the database side.

    The parse step also explains why parameterized queries are safer than string interpolation, covered in the next tab.

=== ":material-shield: Security Boundaries"

    SQL injection, cross-site scripting (XSS), and template injection attacks all exploit the gap between what a developer thinks a parser will do with input and what it actually does. The parse boundary, where input turns from data into structure, is where these vulnerabilities live.

    Parameterized queries work because they keep user input outside the parse boundary: the query is parsed first, and the values are bound afterward, as data. The [OWASP SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) makes this its first defense.

## Why Is Parsing Necessary?

To a computer, source code is just a string of characters, even something as simple as `x = 2 + 3`. Parsing is what gives it structure.

**The Problem: Text is ambiguous and unstructured**

When you write `2 + 3 * 4`, you know multiplication happens first. But to a computer, it's just a string: `"2 + 3 * 4"`. How does it know:

- What's an operator vs. a number?
- Which operation happens first?
- Whether the syntax is valid?
- How to represent nested structures like `f(g(x))`?

**What Happens Without Parsing?**

Imagine trying to execute code directly from text:

- `"x = 2 + 3 * 4"` - Which `+` or `*` do you do first?
- `"if (x > 5) print(x)"` - Where does the condition end and the body begin?
- `"func(a, b)"` - How do you know `func` is a function call and `a, b` are arguments?

Without a general method, every possible code pattern would need custom logic.

**The Solution: Structured Representation**

Parsing transforms unstructured text into a **tree structure** that:

1. ✓ Validates syntax ("Is this valid code?")
2. ✓ Captures meaning ("What operations are being done?")
3. ✓ Shows relationships ("Which operations happen first?")
4. ✓ Enables execution ("Now I can evaluate/compile this!")

Without parsing, you can't compile, execute, or even validate code. It's the bridge between human-readable text and computer-executable instructions.

## The Big Picture

A compiler or interpreter processes source code in three stages:

<figure markdown>
![One line of code, x = 2 + 3 * 4, through all three stages. The lexer turns the characters into a flat list of tokens: IDENTIFIER x, EQUALS, NUMBER 2, PLUS, NUMBER 3, STAR, NUMBER 4. The parser turns the tokens into a tree: = at the root with x and +; + with 2 and *; * with 3 and 4. Because * sits deeper than +, it is evaluated first, and the interpreter produces x = 14.](../images/how_parsers_work/pipeline.svg){ width="900" }
<figcaption>Lexing finds the words, parsing finds the structure, and only then does anything run. Each stage's output is the next stage's input.</figcaption>
</figure>

| Stage | Input | Output | What It Does |
|:------|:------|:-------|:-------------|
| **Lexer** | Source Code | Tokens | Breaks text into meaningful chunks<br/>Example: `"x = 42"` → `[ID:x, EQUALS, NUM:42]` |
| **Parser** | Tokens | Parse Tree / AST | Builds a tree structure from tokens<br/>Example: Tokens → Tree with assignment node |
| **Compiler/Interpreter** | Parse Tree / AST | Result | Executes or compiles the tree<br/>Example: Tree → machine code or output |

An **abstract syntax tree (AST)** is a simplified tree of the code's structure, without punctuation and other syntax details; [Parse Trees vs Abstract Syntax Trees](#parse-trees-vs-abstract-syntax-trees) below compares it with the full parse tree. This page covers the first two stages, lexing and parsing; [Compilers vs. Interpreters](compilers_vs_interpreters.md) covers the third.

## Stage 1: Lexical Analysis (Lexing)

The **lexer** (or tokenizer) breaks raw text into meaningful chunks called **tokens**, turning a stream of characters into a stream of words.

### What Tokens Look Like

For the expression `total = price * 2 + tax`:

| Token Type | Value |
|:-----------|:------|
| IDENTIFIER | "total" |
| EQUALS | "=" |
| IDENTIFIER | "price" |
| STAR | "*" |
| NUMBER | "2" |
| PLUS | "+" |
| IDENTIFIER | "tax" |

The lexer doesn't understand grammar; it only recognizes patterns. "Is this a number? A keyword? An operator?" is all it asks.

### Lexer Implementation

Lexers are typically implemented as [finite state machines](finite_state_machines.md), with [regular expressions](regular_expressions.md) defining the token patterns:

<figure markdown>
![The lexer as a state machine. From Start, a digit moves to InNumber, which loops on digits and returns to Start on whitespace, emitting NUMBER. A letter moves to InIdent, which loops on letters and digits and returns to Start on whitespace, emitting IDENTIFIER. In Start, the operators +, * and = emit PLUS, STAR and EQUALS, and whitespace is skipped.](../images/how_parsers_work/lexer_fsm.svg){ width="900" }
<figcaption>A lexer is a state machine: it reads characters until a word ends, emits a token, and starts again.</figcaption>
</figure>

In Python, a working lexer is a few lines around one regular expression:

```python title="A Regex-Driven Lexer" linenums="1"
import re

TOKEN_SPEC = [  # (1)!
    ("NUMBER", r"\d+"),
    ("IDENTIFIER", r"[A-Za-z_]\w*"),
    ("PLUS", r"\+"), ("MINUS", r"-"), ("STAR", r"\*"), ("SLASH", r"/"),
    ("LPAREN", r"\("), ("RPAREN", r"\)"), ("EQUALS", r"="),
    ("SKIP", r"\s+"),
]
MASTER = re.compile("|".join(f"(?P<{name}>{pat})" for name, pat in TOKEN_SPEC))  # (2)!


def tokenize(text):
    tokens, pos = [], 0
    while pos < len(text):
        m = MASTER.match(text, pos)  # (3)!
        if not m:
            raise SyntaxError(f"Unexpected character {text[pos]!r} at column {pos}")
        if m.lastgroup != "SKIP":  # (4)!
            tokens.append((m.lastgroup, m.group()))
        pos = m.end()
    return tokens


print(tokenize("total = price * 2 + tax"))
# [('IDENTIFIER', 'total'), ('EQUALS', '='), ('IDENTIFIER', 'price'),
#  ('STAR', '*'), ('NUMBER', '2'), ('PLUS', '+'), ('IDENTIFIER', 'tax')]
```

1. One regular expression per token type; order matters when two patterns could match the same text
2. Combine them into one alternation of named groups, so a single match finds the next token of any type
3. Match at the current position only; the regex engine is the state machine from the figure
4. `lastgroup` names the token type that matched; whitespace is recognized, then dropped

This produces a **list of tokens**, where each token is a tuple of `(TOKEN_TYPE, VALUE)`: the pieces the parser works with.

## Stage 2: Parsing

The **parser** takes tokens and builds a structured representation, usually a tree, according to the grammar rules.

### Why Trees?

A flat list of tokens doesn't capture the **structure** and **relationships** in code. Consider `2 + 3 * 4`:

- As tokens: `[NUM:2, PLUS, NUM:3, STAR, NUM:4]`, just a flat sequence
- As a tree: `3 * 4` sits deeper, so it happens first, and then `2 +` the result

Trees naturally represent:

1. **Operator precedence**: Deeper operations execute first (`*` before `+`)
2. **Hierarchical structure**: Nested expressions, function calls, code blocks
3. **Grammar rules**: Each tree node represents a grammar rule being applied
4. **Evaluation order**: Walk the tree to know what to compute when

Without a tree, "which operation happens first?" would need complex logic. The tree makes it plain: start at the leaves and work up to the root.

??? tip "Connection to BNF"

    BNF (Backus–Naur Form) is the standard notation for writing a grammar: a set of rules that formally **describe** valid syntax. The parser uses those rules to **build** the tree:

    - **Each rule applied becomes a tree node:** when the parser applies `<expression> ::= <term> "+" <term>`, it creates an expression node with two term children
    - **Recursion in the grammar becomes recursion in the tree:** nested expressions in code become nested nodes

    The grammar is the blueprint, the tree is the structure built from it, and the parser is what follows the plans. Extended BNF (EBNF) adds shorthand like `*` for repetition, used in the grammar below.

### A Recursive Descent Parser

Recursive descent turns each grammar rule into one function. Here is the grammar for arithmetic, in the notation the rest of this page uses:

```text title="Arithmetic Expression Grammar"
expression → term (("+" | "-") term)*
term       → factor (("*" | "/") factor)*
factor     → NUMBER | "(" expression ")"
```

Precedence lives in the nesting: `expression` is built from `term`s, and `term`s from `factor`s, so `*` binds tighter than `+` without any special-case logic. The parser mirrors the grammar line for line:

```python title="Recursive Descent Parser for Arithmetic" linenums="1"
class Parser:
    def __init__(self, tokens):
        self.tokens, self.pos = tokens, 0

    def current_token(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def consume(self, expected_type):  # (1)!
        token = self.current_token()
        if token is None or token[0] != expected_type:
            raise SyntaxError(f"Expected {expected_type}, got {token}")
        self.pos += 1
        return token

    def parse_expression(self):  # (2)!
        node = self.parse_term()
        while self.current_token() and self.current_token()[0] in ("PLUS", "MINUS"):
            op = self.consume(self.current_token()[0])[1]
            node = ("binop", op, node, self.parse_term())
        return node

    def parse_term(self):  # (3)!
        node = self.parse_factor()
        while self.current_token() and self.current_token()[0] in ("STAR", "SLASH"):
            op = self.consume(self.current_token()[0])[1]
            node = ("binop", op, node, self.parse_factor())
        return node

    def parse_factor(self):  # (4)!
        token = self.current_token()
        if token and token[0] == "NUMBER":
            self.consume("NUMBER")
            return ("number", int(token[1]))
        if token and token[0] == "LPAREN":
            self.consume("LPAREN")
            node = self.parse_expression()  # (5)!
            self.consume("RPAREN")
            return node
        raise SyntaxError(f"Expected a number or '(', got {token}")


print(Parser(tokenize("2 + 3 * 4")).parse_expression())
# ('binop', '+', ('number', 2), ('binop', '*', ('number', 3), ('number', 4)))
print(Parser(tokenize("(2 + 3) * 4")).parse_expression())
# ('binop', '*', ('binop', '+', ('number', 2), ('number', 3)), ('number', 4))
```

1. Every token is checked against what the grammar expects at this point; a mismatch is a syntax error
2. `expression → term (("+" | "-") term)*`: the loop handles a chain like `1 + 2 - 3`, building the tree left to right
3. `term` has the same shape one level down, which is what gives `*` and `/` higher precedence
4. `factor` is the base case: a number, or a parenthesized sub-expression
5. The recursion: parentheses send the parser back to the top rule, which is how nesting of any depth works with a fixed set of functions

The `while` loops are why the grammar is written with `(...)*` instead of the left-recursive `expression → expression "+" term`: a recursive descent function for a left-recursive rule would call itself before consuming any token, and recurse forever.

### Parse Trees vs Abstract Syntax Trees

**Parse Tree (Concrete Syntax Tree):** Shows every grammar rule applied.

**Abstract Syntax Tree (AST):** A simplified tree focused on meaning rather than syntax.

For `2 + 3 * 4`, using the grammar above:

```text title="Concrete Syntax Tree"
         Expression
              |
    +---------+---------+
    |         |         |
  Term       '+'      Term
    |                   |
  Factor        +-------+-------+
    |           |       |       |
   '2'        Factor   '*'   Factor
                |               |
               '3'             '4'
```

```text title="Abstract Syntax Tree"
        +
       / \
      2   *
         / \
        3   4
```

The AST is what most compilers actually work with. At the far end of the spectrum, Lisp-family languages such as Scheme write code as nested lists in prefix notation, `(+ 2 (* 3 4))`, so the written code already *is* the tree: the parentheses mark every node, and no precedence rules are needed.

??? tip "Why ASTs Drop Punctuation"

    The AST above has no parentheses, commas, or semicolons, by design. Once the tree is built, punctuation has served its purpose: it told the parser how to group things.

    **What gets dropped:**

    - Parentheses `()` - the tree structure already shows grouping
    - Commas `,` - already represented as multiple children
    - Semicolons `;` - just statement separators, not meaningful after parsing
    - Keywords like `then`, `do` - the tree node type already captures the meaning

    **What gets kept:**

    - Operators `+`, `-`, `*` - needed to know which operation to perform
    - Literals `42`, `"hello"` - the actual values
    - Identifiers `x`, `foo` - variable and function names

    The AST keeps only what's needed for execution or compilation. This makes it smaller and easier to work with than the full parse tree.

??? tip "SQL Execution Plans: A Related Concept"

    SQL execution plans are trees too. They're related to ASTs but different:

    **Parse Tree/AST** (what parsers build):

    - Represents the **syntactic structure** of the code
    - Shows what the query *means* grammatically
    - Created during parsing (before execution)

    **Execution Plan** (what query optimizers build):

    - Represents the **execution strategy** for running the query
    - Shows *how* to efficiently execute the query (which indexes, join order, etc.)
    - Created after parsing, during query optimization

    The full pipeline is: `SQL text → Lexer → Parser → AST → Query Optimizer → Execution Plan → Results`

    Tuning a query by examining its execution plan means looking at a tree that comes *after* parsing: the optimized plan for executing the already-parsed query. Both are trees showing hierarchical operations, but the AST captures syntax while the execution plan captures runtime strategy.

## Grammar Ambiguity

Some grammars are **ambiguous**: they allow more than one valid parse tree for the same input. This is a problem because the program's meaning becomes unclear.

### The Classic Example: Dangling Else

Consider this grammar for if-statements:

```bnf title="Ambiguous If-Statement Grammar" linenums="1"
<statement> ::= <if-statement> | <other>
<if-statement> ::= "if" <condition> "then" <statement>
                 | "if" <condition> "then" <statement> "else" <statement>
```

Now parse this code:

```text
if a then if b then x else y
```

**Two valid parse trees exist:**

**Interpretation 1:** The `else` belongs to the inner `if`:

```text
if a then (if b then x else y)
```

**Interpretation 2:** The `else` belongs to the outer `if`:

```text
if a then (if b then x) else y
```

Both are valid according to the grammar. This is the **dangling else** problem.

### How Languages Solve It

Languages resolve it in one of three ways:

1. **Convention:** the `else` matches the nearest unmatched `if` (Interpretation 1). C, Java, and JavaScript do this, and braces `{ }` let a programmer force the other reading
2. **Make blocks unambiguous by layout:** Python's indentation shows which `if` each `else` belongs to
3. **Require closing keywords:** Ada (`end if`), Ruby (`end`), and the shell (`fi`) close every `if`, so the question never arises

### Why Ambiguity Matters for Parsing

An ambiguous grammar is more than a theoretical flaw:

- **Parsers must make choices**: When faced with ambiguity, the parser picks one interpretation (usually via precedence rules)
- **Different parsers might choose differently**: Without explicit rules, two implementations could parse the same code differently
- **Grammar design is crucial**: Good language design avoids ambiguity through careful grammar construction

**Key insight:** Ambiguity is a property of the **grammar**, not the parser. A well-designed grammar eliminates ambiguity before parsing begins.

## Parsing Strategies

Not all grammars are equally easy to parse, and different approaches have different trade-offs.

### Choosing Your Approach

The choice turns on the grammar, the error messages needed, and who writes the parser.

**Why Different Strategies?**

Different parsing strategies exist because:

1. **Grammar constraints**: Some grammars are ambiguous or have features (like left-recursion) that break certain parsing approaches
2. **Implementation complexity**: Hand-written parsers need simplicity; generated parsers can be more complex
3. **Error handling**: Some strategies give better error messages than others
4. **Performance**: Different strategies have different speed and memory characteristics
5. **Parsing power**: Some strategies can handle more complex grammars than others

**Which Strategy Should You Use?**

| Situation | Recommended Strategy | Why? |
|:----------|:--------------------|:-----|
| **Writing by hand** | Top-down (Recursive Descent) | Easy to understand, maps directly to grammar, good error messages |
| **Using a parser generator** | Bottom-up (LR/LALR) or PEG | Handles more grammars; the tool does the hard work |
| **Simple expressions** | Top-down | Quick to implement, sufficient for most expression grammars |
| **Production compilers** | Hand-written recursive descent | GCC, Clang, `javac`, Go, and Rust all use one, for control over error messages and recovery |
| **Learning** | Top-down | Easier to understand and trace |

For most projects: start with **recursive descent** (top-down) because it's intuitive. Only reach for more powerful strategies when you hit limitations.

**Top-down (LL) parsers** start with the goal (such as "program") and work down to terminals. Recursive descent is the most common variant, with each grammar rule becoming a function, as in the parser above. It's intuitive, easy to debug, and produces clear error messages, which is why GCC moved its C and C++ front ends from a Bison-generated parser to hand-written recursive descent in the mid-2000s. CPython is the notable exception that uses a generator: since Python 3.9 its parser is generated from a PEG (parsing expression grammar), [PEP 617](https://peps.python.org/pep-0617/).

**Bottom-up (LR) parsers** start with terminals and work up, deferring decisions until more context is available. They handle a larger class of grammars (including left-recursive rules) but are impractical to write by hand. Parser generators like [YACC](https://en.wikipedia.org/wiki/Yacc) and [GNU Bison](https://www.gnu.org/software/bison/) build the tables automatically; PostgreSQL's SQL parser is a Bison grammar.

## Working with Parse Trees

Once a parse tree or AST exists, something has to use it: evaluate it, compile it, or analyze it.

### Evaluating the AST

Walking the AST computes the result, with the same recursion the parser used to build it:

=== ":material-language-python: Python"

    ```python title="AST Evaluator in Python" linenums="1"
    def evaluate(node):  # (1)!
        if node[0] == 'number':  # (2)!
            return node[1]

        elif node[0] == 'binop':  # (3)!
            op, left, right = node[1], node[2], node[3]  # (4)!
            left_val = evaluate(left)  # (5)!
            right_val = evaluate(right)

            if op == '+': return left_val + right_val  # (6)!
            if op == '-': return left_val - right_val
            if op == '*': return left_val * right_val
            if op == '/': return left_val / right_val

        raise ValueError(f"Unknown node type: {node[0]}")

    # The AST the parser produced for "2 + 3 * 4"
    ast = ('binop', '+', ('number', 2), ('binop', '*', ('number', 3), ('number', 4)))
    print(evaluate(ast))  # 14
    ```

    1. Recursively evaluate an AST node and return its computed value
    2. Base case: if it's a number node, return its value
    3. If it's a binary operation, evaluate both operands and apply the operator
    4. Unpack the operator and operands from the tuple
    5. Recursively evaluate left and right subtrees first
    6. Apply the operator to the evaluated operands

This tree-walking interpreter is the simplest approach. Real interpreters might:

- Compile the AST to bytecode
- Optimize the tree before execution
- Generate machine code

### Error Handling

Good parsers give helpful error messages, which means `consume()` should say *where* it failed. With line and column numbers recorded during lexing ([Challenge 3](#practice-problems) below), it can:

```python title="Error Handling in Parser" linenums="1"
def consume(self, expected_type):
    token = self.current_token()
    if token is None:  # (1)!
        raise SyntaxError(f"Unexpected end of input, expected {expected_type}")
    if token[0] != expected_type:  # (2)!
        raise SyntaxError(
            f"Line {self.line}, column {self.column}: "  # (3)!
            f"Expected {expected_type}, got {token[0]} ('{token[1]}')"
        )
    self.pos += 1
    return token
```

1. Check if we've run out of tokens unexpectedly
2. Validate that the token type matches what we expected
3. Provide location information (line and column) for better error messages

More sophisticated parsers can:

- **Recover** from errors and continue parsing
- **Suggest** corrections ("Did you mean...?")
- **Highlight** the exact location of the problem

## Parser Generators

For a new format or a domain-specific language (DSL), a parser generator often saves writing the parser by hand:

| Tool | Language | Grammar Style |
|:-----|:---------|:--------------|
| **[ANTLR](https://www.antlr.org/)** | Java, Python, etc. | EBNF-like |
| **[PLY](https://github.com/dabeaz/ply)** | Python | YACC-like (archived in 2025; no longer maintained) |
| **[Lark](https://github.com/lark-parser/lark)** | Python | EBNF |
| **[Peggy](https://peggyjs.org/)** (formerly PEG.js) | JavaScript | PEG |
| **[GNU Bison](https://www.gnu.org/software/bison/)** | C/C++ | YACC |

You write the grammar, the tool generates the parser code. Parser generators make this pattern practical for complex grammars.

**Example with Lark (Python):**

```python title="Parser Generator with Lark" linenums="1"
from lark import Lark

grammar = """  # (1)!
    start: expr  # (2)!
    expr: term (("+"|"-") term)*  # (3)!
    term: factor (("*"|"/") factor)*  # (4)!
    factor: NUMBER | "(" expr ")"  # (5)!
    NUMBER: /\d+/  # (6)!
    %ignore " "  # (7)!
"""

parser = Lark(grammar)  # (8)!
tree = parser.parse("2 + 3 * 4")
print(tree.pretty())
```

1. Define grammar using EBNF-like syntax as a multi-line string
2. Entry point of the grammar: the input must be one expression
3. Expression handles lowest precedence: addition and subtraction
4. Term handles higher precedence: multiplication and division
5. Factor handles highest precedence: numbers and parenthesized expressions
6. Define what a NUMBER token looks like using regex
7. Ignore whitespace in the input
8. Create parser from grammar - Lark generates all parsing code automatically

## Real-World Parsing

Three parsers in everyday use, from easiest to hardest:

=== ":material-code-json: JSON Parser"

    JSON is simple enough to parse by hand. Its grammar, abridged:

    ```text
    value   = object | array | string | number | "true" | "false" | "null"
    object  = "{" [ pair { "," pair } ] "}"
    pair    = string ":" value
    array   = "[" [ value { "," value } ] "]"
    ```

    Most languages have built-in JSON parsers because it's so common. The grammar is small, needs only one token of lookahead, and is recursive (`value` contains `object`, which contains `value`), so a hand-written recursive descent parser fits it exactly. That recursion is also why JSON isn't a regular language: no regex can validate arbitrarily nested JSON.

=== ":material-language-html5: HTML Parser"

    HTML is messy, and browsers are required to handle malformed HTML. Real HTML parsers use elaborate error recovery:

    ```html title="Malformed HTML Example" linenums="1"
    <p>This is <b>bold and <i>italic</b> text</i>
    ```

    Invalid, but every browser renders it the same way, because the [HTML standard](https://html.spec.whatwg.org/multipage/parsing.html) specifies exactly how to recover from misnested tags (the "adoption agency algorithm").

    **Why HTML parsing is hard:**

    - Browsers must handle broken HTML (unclosed tags, misnested elements)
    - Contextual parsing rules (what's valid inside `<script>` differs from `<div>`)
    - Historical quirks mode for backward compatibility

=== ":material-code-braces: Programming Language Parsers"

    Modern language parsers go well beyond accept-or-reject:

    - **Error recovery:** syntax highlighting and autocomplete keep working on incomplete or invalid code
    - **Incremental parsing:** re-parsing on each edit updates only the changed parts of the tree (Tree-sitter, used by many editors, is built around this)
    - **Fault-tolerant modes:** half-typed code still produces a usable tree for real-time feedback

## Technical Interview Context

Parsers come up in security-focused interviews (injection attacks) and in any discussion about building interpreters, config file processors, or DSLs.

??? question "Why does parameterized SQL prevent SQL injection?"

    SQL injection exploits the parse boundary: user input is treated as SQL syntax rather than data. Parameterized queries keep user data outside the parse boundary entirely; the SQL structure is fixed before user input arrives, so no crafted input can change it.

??? question "What is an AST and where do you see them?"

    An Abstract Syntax Tree is the parsed representation of structured input. Python's `ast` module exposes the AST for any Python file. Linters, type checkers, transpilers, and compilers all operate on ASTs rather than raw source text.

??? question "What's the difference between top-down and bottom-up parsing?"

    Top-down parsers start from the root grammar rule and work toward the leaves; recursive descent parsers are top-down. Bottom-up parsers build the tree from leaves up, recognizing patterns as they accumulate input. Most hand-written parsers are top-down; most generated parsers (yacc, LALR) are bottom-up.

??? question "When would you write a parser vs use an existing library?"

    Use an existing library for any standard format (JSON, YAML, TOML, SQL). Write a parser when defining a custom DSL or config format, and even then a parser generator (ANTLR, Lark, `pest` in Rust) is usually faster to build with than hand-rolling from scratch.

## Practice Problems

??? question "Challenge 1: Add Unary Minus"

    Modify the expression grammar and [the parser above](#a-recursive-descent-parser) to handle unary minus:

    - `-5`
    - `2 + -3`
    - `-(-4)`

    Where does the new rule go in the precedence hierarchy?

    ??? tip "Solution"

        **Where it goes: the `factor` level**, the same depth as number literals and parenthesized expressions. This gives unary minus the highest precedence, so `-2 * 3` parses as `(-2) * 3` and `2 + -3` parses as `2 + (-3)`.

        **Updated grammar rule:**

        ```text
        factor → NUMBER
               | '(' expression ')'
               | '-' factor          ← new: unary minus
        ```

        **Why `factor` calls itself recursively:** This handles `-(-4)`. The outer `-` is consumed, then `parse_factor()` is called again; it sees `(`, parses the inner expression `-4` (which takes the same path once more), and returns. Without recursion here, double negation would fail to parse.

        **Parser change:**

        ```python title="Unary Minus in parse_factor()" linenums="1"
        def parse_factor(self):
            token = self.current_token()
            if token and token[0] == "MINUS":
                self.consume("MINUS")                 # consume the '-'
                return ("neg", self.parse_factor())   # recursive: handles -(-4)
            # ... existing NUMBER and LPAREN handling, unchanged
        ```

        The evaluator needs one more case: `if node[0] == "neg": return -evaluate(node[1])`. With it, `-5`, `2 + -3`, and `-(-4)` evaluate to -5, -1, and 4.

        **Why not at the `expression` level?** Placing it there would make `-2 + 3` parse as `-(2 + 3) = -5` instead of `(-2) + 3 = 1`. Grammar depth controls precedence: deeper means higher priority.

??? question "Challenge 2: Parse Variable Assignments"

    Extend the grammar to handle:

    ```text
    x = 10
    y = x + 5
    ```

    You'll need to track variable names and store their values.

    ??? tip "Solution"

        **Updated grammar:**

        ```text
        program    → statement*
        statement  → IDENTIFIER '=' expression    ← assignment
                   | expression                   ← expression statement
        expression → term ('+' term | '-' term)*
        ...
        ```

        **Key additions:**

        **1. Symbol table:** a `dict` mapping variable names to current values:

        ```python title="Symbol Table" linenums="1"
        symbol_table = {}
        ```

        **2. Assignment parsing:** look ahead one token. If the current token is an identifier AND the next is `=`, it's an assignment:

        ```python title="Parsing Assignment" linenums="1"
        def peek(self):
            nxt = self.pos + 1
            return self.tokens[nxt] if nxt < len(self.tokens) else None

        def parse_statement(self):
            token = self.current_token()
            if token and token[0] == "IDENTIFIER" and self.peek() and self.peek()[0] == "EQUALS":
                name = self.consume("IDENTIFIER")[1]
                self.consume("EQUALS")
                symbol_table[name] = evaluate(self.parse_expression())
                return name
            return self.parse_expression()
        ```

        **3. Variable lookup:** when an identifier appears in expression context, look it up:

        ```python title="Variable Lookup in parse_factor()" linenums="1"
        if token and token[0] == "IDENTIFIER":
            self.consume("IDENTIFIER")
            if token[1] not in symbol_table:
                raise NameError(f"Undefined variable: {token[1]!r}")
            return ("number", symbol_table[token[1]])
        ```

        Parsing `x = 10` and then `y = x + 5` leaves `symbol_table` as `{'x': 10, 'y': 15}`.

        **The order matters:** `y = x + 5` only works if `x` was assigned first. Your parser can enforce this at parse time (eager lookup, as above) or defer to evaluation time (build a full AST, evaluate later). Most real compilers do the latter, which enables forward references and calls to functions defined later.

??? question "Challenge 3: Error Messages"

    Improve the parser to give line and column numbers in error messages.
    What information do you need to track during lexing?

    ??? tip "Solution"

        **Track position in the lexer:** capture line and column as you scan, and snapshot them at the start of each token:

        ```python title="Line/Column Tracking in the Lexer" linenums="1"
        class Lexer:
            def __init__(self, text):
                self.text = text
                self.pos = 0
                self.line = 1    # ← track line number
                self.col = 1     # ← track column number

            def advance(self):
                if self.pos < len(self.text) and self.text[self.pos] == '\n':
                    self.line += 1
                    self.col = 1
                else:
                    self.col += 1
                self.pos += 1
        ```

        **Store position in every token:**

        ```python title="Token with Position" linenums="1"
        class Token:
            def __init__(self, type, value, line, col):
                self.type = type
                self.value = value
                self.line = line   # ← snapshot at token start
                self.col = col
        ```

        **Use position in parser errors:**

        ```python title="Error Message with Position" linenums="1"
        def expect(self, token_type):
            if self.current_token.type != token_type:
                t = self.current_token
                raise ParseError(
                    f"Expected {token_type} at line {t.line}, col {t.col}, "
                    f"but got {t.type} ({t.value!r})"
                )
        ```

        **Critical insight:** Snapshot line and column at the *start* of each token during lexing, not at parse time. By the time the parser raises an error, the lexer has long since moved past the relevant position. Python, Go, and Rust compilers all store source positions in their tokens this way, which is what lets CPython point at the exact character:

        ```text title="CPython 3.15 Syntax Error"
          File "calc.py", line 2
            b = 2 +* 3
                   ^
        SyntaxError: invalid syntax
        ```

## Key Takeaways

| Concept | What It Does |
|:--------|:-------------|
| **Lexer** | Breaks text into tokens |
| **Parser** | Builds tree from tokens |
| **Token** | Meaningful chunk (keyword, number, operator) |
| **AST** | Tree representing program structure |
| **Recursive Descent** | Each grammar rule = one function |
| **Precedence** | Handled by grammar structure (nesting depth) |

## What's Next

- **[Compilers vs. Interpreters](compilers_vs_interpreters.md)** — the third stage: what happens to the AST once the parser has built it.
- **[jq: Parsing JSON](https://tools.bradpenney.io/essentials/jq_parsing_json/)** — the practical side of the same tree structure: `jq` parses a JSON response, then walks its tree with filters.

## Further Reading

**On This Site**

- [Trees](../essentials/trees_basics.md) — tree structures and hierarchical data
- [Finite State Machines](finite_state_machines.md) — the foundation for lexers

**External**

- [**Crafting Interpreters**](https://craftinginterpreters.com/) by Robert Nystrom — free online book that builds two complete interpreters, recursive descent parser included

---

Parsing bridges the gap between human-readable text and computer-manipulable structure. It's where formal grammar theory meets production code: BNF rules become the error messages you read, the config formats you write, and the query languages you depend on. Every tool that reads structured text runs a parser. Knowing how parsers work turns those tools from black boxes into understandable systems you can reason about, debug, and extend.
