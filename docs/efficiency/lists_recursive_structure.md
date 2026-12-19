---
date: "2026-02-27 08:27"
title: "Linked Lists as Recursive Structures: cons and null"
description: "How CS theory defines a list recursively with cons and null, why list operations follow a recursive template, and how fold underlies map, filter, and reduce."
---

# Lists as Recursive Data Structures

`.map()`, `.filter()`, and `.reduce()` run on arrays in nearly every codebase, alongside sliced Python lists, spread JavaScript arrays, and ranged-over Go slices. Underneath them sits a question that storage details (arrays versus linked lists) don't answer: *what is a list, formally?*

**The answer is a recursive structure**, and that structure is why recursion is the natural way to process lists: a function that follows the definition handles every list. This page gives the definition, its three primitives and their names across languages, the recursive template for list operations, the fold pattern that generalizes them, and lists nested inside lists.

!!! info "Learning Objectives"

    By the end of this article, you'll be able to:

    - Define a list recursively using the `cons` / `null` formulation from CS theory
    - Explain `head`, `tail`, and `cons` as the three fundamental list primitives
    - Implement `length`, `max`, `reverse`, and `flatten` using the recursive list template
    - Recognize `map`, `filter`, and `reduce` as instances of the fold pattern
    - Connect Scheme/Lisp list theory to Python `list`, JavaScript arrays, and Go slices

## Where You Might Have Seen This

The recursive structure of lists appears everywhere in production code:

- **Functional array methods:** `.map()`, `.filter()`, `.reduce()` in JavaScript, and `map()`, `filter()`, `functools.reduce()` in Python, are the fold patterns this page derives from the recursive definition
- **Clojure, Haskell, Erlang:** provide immutable linked lists as a core sequence type; Clojure's `first` and `rest` are `car` and `cdr` under friendlier names
- **React state updates:** immutable patterns like `[newItem, ...existingList]` are the spread-syntax equivalent of `cons` (with a copy, as the next section explains)
- **Recursive JSON processing:** nested arrays processed with recursive functions follow the same base-case/recursive-case structure
- **Lisp-family code:** in Scheme and Clojure, the program itself is written as nested lists, so the parser's output *is* a recursive list structure

## Why This Matters for Production Code

The recursive definition pays off in four practical places:

=== ":material-layers: Why List Operations Have the Costs They Do"

    Once the recursive structure is clear, the performance characteristics of list operations follow from it instead of needing to be memorized.

    A linked list operation that touches every element (`length()` without a stored count, `sum()`, `find()`) is $O(n)$ because it must traverse the recursive structure from head to tail, one step per recursive call. There's no shortcut.

    An operation that only touches the front (`prepend()`, `head()`) is $O(1)$ because it only needs to create or inspect one cons cell.

    Reasoning at the structural level works for unfamiliar list operations too, without looking up their complexity. Ask: does this operation need to visit every element? Then it's $O(n)$. Does it only touch the head? Then it's $O(1)$.

=== ":material-function-variant: Immutable List Patterns"

    Immutable data structures in functional languages (Clojure, Haskell, Erlang) use cons-style prepending with true structural sharing: prepending creates a new head node that points to the existing list, so the new list and the old list share the same tail in memory. This makes prepend $O(1)$ in both time and space.

    Python `list` and JavaScript `Array` are dynamic arrays, not linked cons lists. `[new_item] + existing_list` in Python copies all elements into a new array, which is $O(n)$, and so does JavaScript's spread syntax `[newItem, ...existingList]`. Functional-style code that builds lists by prepending and reversing follows the *pattern* from cons-list theory, but in Python and JavaScript, the reversal at the end is the cheaper part; it's the intermediate prepends that can add up.

=== ":material-code-braces: Recursive Data Processing"

    When data is recursively structured (nested JSON, file trees, ASTs, DOM nodes), recursive functions are the natural fit. The structure of the code mirrors the structure of the data: the base case handles the leaf values, the recursive case processes each nested level.

    List recursion generalizes to trees and other recursive structures: the pattern (`null? → base case; else → recurse on cdr`) is the same, with one recursive call per child instead of one per tail.

=== ":material-database: The fold/reduce Family"

    The `list-accumulate` pattern from CS theory is the general form of every `reduce`, `fold`, `aggregate`, and `inject` in modern languages. SQL's `SUM`, `COUNT`, `MAX` are all specializations of fold. Understanding the recursive structure makes the family of operations clear:

    - **fold-left:** accumulate from left to right
    - **fold-right:** accumulate from right to left (the natural recursive form)
    - **map:** a fold that produces a new list
    - **filter:** a fold that selectively includes elements
    - **reduce:** a fold that produces a single value

    They're all the same recursive pattern with different accumulator functions.

## The Recursive Definition of a List

Here is the formal CS definition of a list:

> A **List** is either:
>
> 1. **`null`** (the empty list), or
> 2. A **pair** consisting of a value followed by a List.

A list is defined in terms of itself: a recursive definition. Reading it symbolically:

```text
List ::= null
List ::= (cons Value List)
```

This mirrors the grammar rules in [How Parsers Work](how_parsers_work.md), written in Backus–Naur Form: a recursive rule, plus a base case that stops the recursion.

From this definition, every list is built the same way:

```text
null                           → empty list: ()
(cons 1 null)                  → one-element list: (1)
(cons 1 (cons 2 null))         → two-element list: (1 2)
(cons 1 (cons 2 (cons 3 null))) → three-element list: (1 2 3)
```

### The Three List Primitives

Every list-based language provides three fundamental operations, named after their Lisp origins:

| Operation | Type | What it does |
|:----------|:-----|:-------------|
| `cons` | `Value × List → List` | Creates a new list by prepending a value to an existing list |
| `car` (head/first) | `List → Value` | Returns the first element of a non-empty list |
| `cdr` (tail/rest) | `List → List` | Returns the list with its first element removed |

The names `car` and `cdr` are artifacts of the IBM 704, the machine the first Lisp ran on in the late 1950s: "contents of the address part of register" and "contents of the decrement part of register", two fields of a 36-bit memory word. Modern languages use friendlier names: `head`/`tail` in Haskell and Erlang, `first`/`rest` in Clojure, and `[0]`/`[1:]` in Python slicing.

<figure markdown>
![The list (1, 2, 3) as three linked pairs. Each pair holds a value on the left and a pointer to the rest of the list on the right: cons(1, …) points to cons(2, …), which points to cons(3, …), whose rest is null. The first value is called car, head or first; the rest is called cdr, tail or rest, and it is itself a list. So (1, 2, 3) equals cons(1, cons(2, cons(3, null))).](../images/lists_recursive_structure/cons_cells.svg){ width="900" }
<figcaption>Every list is a first value plus the rest, and the rest is again a list. That is why list functions recurse so naturally.</figcaption>
</figure>

The highlighted node is the head (`car`). The rest is the tail (`cdr`). `car` of the whole list is `1`. `cdr` of the whole list is `(2 3)`. `car` of `(cdr list)` is `2`. And so on.

### Modern Language Equivalents

Each language spells the three primitives differently, but every one of them has head, tail, and prepend:

=== ":material-language-python: Python"

    ```python title="List Structure in Python" linenums="1"
    lst = [1, 2, 3]

    head = lst[0]       # car — the first element: 1  # (1)!
    tail = lst[1:]      # cdr — everything else: [2, 3]  # (2)!

    new_list = [0] + lst  # cons — prepend: [0, 1, 2, 3]  # (3)!

    is_empty = len(lst) == 0  # null? check  # (4)!
    ```

    1. `lst[0]` is the `car` (head) of the list
    2. `lst[1:]` is the `cdr` (tail): a new list without the first element, built by copying, so it costs $O(n)$
    3. `[0] + lst` is the `cons` operation: prepend a value to create a new list (also a copy)
    4. The null check: is this the empty list?

=== ":material-language-javascript: JavaScript"

    ```javascript title="List Structure in JavaScript" linenums="1"
    const lst = [1, 2, 3];

    const head = lst[0];              // car: 1  // (1)!
    const tail = lst.slice(1);        // cdr: [2, 3]  // (2)!

    const newList = [0, ...lst];      // cons: [0, 1, 2, 3]  // (3)!

    const isEmpty = lst.length === 0; // null? check  // (4)!
    ```

    1. Index 0 is `car`
    2. `slice(1)` is `cdr`: a copy of everything after index 0
    3. Spread syntax is the modern `cons`
    4. Length check for the empty list

=== ":material-language-go: Go"

    ```go title="List Structure in Go" linenums="1"
    lst := []int{1, 2, 3}

    head := lst[0]           // car: 1  // (1)!
    tail := lst[1:]          // cdr: [2, 3]  // (2)!

    newList := append([]int{0}, lst...)  // cons: [0, 1, 2, 3]  // (3)!

    isEmpty := len(lst) == 0  // null? check  // (4)!
    ```

    1. First element is the head
    2. Slice from index 1 is the tail; a Go slice is a view, so this one doesn't copy
    3. `append` with a single element prepended is cons (but copies the slice)
    4. `len(lst) == 0` is the null check

=== ":material-language-rust: Rust"

    ```rust title="List Structure in Rust" linenums="1"
    let lst = vec![1, 2, 3];

    let head = lst.first();          // car: Some(&1)  // (1)!
    let tail = &lst[1..];            // cdr: [2, 3]  // (2)!

    let mut new_list = vec![0];
    new_list.extend_from_slice(&lst); // cons: [0, 1, 2, 3]  // (3)!

    let is_empty = lst.is_empty();   // null? check  // (4)!
    ```

    1. `first()` returns `Option<&T>`, so an empty list gives `None` instead of a crash
    2. A slice from index 1 is the tail, a borrowed view with no copy
    3. Prepend 0 and extend with the original list
    4. `is_empty()` is the null check

=== ":material-language-java: Java"

    ```java title="List Structure in Java" linenums="1"
    import java.util.List;
    import java.util.ArrayList;

    List<Integer> lst = List.of(1, 2, 3);

    int head = lst.get(0);                    // car: 1  // (1)!
    List<Integer> tail = lst.subList(1, lst.size()); // cdr: [2, 3]  // (2)!

    List<Integer> newList = new ArrayList<>();
    newList.add(0);
    newList.addAll(lst);                       // cons: [0, 1, 2, 3]  // (3)!

    boolean isEmpty = lst.isEmpty();           // null? check  // (4)!
    ```

    1. `get(0)` is the head
    2. `subList(1, size)` is the tail, a view backed by the original list
    3. Manual cons using add + addAll
    4. `isEmpty()` is the null check

=== ":material-language-cpp: C++"

    ```cpp title="List Structure in C++" linenums="1"
    #include <vector>

    std::vector<int> lst = {1, 2, 3};

    int head = lst.front();                               // car: 1  // (1)!
    std::vector<int> tail(lst.begin() + 1, lst.end());   // cdr: [2, 3]  // (2)!

    std::vector<int> newList = {0};
    newList.insert(newList.end(), lst.begin(), lst.end()); // cons: [0,1,2,3]  // (3)!

    bool isEmpty = lst.empty();                           // null? check  // (4)!
    ```

    1. `front()` is the head
    2. Iterator range from index 1 is the tail
    3. Insert all elements after prepending 0
    4. `empty()` is the null check

## Recursive List Operations

With the recursive definition in hand, recursive procedures are the natural fit. The template is always the same:

```text
if (list is empty):         # base case — null
    return base_value
else:
    process head (car)
    recurse on tail (cdr)   # recursive case — smaller list
```

The template follows from the definition: if a list is either null or (cons head tail), a function on lists has to handle exactly those two cases, and a function that handles both, recursing on the tail, works for every list.

### Length

The simplest case counts the elements:

```text
length(null)    → 0
length(cons h t) → 1 + length(t)
```

=== ":material-language-python: Python"

    ```python title="Recursive List Length" linenums="1"
    from typing import TypeVar
    T = TypeVar('T')

    def list_length(lst: list) -> int:
        if not lst:           # base case: empty list  # (1)!
            return 0
        return 1 + list_length(lst[1:])  # recursive case  # (2)!

    # Python's built-in len() doesn't do this at all: a list stores
    # its own size, so len() is O(1).
    ```

    1. Empty list is the base case; length is 0
    2. Length of non-empty list = 1 (for the head) + length of tail

=== ":material-language-javascript: JavaScript"

    ```javascript title="Recursive List Length" linenums="1"
    function listLength(lst) {
        if (lst.length === 0) return 0;          // base case  // (1)!
        return 1 + listLength(lst.slice(1));     // recursive case  // (2)!
    }
    ```

    1. Empty array: length is 0
    2. Count the head (1) plus the length of the tail

=== ":material-language-go: Go"

    ```go title="Recursive List Length" linenums="1"
    func listLength(lst []int) int {
        if len(lst) == 0 {                    // base case  // (1)!
            return 0
        }
        return 1 + listLength(lst[1:])        // recursive case  // (2)!
    }
    ```

    1. Empty slice: length is 0
    2. Count the head and recurse on the tail

=== ":material-language-rust: Rust"

    ```rust title="Recursive List Length" linenums="1"
    fn list_length(lst: &[i64]) -> usize {
        if lst.is_empty() {                   // base case  // (1)!
            return 0;
        }
        1 + list_length(&lst[1..])            // recursive case  // (2)!
    }
    ```

    1. Empty slice: base case returns 0
    2. Recurse on the tail slice

=== ":material-language-java: Java"

    ```java title="Recursive List Length" linenums="1"
    import java.util.List;

    static int listLength(List<Integer> lst) {
        if (lst.isEmpty()) return 0;                           // base case  // (1)!
        return 1 + listLength(lst.subList(1, lst.size()));     // recursive case  // (2)!
    }
    ```

    1. Empty list: length is 0
    2. Count head plus length of tail

=== ":material-language-cpp: C++"

    ```cpp title="Recursive List Length" linenums="1"
    #include <vector>

    int listLength(const std::vector<int>& lst) {
        if (lst.empty()) return 0;  // base case  // (1)!
        std::vector<int> tail(lst.begin() + 1, lst.end());
        return 1 + listLength(tail);  // recursive case  // (2)!
    }
    ```

    1. Empty vector: length is 0
    2. Recurse on the tail

These versions show the *shape* of list recursion, not production code. Where the tail is a copy (`lst[1:]` in Python, `slice(1)` in JavaScript, a new `std::vector` in C++), each call copies the rest of the list, so the whole function is $O(n^2)$: in Python, doubling the list from 2,000 to 4,000 elements roughly tripled the time. Go slices, Rust slices, and Java's `subList` are views, so those versions stay $O(n)$. And every version uses one stack frame per element, so a long list overflows the stack ([Recursion](../essentials/recursion.md) covers why); on a real linked list, a loop over the cells does the same job in constant space.

### The General Accumulator Pattern

Most recursive list operations share the same structure: apply a combining function to the head and the result of processing the tail. This pattern is called **fold** (or reduce):

```text
fold(f, base, null)     → base
fold(f, base, cons h t) → f(h, fold(f, base, t))
```

From this single pattern, all the standard list operations are just specializations:

| Operation | Combining function `f` | Base value |
|:----------|:-----------------------|:-----------|
| `sum(lst)` | `(x, acc) → x + acc` | `0` |
| `product(lst)` | `(x, acc) → x * acc` | `1` |
| `length(lst)` | `(_, acc) → 1 + acc` | `0` |
| `max(lst)` | `(x, acc) → max(x, acc)` | `-∞` |
| `any(predicate, lst)` | `(x, acc) → predicate(x) or acc` | `false` |
| `all(predicate, lst)` | `(x, acc) → predicate(x) and acc` | `true` |

`map` and `filter` are folds that produce a new list instead of a single value: all of them derive from the same recursive structure.

## Lists of Lists

Since the elements of a list can be any value, they can be other lists, and that is where recursive processing earns its keep.

A nested list like `[[1, 2, 3], [4, 5, 6], [7, 8, 9]]` has:

- Outer list: a list of 3 elements
- Each element: itself a list of 3 numbers

Processing it requires two levels of recursion: one for the outer structure, one for each inner list.

<figure markdown>
![The list ((1, 2, 3), (4, 5, 6), (7, 8, 9)) as pairs. The outer list is a spine of three pairs ending in null; each pair's first value points down to a whole inner list of three pairs: 1, 2, 3; then 4, 5, 6; then 7, 8, 9. Processing it takes two levels of recursion: the outer recursion makes one call per inner list, and the inner recursion makes one call per number.](../images/lists_recursive_structure/nested.svg){ width="900" }
<figcaption>Nested data needs nested recursion: one call per level of structure.</figcaption>
</figure>

### Flattening

A common operation takes a nested list, to any depth, and produces a single flat list.

=== ":material-language-python: Python"

    ```python title="Recursive List Flatten" linenums="1"
    def flatten(nested: list) -> list:
        if not nested:                        # outer base case  # (1)!
            return []
        head = nested[0]
        tail_flat = flatten(nested[1:])       # recurse on outer tail  # (2)!
        if isinstance(head, list):
            return flatten(head) + tail_flat  # head is a list: flatten it too  # (3)!
        else:
            return [head] + tail_flat         # head is a value: include it  # (4)!

    print(flatten([1, [2, [3, 4]], 5]))  # [1, 2, 3, 4, 5]
    # A comprehension like [x for sub in nested for x in sub] flattens
    # exactly one level; only the recursive version handles any depth.
    ```

    1. Base case: empty outer list → empty result
    2. Recursively flatten the tail of the outer list
    3. If the head is itself a list, recursively flatten it
    4. If the head is a scalar value, include it directly

=== ":material-language-javascript: JavaScript"

    ```javascript title="Recursive List Flatten" linenums="1"
    function flatten(nested) {
        if (nested.length === 0) return [];   // base case  // (1)!
        const [head, ...tail] = nested;
        const flatTail = flatten(tail);       // recurse on tail  // (2)!
        if (Array.isArray(head)) {
            return [...flatten(head), ...flatTail]; // flatten nested array  // (3)!
        }
        return [head, ...flatTail];           // scalar: include directly  // (4)!
    }

    // Built-in equivalent: nested.flat(Infinity)
    ```

    1. Empty array: nothing to flatten
    2. Flatten the tail first
    3. If head is an array, recursively flatten it
    4. If head is a scalar, include it directly

=== ":material-language-go: Go"

    ```go title="Recursive List Flatten" linenums="1"
    func flatten(nested []interface{}) []int {
        if len(nested) == 0 {                 // base case  // (1)!
            return []int{}
        }
        head := nested[0]
        tail := flatten(nested[1:])           // recurse on tail  // (2)!
        switch v := head.(type) {
        case []interface{}:
            return append(flatten(v), tail...) // head is a slice  // (3)!
        case int:
            return append([]int{v}, tail...)  // head is a value  // (4)!
        default:
            return tail
        }
    }
    ```

    1. Empty slice: base case
    2. Recurse on the tail
    3. Type switch: if head is a slice, flatten it
    4. If head is an int, prepend it to the result

=== ":material-language-rust: Rust"

    ```rust title="Recursive List Flatten" linenums="1"
    #[derive(Debug)]
    enum NestedList {
        Value(i64),
        List(Vec<NestedList>),  // (1)!
    }

    fn flatten(nested: &[NestedList]) -> Vec<i64> {
        if nested.is_empty() {              // base case  // (2)!
            return vec![];
        }
        let head = &nested[0];
        let mut tail_flat = flatten(&nested[1..]);  // recurse on tail  // (3)!
        match head {
            NestedList::List(inner) => {
                let mut inner_flat = flatten(inner);
                inner_flat.append(&mut tail_flat);
                inner_flat                          // flatten inner list  // (4)!
            }
            NestedList::Value(v) => {
                let mut result = vec![*v];
                result.append(&mut tail_flat);
                result                              // include scalar  // (5)!
            }
        }
    }
    ```

    1. Rust requires explicit recursive enum for nested lists
    2. Empty slice: base case
    3. Recurse on the tail
    4. If head is a nested list, flatten it recursively
    5. If head is a value, prepend it to the result

=== ":material-language-java: Java"

    ```java title="Recursive List Flatten" linenums="1"
    import java.util.*;

    @SuppressWarnings("unchecked")
    static List<Integer> flatten(List<?> nested) {
        if (nested.isEmpty()) return new ArrayList<>();   // base case  // (1)!
        Object head = nested.get(0);
        List<?> rest = nested.subList(1, nested.size());
        List<Integer> flatTail = flatten(rest);           // recurse on tail  // (2)!
        if (head instanceof List<?> innerList) {
            List<Integer> flatHead = flatten(innerList);  // flatten inner list  // (3)!
            flatHead.addAll(flatTail);
            return flatHead;
        } else {
            List<Integer> result = new ArrayList<>();
            result.add((Integer) head);                   // include scalar  // (4)!
            result.addAll(flatTail);
            return result;
        }
    }
    ```

    1. Empty list: base case
    2. Flatten the tail
    3. If head is a List, recursively flatten it
    4. If head is a scalar, prepend it

=== ":material-language-cpp: C++"

    ```cpp title="Recursive List Flatten" linenums="1"
    #include <variant>
    #include <vector>

    struct Nested {  // (1)!
        std::variant<int, std::vector<Nested>> value;
    };

    std::vector<int> flatten(const std::vector<Nested>& nested, size_t from = 0) {
        if (from == nested.size()) return {};                    // base case  // (2)!
        std::vector<int> tail = flatten(nested, from + 1);       // recurse on tail  // (3)!
        std::vector<int> result;
        if (auto* inner = std::get_if<std::vector<Nested>>(&nested[from].value)) {
            result = flatten(*inner);                            // flatten inner list  // (4)!
        } else {
            result.push_back(std::get<int>(nested[from].value)); // include scalar  // (5)!
        }
        result.insert(result.end(), tail.begin(), tail.end());
        return result;
    }
    ```

    1. A recursive type: each element is an `int` or a vector of further elements (a vector of an incomplete type is allowed since C++17)
    2. Index past the end: base case
    3. Recurse on the tail by index, with no copying
    4. If the head is a nested list, flatten it recursively
    5. If the head is a value, include it, then append the flattened tail

## Technical Interview Context

List operations and their time complexities are classic interview territory. The recursive structure explains why these operations have the costs they do, instead of a lookup table to memorize.

??? question "What's the time complexity of prepend vs append on a linked list?"

    Prepend is $O(1)$: create a new head that points to the existing list. Append is $O(n)$ on a singly linked list: traverse to the tail before adding (implementations that keep a tail pointer make it $O(1)$, but immutable lists can't share structure that way). This asymmetry is why functional languages build lists by prepending and reversing, rather than appending directly.

??? question "Implement `map` / `filter` / `reduce` from scratch"

    All three are specializations of the `fold` pattern: recurse to the tail, apply the function (or condition, or accumulator) at each step, and combine results on the way back up. With the template in hand, each is a few lines.

??? question "When would you use a linked list vs an array?"

    Arrays have $O(1)$ random access and cache-friendly sequential access but $O(n)$ insertion at the head. Linked lists have $O(1)$ head insertion but $O(n)$ random access and poor cache locality. In practice, arrays win for most use cases; linked lists are valuable for queue implementations and scenarios requiring frequent head insertion without copying.

??? question "What is structural sharing in immutable data structures?"

    In languages with cons-cell linked lists (Clojure, Haskell, Erlang), prepending creates a new head node pointing to the existing list; both share the same tail in memory, so prepend is $O(1)$ with no copying. In Python and JavaScript (dynamic arrays), `[new_head] + existing_list` allocates a new array and copies all elements: $O(n)$. Structural sharing is a property of the data structure, not the language syntax.

## Practice Problems

??? question "Practice 1: List Sum"

    Write a recursive `list_sum` function that sums all numbers in a list using only the head/tail (car/cdr) pattern — no built-in `sum()`.

    What is the base case? What is the recursive case?

    ??? tip "Solution"

        ```python title="Recursive List Sum" linenums="1"
        def list_sum(lst: list[int]) -> int:
            if not lst:             # base case: empty list sums to 0
                return 0
            return lst[0] + list_sum(lst[1:])  # head + sum of tail
        ```

        Base case: the sum of an empty list is 0.
        Recursive case: the sum is the first element plus the sum of the rest.

??? question "Practice 2: Tracing the Recursion"

    Trace the execution of `list_sum([1, 2, 3])` step by step, showing each recursive call and return value.

    ??? tip "Solution"

        ```text
        list_sum([1, 2, 3])
          = 1 + list_sum([2, 3])
               = 2 + list_sum([3])
                    = 3 + list_sum([])
                              = 0
                    = 3 + 0 = 3
               = 2 + 3 = 5
          = 1 + 5 = 6
        ```

        The recursion bottoms out at `[]`, then unwinds back up adding each element. This is the natural right-to-left evaluation of a right fold.

??? question "Practice 3: Deep Sum"

    Write a function `deep_sum` that sums all numbers in a potentially nested list, like `[1, [2, 3], [4, [5, 6]]]` → `21`.

    ??? tip "Solution"

        ```python title="Deep List Sum" linenums="1"
        def deep_sum(lst) -> int:
            if not lst:                          # base case: empty
                return 0
            head = lst[0]
            tail_sum = deep_sum(lst[1:])         # always recurse on tail
            if isinstance(head, list):
                return deep_sum(head) + tail_sum  # head is nested: recurse into it
            else:
                return head + tail_sum            # head is a number: add directly
        ```

        Two recursive calls: one for each inner list encountered, and one for the tail of the outer list.

## Key Takeaways

| Concept | What to Remember |
|:--------|:----------------|
| Recursive definition | A list is null OR (cons value list): two cases, nothing else |
| car / head | The first element of a non-empty list |
| cdr / tail | The rest of the list after the first element |
| cons / prepend | Create a new list by adding an element to the front |
| Recursive operations | Base case = empty list; recursive case = process head, recurse on tail |
| Fold/reduce | The universal pattern; map and filter are specializations of it |
| Lists of lists | One level of recursion per level of nesting; flatten, deep-sum, deep-map follow the same template |
| Linked-list costs | Prepend is $O(1)$, append is $O(n)$: the structure makes this inevitable |
| Python and JavaScript lists | Dynamic arrays: `len()` is $O(1)$, but slicing and spreading copy, $O(n)$ |

## What's Next

- **[Trees](../essentials/trees_basics.md)** — the same recursive template with more than one "rest": every subtree is a tree, so traversal follows the list pattern with one call per child.

## Further Reading

**On This Site**

- [Recursion: Solving Problems by Dividing Them](../essentials/recursion.md) — the general recursion pattern that list operations apply

**External**

- [*Introduction to Computing*](https://computingbook.org/) by David Evans, Chapter 5 — the Scheme-based treatment that defines lists precisely from first principles
- [*Structure and Interpretation of Computer Programs* (SICP)](https://mitp-content-server.mit.edu/books/content/sectbyfn/books_pres_0/6515/sicp.zip/index.html), Chapter 2 — pairs and lists as the foundation of data
- [Clojure docs on sequences](https://clojure.org/reference/sequences) — a modern language where the cons-list structure is the primary abstraction

A chain like `.filter().map().reduce()` applies the whole recursive list-processing toolkit. The methods do the recursion (or an equivalent loop) internally; the recursive structure underneath is what makes their behavior and costs predictable.
