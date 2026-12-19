---
date: "2025-11-17 22:10"
title: CS Theory for Working Engineers
description: The CS theory behind the production code you write. Big-O, data structures, algorithms, and computational theory for back-end and platform engineers.
---

# Exploring Computer Science

**The CS theory behind the production code you write.**

<img src="images/exploring_computer_science.png" alt="Exploring Computer Science" class="img-responsive-right" width="300">

A practical guide to the computer science foundations underneath production code.

## The Problem

Code review runs on theory vocabulary. A reviewer calls a change "$O(n^2)$", and the fix is only convincing when someone can say *why* the new version scales better. Stack traces are called stacks for a reason. Hash tables (Python `dict`, JavaScript `Map`) give average $O(1)$ lookup through a specific mechanism, with a specific worst case.

**Knowing how to write code and knowing why it behaves as it does are different skills. This site teaches the second.**

## The Solution

While [Exploring Linux](https://linux.bradpenney.io), [Exploring Python](https://python.bradpenney.io), and [Exploring Kubernetes](https://k8s.bradpenney.io) teach practical skills, this site teaches the *theory* underneath them. Work through it and you'll be able to:

- Discuss time and space complexity precisely in code reviews
- Recognize when your algorithm won't scale
- Understand what's happening under the hood in your tools
- Answer theory questions in technical interviews
- Debug more effectively by understanding fundamentals

## How It's Organized

Three tiers, increasing in depth. Each has its own overview covering exactly what's inside.

<div class="grid cards two-col" markdown>

-   :material-package-variant: **[Essentials](essentials/overview.md)**

    ---

    The CS behind interviews and performance work: Big-O, type systems, recursion, trees, and what actually happens when code runs.

-   :material-lightning-bolt: **[Efficiency](efficiency/overview.md)**

    ---

    CS for debugging and system design: parsers, compilers, operating systems, and the protocols behind every API call.

-   :material-target: **Mastery** *(in progress)*

    ---

    Will cover the deep theory of what computation can and can't do: information theory, formal languages, computability, and functional programming.

</div>

## Deep Dives

<div class="grid cards" markdown>

-   :material-map-marker-path: **[Deep Dives](https://bradpenney.io/deep-dives#computer-science)**

    ---

    Ordered article series that stay inside this site, start to finish: How Programs Actually Run, Languages & Parsing, Operating Systems, and Web & APIs.

</div>

## Who This Is For

The site is written for **back-end engineers, platform engineers, and software developers** who:

- Write production code (Python, Go, Java, JavaScript, and others)
- Ship features and debug issues for a living
- Want the "why" behind their tools, whether or not a CS course ever covered it

It assumes programming experience, not a CS degree. **The theory is what it adds.**

## Part of the BradPenney.io Network

This site is one of a family of technical learning sites, each covering its own layer:

- **[Exploring Linux](https://linux.bradpenney.io)** — Linux commands and system administration
- **[Exploring Kubernetes](https://k8s.bradpenney.io)** — Kubernetes for platform engineers
- **[Exploring Python](https://python.bradpenney.io)** — Python automation and scripting
- **[Exploring Software Development Tools](https://tools.bradpenney.io)** — Git, tmux, vim, and developer tooling
- **[Exploring Networking](https://networking.bradpenney.io)** — DNS, TLS, load balancers, and the network under every service

**How they connect:** CS + Python explains why code performs the way it does; CS + Tools explains the theory behind `grep` (regex), `git` (directed acyclic graphs), and parsers; CS + Networking grounds the protocols in the Web & APIs articles.

---

**Where to start:** **[Essentials](essentials/overview.md)** for the foundations, then **[Efficiency](efficiency/overview.md)** to go deeper.

## Subscribe by RSS

New articles publish straight to the [RSS feed](https://cs.bradpenney.io/feed_rss_created.xml), with no algorithm and no email required.

<a href="https://iheartrss.com/"><img src="https://iheartrss.com/iheartrss-dark.svg" alt="I ♥ RSS" width="88" height="31"></a>
