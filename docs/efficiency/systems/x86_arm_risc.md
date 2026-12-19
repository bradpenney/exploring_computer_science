---
date: "2026-07-28 09:00"
title: "x86 vs ARM vs RISC-V: CPU Instruction Sets Explained"
description: "Why one program ships as separate x86-64 and ARM64 builds, why an image built on an Apple Silicon laptop fails in x86 CI, and what RISC-V changes."
---

# x86, ARM, and RISC-V: Why Your CPU's Instruction Set Isn't a Detail

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [Operating Systems](operating_system_basics.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-desktop-classic: __Operating Systems__ — step 4 of 4

        ---

        ← [How the OS Scheduler Actually Decides](os_scheduler.md) · **you are here** · *(last step)* →

        [Start the deep dive →](operating_system_basics.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Download pages for desktop software (an editor, a container engine, a database client) rarely offer one file. They offer a menu: macOS (Apple Silicon), macOS (Intel), Windows, Linux (x86_64), Linux (ARM64). The *same program* needs separate builds to do the same job, because each build speaks a different processor's language.

That menu reflects engineering decisions made decades apart by different chip designers, and it has production consequences: a container image that fails in CI, a cloud bill, a choice of server instance. **[What Actually Happens When Your Code Runs](../../essentials/cpu_and_machine_code.md)** established that every program eventually becomes opcodes for one specific instruction set architecture (ISA). This page compares the two design philosophies (CISC and RISC) and the three major ISAs that embody them, disassembles one function on all three, weighs how much the ISA really matters for power, and ends with what it means for multi-architecture container images.

## Where You Might Have Seen This

The instruction set surfaces in more places than download menus:

- **That download menu itself:** one program, five files, because there's no such thing as a single set of opcodes that runs on every architecture.
- **`exec format error`** running a container built for the wrong architecture. The kernel tried to execute opcodes its CPU doesn't have.
- **`docker buildx build --platform linux/amd64,linux/arm64`:** building the *same* source twice, into two genuinely different sets of machine instructions.
- **AWS Graviton, Google Axion, Azure Cobalt:** cloud providers' own ARM-based server chips, sold specifically on a price-performance advantage.
- **Phones and tablets:** almost all run ARM chips, an architecture first designed in the mid-1980s, with low power as a design goal from the start.

## Two Philosophies for the Same Job

**x86-64** (what almost every laptop, desktop, and traditional cloud server runs) is a **CISC** (Complex Instruction Set Computer) design. Its instructions are *variable-length* (anywhere from 1 to 15 bytes) and individually powerful: a single x86 instruction can read from memory, perform arithmetic, and write the result back to memory, all in one opcode, with several different addressing modes for how it locates that memory.

**ARM** (and, differently, **RISC-V**) are **RISC** (Reduced Instruction Set Computer) designs. Instructions are *fixed-length* (always 32 bits in 64-bit ARM; 32 bits in base RISC-V, with an optional 16-bit compressed form for common instructions) and deliberately simple: a **load/store architecture**, where only dedicated `load`/`store` instructions ever touch memory at all, and every arithmetic instruction operates purely on registers.

<figure markdown>
![The same job, a = a + b with both values in memory, on two architectures. x86-64, a CISC design, takes 2 instructions: mov rax, (b) loads b, then add (a), rax reads a, adds and writes a back, because arithmetic may read and write memory; even so it needs the load first, since no x86 instruction takes two memory operands. ARM64, a RISC design, takes 4: ldr x0, (a) and ldr x1, (b) load the values, add x0, x0, x1 works on registers only, and str x0, (a) stores the result; only load and store touch memory, and every instruction is a fixed 4 bytes. Addresses are written symbolically.](../../images/x86_arm_risc/cisc_risc.svg){ width="900" }
<figcaption>CISC packs memory access into arithmetic; RISC keeps them apart. Both still touch memory three times.</figcaption>
</figure>

Same job, same result, genuinely different instructions underneath, not just different names for the same opcodes.

### Seeing It Happen

The clearest demonstration is one trivial function, compiled for all three ISAs by each language that produces native code at build time (outputs below are from Go 1.27, Rust 1.92, and GCC 16):

=== ":material-language-go: Go"

    ```go title="add.go" linenums="1"
    package main

    //go:noinline
    func add(a, b int) int {
        return a + b
    }

    func main() { println(add(2, 3)) }
    ```

    Unlike Python or JavaScript, Go compiles straight to native machine code, so this has to happen three times. (`//go:noinline` keeps the compiler from inlining `add` into `main`, which would leave nothing to disassemble; a `main` package won't build without `main()`.)

    ```bash title="Build for Three Architectures, Then Disassemble Natively"
    GOARCH=amd64   go build -o add-amd64   add.go
    GOARCH=arm64   go build -o add-arm64   add.go
    GOARCH=riscv64 go build -o add-riscv64 add.go

    objdump -d add-amd64          | grep -A2 '<main.add>:'
    aarch64-elf-objdump -d add-arm64   | grep -A2 '<main.add>:'
    riscv64-elf-objdump -d add-riscv64 | grep -A2 '<main.add>:'
    ```

    ```text title="x86-64"
    000000000047db00 <main.add>:
      47db00: 48 01 d8    add    %rbx,%rax
      47db03: c3          ret
    ```

    ```text title="ARM64"
    0000000000087f10 <main.add>:
      87f10: 8b010000    add x0, x0, x1
      87f14: d65f03c0    ret
    ```

    ```text title="RISC-V, RV64GC (compressed extension active, Go's default)"
    000000000006d630 <main.add>:
      6d630: 952e        add a0,a0,a1
      6d632: 00008067    ret
    ```

    Same `go build`, one environment variable, three genuinely different binaries: exactly what a multi-platform container build automates. (Addresses vary between Go versions.) All three converge on the same shape here, one register-to-register `add` and one `ret`, because Go passes arguments in registers on all three; the function is trivial enough that the architecture barely shows through until the C++ tab, where `-O0` stops smoothing it over.

=== ":material-language-rust: Rust"

    ```rust title="add.rs" linenums="1"
    #[no_mangle]  // (1)!
    pub extern "C" fn add(a: i32, b: i32) -> i32 {
        a + b
    }
    ```

    1. Without this, Rust mangles the symbol into something like `_ZN3add3add17h...E` to support overloading and generics. `#[no_mangle]` keeps the symbol readable as plain `add` in the disassembly below; it changes nothing about the generated instructions.

    Also compiled ahead of time, also needs a build per target. `--emit=obj` skips linking entirely, since disassembling one function doesn't need a runnable binary, and that sidesteps needing a cross-linker for each target (each target is added once with `rustup target add`):

    ```bash title="Build for Three Architectures, Then Disassemble Natively"
    rustc -O --target x86_64-unknown-linux-gnu   --crate-type lib --emit=obj add.rs -o add-x86_64.o
    rustc -O --target aarch64-unknown-linux-gnu  --crate-type lib --emit=obj add.rs -o add-arm64.o
    rustc -O --target riscv64gc-unknown-linux-gnu --crate-type lib --emit=obj add.rs -o add-riscv64.o

    objdump -d add-x86_64.o             | grep -A2 '<add>:'
    aarch64-elf-objdump -d add-arm64.o  | grep -A2 '<add>:'
    riscv64-elf-objdump -d add-riscv64.o | grep -A2 '<add>:'
    ```

    ```text title="x86-64"
    0000000000000000 <add>:
       0: 8d 04 37    lea    (%rdi,%rsi,1),%eax
       3: c3          ret
    ```

    ```text title="ARM64"
    0000000000000000 <add>:
       0: 0b000020    add w0, w1, w0
       4: d65f03c0    ret
    ```

    ```text title="RISC-V, RV64GC (compressed extension active, the toolchain's default)"
    0000000000000000 <add>:
       0: 9d2d        addw a0,a0,a1
       2: 8082        ret
    ```

    Optimized Rust collapses to almost nothing on all three: one `add`-family instruction and a return. RISC-V and ARM64 land on nearly the same shape; x86-64's `lea` trick is the odd one out, folding the addition into an address calculation. RISC-V's version here is only 2 bytes per instruction, not 4, because real-world RV64GC toolchains default to the compressed extension, which packs common instructions into 16 bits. The next tab turns compression off deliberately, to compare RISC-V against ARM64's always-4-bytes rule on equal footing.

=== ":material-language-cpp: C++"

    ```cpp title="add.cpp" linenums="1"
    int add(int a, int b) {
        return a + b;
    }
    ```

    Compiled straight to native machine code, same as Go and Rust. The same three-target story:

    ```bash title="Build for Three Architectures, Then Disassemble Natively"
    g++ -O0 -c add.cpp -o add-x86_64.o
    aarch64-elf-g++ -O0 -c add.cpp -o add-arm64.o
    riscv64-elf-g++ -O0 -march=rv64g -mabi=lp64d -c add.cpp -o add-riscv64.o   # (1)!

    objdump -d add-x86_64.o             | grep -A20 '<_Z3addii>:'
    aarch64-elf-objdump -d add-arm64.o  | grep -A20 '<_Z3addii>:'
    riscv64-elf-objdump -d add-riscv64.o | grep -A20 '<_Z3addii>:'
    ```

    1. `-march=rv64g` deliberately excludes the compressed extension (the `C` in `RV64GC`), so every instruction below is a full 4 bytes: the fair comparison against ARM64's fixed-length rule. The Rust tab above showed what the same function looks like *with* compression on, which is the more common real-world default.

    ```text title="x86-64 Machine Code"
    0000000000000000 <_Z3addii>:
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

    Twenty bytes across 9 instructions, of three different lengths: `push` is one byte, `add %edx,%eax` two, `mov %esi,-0x8(%rbp)` three. The CISC-style `mov` freely reads and writes memory at `-0x4(%rbp)` directly; nothing here is dedicated purely to load or store.

    ```text title="ARM64 Machine Code"
    0000000000000000 <_Z3addii>:
       0:   d10043ff    sub    sp, sp, #0x10
       4:   b9000fe0    str    w0, [sp, #12]
       8:   b9000be1    str    w1, [sp, #8]
       c:   b9400fe1    ldr    w1, [sp, #12]
      10:   b9400be0    ldr    w0, [sp, #8]
      14:   0b000020    add    w0, w1, w0
      18:   910043ff    add    sp, sp, #0x10
      1c:   d65f03c0    ret
    ```

    Every instruction exactly 4 bytes: fixed-length, always. `w0`/`w1` get explicitly `str`'d to the stack and `ldr`'d back before the `add` itself: the load/store discipline, spelled out as separate steps. (The symbol is the C++-mangled `_Z3addii`, "`add`, taking two `int`s", rather than plain `add`: unlike the Rust tab, this one has no `extern "C"` telling the compiler to skip mangling. `objdump -dC` would demangle it.)

    ```text title="RISC-V Machine Code (base ISA, compressed extension disabled)"
    0000000000000000 <_Z3addii>:
       0:   fe010113    addi   sp,sp,-32
       4:   00113c23    sd     ra,24(sp)
       8:   00813823    sd     s0,16(sp)
       c:   02010413    addi   s0,sp,32
      10:   00050793    mv     a5,a0
      14:   00058713    mv     a4,a1
      18:   fef42623    sw     a5,-20(s0)
      1c:   00070793    mv     a5,a4
      20:   fef42423    sw     a5,-24(s0)
      24:   fec42783    lw     a5,-20(s0)
      28:   00078713    mv     a4,a5
      2c:   fe842783    lw     a5,-24(s0)
      30:   00f707bb    addw   a5,a4,a5
      34:   0007879b    sext.w a5,a5
      38:   00078513    mv     a0,a5
      3c:   01813083    ld     ra,24(sp)
      40:   01013403    ld     s0,16(sp)
      44:   02010113    addi   sp,sp,32
      48:   00008067    ret
    ```

    RISC-V shares ARM64's discipline (explicit stack spills, explicit reloads, `add`/`addw` only ever touching registers, never memory directly), but its `-O0` output here is noticeably longer: a real frame pointer (`s0`) saved and restored alongside the return address, and an extra `sext.w` to sign-extend the 32-bit result before it's usable as a 64-bit value. Same RISC philosophy, a chattier compiler at this specific optimization level. x86-64 is still the one that looks fundamentally different, because it's the only CISC design of the three.

!!! tip "Where Are Python, JavaScript, and Java?"

    Not shown above on purpose. None of them normally produce architecture-specific machine code from source at build time: they compile to bytecode for their own virtual machine first (CPython's bytecode, V8's, the JVM's), and that bytecode is the same whether it ends up running on x86-64, ARM64, or RISC-V. The step that eventually gets *them* to real machine code (a JIT compiler, at runtime) is covered in [Compilers vs. Interpreters](../compilers_vs_interpreters.md). The architecture still matters to them in two places: the interpreter or VM itself is a native binary built per ISA, and so are compiled extensions, which is why `pip` downloads separate wheels for `x86_64` and `aarch64` and why an image's Python dependencies must match its platform.

## Why Fixed-Length, Simple Instructions Win on Power

A CPU has to **decode** every instruction before executing it: work the **[fetch-decode-execute cycle](../../essentials/cpu_and_machine_code.md)** does billions of times a second. The two designs pay a very different price for that.

=== ":material-cpu-64-bit: x86-64 (Variable-Length Decode)"

    Variable-length x86 instructions mean the decoder doesn't know where the *next* instruction starts until it has worked out the length of the current one, so decoding several at once takes extra circuitry. Modern x86 chips spend real silicon on a stage that translates these instructions into simpler internal micro-ops, and add a **micro-op cache** so hot loops skip decoding altogether.

=== ":material-chip: ARM & RISC-V (Fixed-Length Decode)"

    Fixed-length instructions sidestep that: the decoder always knows exactly where the next instruction starts, so several instructions can be decoded in parallel with simpler circuitry. Simpler decode logic means fewer transistors switching per instruction, so less power drawn.

??? tip "How Much Credit Does the ISA Actually Deserve?"

    Less than the reputation suggests. Measurements on AMD's Zen 2 found that the whole fetch-and-decode path used only about 4–10% of core power even with the micro-op cache disabled, and less in normal operation ([Chips and Cheese](https://chipsandcheese.com/p/arm-or-x86-isa-doesnt-matter)); high-end ARM cores have adopted micro-op caches too. Most of a chip's efficiency comes from choices outside the ISA: what it was designed for (phone chips are built around low power from the start, and aggressively switch off idle parts), the manufacturing process node, and how much is integrated onto one system-on-chip (SoC) with memory close by, as in Apple Silicon. The ISA is a real but modest factor; the design target and implementation decide most of the outcome.

## RISC-V: The Open Standard Among RISC Designs

**RISC-V is an open standard**: the specification is [public](https://riscv.org/specifications/ratified/), and anyone can design a chip that implements it without paying a license fee. ARM is something else: a separate, independently designed RISC instruction set, not a version of RISC-V and not built on it. The differences are mostly about governance:

| | ARM | RISC-V |
|---|---|---|
| **Governed by** | Arm, a company | RISC-V International, an open standards body |
| **License fee** | Yes: chip makers license designs or the architecture | None |
| **Who can implement it** | Licensees only | Anyone |
| **Extensibility** | Controlled by Arm (custom instructions only on some cores) | Modular: base ISA plus optional standardized extensions, and room for custom ones |

x86-64, ARM, and RISC-V are three separate, mutually incompatible instruction sets, as the disassembly tabs showed. What RISC-V changes is less the design than *who's allowed to build one*, and that combination (free and modular) is why it has spread first where a license fee or x86's legacy weighs most: microcontrollers (Espressif's [ESP32-C3](https://www.espressif.com/en/products/socs/esp32-c3), for example, is a RISC-V chip), small control cores embedded inside larger chips, and custom accelerators. RISC-V servers and laptops exist but are still early.

## Why This Matters for Production Code

The ISA shows up in production in four places:

- **"Works on an Apple Silicon Mac, fails in x86 CI" is an architecture bug, not a container bug.** An image built for `linux/arm64` contains ARM64 opcodes; an x86-64 runner's CPU can't execute them, and `exec format error` is the honest, correct response, not a flaky pipeline.
- **Multi-arch images are a build-time decision, not a runtime one.** `podman build --platform linux/amd64,linux/arm64 --manifest myimage:tag .` followed by `podman manifest push myimage:tag`, or `docker buildx build --platform linux/amd64,linux/arm64 -t myimage:tag --push .`, builds the same source for both and publishes them under one **manifest list** (an OCI image index), which lets each machine's pull transparently fetch its own architecture's image.
- **ARM server instances like AWS Graviton often cost less for the same throughput**, for reasons that are partly the ISA and mostly business and design: the provider designs the chip itself for its own data centers (no third-party chip margin), and the chips favor many cores at modest power. The catch is software: anything relying on x86-specific instructions (some SIMD-heavy numerical code, dependencies shipped only as x86 binaries) needs testing, not just a rebuild.
- **Cross-compiling generates a genuinely different program, not a translation.** `GOARCH=arm64 go build` doesn't "convert" an x86 binary: the compiler emits ARM64 opcodes from the source directly, the same as building for x86-64 does, just targeting the other ISA from the start.

## Technical Interview Context

Two questions on this topic come up often:

- **"Why does ARM tend to be more power-efficient than x86?":** the strong answer gives the mechanism and its limits: fixed-length instructions make parallel decode simpler, while x86 needs extra circuitry to find instruction boundaries and translate to micro-ops. Then the caveat that marks real understanding: decode is a modest share of core power, and most of the gap comes from design targets, process node, and SoC integration rather than the ISA itself.
- **"What's the practical difference between ARM and RISC-V?":** both are RISC designs; the real-world difference is licensing and governance. ARM is a licensed, company-controlled architecture; RISC-V is an open standard anyone can implement free of royalties, which is why RISC-V adoption is concentrated in cost-sensitive and custom-silicon use cases.

## Practice Problems

??? question "Practice Problem 1: Reading the Instruction Count"

    In the C++ tab, the x86-64 disassembly has 9 instructions; the ARM64 version has 8, but 4 of them (`sub`, two `str`s, and the final `add sp, sp`) exist purely to manage the stack. Why does ARM need explicit stack management instructions that x86 handles more implicitly here?

    ??? tip "Solution"

        Partly a trick framing: x86 does stack bookkeeping too (`push %rbp` and `mov %rsp,%rbp` set up a frame), but two things hide the rest. First, CISC instructions bundle side effects: `push` stores a register *and* adjusts the stack pointer in one instruction, and AArch64 has no `push`. Second, the x86-64 Linux calling convention gives every function a 128-byte **red zone** below the stack pointer that it may use without moving the stack pointer, so this leaf function stores `a` and `b` at `-0x4(%rbp)` and `-0x8(%rbp)` without ever reserving space. The ARM64 calling convention has no red zone, so the function must `sub sp` before storing and `add sp` before returning. RISC's one-job-per-instruction philosophy makes the same conceptual work visible as separate, explicit, fixed-size instructions.

??? question "Practice Problem 2: Multi-Arch in Practice"

    A team builds a container image only on Apple Silicon (ARM-based) laptops and pushes it to a registry without specifying any platforms. Their x86-64 production Kubernetes nodes then fail to run it. What's the actual mechanism, and what's the fix?

    ??? tip "Solution"

        The image contains ARM64 machine code, because a plain build targets the architecture of the machine running the build. The x86-64 node pulls it and tries to start it, handing its CPU opcodes it doesn't have: `exec format error` (unless an emulation layer such as QEMU is registered, which runs it slowly instead). The fix is a multi-platform build in CI, `podman build --platform linux/amd64,linux/arm64 --manifest ...` then `podman manifest push`, or `docker buildx build --platform linux/amd64,linux/arm64 ... --push`, which builds for both architectures and publishes a manifest list, so each node's pull gets the opcodes its own CPU understands.

## Key Takeaways

| Concept | What It Means |
|---|---|
| **CISC (x86-64)** | Variable-length, powerful instructions; can touch memory and do arithmetic in one instruction |
| **RISC (ARM, RISC-V)** | Fixed-length, simple instructions; only dedicated load/store instructions touch memory |
| **Why RISC saves power** | Simpler, parallel-friendly decode logic: no dedicated stage to untangle variable-length instructions |
| **RISC-V** | RISC philosophy, but an open, royalty-free, modular standard: not owned by one company |
| **ISA vs. implementation** | Decode is a modest share of power; design target, process node, and SoC integration matter more |
| **Manifest list (OCI image index)** | One tag, multiple architecture-specific images underneath, resolved automatically on pull |

The instruction set a program compiles to is a real design decision, with consequences for cost, portability, and whether a container even runs where it's scheduled. Download menus and multi-arch manifests both trace back to choices that different chip designers made decades apart.

## What's Next

- **[What Actually Happens When Your Code Runs](../../essentials/cpu_and_machine_code.md)** — the fetch-decode-execute cycle and six-language disassembly on one ISA, now readable as one choice among three.
- **[Compilers vs. Interpreters](../compilers_vs_interpreters.md)** — how each language family gets from source to the opcodes of whichever ISA it runs on.

---

## Further Reading

### Related Reading

- **[What Actually Happens When Your Code Runs](../../essentials/cpu_and_machine_code.md):** the fetch-decode-execute cycle every one of these ISAs implements, just differently.
- **[Compilers vs. Interpreters](../compilers_vs_interpreters.md):** how source code becomes opcodes for whichever ISA you're targeting.

### External Resources

- [Compiler Explorer (Godbolt)](https://godbolt.org/): compile the same source for x86-64, ARM64, and RISC-V side by side, live.
- [Chips and Cheese: "ARM or x86? ISA Doesn't Matter"](https://chipsandcheese.com/p/arm-or-x86-isa-doesnt-matter): the measurements behind how little decode costs.
- [RISC-V International](https://riscv.org/): the open standard's official technical specifications.
- [AWS Graviton documentation](https://aws.amazon.com/ec2/graviton/): the real-world cloud economics case for ARM in the server room.
