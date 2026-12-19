---
date: "2026-07-26 09:45"
title: "Processes vs Threads: What a Context Switch Costs"
description: "On one core, a concurrent program never runs two things at once; the kernel switches between them. Processes, threads, context switches, and what each costs."
---

# Processes and Threads: What the OS Actually Schedules

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [Operating Systems](operating_system_basics.md){: .pathway-pill } [How Modern Software Really Runs on a CPU](https://bradpenney.io/pathways/cpu-to-cluster){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-desktop-classic: __Operating Systems__ — step 2 of 4

        ---

        ← [Operating System Basics](operating_system_basics.md) · **you are here** · [How the OS Scheduler Actually Decides](os_scheduler.md) →

        [Start the deep dive →](operating_system_basics.md)

    -   :material-chip: __How Modern Software Really Runs on a CPU__ — step 5 of 17

        ---

        ← [Operating System Basics](https://cs.bradpenney.io/efficiency/systems/operating_system_basics/) · **you are here** · [How the OS Scheduler Actually Decides](https://cs.bradpenney.io/efficiency/systems/os_scheduler/) →

        [Start the pathway →](https://bradpenney.io/pathways/cpu-to-cluster)

    </div>
<!-- PATHWAY_ROADMAP:END -->

A Python service pinning one CPU core at 100% while seven others sit idle gets explained away with "the GIL" (Global Interpreter Lock), an answer that's often accepted without knowing what it explains. A race condition that only shows up in production gets filed under "threading issue" as if that settles anything. `nginx` answers concurrency with a handful of worker *processes*; Node.js answers it with a single *thread* handling thousands of connections: two completely different answers to what looks like the same problem.

Both are real architectural choices, and the choice is between two different units the operating system schedules: the **process** and the **thread**. This page defines each, shows how processes are created and cleaned up, explains the context switch that makes them look simultaneous, and separates concurrency from parallelism.

## Where You Might Have Seen This

The process/thread distinction shows up across familiar systems:

- **The Python GIL:** a rule that only one thread in a CPython process may execute Python bytecode at a time, which only matters *because* threads share memory in the first place.
- **`nginx`'s worker processes** vs. **Node.js's single-threaded event loop:** two opposite bets about whether isolation or shared-memory speed matters more for a web server's workload.
- **A crash in one browser tab that doesn't take down the whole browser:** modern browsers run tabs (more precisely, sites) in separate OS processes specifically to buy that isolation.
- **`ulimit -u` or a container's PID limit:** a cap on how many tasks a user or container may create. On Linux both count *threads* as well as processes, because the kernel schedules each thread as its own task, which is why a thread-hungry Java service can hit a "PID limit" with only one process.

## The Process: An Isolated Universe

A **process** is a running instance of a program, and the operating system gives it everything **[The Stack, the Heap, and Virtual Memory](../../essentials/stack_heap_virtual_memory.md)** described as private: its own virtual address space, its own file descriptors, its own security context (which user it runs as). Two processes cannot see or corrupt each other's memory, because their virtual addresses don't translate into the same physical RAM (except for regions both deliberately share).

That isolation is valuable and expensive at the same time. Valuable, because one process crashing doesn't take down another: the reason browsers moved from one giant process to many, and a foundation for containers running unrelated workloads on the same kernel (namespaces and cgroups add the rest). Expensive, because creating a process means the kernel building a new address space, page tables, and set of kernel data structures: real, measurable work.

On Linux and other Unix systems, a process is created in two steps. `fork()` duplicates the calling process; the copy is cheap because of **copy-on-write**: parent and child share the same physical pages, marked read-only, and the kernel copies a page only when one side writes to it. Then the child usually calls `exec()`, which replaces its program with a new one; that's how a shell runs every command. When a process exits, it lingers as a **zombie** (state `Z` in `ps`) until its parent collects the exit status with `wait()`. A process whose parent dies first is adopted by PID 1, which is expected to reap it.

That last duty matters in containers, where the application often *is* PID 1. A PID 1 that never calls `wait()` accumulates zombies, and the kernel delivers signals to a namespace's PID 1 only if it installed a handler ([pid_namespaces(7)](https://man7.org/linux/man-pages/man7/pid_namespaces.7.html)), so a `SIGTERM` that would stop the program anywhere else is silently ignored and the container takes the full grace period to die. A minimal init such as [`tini`](https://github.com/krallin/tini) (`docker run --init`, `podman run --init`) or a shell-free entrypoint that handles signals fixes both.

## The Thread: Doing Several Things, Sharing One Address Space

A **thread** is a separate sequence of execution *within* a process: its own program counter, registers, and stack, but sharing that process's heap, file descriptors, and everything else. Spawning a new thread is far cheaper than a new process, because there's no new address space to build, just a new execution context inside the one that already exists.

That shared memory is the entire trade. It's what makes threads fast to create and fast to communicate through (no serialization, no inter-process communication (IPC), just a shared variable). It's also what makes them dangerous: two threads writing the same variable at the same time, with no coordination, produce a **race condition**, a bug whose entire cause is that the OS makes no promise about which thread's instructions interleave with which. Locks, mutexes, and Python's GIL all exist to put rules back on top of a mechanism that, left alone, guarantees nothing about ordering.

| | Process | Thread |
|---|---|---|
| **Memory** | Fully isolated: separate virtual address space | Shared with every other thread in the same process |
| **Creation cost** | High: new address space, page tables, kernel structures | Low: reuses the existing address space |
| **Crash impact** | Contained to that process | Can corrupt or crash the entire process |
| **Communication** | Explicit: pipes, sockets, shared memory segments | Implicit: just read or write a shared variable |
| **Failure mode** | Isolated crash | Race conditions, deadlocks |

## The Switch That Makes This All Look Simultaneous

A CPU core runs one instruction stream at a time (two with simultaneous multithreading, "hyper-threading", which shares one core's execution units). Whenever there are more runnable threads than cores, which is common on a busy machine, the illusion of everything happening "at once" comes from **context switching**: the kernel periodically stops the running thread, saves its state (registers and program counter: everything needed to resume it later, exactly where it left off), and loads a different thread's saved state in its place.

<figure markdown>
![Three lanes over time: Thread A, the kernel and Thread B. Thread A is running when a timer interrupt fires; the kernel takes over, saves A's registers and program counter into A's saved context, loads B's registers and program counter from B's saved context, and returns, so Thread B resumes running. Thread A is paused, unaware that any time has passed.](../../images/processes_and_threads/context_switch.svg){ width="900" }
<figcaption>A thread is mostly its registers. Swap them, and a different thread is running.</figcaption>
</figure>

*What decides when this switch happens, and which thread runs next, is the kernel's **[scheduler](os_scheduler.md)**.*

Like the syscall crossing from **[Operating System Basics](operating_system_basics.md)**, a context switch costs real cycles: saving and restoring CPU state, and switching between threads of *different processes* costs more still, because the memory management unit has to load a different page table, and the cached translations and data the previous thread had warmed up are no longer useful. This is the mechanism behind **oversubscription** (sometimes loosely called thrashing, a term borrowed from memory paging): run far more busy threads than there are cores, and the CPU spends a growing share of its time switching between work instead of doing it.

## Concurrency vs. Parallelism

These two words get used interchangeably and shouldn't be:

- **Concurrency** is *structuring* a program as multiple independent, interleavable tasks, which works even on a single core, via context switching. A single-threaded `async` event loop is concurrent: many tasks in flight, one at a time, none of them blocking the others for long.
- **Parallelism** is *actually running* more than one instruction stream at the exact same instant, which requires more than one CPU core.

A single-core machine can be concurrent but never parallel. A multi-core machine doing genuinely independent work on each core is both.

## Why This Matters for Production Code

The process/thread choice shows up in four recurring production questions:

- **"Why doesn't adding more threads make my Python CPU-bound code faster?":** on the default CPython build, the GIL lets only one thread execute Python bytecode at a time, so extra threads buy concurrency (useful for I/O-bound waiting) but not parallelism for CPU-bound work. `multiprocessing` (separate processes, separate GILs) is the established fix, at the cost of process-creation overhead and explicit inter-process communication. C extensions such as NumPy release the GIL during heavy computation, and CPython's **free-threaded build** removes the GIL entirely: experimental in 3.13 ([PEP 703](https://peps.python.org/pep-0703/)), officially supported but still optional since 3.14 ([PEP 779](https://peps.python.org/pep-0779/)).
- **Choosing processes vs. threads for a service architecture is an isolation-vs-speed trade, made explicit.** `nginx`'s multi-process model survives a worker crash without taking down the server (the master process starts a replacement); Node.js runs JavaScript on one thread, avoiding the memory and creation overhead of processes entirely and betting that async I/O covers most of the workload (it still uses a small background thread pool for file system and DNS work).
- **A "hang" that's actually oversubscription looks identical to a hang on blocked I/O** until the context-switch rate is checked (`vmstat`, `pidstat -w`): high, sustained switching between too many runnable threads is a distinct, diagnosable problem from a thread stuck waiting on a lock or a socket.
- **Container CPU limits interact directly with thread count.** A CPU limit is a time quota, not a core count: a container limited to one CPU gets 100 ms of CPU time per 100 ms period. Eight busy threads can run on eight cores at once and spend the whole quota in about 12.5 ms, then the container is **throttled** for the rest of the period, which shows up as latency spikes rather than slow, steady work ([kernel CFS bandwidth docs](https://docs.kernel.org/scheduler/sched-bwc.html)). Sizing worker pools to the CPU limit, not the node's core count, avoids it.

## Technical Interview Context

Two questions on this topic come up often:

- **"What's the actual difference between concurrency and parallelism?":** the strongest answer draws the single-core case explicitly: a single-core machine can be concurrent (interleaved via context switching) but can never be parallel, because parallelism requires more than one thing physically executing at once.
- **"Why is thread creation cheaper than process creation?":** the mechanism, not just the fact: a new thread reuses the process's existing virtual address space and page tables, where a new process needs its own (copy-on-write `fork()` makes that cheaper than building from scratch, but the page tables and kernel structures still have to be duplicated).

## Practice Problems

??? question "Practice Problem 1: Diagnosing a Race Condition"

    Two threads in the same C or Java process both increment a shared counter (`counter++`) a million times each, with no locking, on a multi-core machine. The final value is reliably less than two million (a test run of the C version printed 1,060,679). Why?

    ??? tip "Solution"

        `counter++` is three separate steps under the hood: read the current value, add one, write it back (echoing the multi-instruction reality from **[What Actually Happens When Your Code Runs](../../essentials/cpu_and_machine_code.md)**). If the two threads overlap between the read and the write, whether on two cores at once or through a context switch on one, both can read the same value, each add one, and each write back the same result: one increment is silently lost. With no lock (or atomic increment), nothing guarantees that "read, add, write" happens as one uninterrupted unit.

        The same loop in default CPython often prints exactly two million (it did in a CPython 3.15 test), because the GIL switches threads only at certain points in the bytecode. That's luck, not safety: the language doesn't guarantee it, and a free-threaded build loses increments like C does. Use a lock either way.

??? question "Practice Problem 2: Process or Thread?"

    You're designing a service that runs untrusted, user-submitted code snippets and returns the result. Should each snippet run in its own thread or its own process?

    ??? tip "Solution"

        A process at minimum, and in practice more than that. Untrusted code is exactly the case isolation exists for: a process boundary means a crashing, memory-corrupting, or malicious snippet can't touch the service's own memory or any other snippet's. A shared-memory thread would hand untrusted code a direct line into everything else in the same address space. A bare process still shares the kernel, the file system, and the network with everything else, though, so real code-execution services add a sandbox on top: a container with dropped capabilities and a `seccomp` filter, a user-space kernel such as gVisor, or a lightweight virtual machine such as Firecracker.

## Key Takeaways

| Concept | What It Means |
|---|---|
| **Process** | An isolated unit with its own virtual address space: expensive to create, safe to crash |
| **Thread** | A lightweight execution context sharing its process's memory: cheap to create, dangerous to share carelessly |
| **Context switch** | The kernel saving one thread's state and loading another's: the mechanism behind "simultaneous" execution |
| **`fork` and `exec`** | Copy-on-write duplication, then program replacement; exited children are zombies until reaped |
| **Race condition** | Two threads accessing shared memory with no coordination, and no guaranteed ordering |
| **Concurrency vs. parallelism** | Structuring work as interleavable (possible on one core) vs. actually running it at once (needs multiple cores) |

Which threads or processes run *when* isn't left to chance. It's a deliberate decision made thousands of times a second by a specific piece of kernel code with its own rules and trade-offs.

## What's Next

**[How the OS Scheduler Actually Decides](os_scheduler.md)** covers exactly that: the algorithm choosing who runs next, every time a context switch happens.

---

## Further Reading

### Related Reading

- **[Operating System Basics](operating_system_basics.md):** the privilege boundary and syscall mechanism a context switch operates alongside.
- **[The Stack, the Heap, and Virtual Memory](../../essentials/stack_heap_virtual_memory.md):** the isolated address space a process gets and a thread shares.
- **[How the OS Scheduler Actually Decides](os_scheduler.md):** what actually triggers and governs the context switch described here.
- **[Is This Whole Stack Healthy? (python.bradpenney.io)](https://python.bradpenney.io/efficiency/stack_health/):** the GIL and shared-memory trade-off covered here, applied to a real task — when threading a fan-out of network calls actually helps, and why it stops helping the moment the work turns CPU-bound.

### External Resources

- [Python free-threading HOWTO](https://docs.python.org/3/howto/free-threading-python.html): the official guide to running CPython without the GIL, and what changes for thread safety.
- [Linux `pidstat` man page](https://man7.org/linux/man-pages/man1/pidstat.1.html): `-w` shows context switches per process, the diagnostic tool mentioned above.
