---
date: "2025-12-22 22:21"
title: "Compilers vs Interpreters Explained: How Code Runs"
description: "What compilers, interpreters, bytecode VMs, and JIT compilers actually do, and how that choice shapes build times, error timing, and deployment."
---

# Compilers vs. Interpreters: How Your Code Becomes Execution

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [Languages & Parsing](../essentials/regular_expressions.md){: .pathway-pill } [How Modern Software Really Runs on a CPU](https://bradpenney.io/pathways/cpu-to-cluster){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-file-tree: __Languages & Parsing__ — step 5 of 5

        ---

        ← [How Parsers Work](how_parsers_work.md) · **you are here** · *(last step)* →

        [Start the deep dive →](../essentials/regular_expressions.md)

    -   :material-chip: __How Modern Software Really Runs on a CPU__ — step 2 of 17

        ---

        ← [What Actually Happens When Your Code Runs](https://cs.bradpenney.io/essentials/cpu_and_machine_code/) · **you are here** · [The Stack, the Heap, and Virtual Memory](https://cs.bradpenney.io/essentials/stack_heap_virtual_memory/) →

        [Start the pathway →](https://bradpenney.io/pathways/cpu-to-cluster)

    </div>
<!-- PATHWAY_ROADMAP:END -->

"Python is interpreted, Go is compiled" is one of those lines repeated so often it's stopped meaning anything specific. Running `go build` produces a binary; running `python app.py` does something else entirely. But what, exactly?

The question matters more than trivia. It explains why Go programs start instantly and Python programs spin up a virtual machine. It explains why TypeScript errors appear in your editor before you run anything. It explains why a Java stack trace points to a source line even though the JVM is running bytecode, and what happens to a 500-line Python file before a single line of it executes. This page walks the compiler's pipeline, then the interpreter's, compares when each catches errors, and ends with the hybrids (bytecode VMs and JIT compilers) that most languages actually use.

!!! info "Learning Objectives"

    By the end of this article, you'll be able to:

    - Describe the compilation pipeline: source code → tokens → AST → IR → machine code
    - Distinguish compilers, interpreters, bytecode VMs, and JIT compilers. And give real examples of each
    - Explain why compiled and interpreted languages report errors at different times
    - Connect build times, deployment artifacts, and stack trace formats to the compile/interpret choice
    - Reason about the performance trade-offs between ahead-of-time compilation and JIT compilation

## Where You Might Have Seen This

The compile/interpret distinction shapes everyday development work:

- **Build times:** `cargo build` takes minutes on a large Rust project; `python script.py` starts instantly. That asymmetry is compilation work happening at different times.
- **Error timing:** a Go or Rust type error appears during `build`, before any code runs; a Python `TypeError` appears at runtime, only when that code path executes
- **Deployment artifacts:** shipping a Go service means shipping a single binary; shipping a Python service means shipping source files plus a Python runtime
- **Container image size:** a Go program built with `CGO_ENABLED=0` compiles to a single static binary that can run in a `FROM scratch` image (plus CA certificates if it makes TLS calls); Python requires the interpreter, standard library, and all dependencies
- **IDE autocomplete:** TypeScript's language server can autocomplete and flag errors because it compiles your code in the background as you type
- **`pyc` files:** the `.pyc` files Python creates in `__pycache__` are bytecode, an intermediate form between source and machine code, which makes CPython more than "purely interpreted"

## Why This Matters for Production Code

The translation strategy shows up in four places: speed, error timing, deployment, and debugging.

=== ":material-lightning-bolt: Performance Characteristics"

    Compiled languages (C, C++, Rust, Go) translate source code into native machine instructions *before* the program runs. At runtime, the CPU executes those instructions directly, with no translation overhead.

    Interpreted execution (a shell script, CPython's bytecode loop, early JavaScript engines) decides what each operation means while the program runs: looking up names, checking types, dispatching to the right handler. A compiler already resolved that work at build time.

    For CPU-bound code the difference is commonly one to two orders of magnitude; the [Computer Language Benchmarks Game](https://benchmarksgame-team.pages.debian.net/benchmarksgame/) shows its fastest CPython n-body program taking about 370 seconds against about 6 for Go and between 2 and 7 for C++, a gap of roughly 50 to 170 times. This is why game engines, database internals, and operating system kernels are written in C, C++, or Rust, while web frameworks and scripting are comfortable in Python or Ruby, where the time usually goes to I/O.

    JIT compilers (the JVM's HotSpot, V8 for JavaScript, PyPy for Python) narrow this gap by compiling hot code paths to native machine code at runtime, trading startup time for sustained performance.

=== ":material-bug: Error Detection Timing"

    When compilation happens affects when you discover bugs:

    | Error type | Compiled (before run) | Interpreted (at runtime) |
    |:-----------|:----------------------|:------------------------|
    | Type mismatch | Caught (in statically typed languages) | Only if that code path runs |
    | Missing variable | Always caught | Only when that line executes |
    | Syntax error | Always caught | At startup, when the file is compiled to bytecode |
    | Logic error | Never caught by either | Only when triggered |

    This is why "interpreted" and "dynamically typed" tend to go together: without a compilation step, type checking has to happen at runtime anyway. And it's why adding TypeScript to JavaScript (a compiled type-checking layer over a dynamically typed language) catches so many real bugs: it moves type errors from runtime to compile time. (Compiled doesn't guarantee strict, though: C's implicit conversions let many mismatches through, and pre-C99 C even accepted calls to undeclared functions.)

=== ":material-package-variant: Deployment and Portability"

    Compiled binaries are platform-specific: code compiled for Linux/amd64 won't run on macOS/arm64 without recompilation. This is why Go and Rust projects use cross-compilation targets (`GOOS=linux GOARCH=amd64 go build`).

    Interpreted languages trade this for portability: Python code runs on any platform with a Python interpreter. Bytecode formats add another layer: a `.class` file runs on any compatible JVM, the "Write Once, Run Anywhere" promise Sun made for Java in 1995. (Python's `.pyc` files are tied to one Python version and are a cache, not a distribution format.)

=== ":material-wrench: Debugging Experience"

    Interpreters can provide extremely precise error location: "line 47 of `utils.py`" because the interpreter knows exactly which source line it's currently executing. Source maps in transpiled JavaScript provide the same experience.

    A compiled binary without debug information knows only addresses. Debug builds (`-g` flags) embed source locations so debuggers can show source lines, and release builds often strip them for size. Go is a middle case: every binary keeps a compact line table, so a panic still reports file and line even when debug information is stripped.

## What a Compiler Actually Does

A compiler is a program that translates source code in one language into equivalent code in another language. Usually the target is machine code (native instructions for a specific CPU), but it could also be bytecode or even another high-level language.

The compilation pipeline has distinct phases:

<figure markdown>
![Three execution models on one map, split into before the program runs and while it runs, with the ahead-of-time compiler route highlighted. Ahead-of-time compiler (Go, Rust, C): source, lexer, parser, semantic analysis and code generation all happen before it runs, producing machine code that the CPU runs; the compiler is gone by then. Tree-walking interpreter: the source is parsed to an AST and walked, executing, every time it runs. Bytecode and virtual machine (Python, Java): a bytecode compiler produces bytecode, which a virtual machine executes; javac runs at build time, while CPython compiles on import and caches .pyc files.](../images/compilers_vs_interpreters/compiler.svg){ width="900" }
<figcaption>A compiler does all of its work before the program runs, and ships only machine code.</figcaption>
</figure>

1. **Lexing (tokenizing):** the source text is split into tokens: keywords (`func`, `if`), identifiers (`userName`), operators (`+`, `:=`), literals (`42`, `"hello"`)
2. **Parsing:** tokens are arranged into an Abstract Syntax Tree (AST) that represents the grammatical structure of the program (see [How Parsers Work](how_parsers_work.md))
3. **Semantic analysis:** type checking, name resolution, scope analysis; this is where `undefined variable` and type mismatch errors come from
4. **Code generation:** the verified AST is translated into machine instructions or an intermediate representation

All of this happens before the program runs. When it fails, you get a compile error. When it succeeds, you get a binary.

## What an Interpreter Actually Does

An interpreter does the same kinds of analysis, but **at runtime**: it parses the program when it starts, and resolves names and checks types as each operation executes.

The simplest model: the interpreter reads one statement, executes it, reads the next, executes it, and so on, like a live translator.

<figure markdown>
![Three execution models on one map, split into before the program runs and while it runs, with the tree-walking interpreter route highlighted. Ahead-of-time compiler (Go, Rust, C): source, lexer, parser, semantic analysis and code generation all happen before it runs, producing machine code that the CPU runs; the compiler is gone by then. Tree-walking interpreter: the source is parsed to an AST and walked, executing, every time it runs. Bytecode and virtual machine (Python, Java): a bytecode compiler produces bytecode, which a virtual machine executes; javac runs at build time, while CPython compiles on import and caches .pyc files.](../images/compilers_vs_interpreters/interpreter.svg){ width="900" }
<figcaption>An interpreter does its parsing while the program runs, every time it runs.</figcaption>
</figure>

The consequence: every time the program runs, the interpreter does this work again. Even `python -c "print('hi')"` takes about 10 milliseconds on a modern machine, mostly starting the runtime and importing its startup modules, before `print` is parsed and run. For a large application, importing (and compiling, if no cached `.pyc` exists) hundreds of modules adds far more.

## Why You Can Hot-Reload a Flask App, But Not a Go Binary

Save a change to a Python or JavaScript file and, in most dev setups, the running app just updates. Save a change to a `.go` or `.rs` file and nothing happens until it's rebuilt and restarted. That difference follows from everything above.

An interpreter is a running program that keeps treating the source (or its bytecode) as *data* it reads on every call, and data can be swapped out mid-flight. A compiler performs a one-way translation into opcodes the CPU executes directly; once that's done, the running process has no "source" left to consult, and nothing obvious to swap.

That said, "hot-reload" covers a few genuinely different things, worth telling apart:

- **A full, fast, automated restart.** What Flask's or Django's dev-server reloader actually does. It watches the files and kills and respawns the whole process the moment one changes. It *feels* live because it's instant and automatic, but it's a restart: any in-memory state that wasn't persisted is gone.

    That's easy to prove. A trivial Flask app returns its own process ID (PID) and an in-memory counter that increments per request:

    ```text title="Before and after touching the file, no code change needed"
    $ curl 127.0.0.1:5055/
    pid=1602188 counter=1
    $ curl 127.0.0.1:5055/
    pid=1602188 counter=2
    $ touch app.py
    # server.log: "Detected change in 'app.py', reloading" / "Restarting with stat"
    $ curl 127.0.0.1:5055/
    pid=1603138 counter=1
    ```

    New PID, counter back to 1: a different process, and Werkzeug's own log calls it "restarting."

- **REPL-style redefinition.** A Python, Ruby, or Node read-eval-print loop (REPL), or a Jupyter kernel, lets you redefine a function directly, and the *next call* uses the new version, in the same process, with all its state intact. This is closer to true live editing.
- **Real hot code swapping.** Erlang and Elixir's BEAM VM can replace a running module's code with zero downtime and no state loss, a capability the language was explicitly designed around (it's how telecom systems patch live call-handling code without dropping calls). Smalltalk and Lisp environments work the same way, treating the running program as a "live image" you edit in place rather than a fixed artifact you rebuild.

Natively compiled languages can only get close to the last two with heavy machinery, because the running process is machine code in memory with no source to point back to. Tools that do it (Visual Studio's Edit and Continue and Live++ for C++, plugin systems that reload a shared library with `dlopen`) work by compiling new machine code and patching it into the live process, with strict limits on what may change. The everyday Go tools, `air` and `CompileDaemon`, just automate the rebuild-and-restart cycle: the same restart Flask's reloader does.

## Error Timing in Practice

The most concrete difference between compiled and interpreted languages is *when* a type error gets caught. The same logical mistake (passing a number where a string is expected) is caught at completely different points:

=== ":material-language-python: Python"

    ```python title="Type Error at Runtime (Python)" linenums="1"
    def greet(name: str) -> str:
        return "Hello, " + name

    greet(42)  # TypeError: can only concatenate str (not "int") to str
    # Caught only when this line executes: if it's in a branch that never runs,
    # the bug is invisible. The `: str` annotation is a hint, not enforcement.
    ```

    **When caught:** runtime, only if the code path executes.

=== ":material-language-javascript: JavaScript"

    ```javascript title="Silent Coercion (JavaScript)" linenums="1"
    function greet(name) {
        return "Hello, " + name;
    }

    console.log(greet(42));  // "Hello, 42": no error, JavaScript coerces 42 to "42"
    // The bug silently "succeeds". TypeScript would catch this at compile time:
    // function greet(name: string): string { ... }
    // greet(42);  // TS2345: Argument of type 'number' is not assignable to 'string'
    ```

    **When caught:** never in JavaScript (silent coercion). TypeScript catches it before any code runs.

=== ":material-language-go: Go"

    ```go title="Type Error at Compile Time (Go)" linenums="1"
    package main

    import "fmt"

    func greet(name string) string {
        return "Hello, " + name
    }

    func main() {
        fmt.Println(greet(42))
        // cannot use 42 (untyped int constant) as string value in argument to greet
    }
    // go build fails, and no binary is produced
    ```

    **When caught:** compile time. `go build` rejects this before a single instruction executes.

=== ":material-language-rust: Rust"

    ```rust title="Type Error at Compile Time (Rust)" linenums="1"
    fn greet(name: &str) -> String {
        format!("Hello, {}", name)
    }

    fn main() {
        println!("{}", greet(42));
        // error[E0308]: mismatched types: expected `&str`, found integer
    }
    // rustc fails, and no binary is produced
    ```

    **When caught:** compile time. The Rust compiler rejects the mismatch before producing any output.

=== ":material-language-java: Java"

    ```java title="Type Error at Compile Time (Java)" linenums="1"
    public class Greeting {
        public static String greet(String name) {
            return "Hello, " + name;
        }

        public static void main(String[] args) {
            System.out.println(greet(42));
            // error: incompatible types: int cannot be converted to String
        }
    }
    // javac fails, and no .class file is produced
    ```

    **When caught:** compile time. `javac` rejects this before the JVM processes it.

=== ":material-language-cpp: C++"

    ```cpp title="Type Error at Compile Time (C++)" linenums="1"
    #include <iostream>
    #include <string>

    std::string greet(std::string name) {
        return "Hello, " + name;
    }

    int main() {
        std::cout << greet(42) << std::endl;
        // g++: error: could not convert '42' from 'int' to 'std::string'
    }
    // g++ / clang++ produce no binary
    ```

    **When caught:** compile time. The C++ compiler rejects the type mismatch before producing any object code.

## The Hybrid Reality: Bytecode and Virtual Machines

Modern "interpreted" languages rarely operate purely as described above. Python, Ruby, Lua, and the JVM languages all use a **hybrid approach**:

1. **Compile to bytecode:** the source is compiled to a compact intermediate representation (Python's `.pyc` files, Java's `.class` files). This step catches syntax errors and does some optimization.
2. **Execute bytecode in a virtual machine:** a specialized interpreter reads bytecode instructions (which are simpler and more uniform than source code) and executes them.

<figure markdown>
![Three execution models on one map, split into before the program runs and while it runs, with the bytecode and virtual machine route highlighted. Ahead-of-time compiler (Go, Rust, C): source, lexer, parser, semantic analysis and code generation all happen before it runs, producing machine code that the CPU runs; the compiler is gone by then. Tree-walking interpreter: the source is parsed to an AST and walked, executing, every time it runs. Bytecode and virtual machine (Python, Java): a bytecode compiler produces bytecode, which a virtual machine executes; javac runs at build time, while CPython compiles on import and caches .pyc files.](../images/compilers_vs_interpreters/bytecode.svg){ width="900" }
<figcaption>Bytecode splits the work: compile once to a simple format, then let a virtual machine run it.</figcaption>
</figure>

Java's bytecode portability is the design intention: compile once to `.class` files, run on any JVM on any platform. Python's `.pyc` files are a performance optimization: they skip re-compiling a module whose source hasn't changed.

## JIT Compilation: The Best of Both

**Just-in-time (JIT) compilation** takes the hybrid approach further: the virtual machine monitors which code runs frequently ("hot paths") and compiles those specific pieces to native machine code at runtime.

The result: a JIT-compiled program starts at interpreter speed, then approaches native speed as the JIT finds and compiles its hot paths.

- **V8** (Node.js, Chrome) JIT-compiles JavaScript, which is why Node.js is fast enough for production servers
- **HotSpot**, the standard JVM, JIT-compiles Java bytecode; after warmup, long-running Java services can come close to C++ on many workloads
- **PyPy** is a JIT-compiled Python implementation, often several times faster than CPython on long-running pure-Python code ([speed.pypy.org](https://speed.pypy.org/) tracks it benchmark by benchmark)
- **CPython** itself gained an experimental JIT in Python 3.13 ([PEP 744](https://peps.python.org/pep-0744/)), off by default and still early

The trade-off is warmup: the first requests run slowly while the JIT gathers profiles and compiles. That's one ingredient of a serverless "cold start", added on top of provisioning the environment, starting the runtime, and loading and initializing the code.

## Summary Table

The four approaches side by side:

| Approach | When translation happens | Examples | Trade-offs |
|:---------|:------------------------|:---------|:-----------|
| **Compiled** | Before runtime | Go, Rust, C, C++ | Fast runtime; slow build; early error detection |
| **Interpreted** | At runtime | Shell scripts, early JavaScript engines | Flexible; portable; slower; late error detection |
| **Bytecode VM** | Bytecode at build or load time, execution at runtime | CPython, Ruby (YARV), Lua | Portable bytecode; moderate performance |
| **JIT** | Hot paths at runtime | V8, HotSpot (JVM), PyPy | Near-native performance after warmup; warmup cost |
| **Transpiled** | Build time, target is another language | TypeScript → JS, Babel | Source-level benefits; adds build step |

In practice the table collapses into three tiers. **C++, Go, and Rust** hand the CPU real opcodes, produced at compile time: nothing stands between the program and the hardware at runtime. **CPython** hands its own bytecode to its own interpreter, a compiled C program running a fetch-decode-execute loop of its own on every operation. **Java and JavaScript (in Node)** start the same way, through the JVM and V8, but with a JIT built in to remove that extra layer for code that runs often enough. No program skips the CPU's [fetch-decode-execute cycle](../essentials/cpu_and_machine_code.md); some pay for an extra layer on top of it, until a JIT decides that layer is worth removing.

## Technical Interview Context

The compile/interpret distinction is relevant for system design interviews, language choice discussions, and questions about build pipelines and deployment.

??? question "Why does Go start up faster than Python?"

    Go compiles to native machine code ahead of time; the resulting binary runs directly on the CPU. Python starts its runtime on every invocation, then imports each module, compiling it to bytecode unless a current cache exists in `__pycache__`. The difference is when translation work happens: ahead of time (AOT) versus at runtime.

??? question "What causes Lambda / container cold start latency?"

    Several costs stack up: the platform provisions an execution environment, starts the language runtime, loads the code and its dependencies, and runs initialization (opening connections, reading config). JIT-compiled runtimes (the JVM, V8 in Node.js) add warmup on top: the first requests run as interpreted bytecode until the JIT has compiled the hot paths. AOT-compiled runtimes (Go, Rust, or Java compiled ahead of time with GraalVM Native Image) skip the warmup part.

??? question "What is AOT vs JIT compilation?"

    Ahead-of-time (AOT) compiles before the program runs (Go, Rust, C); the binary is fully optimized at build time. Just-in-time (JIT) compiles hot paths at runtime (JVM, V8, PyPy); startup is slower but the JIT can optimize based on actual runtime behavior.

??? question "Why does TypeScript need a build step if JavaScript doesn't?"

    TypeScript adds a compilation phase that type-checks your code and emits JavaScript. This catches type errors at build time (before any code runs) at the cost of a build step. It's a compiled layer over a dynamically typed language: the safety of static analysis without changing the runtime.

## Practice Problems

??? question "Practice 1: Choosing a Compilation Strategy"

    You're building a CLI tool that will be distributed to users across macOS, Linux, and Windows. It needs to start in under 100ms and have no runtime dependencies (no "please install Python first").

    Which approach (compiled, bytecode VM, or interpreted) best fits this use case? Why?

    ??? tip "Solution"

        **Compiled** (Go or Rust are popular choices for exactly this use case).

        - No runtime dependencies: a compiled binary is self-contained
        - Sub-100ms startup: no interpreter or VM startup overhead
        - Cross-platform: compile separate binaries for each target OS/arch (`GOOS=linux GOARCH=amd64 go build`)

        Tools like `kubectl`, `gh` (GitHub CLI), `ripgrep`, and `fd` are all compiled Go or Rust for these exact reasons.

??? question "Practice 2: Diagnosing Error Timing"

    For each scenario, identify whether the error would be caught at compile time or at runtime, and why.

    a. In TypeScript: calling a method that doesn't exist on a type
    b. In Python: dividing by zero in a function that's only called when the user provides input `0`
    c. In Go: assigning a string to a variable declared as `int`
    d. In any language: an infinite loop with no exit condition

    ??? tip "Solution"

        a. **Compile time:** TypeScript's compiler checks method existence against type definitions during `tsc`; error appears before any code runs.

        b. **Runtime:** Python only executes this code path when the user provides `0`; the error appears as a `ZeroDivisionError` at runtime, only when triggered.

        c. **Compile time:** Go is statically typed; `go build` rejects this type mismatch before the program runs.

        d. **Neither:** no compiler or interpreter can detect infinite loops in general (that's the halting problem, which is undecidable). A linter may flag an obvious `while True:` with no `break`, but the general case just runs forever.

## Key Takeaways

| Concept | What to Remember |
|:--------|:----------------|
| Compiler | Translates entire program to machine code before runtime; errors at build time |
| Interpreter | Translates and executes line by line at runtime; errors at execution time |
| Bytecode | Intermediate form between source and machine code; portable across platforms |
| Virtual Machine | The interpreter that runs bytecode (CPython, JVM, CLR) |
| JIT | Compiles hot code paths to native instructions at runtime; near-native speed after warmup |
| Static typing + compiled | Type errors caught before runtime; why Go/Rust/TypeScript catch bugs early |
| Cold start | Cost of JIT warmup or interpreter startup; matters for serverless and short-lived containers |

## What's Next

- **[The Stack, the Heap, and Virtual Memory](../essentials/stack_heap_virtual_memory.md)** — where compiled instructions and their data live while they run, and why a process can trust that its memory is its own.

## Further Reading

**On This Site**

- [How Parsers Work](how_parsers_work.md) — the lexing and parsing phases that both compilers and interpreters share
- [Finite State Machines](finite_state_machines.md) — the theory behind lexers; how source text is tokenized
- [Regular Expressions](regular_expressions.md) — the pattern matching that drives tokenization

**External**

- [*Introduction to Computing*](https://computingbook.org/) by David Evans, Chapter 3 — the motivation for formal languages over natural languages, and Scheme as an example of a language designed for interpretation
- [*Crafting Interpreters*](https://craftinginterpreters.com/) by Robert Nystrom — a complete walk-through of building both a tree-walking interpreter and a bytecode VM

"Python is slow" and "Go is fast" are statements about when translation work happens and what it costs at runtime. Neither approach is universally better; they're different trade-offs for different problems.
