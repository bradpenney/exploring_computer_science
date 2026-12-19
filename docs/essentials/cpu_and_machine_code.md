---
date: "2026-07-26 09:00"
title: "Fetch-Decode-Execute: How CPUs Actually Run Your Code"
description: "CPUs never run Python or Go source; they run machine code. The fetch-decode-execute cycle, registers, and real disassembly from six languages."
---

# What Actually Happens When Your Code Runs

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [How Programs Actually Run](cpu_and_machine_code.md){: .pathway-pill } [How Modern Software Really Runs on a CPU](https://bradpenney.io/pathways/cpu-to-cluster){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-cpu-64-bit: __How Programs Actually Run__ — step 1 of 2

        ---

        ← *(first step)* · **you are here** · [The Stack, the Heap, and Virtual Memory](stack_heap_virtual_memory.md) →

        [Start the deep dive →](cpu_and_machine_code.md)

    -   :material-chip: __How Modern Software Really Runs on a CPU__ — step 1 of 17

        ---

        ← *(first step)* · **you are here** · [Compilers vs. Interpreters](https://cs.bradpenney.io/efficiency/compilers_vs_interpreters/) →

        [Start the pathway →](https://bradpenney.io/pathways/cpu-to-cluster)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Profiling a hot loop and watching a flame graph collapse into one function that eats most of the CPU time is routine work. "Instructions per cycle" shows up in a `perf` report, and `top` shows a process pinned at 100% CPU. Both describe *something* running, without saying what "running" means at the level of the hardware.

The fact underneath them: **a CPU never executes a line of Python, Go, JavaScript, or Rust.** It executes exactly one language, machine code, and this page shows what that language looks like, the loop the CPU runs it with, and how each of six languages gets from source code to it.

## Where You Might Have Seen This

This layer shows up more often than it gets credit for:

- **`perf` and flame graphs:** every sample is the CPU caught mid-instruction, and the "self time" you're optimizing is instructions, not code.
- **`objdump -d` or a debugger's disassembly view:** the wall of `mov`, `add`, `cmp`, `jmp` you've scrolled past is the actual program the CPU runs.
- **"Segmentation fault (core dumped)":** the CPU tried to execute or access something the hardware refused, and this is the layer where that refusal happens.
- **Cross-compiling for ARM vs x86-64** (Apple Silicon Macs, AWS Graviton instances): you're not translating your code, you're generating an entirely different set of machine instructions for a different hardware dialect.
- **"JIT warmup":** a **just-in-time (JIT) compiler** translates code to machine instructions while the program runs, rather than ahead of time. [Compilers vs. Interpreters](../efficiency/compilers_vs_interpreters.md#jit-compilation-the-best-of-both) covers it in depth, including the JVM/V8/PyPy examples.

## The Machine's Only Language

A CPU is a piece of silicon wired to do one thing on a loop, forever: read a number from memory, treat that number as an instruction, and act on it. That's the whole job. The "number" is called an **opcode**, and the full vocabulary of opcodes a given CPU understands is its **instruction set architecture (ISA)**: x86-64 on most servers and laptops, ARM64 on Apple Silicon and most phones, and RISC-V, an open ISA used mostly in embedded chips so far. [x86, ARM, and RISC-V](../efficiency/systems/x86_arm_risc.md) covers why those three vocabularies are genuinely different, not just different names for the same thing.

Every one of these opcodes does something almost insultingly small:

| Instruction (x86-64, simplified) | What it does |
|---|---|
| `mov rax, 5` | Copy the value 5 into register `rax` |
| `add rax, rbx` | Add the value in `rbx` to `rax` |
| `cmp rax, rcx` | Compare `rax` and `rcx`, set flags |
| `jne 0x401020` | Jump to that address if the last comparison wasn't equal |
| `call 0x401200` | Push a return address, jump to a function |
| `ret` | Pop a return address, jump back |

No loops. No functions, in the sense you mean them: `call` and `ret` are the entire mechanism, and every language's function-call convention is built out of them. No variables with names, just numbered **registers**, a handful of tiny, extremely fast storage slots built directly into the CPU (typically 16 general-purpose ones on x86-64), plus addresses into RAM for everything that doesn't fit. `if`, `for`, and `while` are all, underneath, comparisons and jumps.

Everything you've ever written (a Django view, a React component, a Kubernetes controller) eventually reduces to a long sequence of instructions built from this tiny vocabulary. That reduction is what a compiler or interpreter does; **[Compilers vs. Interpreters](../efficiency/compilers_vs_interpreters.md)** covers exactly how. This article is about what happens *after* that reduction: what the CPU does with the result.

## The Fetch-Decode-Execute Cycle

The CPU runs a loop with three steps, over and over, billions of times a second:

<figure markdown>
![The fetch-decode-execute loop. Memory holds instruction bytes; the program counter holds 0x401000. Fetch reads the bytes at the PC, 48 01 D8. Decode works out that opcode 01 means add, on registers rax and rbx: add rax, rbx. Execute has the arithmetic unit add, so rax gets the sum. Advance moves the PC forward by the instruction's 3 bytes, to 0x401003, unless a jump sets it instead. Every language feature compiles down to a long sequence of turns of this loop.](../images/cpu_and_machine_code/fetch_decode_execute.svg){ width="900" }
<figcaption>The real bytes 48 01 D8 are add rax, rbx. Every program is a long run of turns of this loop.</figcaption>
</figure>

1. **Fetch.** The CPU reads the instruction sitting at the address held in the **program counter (PC)**, a register that always points at "what runs next."
2. **Decode.** Circuitry figures out what that instruction actually means: which opcode, which registers or memory addresses it touches.
3. **Execute.** The CPU does it: an arithmetic unit adds two numbers, a comparison sets a flag, a jump overwrites the program counter with a new address.

Then the program counter advances (or gets overwritten by a jump), and the cycle repeats. Every abstraction a language offers (objects, closures, `async`/`await`, list comprehensions) is a story told about a much longer sequence of this three-step loop.

Real CPUs keep the *illusion* of one instruction at a time while doing far more: a **pipeline** fetches the next instructions while earlier ones are still executing, a superscalar core issues several per clock cycle, and out-of-order execution runs independent instructions early. All of that is arranged so the results come out exactly as if the simple loop had run, which is why the simple loop remains the right model for reasoning about a program.

### Seeing It Happen

Here's a function too small to hide anything, in each of six common languages. The goal is the same in every tab: get past the source code to what actually executes underneath it.

=== ":material-language-python: Python"

    ```python title="add.py" linenums="1"
    def add(a, b):
        return a + b
    ```

    CPython doesn't produce CPU machine code from this at all. It compiles to its own **bytecode**, instructions for the CPython virtual machine, not the hardware. See it directly:

    ```bash title="Disassemble Python Bytecode"
    python3 -m dis add.py
    ```

    ```text title="CPython 3.12 Bytecode for add"
      1           RESUME                   0

      2           LOAD_FAST                0 (a)
                  LOAD_FAST                1 (b)
                  BINARY_OP                0 (+)
                  RETURN_VALUE
    ```

    `dis` on a file prints the module-level code first (the instructions that create the function), then each function; the `add` part is shown here. Exact opcodes change between versions: 3.13 fuses the two loads into one `LOAD_FAST_LOAD_FAST` instruction, and 3.14 renames it again.

    That's a real layer of indirection C never pays: CPython's own compiled C code is what actually executes on the CPU, and *it* interprets these bytecode instructions one at a time on the program's behalf.

=== ":material-language-javascript: JavaScript"

    ```javascript title="add.js" linenums="1"
    function add(a, b) {
        return a + b;
    }
    ```

    Node's V8 engine compiles this to its own bytecode for the Ignition interpreter first, not native machine code:

    ```bash title="Dump V8 Bytecode"
    node --print-bytecode --print-bytecode-filter=add add.js
    ```

    ```text title="V8 Ignition Bytecode (Node 26, trimmed; details vary by V8 version)"
    [generated bytecode for function: add]
      Ldar a1
      Add a0, FBV[0]
      Return
    ```

    `Ldar a1` loads argument `b` into V8's accumulator register, `Add a0` adds argument `a` to it, and `FBV[0]` names the feedback slot where V8 records which types it has seen, the information its JIT compiler uses later.

    If `add` runs often enough, V8's JIT compiler ([covered in depth here](../efficiency/compilers_vs_interpreters.md#jit-compilation-the-best-of-both)) compiles this bytecode to real machine code, skipping the interpreter entirely on later calls.

=== ":material-language-go: Go"

    ```go title="add.go" linenums="1"
    package main

    func add(a, b int) int {
        return a + b
    }
    ```

    Go compiles directly to native machine code, ahead of time. There's no bytecode and no interpreter; Go's runtime (the garbage collector and goroutine scheduler) is compiled into the same binary as ordinary machine code. Add a `func main() { println(add(1, 2)) }` so the program links, then:

    ```bash title="Compile and Disassemble"
    go build -gcflags="-N -l" -o add add.go
    go tool objdump -s 'main.add' add
    ```

    ```text title="Resulting x86-64 Machine Code (Go 1.27, optimizations off, addresses trimmed)"
    TEXT main.add(SB) add.go
      55                  PUSHQ BP
      4889e5              MOVQ SP, BP
      4883ec08            SUBQ $0x8, SP
      4889442418          MOVQ AX, 0x18(SP)
      48895c2420          MOVQ BX, 0x20(SP)
      48c7042400000000    MOVQ $0x0, 0(SP)
      4801d8              ADDQ BX, AX
      48890424            MOVQ AX, 0(SP)
      4883c408            ADDQ $0x8, SP
      5d                  POPQ BP
      c3                  RET
    ```

    Same destination as C, different toolchain: real x86-64 opcodes, generated by `go build` instead of `gcc`. Since Go 1.17, arguments arrive in registers (`a` in `AX`, `b` in `BX`); `-N -l` turns off optimization and inlining, which is why the values are also copied to the stack.

=== ":material-language-rust: Rust"

    ```rust title="add.rs" linenums="1"
    #[no_mangle]
    pub extern "C" fn add(a: i32, b: i32) -> i32 {
        a + b
    }
    ```

    Also compiled ahead of time to native machine code, via LLVM. `#[no_mangle]` keeps the symbol named plain `add`, and building a shared library (`cdylib`) guarantees the function is emitted:

    ```bash title="Compile and Disassemble"
    rustc -O --crate-type cdylib add.rs
    objdump -d libadd.so
    ```

    ```text title="Resulting x86-64 Machine Code (addresses vary)"
    00000000000122b0 <add>:
       122b0: 8d 04 37     lea    (%rdi,%rsi,1),%eax
       122b3: c3           ret
    ```

    Optimized Rust often compiles *smaller* than the unoptimized C++ in the last tab: `lea` computes the sum as a side effect of an address calculation, one instruction instead of several.

=== ":material-language-java: Java"

    ```java title="Add.java" linenums="1"
    public class Add {
        public static int add(int a, int b) {
            return a + b;
        }
    }
    ```

    Java compiles to JVM bytecode, a different, longer-lived VM target than Python's, designed from the start to be JIT-compiled by HotSpot at runtime:

    ```bash title="Compile and Disassemble"
    javac Add.java
    javap -c Add
    ```

    ```text title="JVM Bytecode"
    public static int add(int, int);
        Code:
           0: iload_0
           1: iload_1
           2: iadd
           3: ireturn
    ```

    `iadd` is a JVM instruction, not an x86-64 one. The JVM's own C++ implementation is what actually executes on the CPU, interpreting this bytecode until HotSpot's JIT decides `add` is hot enough to compile directly.

=== ":material-language-cpp: C++"

    ```cpp title="add.cpp" linenums="1"
    int add(int a, int b) {
        return a + b;
    }
    ```

    Compile it with optimization off, so every step stays visible, then disassemble the result (`-C` turns the compiler's mangled symbol name, `_Z3addii`, back into `add(int, int)`):

    ```bash title="Compile and Disassemble"
    g++ -O0 -c add.cpp -o add.o
    objdump -dC add.o
    ```

    ```text title="Resulting x86-64 Machine Code"
    0000000000000000 <add(int, int)>:
       0:   55                      push   %rbp
       1:   48 89 e5                mov    %rsp,%rbp
       4:   89 7d fc                mov    %edi,-0x4(%rbp)
       7:   89 75 f8                mov    %esi,-0x8(%rbp)
       a:   8b 55 fc                mov    -0x4(%rbp),%edx
       d:   8b 45 f8                mov    -0x8(%rbp),%eax
      10:   01 d0                   add    %edx,%eax
      12:   5d                      pop    %rbp
      13:   c3                      ret
    ```

    Nine instructions to add two numbers and return. `a + b` in source code isn't one operation to the hardware. It's "load `a` into a register, load `b` into a register, add them, put the result somewhere the caller can find it." The hex bytes on the left (`55`, `48 89 e5`, ...) are the literal opcodes: the numbers the fetch step reads directly out of memory. `objdump` translates them into names a human can read; the CPU never sees `mov` or `add`, only `48 89 e5`.

Six languages, three tiers underneath them (native code, a bytecode VM with a JIT, and a bytecode interpreter): none of them skip the cycle from the previous section, and some pay for an extra layer of it. [Compilers vs. Interpreters](../efficiency/compilers_vs_interpreters.md#summary-table) covers exactly where that extra layer comes from and what it costs.

## Why This Matters for Production Code

Four everyday production facts follow directly from the loop:

- **"CPU-bound" has a literal meaning.** When a profiler says your service is CPU-bound, it means the fetch-decode-execute loop is the bottleneck, not I/O wait. Optimizing means reducing the *number of instructions* on the hot path, or making each one cheaper (better cache locality, fewer branches the CPU predicts wrong).
- **Interpreter overhead is real overhead.** A Python interpreter is a C program running its own fetch-decode-execute-shaped loop *on top of* the hardware's: for every bytecode instruction in your `.pyc`, it fetches, decodes, and executes a chunk of C that then does the real work. That's an extra layer of indirection your compiled Go service doesn't pay for, and it's the actual mechanism behind "Python is slower than Go," not a vague reputation.
- **"Compiled for the wrong architecture" is a same-day production incident.** A binary built for x86-64 contains x86-64 opcodes, and an ARM64 CPU's decode stage can't run them at all (the kernel refuses with `exec format error`). This is why multi-architecture container images exist, and why "works on an Intel laptop, fails on the ARM build server" is a machine-code problem wearing a container costume.
- **Branch-heavy code has a real, measurable cost.** Modern CPUs guess which way an `if` will go before they know, so they can keep the pipeline full: a wrong guess means throwing away work. This is why "the fast path should be the common path" is engineering advice with a mechanism behind it, not superstition.

## Technical Interview Context

Two interview questions turn on this layer:

- **"Why is Python slower than C for CPU-bound work?":** the honest answer isn't "Python is interpreted" as a fact to recite; it's that CPython's bytecode interpreter is itself a compiled C program executing its own fetch-decode-execute loop for every one of your bytecode instructions, adding a full layer of indirection C code skipped entirely.
- **"What does 'undefined behavior' actually mean in C?":** often, it means the compiler generated a machine instruction sequence that assumed something about your program (like signed integer overflow never happening) that turned out to be false, and there's no fetch-decode-execute step that checks for it. The hardware does exactly what the instructions say, even when the instructions encode a mistake.

## Practice Problems

??? question "Practice Problem 1: The Missing Instruction"

    Looking at the C++ tab's disassembly, why are there instructions to save `%rbp` (`push %rbp` / `mov %rsp,%rbp`) that have nothing to do with adding two numbers?

    ??? tip "Solution"
        Those instructions set up a **stack frame**: bookkeeping so the function can find its own local variables and arguments, and so the caller's stack frame is preserved and restorable when this function returns. It's the machine-code reality behind every function call; the calling convention has to be built out of the same `mov`/`push`/`call`/`ret` vocabulary as everything else. [The Stack, the Heap, and Virtual Memory](stack_heap_virtual_memory.md) covers what that stack actually is.

??? question "Practice Problem 2: Same Source, Different Machine Code"

    If you compiled `add.cpp` with optimizations on (`g++ -O2` instead of `-O0`), the resulting instructions would very likely be *fewer and different*, possibly the same single `lea` trick the Rust tab already shows, with no stack frame at all. Why does the source code staying identical not mean the machine code stays identical?

    ??? tip "Solution"
        The compiler isn't a translator that maps each line to a fixed instruction sequence. It's free to produce *any* instruction sequence that has the same observable behavior. `-O0` prioritizes fast, predictable compilation and easy debugging (each line maps close to 1:1 with generated code); `-O2` is allowed to eliminate the stack frame entirely, keep values in registers instead of memory, and inline the whole function at its call site. Same contract, wildly different machine code: exactly why disassembly, not source code, is the ground truth for "what will actually run."

## Key Takeaways

| Concept | What It Means |
|---|---|
| **Machine code** | The only language a CPU executes: a sequence of numeric opcodes, nothing more |
| **Instruction set architecture (ISA)** | The specific vocabulary of opcodes a CPU family understands: [x86-64, ARM64, and RISC-V](../efficiency/systems/x86_arm_risc.md) are genuinely different, not just different names |
| **Register** | A tiny, extremely fast storage slot built into the CPU itself: where active work happens |
| **Fetch-decode-execute** | The three-step loop, repeated billions of times a second, that is the entire mechanism of "running a program" |
| **Program counter** | The register that always points at the next instruction to fetch |
| **CPU-bound** | The fetch-decode-execute loop itself is the bottleneck, not waiting on I/O |

Everything you write eventually becomes this: a long list of opcodes and a CPU that has no idea, and no need to know, whether they came from Python, Rust, or a Makefile. The next layer up the stack, the operating system deciding *when* your instructions get to run at all, is where that indifference starts to matter operationally.

## What's Next

This article started from machine code and never explained how your source code actually became those instructions. That translation step (compiling or interpreting) is its own subject. **[Compilers vs. Interpreters](../efficiency/compilers_vs_interpreters.md)** covers it in full.

---

## Further Reading

### Related Reading

- **[Compilers vs. Interpreters](../efficiency/compilers_vs_interpreters.md):** how your code becomes the machine code covered here.
- **[The Stack, the Heap, and Virtual Memory](stack_heap_virtual_memory.md):** what the "memory" in `mov -0x4(%rbp)` actually refers to.
- **[Recursion](recursion.md):** the call stack, from the language's-eye view.

### External Resources

- [Compiler Explorer (Godbolt)](https://godbolt.org/): paste code in any of a dozen languages, see the real generated assembly, live, for free.
- [Agner Fog's Optimization Manuals](https://www.agner.org/optimize/): the canonical deep reference on what CPUs actually do with instructions, for when "why is this loop slow" needs a real answer.
