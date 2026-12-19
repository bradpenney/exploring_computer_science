---
date: "2025-11-21 22:09"
title: "Finite State Machines Explained: Protocols to Parsers"
description: "Finite state machines (FSMs): the formal model behind TCP connection states, regex engines, lexers, and order lifecycles, and the limit of what they can recognize."
---
# Finite State Machines (FSMs)

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [Languages & Parsing](../essentials/regular_expressions.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-file-tree: __Languages & Parsing__ — step 2 of 5

        ---

        ← [Regular Expressions: The Complete Syntax Reference](../essentials/regular_expressions.md) · **you are here** · [Regular Expressions: The Formal Model](regular_expressions.md) →

        [Start the deep dive →](../essentials/regular_expressions.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Authentication flows move users through states: unauthenticated → logging in → authenticated → session expired. TCP connections report their status in exactly the same shape, right in debugging output: `LISTEN`, `SYN_SENT`, `ESTABLISHED`, `CLOSE_WAIT`. Form validation that changes behavior based on whether input is empty, invalid, or valid is the same pattern again. All three are implementations of the same theoretical model.

**This is that model.**

A finite state machine (FSM) is a formal model of computation that describes any system which moves through a fixed set of states based on inputs. The formal version gives a precise vocabulary for designing state-dependent systems, and explains why regex engines, lexers, and network protocols work the way they do. This page builds the model from a light switch to its formal definition, then marks the boundary of what it can recognize, and ends with code.

Understanding FSMs requires [computational thinking](computational_thinking.md): **decomposing** systems into states, **recognizing patterns** in transitions, **abstracting** away implementation details, and **designing algorithms** to process inputs.

!!! info "Learning Objectives"

    By the end of this article, you'll be able to:

    - Define an FSM using the formal 5-tuple: states, alphabet, transition function, initial state, and accepting states
    - Design an FSM from a prose description of a system's behavior
    - Distinguish deterministic (DFA) from non-deterministic (NFA) finite automata and explain the tradeoffs
    - Implement an FSM in code and explain why explicit state machines improve testability
    - Identify what FSMs cannot do — and why that boundary matters for regex and parsers

## Where You Might Have Seen This

FSMs appear throughout production software:

- **TCP:** every connection moves through the states defined in the TCP specification. A server goes `LISTEN` → `SYN_RECEIVED` → `ESTABLISHED`; the side that closes first goes `ESTABLISHED` → `FIN_WAIT_1` → `FIN_WAIT_2` → `TIME_WAIT` → `CLOSED`, while the other side passes through `CLOSE_WAIT`. `ss -tan` shows each socket's current state
- **Regex engines:** a true regular expression is equivalent to an FSM. Automaton-based engines (Go's `regexp`, Rust's `regex`, RE2) simulate that machine and run in time linear in the input. Backtracking engines (Python `re`, JavaScript, Java, PHP, Ruby) explore alternatives one at a time, which supports extras like backreferences but can take exponential time on adversarial input. FSMs explain the difference
- **Lexers:** the first stage of most compilers and parsers breaks source text into tokens, and each token type (identifier, number, string literal) is recognized by a state machine
- **Authentication flows:** unauthenticated → authenticating → authenticated → expired → locked is a classic FSM. Implementing it explicitly prevents bugs like "how did a locked user end up in the authenticated state?"
- **Game AI:** enemies with patrol → alert → attack → retreat states; characters with idle → running → jumping → falling states
- **Other protocols:** SMTP sessions, FTP, TLS handshakes, and WebSocket connections all define state machines for their lifecycle

## What is a Finite State Machine?

A Finite State Machine is an abstract model of computation that:

- Has a finite number of **states** (hence the name)
- Starts in an **initial state**
- **Transitions** between states based on inputs
- May have one or more **accepting states** (the input is valid if the machine ends in one)

There's no other memory and no arithmetic: only states and transitions.

<figure markdown>
![A light switch as a state machine: two states, Off and On. Pressing in Off moves to On; pressing in On moves back to Off. The machine starts in Off and remembers exactly one thing: which state it is in.](../images/finite_state_machines/light_switch.svg){ width="900" }
<figcaption>Two states and one input. Everything the machine knows is which state it is in.</figcaption>
</figure>

This is an FSM for a light switch: two states (On, Off), one input (press), deterministic behavior.

## Formal Definition

For the mathematically inclined, an FSM is a 5-tuple \((Q, \Sigma, \delta, q_0, F)\):

| Symbol | Meaning |
|:-------|:--------|
| \(Q\) | Finite set of states |
| \(\Sigma\) | Finite alphabet (possible inputs) |
| \(\delta\) | Transition function \((state \times input \to state)\) |
| \(q_0\) | Initial state |
| \(F\) | Set of accepting/final states |

The rest of this page works mostly with diagrams, which carry the same information.

## Example: Turnstile

A classic FSM example is a subway turnstile:

<figure markdown>
![A turnstile with two states. In Locked, a coin moves to Unlocked and a push does nothing. In Unlocked, a push moves back to Locked and an extra coin is wasted. One run: starting Locked, the inputs coin, push, push, coin, coin, push visit Locked, Unlocked, Locked, Locked, Unlocked, Unlocked, Locked: the two pushes in a row behave differently because the state differs.](../images/finite_state_machines/turnstile.svg){ width="900" }
<figcaption>The same push does different things depending on the state: that is the whole point of a state machine.</figcaption>
</figure>

**States:** Locked, Unlocked

**Inputs:** coin, push

**Behavior:**

- Start Locked
- Insert coin → Unlocked
- Push while Unlocked → Locked (you go through)
- Push while Locked → stays Locked (nothing happens)
- Insert coin while Unlocked → stays Unlocked (no state change)

This is a complete specification of turnstile behavior. No ambiguity.

## Example: Validating Binary Numbers Divisible by 3

A less obvious example: can a machine with a fixed number of states accept exactly the binary numbers divisible by 3, however long they are?

<figure markdown>
![A three-state machine that accepts binary numbers divisible by 3. Each state is the remainder of the bits read so far: S0 is remainder 0 and the accepting state, S1 remainder 1, S2 remainder 2. Reading bit b takes remainder r to (2r + b) mod 3: S0 stays on 0 and goes to S1 on 1; S1 goes to S2 on 0 and back to S0 on 1; S2 goes to S1 on 0 and stays on 1. Reading 110, which is 6, visits S0, S1, S0, S0 and is accepted; reading 111, which is 7, ends in S1 and is rejected.](../images/finite_state_machines/divisible_by_3.svg){ width="900" }
<figcaption>Three states are enough for any length of input, because the remainder is all that matters.</figcaption>
</figure>

**Formal Definition of this FSM:**

- $Q = \{S0, S1, S2\}$
- $\Sigma = \{0, 1\}$
- $q_0 = S0$
- $F = \{S0\}$
- \(\delta\) is defined by the following table:

| State | Input '0' | Input '1' |
|:------|:----------|:----------|
| **S0**| S0        | S1        |
| **S1**| S2        | S0        |
| **S2**| S1        | S2        |

**States represent remainders when dividing by 3:**

- S0 = remainder 0 (divisible by 3!)
- S1 = remainder 1
- S2 = remainder 2

**Trace through "110" (binary for 6):**

1. Start at S0 (remainder 0)
2. Read '1': move to S1 (1 mod 3 = 1)
3. Read '1': move to S0 (3 mod 3 = 0)
4. Read '0': stay at S0 (6 mod 3 = 0)
5. End at S0: accept, because 6 is divisible by 3. ✓

??? tip "Try It Yourself"

    Trace "101" (binary for 5). Does it end in an accepting state?

    What about "1001" (binary for 9)?

## Deterministic vs Non-Deterministic

FSMs come in two flavors, which turn out to be equally powerful.

### Deterministic FSM (DFA)

Every state has exactly one transition for each input. Given a state and input, you *always* know where to go next.

### Non-Deterministic FSM (NFA)

A state might have:

- Multiple transitions for the same input
- Transitions on "ε" (epsilon), moving without consuming input
- No transition for some inputs

<figure markdown>
![An NFA with states S0, S1 and accepting S2. On a, S0 can stay in S0 or move to S1: two arrows with the same label. S1 moves to S2 on b. Reading aab, track the set of states it could be in: {S0}, then {S0, S1}, then {S0, S1}, then {S2}, which contains the accepting state, so aab is accepted. Each set is one state of an equivalent DFA: the subset construction.](../images/finite_state_machines/nfa.svg){ width="900" }
<figcaption>An NFA can be in several states at once. Tracking the set turns it back into a DFA.</figcaption>
</figure>

From S0, reading 'a' could go to S0 *or* S1, which is what makes it non-deterministic.

NFAs and DFAs are equally powerful: the *subset construction* shown in the figure converts any NFA into an equivalent DFA, though an NFA with $n$ states can need up to $2^n$ DFA states. NFAs are often easier to design and DFAs are faster to run, and the conversion lets a regex engine have both.

## FSMs and Regular Languages

The exact set of problems FSMs can solve has a name, the regular languages, and it lines up with regular expressions.

### What's a "Language" in Computer Science?

A language is simply a set of valid strings. Examples:

- "All strings that start with 'a' and end with 'b'"
- "All valid email addresses"
- "All binary numbers divisible by 3"
- "All strings with balanced parentheses"

### What Does "Recognize" Mean?

An FSM "recognizes" a language if it accepts exactly the strings in it (ending in an accepting state) and rejects every other string (ending in a non-accepting state). The FSM is a validator: give it a string, and it says whether the string belongs to the language.

### The Fundamental Equivalence

FSMs recognize exactly the **regular languages**, the same languages described by regular expressions (Kleene's theorem, 1956). These three formalisms describe **exactly the same class of languages:**

| Formalism | Description |
|:----------|:------------|
| FSM (DFA/NFA) | State diagrams |
| Regular Expression | Pattern syntax (`a*b+`) |
| Regular Grammar | Production rules |

**Practical meaning:** If you can write a regex for something, you can build an FSM for it, and vice versa: they're two notations for the **same thing**. (This holds for regex in the formal sense; backreferences in Perl-style engines go beyond regular languages.)

### Examples: Regular vs. Not Regular

The boundary is easiest to see in examples:

✅ **Regular languages** (FSM ✓, Regex ✓):

- "Strings with an even number of a's": regex `b*(ab*ab*)*`
- "Strings ending with '.com'": regex `.*\.com`
- "Binary numbers divisible by 3": the FSM built earlier

❌ **Not regular languages** (FSM ✗, Regex ✗):

- "Same number of a's and b's": needs unbounded counting
- "Balanced parentheses": needs a stack to track nesting
- \(a^nb^n\) (a run of a's followed by the same number of b's): needs unbounded counting

### What FSMs *Cannot* Do

FSMs have no memory beyond their current state. This means they can't:

- Count without a bound ("same number of a's and b's")
- Match nested structures (balanced parentheses)
- Remember arbitrary history

**Example: The "Equal A's and B's" Language**

The language \(\ L = \{a^nb^n \mid n \geq 0\} \) is NOT regular. This notation means "n a's followed by n b's, where n is any number 0 or greater":

- When n=0: "" (empty string)
- When n=1: "ab"
- When n=2: "aabb"
- When n=3: "aaabbb"
- When n=100: 100 a's followed by 100 b's

**Why FSMs Can't Handle This:**

To validate these strings, you'd need to:

1. Count the a's: "I saw 5 a's"
2. **Remember that count**: "I need to see exactly 5 b's"
3. Count the b's and compare: "1... 2... 3... 4... 5... match!"

FSMs can't do step 2. To remember any possible count, you'd need states like:

- state_0_as, state_1_as, state_2_as, state_3_as, ..., state_1000_as, ...

Here's what this impossible FSM would look like:

<figure markdown>
![A chain of states S0, S1, S2, S3, S4, each reached by reading one more a, labeled seen 0 a's through seen 4 a's, trailing off into dots. To match a to the n then b to the n, a machine would need one state per count, forever. A finite machine has a fixed number of states, so past that number it cannot tell counts apart.](../images/finite_state_machines/cannot_count.svg){ width="900" }
<figcaption>Counting without a bound needs unbounded memory, which a finite machine does not have.</figcaption>
</figure>

But there are **infinitely many possible counts**, and FSMs must have a **FINITE** number of states. That's the fundamental limitation.

**Contrast with "divisible by 3":** That FSM only needs 3 states (remainder 0, 1, or 2) because we track the remainder, not the actual count. The remainder is bounded (always 0, 1, or 2), while a count can grow without limit.

Languages that need this kind of counting or nesting (like balanced parentheses) need a more powerful model: an FSM with memory added, covered in [Beyond FSMs](#beyond-fsms-adding-memory) below.

## Real-World FSMs

Four FSMs from outside the classroom:

=== ":material-traffic-light: Traffic Light Controller"

    ![A traffic light as a three-state cycle: Green moves to Yellow on the timer, Yellow to Red, and Red back to Green. It starts in Green.](../images/finite_state_machines/traffic_light.svg){ width="900" }

    *A cycle with one input: the timer decides, nothing else.*

    Real traffic lights are more complex (handling multiple directions, pedestrian buttons, sensors), but the core is an FSM.

=== ":material-gamepad-variant: Video Game AI"

    Enemy behavior in many games:

    ![Enemy behavior in a game as three states. Patrol moves to Chase on see_player. Chase moves to Attack on in_range, or back to Patrol on lose_player. Attack moves back to Chase on player_fled, or to Patrol on player_dead.](../images/finite_state_machines/game_ai.svg){ width="900" }

    *Each state is a behavior; each event is a reason to switch.*

    This creates believable behavior from simple rules, and every behavior can be traced to a state and an event.

=== ":material-network: TCP Connection"

    Network protocols are often specified as FSMs:

    ![Part of the TCP state machine. From CLOSED, a passive open goes to LISTEN on the server side and an active open goes to SYN_SENT on the client side. LISTEN moves to SYN_RECEIVED on receiving a SYN, then to ESTABLISHED on receiving the ACK; SYN_SENT moves to ESTABLISHED on receiving SYN+ACK. From ESTABLISHED, closing goes to FIN_WAIT_1 and receiving a FIN goes to CLOSE_WAIT; the rest of the close continues from there.](../images/finite_state_machines/tcp.svg){ width="900" }

    *TCP is specified as a state machine, and the kernel implements it as one.*

    (Simplified: the full diagram in [RFC 9293](https://www.rfc-editor.org/rfc/rfc9293.html#section-3.3.2) has eleven states.)

=== ":material-code-tags: Lexical Analysis"

    When a compiler reads source code, the first step is **tokenizing**: breaking the code into meaningful chunks called **tokens**.

    **Example:** The code `x = 42 + y` gets broken into tokens:

    - `x` (identifier/variable name)
    - `=` (operator)
    - `42` (number)
    - `+` (operator)
    - `y` (identifier/variable name)

    Compilers use FSMs to recognize different token types. Here are two, one for **numbers** and one for **identifiers** (variable and function names):

    ??? tip "State Names"

        The state names like "InNumber" and "InIdentifier" are descriptive labels that tell us what the FSM is currently doing:

        - **InNumber** = "currently in the middle of reading a number"
        - **InIdentifier** = "currently in the middle of reading an identifier"

        Just like "Locked/Unlocked" for a turnstile, these names help us understand what's happening in each state.

    **Recognizing Numbers:**

    ![A two-state recognizer. From Start, a digit 0-9 moves to InNumber; InNumber stays put on each further digit; a space or operator ends the token and emits NUMBER.](../images/finite_state_machines/number_recognizer.svg){ width="900" }

    *A number is a run of digits; the token ends at the first character that is not one.*

    **Recognizing Identifiers:**

    ![A two-state recognizer. From Start, a letter a-z moves to InIdentifier; InIdentifier stays put on each further letter or digit; a space or operator ends the token and emits IDENTIFIER.](../images/finite_state_machines/identifier_recognizer.svg){ width="900" }

    *An identifier starts with a letter, then takes letters or digits until something else appears.*

    **How it works:**

    - See a **digit** (0-9) first → InNumber state, keep reading digits until hitting something else (space, operator, etc.) → emit a number token
    - See a **letter** (a-z, A-Z) first → InIdentifier state, keep reading letters/digits until hitting something else → emit an identifier token

    **Example trace for `x42`:**

    1. Start state
    2. See 'x' (letter) → InIdentifier
    3. See '4' (digit, allowed in identifiers) → stay InIdentifier
    4. See '2' (digit) → stay InIdentifier
    5. See space → done, emit identifier token `x42`

    This is how compilers turn source text into structured tokens for the parser.

## Why This Matters for Production Code

FSMs are a practical design tool as well as a theoretical model.

**Explicit state machines prevent impossible states.** If you model an order's lifecycle as an FSM (pending → paid → shipped → delivered → refunded), you can enforce that a cancelled order can never become pending again. Without an explicit model, these invalid transitions sneak in as bugs.

**FSMs are directly testable.** A state machine has a finite, enumerable set of (state, input) pairs. You can write a test for every valid transition and every invalid one. Compare this to implicit state scattered across boolean flags (`isLoggedIn`, `isLoading`, `hasError`): $n$ flags make $2^n$ combinations, most of them meaningless, and nothing stops the code from reaching one.

**ReDoS attacks exploit backtracking.** A regex is an NFA; a backtracking engine runs it by trying one path at a time, and some patterns give crafted input exponentially many paths to try. A backtracking regex caused [Cloudflare's global outage in July 2019](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/). The NFA view explains why `^(a+)+$` against `"aaaa…ab"` can hang a server: every way of splitting the a's among the groups is a separate path, and all of them fail. An engine that tracks the *set* of states instead (as in the NFA figure) never backtracks.

**Lexers are FSMs.** The first stage of most compilers, tokenization, uses FSMs to scan source code, which is why lexing takes a single pass in time linear in the length of the file.

## Beyond FSMs: Adding Memory

FSMs hit a fundamental limitation: they can't count without bound or handle nested structures. More powerful models extend FSMs by adding memory. A **pushdown automaton** (PDA) adds a stack and recognizes the context-free languages, which include balanced parentheses and most programming-language syntax; a **Turing machine** adds an unbounded tape and can compute anything computable.

| Feature | FSM | Extended Models (PDA, Turing machine) |
|:--------|:----|:----------------|
| Memory | Current state only | State + stack/tape |
| Power | Regular languages | Context-free & beyond |
| Recursion | No | Yes |
| Nesting | Can't handle | Handles naturally |
| Simplicity | Simpler | More powerful |

A parser is, in effect, a pushdown automaton: the stack is what lets it match each closing bracket to its opening one ([How Parsers Work](how_parsers_work.md)).

## Implementing an FSM

FSMs translate directly into code. Here's the turnstile again:

=== ":material-language-python: Python - Class-Based"

    ```python title="Turnstile FSM in Python" linenums="1"
    class Turnstile:
        def __init__(self):
            self.state = "locked"  # (1)!

        def transition(self, input):  # (2)!
            if self.state == "locked":  # (3)!
                if input == "coin":
                    self.state = "unlocked"  # (4)!
                # push while locked: stay locked

            elif self.state == "unlocked":
                if input == "push":
                    self.state = "locked"  # (5)!
                # coin while unlocked: stay unlocked

            return self.state

    # Usage
    t = Turnstile()
    print(t.transition("push"))   # locked
    print(t.transition("coin"))   # unlocked
    print(t.transition("push"))   # locked
    ```

    1. Initial state - turnstile starts locked
    2. Process an input event and transition to next state
    3. Check current state to determine which transitions are valid
    4. Transition from locked to unlocked when coin inserted
    5. Transition from unlocked to locked when pushed

=== ":material-language-javascript: JavaScript - Class-Based"

    ```javascript title="Turnstile FSM in JavaScript" linenums="1"
    class Turnstile {
        constructor() {  // (1)!
            this.state = "locked";  // (2)!
        }

        transition(input) {
            if (this.state === "locked") {  // (3)!
                if (input === "coin") {
                    this.state = "unlocked";
                }
                // push while locked: stay locked
            } else if (this.state === "unlocked") {
                if (input === "push") {
                    this.state = "locked";
                }
                // coin while unlocked: stay unlocked
            }

            return this.state;  // (4)!
        }
    }

    // Usage
    const t = new Turnstile();
    console.log(t.transition("push"));   // locked
    console.log(t.transition("coin"));   // unlocked
    console.log(t.transition("push"));   // locked
    ```

    1. Constructor method called automatically when creating new instance with `new`
    2. Instance property using `this` - each Turnstile object has its own state
    3. Use strict equality `===` for string comparison (preferred over `==` in JavaScript)
    4. Return current state after transition for convenient chaining and logging

=== ":material-language-go: Go - Class-Based"

    ```go title="Turnstile FSM in Go" linenums="1"
    package main

    import "fmt"

    type Turnstile struct {  // (1)!
        state string
    }

    func NewTurnstile() *Turnstile {  // (2)!
        return &Turnstile{state: "locked"}  // (3)!
    }

    func (t *Turnstile) Transition(input string) string {  // (4)!
        if t.state == "locked" {
            if input == "coin" {
                t.state = "unlocked"
            }
            // push while locked: stay locked
        } else if t.state == "unlocked" {
            if input == "push" {
                t.state = "locked"
            }
            // coin while unlocked: stay unlocked
        }

        return t.state
    }

    func main() {
        t := NewTurnstile()
        fmt.Println(t.Transition("push"))   // locked
        fmt.Println(t.Transition("coin"))   // unlocked
        fmt.Println(t.Transition("push"))   // locked
    }
    ```

    1. Define struct type - Go's way of grouping data (like a class without inheritance)
    2. Constructor function pattern - Go convention to prefix with "New" and return pointer
    3. Return address (&) of struct initialized with field syntax
    4. Method with pointer receiver (*Turnstile) - allows modifying the struct's state

=== ":material-language-rust: Rust - Class-Based"

    ```rust title="Turnstile FSM in Rust" linenums="1"
    #[derive(Debug)]  // (1)!
    enum State {  // (2)!
        Locked,
        Unlocked,
    }

    struct Turnstile {
        state: State,
    }

    impl Turnstile {
        fn new() -> Self {
            Turnstile { state: State::Locked }
        }

        fn transition(&mut self, input: &str) -> &State {  // (3)!
            match (&self.state, input) {  // (4)!
                (State::Locked, "coin") => self.state = State::Unlocked,
                (State::Unlocked, "push") => self.state = State::Locked,
                _ => {}  // (5)!
            }

            &self.state  // (6)!
        }
    }

    fn main() {
        let mut t = Turnstile::new();
        println!("{:?}", t.transition("push"));   // Locked
        println!("{:?}", t.transition("coin"));   // Unlocked
        println!("{:?}", t.transition("push"));   // Locked
    }
    ```

    1. Derive Debug trait to enable printing State values with `{:?}` format
    2. Enum for type-safe states - compiler ensures only Locked or Unlocked exist
    3. Mutable reference (&mut) required to modify state; return immutable reference
    4. Match on tuple (state, input) - Rust's powerful pattern matching handles all cases
    5. Wildcard pattern `_` matches any unhandled case (no transition, stay in current state)
    6. Return reference to internal state (borrowing, not transferring ownership)

=== ":material-language-java: Java - Class-Based"

    ```java title="Turnstile FSM in Java" linenums="1"
    public class Turnstile {
        private String state;  // (1)!

        public Turnstile() {  // (2)!
            this.state = "locked";
        }

        public String transition(String input) {
            if (state.equals("locked")) {  // (3)!
                if (input.equals("coin")) {
                    state = "unlocked";
                }
                // push while locked: stay locked
            } else if (state.equals("unlocked")) {
                if (input.equals("push")) {
                    state = "locked";
                }
                // coin while unlocked: stay unlocked
            }

            return state;
        }

        public static void main(String[] args) {
            Turnstile t = new Turnstile();
            System.out.println(t.transition("push"));   // locked
            System.out.println(t.transition("coin"));   // unlocked
            System.out.println(t.transition("push"));   // locked
        }
    }
    ```

    1. Private field with public methods (encapsulation) - standard Java pattern
    2. Constructor with same name as class - initializes state
    3. Use `.equals()` for string comparison (not `==` which compares references)

=== ":material-language-cpp: C++ - Class-Based"

    ```cpp title="Turnstile FSM in C++" linenums="1"
    #include <iostream>
    #include <string>

    class Turnstile {
    private:
        std::string state;

    public:
        Turnstile() : state("locked") {}  // (1)!

        std::string transition(const std::string& input) {  // (2)!
            if (state == "locked") {  // (3)!
                if (input == "coin") {
                    state = "unlocked";
                }
                // push while locked: stay locked
            } else if (state == "unlocked") {
                if (input == "push") {
                    state = "locked";
                }
                // coin while unlocked: stay unlocked
            }

            return state;
        }
    };

    int main() {
        Turnstile t;
        std::cout << t.transition("push") << std::endl;   // locked
        std::cout << t.transition("coin") << std::endl;   // unlocked
        std::cout << t.transition("push") << std::endl;   // locked
        return 0;
    }
    ```

    1. Initializer list - more efficient than assignment in constructor body
    2. Pass string by const reference to avoid copying (performance optimization)
    3. C++ allows `==` for string comparison (std::string overloads the operator)

For FSMs with many states, a transition table (a dictionary or map keyed on `(state, input)`) scales better than nested conditionals, because the logic stays data rather than code.

## Technical Interview Context

FSMs appear in system design interviews as state modeling problems, and in lower-level discussions about regex engines and protocol parsers.

??? question "Design the state model for a payment / order / user account lifecycle"

    This is an FSM problem whether or not the interviewer uses that term. Define the states, enumerate valid transitions, and sketch a transition table. The exercise of drawing it out prevents invalid state combinations from creeping into the implementation.

??? question "How would you enforce that a cancelled order can't become pending again?"

    Explicit FSM: only permit transitions that appear in the transition table; reject all others. Contrast this with implicit state scattered across boolean flags, where invalid transitions happen when conditions are checked out of order.

??? question "How does a regex engine work?"

    A regex pattern compiles to a finite automaton, usually an NFA. Automaton engines (RE2, Go, Rust) track every state the NFA could be in at once, or build DFA states on the fly, so they run in linear time. Backtracking engines (Python, Java, JavaScript, PCRE) try one path at a time and back up on failure, which allows backreferences and lookaround but can blow up exponentially on adversarial input.

??? question "Why can't a regex match balanced parentheses?"

    FSMs have no memory beyond their current state, so they cannot count without bound. Matching arbitrary nesting requires a stack (a pushdown automaton), which is a more powerful model than an FSM. (Some engines, such as PCRE, add recursive patterns that can match nesting; at that point the pattern is no longer a regular expression in the formal sense.)

## Practice Problems

??? question "Practice Problem 1: Design an FSM"

    Create an FSM that accepts strings over {a, b} that contain an even number of a's.

    Hint: How many states do you need? What do they represent?

    ??? tip "Solution"

        **Two states are sufficient:**

        - **S0** (initial, accepting): even number of `a`s seen so far (including zero)
        - **S1**: odd number of `a`s seen so far

        **Transitions:**

        - `a` toggles between states: S0 → S1, S1 → S0
        - `b` keeps you in the same state: S0 → S0, S1 → S1

        ![A machine accepting strings with an even number of a's. S0 means even so far and is accepting; S1 means odd so far. Reading a flips between them; reading b stays put. Reading abab visits S0, S1, S1, S0, S0: two a's, accepted.](../images/finite_state_machines/even_as.svg){ width="900" }

        *The machine does not count the a's. It only tracks whether the count so far is even.*

        **Trace for `"abba"`:** S0 →(a)→ S1 →(b)→ S1 →(b)→ S1 →(a)→ S0. Accepted ✓

        **Trace for `"aba"`:** S0 →(a)→ S1 →(b)→ S1 →(a)→ S0. Accepted, and correctly so: "aba" has 2 a's. ✓

        **Key insight:** You never need to count the actual *number* of a's — only the *parity* (even or odd). Two states perfectly capture parity. This is a general pattern: if you only care about a value modulo N, you need exactly N states.

??? question "Practice Problem 2: Vending Machine"

    Design an FSM for a vending machine that:

    - Accepts nickels (5¢), dimes (10¢), and quarters (25¢)
    - Dispenses when total reaches 30¢ or more
    - Returns to start after dispensing

    What are your states? (Hint: think about accumulated amounts)

    ??? tip "Solution"

        **States represent accumulated amounts:** S0, S5, S10, S15, S20, S25, plus DISPENSE (accepting).

        | From | Nickel (+5¢) | Dime (+10¢) | Quarter (+25¢) |
        |:-----|:------------|:------------|:---------------|
        | S0 | S5 | S10 | S25 |
        | S5 | S10 | S15 | DISPENSE |
        | S10 | S15 | S20 | DISPENSE |
        | S15 | S20 | S25 | DISPENSE |
        | S20 | S25 | DISPENSE | DISPENSE |
        | S25 | DISPENSE | DISPENSE | DISPENSE |
        | DISPENSE | S0 | S0 | S0 |

        DISPENSE is the accepting state. It transitions back to S0 after dispensing; no change is returned in this model (a common simplification).

        **Why this works:** The possible accumulated amounts are finite and bounded (0¢ to 25¢ before dispensing). The FSM has exactly enough states to track each amount. This is the FSM sweet spot: finite, bounded state space, where each state has a clear meaning.

        **Where the FSM model would break:** returning change is still fine, because the overpayment is bounded (at most 25¢ over), so a few more states cover it. What breaks it is an unbounded quantity, such as a machine that keeps a running credit balance across any number of purchases: that would require infinitely many states, which violates the FSM definition.

??? question "Practice Problem 3: Prove It's Not Regular"

    The language \( L = \{a^nb^n \mid n \geq 0\} \) is not regular.

    Try to design an FSM for it. Where do you get stuck?
    What would you need that an FSM doesn't have?

    ??? tip "Solution"

        **Where you get stuck:**

        To build the FSM, you'd need one state for "seen 0 a's," another for "seen 1 a," another for "seen 2 a's," and so on, because you must remember exactly how many a's you saw in order to accept the same number of b's. Since `n` is unbounded, you'd need an infinite number of states. FSMs have a *finite* state count by definition. The construction fails.

        **What you'd need that FSMs don't have:** a counter, memory that grows with the input. An FSM's only memory is its current state, chosen from a set fixed at design time. A **pushdown automaton** (PDA), an FSM extended with a stack, can solve this: push one symbol per `a`, then pop one per `b`. When the stack is empty after all the b's, accept.

        **Formal argument (pumping lemma sketch):** The pumping lemma says every regular language has a *pump length* `p`: any string in the language at least `p` long can be split as `xyz`, with `y` non-empty and `xy` no longer than `p`, so that repeating `y` any number of times keeps the string in the language. (Intuition: a long enough input must revisit some state, and the loop between visits can be repeated.) Suppose `L` were regular with pump length `p`. Consider the string `a^p b^p`. Because `xy` is at most `p` long, the pumped part `y` falls entirely within the a's. Repeating the pump — pumping up — produces `a^{p+k} b^p` for some `k > 0`. This string is not in `L` because it has more a's than b's. Contradiction. Therefore `L` is not regular.

        **Why this matters in practice:** `{a^n b^n}` is the canonical example of why regex cannot match balanced parentheses or validate matching XML/HTML tags. Those structures require counting depth, which requires a stack, which is exactly what parsers provide.

## Key Takeaways

| Concept | Meaning |
|:--------|:--------|
| **State** | A configuration the machine can be in |
| **Transition** | Rule for moving between states |
| **Initial State** | Where computation begins |
| **Accepting State** | Ending here means the input is accepted |
| **DFA** | Deterministic: exactly one transition per state and input |
| **NFA** | Non-deterministic: several transitions, or none, possible |
| **Pushdown automaton** | An FSM plus a stack: recognizes nesting, which an FSM can't |
| **Regular Language** | What FSMs can recognize |

## What's Next

- **[Regular Expressions: The Formal Model](regular_expressions.md)** — how regex patterns compile to the automata on this page, why backtracking causes ReDoS, and what regex cannot match.

## Further Reading

**On This Site**

- [How Parsers Work](how_parsers_work.md) — the stack-based machinery that picks up where FSMs stop

**External**

- Sipser, Michael. *Introduction to the Theory of Computation* — the standard university text; Chapter 1 covers finite automata and regular languages in full formal detail
- Cox, Russ. ["Regular Expression Matching Can Be Simple And Fast"](https://swtch.com/~rsc/regexp/regexp1.html) — explains why automaton-based engines guarantee linear time; directly relevant to the ReDoS discussion above

---

FSMs are the "hello world" of computation theory: simple enough to understand fully, and useful enough to show up in every layer of the stack. They're also a practical engineering tool: making state explicit, transitions enumerable, and behavior testable. When a system's complexity comes from the number of states rather than the logic within each state, an FSM is usually the right model.
