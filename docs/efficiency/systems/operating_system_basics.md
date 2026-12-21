---
date: "2026-07-26 09:30"
title: "What Does an Operating System Kernel Actually Do?"
description: "User programs never touch the disk, the network, or another process directly; they ask the kernel through a system call. The CPU privilege boundary that enforces it."
---

# Operating System Basics: The Kernel, Privilege, and the Syscall

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [Operating Systems](operating_system_basics.md){: .pathway-pill } [How Modern Software Really Runs on a CPU](https://bradpenney.io/pathways/cpu-to-cluster){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-desktop-classic: __Operating Systems__ — step 1 of 4

        ---

        ← *(first step)* · **you are here** · [Processes & Threads](processes_and_threads.md) →

        [Start the deep dive →](operating_system_basics.md)

    -   :material-chip: __How Modern Software Really Runs on a CPU__ — step 4 of 16

        ---

        ← [The Stack, the Heap, and Virtual Memory](https://cs.bradpenney.io/essentials/stack_heap_virtual_memory/) · **you are here** · [Processes and Threads](https://cs.bradpenney.io/efficiency/systems/processes_and_threads/) →

        [Start the pathway →](https://bradpenney.io/pathways/cpu-to-cluster)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Running `strace` on a hung process turns up a wall of unfamiliar function names (`read`, `epoll_wait`, `futex`) before landing on the one where it actually stalled. "Permission denied" shows up for a file the user plainly owns. And an obvious question goes unasked: why can't a Python script just write to `/dev/sda` directly, when the hardware is right there?

The answer is that the CPU itself refuses, and every one of those puzzles traces back to the same boundary. This page covers the kernel's monopoly on hardware, the privilege levels the CPU enforces, the system call that is the only way across, and what that crossing costs in production.

The boundary isn't a Linux invention: Windows' NT kernel and macOS's XNU enforce the same split between kernel and user mode, because the CPU provides it (rings on x86-64, exception levels on ARM). The concrete tools and syscall names below (`strace`, `epoll_wait`, `futex`, `seccomp`) are Linux's, because Linux is the kernel under nearly all container and Kubernetes infrastructure: every container on a Linux node shares that node's kernel, so this is the kernel those workloads actually talk to.

## Where You Might Have Seen This

The kernel boundary surfaces in everyday tools and error messages:

- **`strace`:** every line it prints is a **system call**, a moment where the process stopped running its own instructions and asked the kernel to do something on its behalf (`strace -c` prints a per-syscall summary instead).
- **`Permission denied` creating, renaming, or deleting a file in a directory the user doesn't own:** those operations change the *directory*, so they need write permission on the directory, even for a file the user owns. Writing to the contents of an existing owned file still works. Either way it's a kernel-enforced check that no application code can override.
- **A "kernel panic" or Windows "Blue Screen":** the operating system itself crashing, which is categorically different from an application crashing, because of exactly the boundary this page covers.
- **Container capabilities:** hardened containers drop every Linux capability (`--cap-drop=ALL`) and add back only what they need (`--cap-add=NET_BIND_SERVICE` to bind port 80): negotiating with the kernel's privilege model from inside a container.

## The Kernel Is the Only Thing That Touches Hardware

The **kernel** is the part of the operating system with direct, unmediated access to the CPU, RAM, disk, and every other physical device. The bootloader loads it first, and it runs until shutdown. Everything else (the shell, the browser, the Python interpreter) is a **user-space process**: normal, unprivileged, and physically incapable of touching hardware on its own.

How much lives inside the kernel is a design choice. Linux is a **monolithic** kernel: drivers, filesystems, and the network stack all run in kernel mode (loadable modules add more at runtime), which is fast but means a driver bug can crash the whole system. A **microkernel** (seL4, QNX, MINIX 3) keeps only the essentials in kernel mode and runs drivers and filesystems as user-space processes, trading some speed for isolation. Windows NT and XNU are hybrids of the two.

"Physically incapable" is literal. Modern CPUs implement multiple **privilege levels** in hardware. On x86-64 there are four "rings," though in practice only two are used (ARM's equivalent is *exception levels*: EL0 for user code, EL1 for the kernel, EL2 for a hypervisor):

- **Ring 0 (kernel mode):** unrestricted. Can execute any instruction, access any memory address, talk to any device.
- **Ring 3 (user mode):** restricted. A defined subset of instructions is simply refused by the CPU if attempted here; touching memory outside what the process owns triggers a hardware fault, not a polite error.

A compiled program, the instructions from **[What Actually Happens When Your Code Runs](../../essentials/cpu_and_machine_code.md)**, runs in ring 3. It can't talk to a disk controller even with hand-written machine code: the CPU refuses privileged instructions (such as x86's port I/O instructions) at the wrong privilege level, and the device's memory-mapped registers simply aren't mapped into the process's address space. This is the actual mechanism behind "an application can't just corrupt the OS": a hardware-enforced wall, not a promise.

## The System Call: The Only Door Through the Wall

So how does `open("data.csv")` ever *actually* read a file? Through a **system call (syscall)**: a tightly controlled mechanism for a ring-3 process to ask ring-0 code to do something on its behalf.

<figure markdown>
![Three bands: ring 3, your process; ring 0, the kernel; and hardware, with a wall between rings 3 and 0 that the CPU enforces. Your process runs, calls write(fd, buf, n), and the syscall instruction makes the CPU switch to ring 0. The kernel checks whether the process owns that file descriptor, performs the actual write on the hardware, and when the result is ready the CPU switches back to ring 3 and your code continues with the result. Your code never touches the disk.](../../images/operating_system_basics/syscall.svg){ width="900" }
<figcaption>Every file read, socket write and memory request crosses this wall the same way.</figcaption>
</figure>

The `syscall` instruction (or `int 0x80`, the legacy 32-bit Linux path) is one of the few things a ring-3 process is allowed to execute that touches ring 0 at all. And it doesn't hand over control freely. It jumps to one specific, kernel-controlled entry point, which then decides what's actually permitted: does this process own this file descriptor, does this user have write access, is the target address even valid. Nothing about the syscall boundary trusts the calling process.

`strace` shows it happening; `-c` counts the calls instead of printing each one:

```bash title="Trace the Syscalls Behind a Trivial Program"
strace -c python3 -c "open('/tmp/test.txt', 'w').write('hi')"
```

```text title="Abbreviated Output (Python 3.15, Linux 7.3)"
% time     seconds  usecs/call     calls    errors syscall
------ ----------- ----------- --------- --------- ------------------
 30.42    0.000504           4       121       102 openat
 17.68    0.000293           1       155        83 newfstatat
 10.02    0.000166           6        27           mmap
  6.76    0.000112           6        18           read
  ...
  0.36    0.000006           6         1           write
------ ----------- ----------- --------- --------- ------------------
100.00    0.001657           3       521       191 total
```

Over five hundred syscalls to run a one-line script. Nearly all of them are the interpreter starting up: loading shared libraries, mapping memory, and searching the import path, which is why most `openat` and `newfstatat` calls *fail* (each miss is a directory where a module wasn't). One `openat` and the single `write` correspond to what the script asked for. Every one of those calls crossed the ring 3 → ring 0 boundary and came back. (Exact counts vary by Python version and installed packages.)

That crossing isn't free. Switching privilege levels, saving and restoring registers, validating the request, and switching back costs real cycles (more since the 2018 Meltdown mitigations, which also switch page tables on each crossing), far more than a plain function call that stays in user space. This is the mechanism behind advice like "batch your writes" or "buffer before flushing": each individual `write()` call pays the full syscall cost again, so fewer, larger calls beat many small ones. Linux even avoids the crossing for a few hot, read-only calls such as `clock_gettime`, which run in user space through the [vDSO](https://man7.org/linux/man-pages/man7/vdso.7.html).

## Why This Matters for Production Code

The syscall boundary explains four recurring production puzzles:

- **"Why is this I/O-heavy loop slow, even though the disk isn't the bottleneck?":** syscall overhead. A loop calling `write()` once per line instead of buffering and writing once per batch pays the ring-crossing cost on every iteration, independent of how fast the underlying disk actually is.
- **Container security is a syscall filtering problem.** `seccomp` profiles (used by Docker, Podman, and Kubernetes) filter which syscalls a container's processes may make: the exact boundary this page describes, narrowed further. Allow-listing is the strong form; Kubernetes applies the runtime's default profile only when a Pod asks for it (`seccompProfile: RuntimeDefault`).
- **"Permission denied" in a container that has file permissions on paper** is often a missing Linux **capability** (`CAP_NET_BIND_SERVICE` to bind port 80, `CAP_CHOWN` to change ownership) or a mandatory access control denial from SELinux or AppArmor: the kernel checking, at the syscall boundary, for something beyond plain file permissions.
- **`strace` (and DTrace on macOS and the BSDs) is the ground truth for "what is this process actually doing"** when application logging goes quiet. A hung process is usually stuck in, or endlessly repeating, a specific syscall, and that's visible at this layer even when nothing else is.

## Technical Interview Context

Two questions on this topic come up often:

- **"Why can't a user-space process directly access hardware?":** the answer that shows real understanding names the mechanism: CPU privilege rings enforced in hardware, not an OS-level convention that a sufficiently clever program could route around.
- **"What's the performance cost of a system call, and why?":** beyond "it's slower," the real answer is the privilege-level switch itself (saving and restoring CPU state, switching stacks and, with Meltdown mitigations, page tables, and validating the request in the kernel). That cost exists even for a syscall that does almost nothing, which is why syscall *count*, not just I/O volume, is a real optimization target.

## Practice Problems

??? question "Practice Problem 1: The Crash Boundary"

    A buggy program tries to write to a memory address it doesn't own. What actually happens, mechanically?

    ??? tip "Solution"

        The CPU's memory management unit, the same mechanism from **[The Stack, the Heap, and Virtual Memory](../../essentials/stack_heap_virtual_memory.md)**, detects that the virtual address has no valid translation for this process (or a mapping that forbids writes), and raises a hardware fault. The kernel's fault handler (running in ring 0) catches it and, finding no legitimate reason for the access, sends the process a signal (`SIGSEGV`) that almost always terminates it. The kernel itself is never at risk. The fault is caught and handled entirely from ring 0, and only the offending ring-3 process pays for the mistake.

??? question "Practice Problem 2: Counting the Cost"

    Two versions of a logging function write 10,000 log lines to a file. Version A calls `write()` once per line. Version B buffers all 10,000 lines in memory and calls `write()` once at the end. Why is B dramatically faster, even though both eventually write the same bytes to the same disk?

    ??? tip "Solution"

        Version A pays the ring 3 → ring 0 → ring 3 privilege-switch cost 10,000 times; version B pays it once. The disk itself is barely involved: `write()` normally copies into the kernel's page cache and returns, and the kernel flushes to disk later in large batches. The syscall overhead, multiplied by 10,000, dominates. This is why C's `stdio` and Python's file objects buffer writes in user space by default. Logging libraries often flush after every record anyway (Python's `logging` handlers do), deliberately trading speed for not losing the last lines in a crash.

## Key Takeaways

| Concept | What It Means |
|---|---|
| **Kernel** | The only code with direct hardware access; runs in the CPU's most privileged mode |
| **Privilege rings** | Hardware-enforced levels (ring 0 = kernel, ring 3 = user space; EL1 and EL0 on ARM); not a software convention |
| **Monolithic vs microkernel** | Linux runs drivers in kernel mode; microkernels move them to user space for isolation |
| **System call (syscall)** | The single, controlled mechanism for user-space code to request kernel action |
| **Syscall cost** | Crossing the privilege boundary is far slower than a same-ring function call: real, optimizable overhead |
| **`strace`** | Shows every syscall a process makes: the ground truth when application logs go quiet |

The kernel's whole job is standing between programs and the hardware, refusing almost everything except through one narrow, audited door. The next layer up is what the kernel does with the programs it lets run: how it decides which of possibly hundreds of competing processes runs next, and for how long.

## What's Next

**[Processes and Threads](processes_and_threads.md)** covers the unit the kernel actually manages and schedules, and what it costs to switch between them.

---

## Further Reading

### Related Reading

- **[What Actually Happens When Your Code Runs](../../essentials/cpu_and_machine_code.md):** the fetch-decode-execute cycle happening inside both ring 3 and ring 0.
- **[The Stack, the Heap, and Virtual Memory](../../essentials/stack_heap_virtual_memory.md):** the memory the kernel is protecting via this same privilege boundary.
- **[Processes and Threads](processes_and_threads.md):** what the kernel schedules once a program is allowed to run.

### External Resources

- [The Linux `syscalls` man page](https://man7.org/linux/man-pages/man2/syscalls.2.html): the complete, authoritative list of what a Linux process can ask the kernel to do.
- [Linux seccomp documentation](https://man7.org/linux/man-pages/man2/seccomp.2.html): the syscall-filtering mechanism containers use, straight from the source.
