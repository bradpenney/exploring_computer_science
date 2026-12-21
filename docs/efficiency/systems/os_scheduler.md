---
date: "2026-07-26 10:00"
title: "Linux CFS Scheduler Explained: How It Picks a Thread"
description: "Thousands of threads, a handful of cores: how the Linux scheduler picks who runs next, what nice actually changes, and why CPU limits throttle."
---

# How the OS Scheduler Actually Decides

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [Operating Systems](operating_system_basics.md){: .pathway-pill } [How Modern Software Really Runs on a CPU](https://bradpenney.io/pathways/cpu-to-cluster){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-desktop-classic: __Operating Systems__ — step 3 of 4

        ---

        ← [Processes & Threads](processes_and_threads.md) · **you are here** · [x86, ARM, and RISC-V](x86_arm_risc.md) →

        [Start the deep dive →](operating_system_basics.md)

    -   :material-chip: __How Modern Software Really Runs on a CPU__ — step 6 of 16

        ---

        ← [Processes and Threads](https://cs.bradpenney.io/efficiency/systems/processes_and_threads/) · **you are here** · [Linux Processes](https://linux.bradpenney.io/essentials/processes/) →

        [Start the pathway →](https://bradpenney.io/pathways/cpu-to-cluster)

    </div>
<!-- PATHWAY_ROADMAP:END -->

`nice -n 19 my_batch_job` is a routine prefix before a backup or a compile, usually with no clear picture of what the number does. `top`'s state column shows `R` for a process that may not be on a CPU at all, because `R` means *runnable*, not *running*. And "noisy neighbor" incidents on shared hosts keep happening, where one process starves everything else of CPU time it should have been entitled to.

**[Processes and Threads](processes_and_threads.md)** established that the kernel context-switches between runnable threads to create the illusion of simultaneity. It left one question open: *which thread runs next?* That's the scheduler's entire job. This page covers the problem it solves, Linux's fairness model and its `vruntime` bookkeeping, what `nice` really changes, and how the same machinery produces container CPU throttling.

## Where You Might Have Seen This

Scheduler decisions surface in everyday tools:

- **`nice` and `renice`:** directly adjusting an input to the scheduler's decision.
- **A process stuck in `D` state in `top`:** *uninterruptible sleep*, usually waiting on disk or network storage I/O, during which the process can't even be killed and isn't competing for CPU time at all.
- **CPU throttling in a container with a CPU limit set**, even though average usage looks fine: a scheduling mechanism, not a bug, and the theory behind [Kubernetes resource limits](https://k8s.bradpenney.io/essentials/resource_requests_limits/).
- **A shell that stays responsive while a compile saturates every core:** the scheduler favors threads that have recently been *waiting* (interactive work) over ones that have been running flat out, with no configuration.

## The Problem: More Runnable Threads Than Cores

A busy machine routinely has more threads in the **runnable** state (ready to execute, waiting only for a CPU core) than it has cores. The scheduler's job is to pick, thousands of times a second, which runnable thread gets the next slice of core time, and for how long. It can also **preempt**: interrupt a running thread without its cooperation, on a timer tick or when a more deserving thread wakes up, so no thread has to give up the CPU voluntarily for others to run.

Get this wrong and the symptoms are specific and painful: an interactive process (a shell, a request handler) waits behind a CPU-hungry batch job and feels laggy even though the machine "isn't that busy" on average; a low-priority background task somehow eats disproportionate CPU; a workload that should be evenly shared instead has one thread monopolizing a core while three others starve.

## Linux's Answer: The Completely Fair Scheduler

Since kernel 2.6.23, Linux's default scheduler for ordinary processes is the **Completely Fair Scheduler (CFS)**. Its guiding idea is simple, even though the implementation isn't: **every runnable thread should get a share of CPU time proportional to its weight, over any given interval**, as if one CPU could be divided infinitely among every runnable thread at once. CFS simulates that ideal on real, one-thread-at-a-time hardware.

CFS tracks, for every runnable thread, a value called **virtual runtime (`vruntime`)**: roughly, "how much CPU time has this thread actually received, adjusted by its priority weight." The decision at every reschedule point is short: **run whichever runnable thread has the lowest `vruntime`.** A thread that's run a lot recently has a high `vruntime` and waits; a thread that's been starved has a low `vruntime` and goes first. Runnable threads are kept in a **red-black tree**, a self-balancing binary search tree (see [Trees](../../essentials/trees_basics.md)) ordered by `vruntime`: inserting and removing a thread costs $O(\log n)$, and the kernel caches the leftmost node, so finding the thread with the least `vruntime` is $O(1)$ rather than a scan.

<figure markdown>
![Two snapshots of runnable threads on a vruntime axis. First, A at 120 ms, B at 135 and C at 160: the scheduler picks the leftmost, A. A runs for 20 ms, so its vruntime rises to 140 and it is reinserted after B, which now has the least and runs next. The threads are kept in a red-black tree, so finding the leftmost is cheap. The values are illustrative.](../../images/os_scheduler/cfs_pick.svg){ width="900" }
<figcaption>Running raises a thread's vruntime, so the thread that has had the least CPU always goes next.</figcaption>
</figure>

Kernels from 6.6 onward replace CFS's pick rule with **EEVDF** (Earliest Eligible Virtual Deadline First), described in the [kernel's EEVDF documentation](https://docs.kernel.org/scheduler/sched-eevdf.html). It keeps the weights, `vruntime`, and red-black tree, but instead of "lowest `vruntime`" it picks, among threads that haven't received more than their fair share (the *eligible* ones), the one with the earliest *virtual deadline*, which gives latency-sensitive threads tighter guarantees. Current distributions run EEVDF; the proportional-fairness model above describes both.

## `nice`: Adjusting the Weight, Not a Suggestion

`nice` values range from -20 (highest priority) to 19 (lowest), and they aren't a hint: they directly set a thread's **weight**, which controls how fast its `vruntime` accumulates. Each step is about a 1.25× change in weight (nice 0 is 1024, nice 19 is 15), and a "nicer" process's `vruntime` climbs faster per unit of real CPU time, so it loses the "least `vruntime`" race more often. It still gets real CPU time, just proportionally less of it, and reliably so.

The effect only shows when the two processes compete for the *same* core; on a multi-core machine they'd otherwise each get a core of their own. `taskset` pins both to one:

```bash title="Watch Priority Actually Change Scheduling Behavior"
taskset -c 0 nice -n 19 python3 -c "while True: pass" &   # (1)!
taskset -c 0 python3 -c "while True: pass" &              # (2)!
sleep 5; ps -o pid,ni,pcpu,stat,comm -p $(jobs -p | paste -sd,)   # (3)!
kill $(jobs -p)
```

1. A deprioritized CPU-bound loop, pinned to core 0.
2. A normal-priority loop pinned to the same core.
3. Compare the `%CPU` column. In a test run the normal process got 98% and the `nice 19` process 1.2%, close to the 15 / (1024 + 15) ≈ 1.4% the weights predict.

Even at `nice 19`, the deprioritized process still gets *some* CPU time: the fairness model doesn't allow outright starvation within the normal scheduling class, just a smaller proportional share. (On desktop systems with *autogroup* enabled, `nice` acts between processes of the same terminal session; across sessions, each session's group shares fairly first.)

## Why This Matters for Production Code

The scheduler explains four recurring production behaviors:

- **Container CPU limits are implemented as a scheduling constraint, not a hard cap on a single moment.** A **[cgroup](https://linux.bradpenney.io/efficiency/namespaces_cgroups/)** CPU quota (covered in depth in [Kubernetes Resource Requests and Limits](https://k8s.bradpenney.io/essentials/resource_requests_limits/)) tells the kernel "this group of threads may only be *scheduled* for X milliseconds out of every Y-millisecond period". The scheduler enforces it by simply refusing to run those threads once the quota's spent for the period, which is the actual mechanism behind CPU throttling with room to spare on the usage graph.
- **"Noisy neighbor" incidents on shared hosts are often a fairness-weight problem with a direct fix.** `nice` or `renice` on a batch job changes its weight in exactly the `vruntime` mechanism above; cgroup CPU weights (`cpu.weight`) do the same for a whole group of processes, such as a container.
- **A process in `D` state doesn't compete for CPU at all.** It's blocked, off the runnable list entirely, yet Linux counts it in the *load average*, which is why a host can show a load of 40 with idle CPUs: the bottleneck is I/O (often a hung network file system), not CPU fairness.
- **Real-time or latency-sensitive workloads sometimes need a different scheduling class entirely** (`SCHED_FIFO` or `SCHED_RR`, set with `chrt`). Real-time classes don't use `vruntime` at all: a runnable real-time thread always beats every normal thread, which is what latency guarantees need and also why a runaway real-time thread can lock up a core (the kernel reserves a slice of each second for normal tasks by default to limit the damage).

## Technical Interview Context

Two questions on this topic come up often:

- **"How does the Linux scheduler decide fairness, mechanically?":** the strong answer names `vruntime` and the red-black tree, not just "it tries to be fair": CFS approximates an ideal of continuous, proportional CPU sharing by always picking the runnable thread that has received the least weight-adjusted CPU time, and EEVDF (the default since 6.6) refines the pick with virtual deadlines.
- **"Why does a CPU limit cause throttling even when average usage looks low?":** because the limit is enforced over fixed periods (100 ms by default), and a bursty, multi-threaded workload can exhaust its entire period's quota in the first few milliseconds, then sit throttled (idle) for the rest of the period, which averages out to a deceptively low number.

## Practice Problems

??? question "Practice Problem 1: Predicting `vruntime` Behavior"

    Two threads at equal priority are both runnable. Thread A has been running heavily for the last second; Thread B just woke up from a long I/O wait. Which one does CFS pick next, and why?

    ??? tip "Solution"

        Thread B. It's been asleep (off the runnable list, accumulating no `vruntime`) while Thread A's `vruntime` climbed the whole time it ran, so B wakes up behind in CPU time and wins the next slot. The kernel caps that advantage: in CFS, a waking thread's `vruntime` is raised to just below the current minimum, so a thread that slept for an hour gets priority on waking but can't then monopolize the CPU for an hour. This is the mechanism that makes interactive, I/O-bound processes (a shell, a request handler that mostly waits on the network) feel snappy on a busy machine: they're rarely running, so they're rarely ahead.

??? question "Practice Problem 2: `nice` vs. a Hard Limit"

    A teammate says `nice -n 19` on a batch job "limits it to almost no CPU." Is that accurate?

    ??? tip "Solution"

        Not quite: `nice` adjusts *relative* weight, not an absolute ceiling. At `nice 19` against one normal-priority competitor on the same core, the job gets about 1.4% of that core, but it still gets *some* share. And with no competition at all, it gets the whole core: `nice` costs nothing on an idle machine. An actual hard ceiling ("this may never exceed X% of a core, full stop") is a different mechanism: a cgroup CPU quota, the same one behind [Kubernetes CPU limits](https://k8s.bradpenney.io/essentials/resource_requests_limits/).

## Key Takeaways

| Concept | What It Means |
|---|---|
| **CFS and EEVDF** | Linux's fair schedulers (EEVDF since 6.6): every runnable thread gets a weight-proportional share of CPU |
| **`vruntime`** | Per-thread accumulated, weight-adjusted CPU time; the scheduler always favors the lowest value |
| **`nice`** | Directly sets scheduling weight: changes proportional share, does not set a hard ceiling |
| **Runnable vs. blocked (`R` vs. `D`)** | Only runnable threads compete for scheduling at all; blocked threads are off the list entirely |
| **Preemption** | The kernel interrupting a running thread so a more deserving one can run |
| **cgroup CPU quota** | A hard ceiling enforced by refusing to schedule a group's threads once a period's budget is spent: the mechanism behind container CPU throttling |

This problem (many contenders, one resource, a rule for who goes next) doesn't disappear when a process is wrapped in a container. It moves up a level: from threads competing for a core, to Pods competing for a Node, decided by a different piece of software solving the same shape of problem.

## What's Next

- **[Linux Processes](https://linux.bradpenney.io/essentials/processes/)** — this theory on a real machine: `ps`, `top`, process states, and signals.
- **[x86, ARM, and RISC-V](x86_arm_risc.md)** — the processor families these schedulers run on, and why the instruction set matters.

---

## Further Reading

### Related Reading

- **[Processes and Threads](processes_and_threads.md):** the context switch this article's scheduler decides *when* to trigger.
- **[Operating System Basics](operating_system_basics.md):** the kernel privilege boundary the scheduler itself runs inside.

### External Resources

- [CFS Scheduler documentation (kernel.org)](https://docs.kernel.org/scheduler/sched-design-CFS.html): the canonical technical reference, straight from the kernel source tree.
- [`nice(1)` man page](https://man7.org/linux/man-pages/man1/nice.1.html): the command referenced above, in full.
