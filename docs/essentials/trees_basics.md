---
date: "2025-12-16 11:08"
title: "Tree Data Structure Explained: Traversal, BSTs & Big O"
description: "The CS theory behind trees: the data structure behind file systems, JSON, the DOM, database indexes, and compiler syntax trees, plus BSTs and traversals."
---
# Trees: The Data Structure Behind Your File System, JSON, and Database Indexes

Your file system navigates to a deeply nested directory in milliseconds. Your database index finds a single row among millions in a handful of comparisons. Your syntax highlighter understands arbitrarily nested function calls. Behind all three is the same data structure: a **tree**.

**This is the CS theory behind tools most engineers use daily.**

Trees are one of the most fundamental data structures in computer science, and the formal theory explains why so many tools in a typical stack are designed the way they are. This page defines a tree, narrows it to binary trees and binary search trees (where the $O(\log n)$ comes from), connects them to production systems, and ends with the three ways to walk one.

!!! info "Learning Objectives"

    By the end of this article, you'll be able to:

    - Define a tree formally using nodes, edges, parent-child relationships, and the root
    - Explain why binary search trees deliver $O(\log n)$ search and what breaks that guarantee
    - Identify where trees appear in your daily work: file systems, JSON, DOM, database indexes, Git
    - Reason about tree height and its relationship to time complexity
    - Explain pre-order, in-order, and post-order traversal and identify which produces sorted output on a BST

## Where You Might Have Seen This

Trees show up everywhere in production systems:

- **File systems:** every directory is a node, every subdirectory a child. The path `/home/user/documents/report.pdf` is a walk from the root to a leaf (hard links and symlinks can bend the shape, but the directory hierarchy is a tree)
- **JSON and XML:** hierarchical data is a tree. Every nested object is a subtree; every scalar value (string, number, boolean) is a leaf
- **The DOM (Document Object Model):** when a browser parses HTML, it builds a tree. `querySelectorAll` is a tree traversal
- **Database indexes:** B-trees, multi-way balanced search trees, are the default index type in PostgreSQL ([`CREATE INDEX` builds one unless told otherwise](https://www.postgresql.org/docs/current/indexes-types.html)), MySQL's InnoDB, and SQLite. This is why indexed queries are fast and full table scans are slow
- **Compilers and interpreters:** when Python or Go parses source code, it builds an abstract syntax tree (AST). Every function call, condition, and expression is a node

One near-miss is worth knowing: Git history is *not* a tree. A merge commit has two parents, which breaks the one-parent rule below, so history is a directed acyclic graph (DAG). The files inside a single commit, though, *are* stored as a tree.

## What is a Tree?

A tree is a hierarchical data structure where each **node** has:

- A **value** (data it stores)
- Zero or more **children** (nodes directly below it)
- Exactly one **parent** (except the root, which has none)

<figure markdown>
![A tree with a root at depth 0, two children at depth 1, and four leaves at depth 2. Every node has exactly one parent except the root, and the leaves have no children. One child and everything below it is outlined as a subtree.](../images/trees_basics/anatomy.svg){ width="900" }
<figcaption>Root, children, leaves: every subtree is itself a tree, which is why tree code is recursive.</figcaption>
</figure>

**Key terminology:**

| Term | Definition |
|:-----|:-----------|
| **Root** | The topmost node (no parent) |
| **Leaf** | A node with no children |
| **Parent** | A node with children |
| **Child** | A node with a parent |
| **Sibling** | Nodes sharing the same parent |
| **Depth** | Number of edges from root to a node |
| **Height** | Maximum depth in the tree |

## Binary Trees

A **binary tree** is a tree where each node has **at most two children**, called **left** and **right**.

That constraint turns out to be surprisingly powerful, because at each level of a binary tree the maximum number of nodes **doubles**:

| Level | Max Nodes | Cumulative Total |
|:------|:----------|:-----------------|
| 0 (root) | 1 | 1 |
| 1 | 2 | 3 |
| 2 | 4 | 7 |
| 3 | 8 | 15 |
| n | \(2^n\) | \(2^{n+1} - 1\) |

A binary tree of depth 20 can hold over one million nodes. A binary tree of depth 30 can hold over one billion. This exponential growth is what makes binary trees so powerful for representing choices, decisions, and searchable data.

### Formal Definition

A binary tree is either:

1. **Empty** (no nodes), or
2. A **root node** with a left subtree and right subtree, each of which is itself a binary tree

This recursive definition mirrors how binary tree algorithms work: operations on trees almost always operate recursively on subtrees (see [Recursion](recursion.md)).

### Implementing a Tree Node

The formal definition maps directly to code. A node holds a value and optional references to its left and right children:

=== ":material-language-python: Python"

    ```python title="Binary Tree Node in Python" linenums="1"
    from dataclasses import dataclass
    from typing import Optional

    @dataclass
    class TreeNode:
        value: int
        left: Optional['TreeNode'] = None  # (1)!
        right: Optional['TreeNode'] = None

    # Build a small tree:    root (50)
    #                        /   \
    #                      30    70
    root = TreeNode(50)
    root.left = TreeNode(30)
    root.right = TreeNode(70)
    ```

    1. `Optional['TreeNode']` uses a forward reference (string) because the class refers to itself

=== ":material-language-javascript: JavaScript"

    ```javascript title="Binary Tree Node in JavaScript" linenums="1"
    class TreeNode {
        constructor(value) {
            this.value = value;
            this.left = null;   // (1)!
            this.right = null;
        }
    }

    // Build a small tree:    root (50)
    //                        /   \
    //                      30    70
    const root = new TreeNode(50);
    root.left = new TreeNode(30);
    root.right = new TreeNode(70);
    ```

    1. JavaScript uses `null` for absent children, with no type annotation needed

=== ":material-language-go: Go"

    ```go title="Binary Tree Node in Go" linenums="1"
    type TreeNode struct {
        Value int
        Left  *TreeNode  // (1)!
        Right *TreeNode
    }

    // Build a small tree:    root (50)
    //                        /   \
    //                      30    70
    root := &TreeNode{Value: 50}
    root.Left = &TreeNode{Value: 30}
    root.Right = &TreeNode{Value: 70}
    ```

    1. Go pointers (`*TreeNode`) are `nil` by default, so no explicit initialization is needed

=== ":material-language-rust: Rust"

    ```rust title="Binary Tree Node in Rust" linenums="1"
    #[derive(Debug)]
    struct TreeNode {
        value: i32,
        left: Option<Box<TreeNode>>,   // (1)!
        right: Option<Box<TreeNode>>,
    }

    // Build a small tree:    root (50)
    //                        /   \
    //                      30    70
    let root = TreeNode {
        value: 50,
        left: Some(Box::new(TreeNode { value: 30, left: None, right: None })),
        right: Some(Box::new(TreeNode { value: 70, left: None, right: None })),
    };
    ```

    1. `Box<TreeNode>` heap-allocates the child. Rust needs to know a struct's size at compile time, and a struct that contained itself directly would be infinitely large

=== ":material-language-java: Java"

    ```java title="Binary Tree Node in Java" linenums="1"
    public class TreeNode {
        int value;
        TreeNode left;   // (1)!
        TreeNode right;

        TreeNode(int value) {
            this.value = value;
            this.left = null;
            this.right = null;
        }
    }

    // Build a small tree:    root (50)
    //                        /   \
    //                      30    70
    TreeNode root = new TreeNode(50);
    root.left = new TreeNode(30);
    root.right = new TreeNode(70);
    ```

    1. Java reference fields default to `null`, so no special optional type is needed for tree nodes

=== ":material-language-cpp: C++"

    ```cpp title="Binary Tree Node in C++" linenums="1"
    #include <memory>

    struct TreeNode {
        int value;
        std::unique_ptr<TreeNode> left;   // (1)!
        std::unique_ptr<TreeNode> right;

        TreeNode(int val) : value(val), left(nullptr), right(nullptr) {}
    };

    // Build a small tree:    root (50)
    //                        /   \
    //                      30    70
    auto root = std::make_unique<TreeNode>(50);
    root->left = std::make_unique<TreeNode>(30);
    root->right = std::make_unique<TreeNode>(70);
    ```

    1. `unique_ptr` gives automatic memory management: the node owns its children and frees them when destroyed, with no manual `delete`

Notice the pattern across all six languages: a node holds a value and two nullable references to other nodes of the same type. That self-referential structure directly encodes the recursive definition above.

## Binary Search Trees

A **binary search tree** (BST) adds one ordering rule to a binary tree, at every node:

- The **left subtree** contains only values **less than** the node
- The **right subtree** contains only values **greater than** the node

<figure markdown>
![A binary search tree with root 50, children 30 and 70, and leaves 20, 40, 60 and 80. At every node, smaller values are on the left and larger on the right. Searching for 40: 40 is less than 50, go left; 40 is greater than 30, go right; found 40 in 3 comparisons. The whole right subtree, 70, 60 and 80, is never looked at.](../images/trees_basics/bst_search.svg){ width="900" }
<figcaption>Each comparison throws away half of what is left, which is what logarithmic time means.</figcaption>
</figure>

This structure enables **logarithmic search time**. To find 40:

1. Start at 50 → 40 < 50, go left
2. At 30 → 40 > 30, go right
3. Found 40 ✓

Only 3 comparisons to find a value in a 7-node tree. For a balanced BST with 1,000,000 nodes, you need at most **20 comparisons**, because \(\log_2(1{,}000{,}000) \approx 20\). Double the data to 2 million? You need 21 comparisons. This is $O(\log n)$ in action.

This is exactly what [Big-O Notation](big_o_notation.md) is describing when it talks about $O(\log n)$ algorithms. The guarantee depends on balance: insert already-sorted values into a plain BST and every node goes to the right, producing a chain with $O(n)$ search. Self-balancing variants (red-black trees, AVL trees) and B-trees exist to prevent exactly that.

## Why This Matters for Production Code

Four production systems lean on trees directly:

=== ":material-database: Database Indexes"

    When you add an index to a database column, the database engine builds a tree structure over that column's values. Queries that filter on that column traverse the tree instead of scanning every row.

    That's why `SELECT * FROM users WHERE id = 42` on an indexed column is nearly instant even with 10 million rows: it's an $O(\log n)$ tree traversal, not an $O(n)$ sequential scan. A B-tree node holds hundreds of keys rather than two, so a 10-million-row index is only three or four levels deep, and each level is one page read. `EXPLAIN` shows whether a query uses an index (tree) or does a full scan (linear).

=== ":material-code-json: Parsing Hierarchical Data"

    Every time you call `json.loads()` or `JSON.parse()`, the parser builds a tree in memory. The nested structure of JSON maps directly to tree nodes — objects and arrays are interior nodes, strings and numbers are leaves.

    When you write `data['user']['address']['city']`, you're traversing that tree. Deep nesting is a traversal-depth concern as well as a style concern: Python's `json` module, for example, raises `RecursionError` on input nested deeper than the recursion limit.

=== ":material-file-tree: File System Operations"

    Recursive directory operations (`find`, `os.walk()`, `glob`) are tree traversals. Understanding tree depth and branching factor helps you predict performance. A deeply nested directory structure with thousands of files isn't just untidy; it has measurable traversal costs.

=== ":material-code-braces: Compilers and Syntax"

    A language runtime parses source code into an AST before executing it. Every `if` statement, function call, and expression becomes a tree node. Syntax errors can name a line and column because the parser tracks each token's position, and knows which token it was trying to fit into the tree when construction failed.

    See **[How Parsers Work](../efficiency/how_parsers_work.md)** for the full story.

## Real-World Applications

The same shape turns up well beyond databases:

=== "File Systems"

    Directory hierarchies are trees:

    ```text
    /
    ├── home/
    │   ├── user/
    │   │   ├── documents/
    │   │   └── pictures/
    │   └── shared/
    └── var/
        └── log/
    ```

    Each directory is a node. `cd` is a tree traversal. `find` is a depth-first search. `ls -R` is a full tree traversal.

=== "Expression Trees"

    Compilers represent code as trees. The expression `2 + 3 * 4` becomes:

    ![The expression 2 + 3 * 4 as a tree: + at the root with children 2 and *; * with children 3 and 4. Evaluating from the leaves up, 3 * 4 = 12, then 2 + 12 = 14. Precedence is not a rule the evaluator checks: * is lower in the tree, so it simply happens first.](../images/trees_basics/expression.svg){ width="900" }

    *The shape of the tree is the order of evaluation.*

    Post-order traversal evaluates children before parents, which naturally enforces operator precedence: `3 * 4` evaluates first because it's deeper in the tree.

=== "Decision Trees"

    Machine learning models use binary trees where each node tests a feature and each leaf gives a classification. A depth-20 decision tree can model over a million distinct paths through data — all from a series of yes/no questions.

=== "Compression"

    Huffman coding builds a binary tree where frequent symbols get shorter paths (fewer bits) and rare symbols get longer ones. It's one stage of the DEFLATE compression in ZIP and gzip, and the entropy-coding stage of baseline JPEG: common symbols travel fewer tree edges.

??? tip "The 20 Questions Insight"

    The classic "20 Questions" game is a binary tree of depth 20. With 20 yes/no questions, you can distinguish among \(2^{20} = 1{,}048{,}576\) possible answers. This exponential relationship between depth and distinguishable values is the fundamental insight behind binary search, Huffman encoding, and decision trees.

## Tree Traversals

Trees don't have a natural "next element" order like arrays do, so you choose a traversal strategy. The three classic depth-first traversal orders differ only in when you visit the current node relative to its subtrees.

Given this tree:

<figure markdown>
![A binary search tree with root 4, children 2 and 6, and leaves 1, 3, 5 and 7, walked three ways. Pre-order, root then left then right: 4, 2, 1, 3, 6, 5, 7. In-order, left then root then right: 1, 2, 3, 4, 5, 6, 7. Post-order, left then right then root: 1, 3, 2, 5, 7, 6, 4. In-order on a BST comes out sorted.](../images/trees_basics/traversals.svg){ width="900" }
<figcaption>Pre-order, in-order and post-order differ only in when the node itself is visited.</figcaption>
</figure>

| Order | Rule | Output | Use case |
|:------|:-----|:-------|:---------|
| **Pre-order** | root → left → right | 4, 2, 1, 3, 6, 5, 7 | Serialize/copy a tree (parents before children) |
| **In-order** | left → root → right | 1, 2, 3, 4, 5, 6, 7 | Extract sorted data from a BST |
| **Post-order** | left → right → root | 1, 3, 2, 5, 7, 6, 4 | Evaluate expressions; compute directory sizes |

In-order is the one to burn into memory: on a BST it always produces sorted output, the direct consequence of the left-less-than-right invariant.

=== ":material-language-python: Python"

    ```python title="Tree Traversals in Python" linenums="1"
    class Node:
        def __init__(self, val, left=None, right=None):
            self.val = val
            self.left = left
            self.right = right

    def preorder(node):  # (1)!
        if node is None:
            return []
        return [node.val] + preorder(node.left) + preorder(node.right)

    def inorder(node):  # (2)!
        if node is None:
            return []
        return inorder(node.left) + [node.val] + inorder(node.right)

    def postorder(node):  # (3)!
        if node is None:
            return []
        return postorder(node.left) + postorder(node.right) + [node.val]

    tree = Node(4, Node(2, Node(1), Node(3)), Node(6, Node(5), Node(7)))
    print(preorder(tree))   # [4, 2, 1, 3, 6, 5, 7]
    print(inorder(tree))    # [1, 2, 3, 4, 5, 6, 7]  ← sorted!
    print(postorder(tree))  # [1, 3, 2, 5, 7, 6, 4]
    ```

    1. Root → Left → Right: parent before children
    2. Left → Root → Right: in-order on a BST yields sorted output
    3. Left → Right → Root: children before parent

=== ":material-language-javascript: JavaScript"

    ```javascript title="Tree Traversals in JavaScript" linenums="1"
    class Node {
        constructor(val, left = null, right = null) {
            this.val = val;
            this.left = left;
            this.right = right;
        }
    }

    const preorder = (node) =>
        node ? [node.val, ...preorder(node.left), ...preorder(node.right)] : [];

    const inorder = (node) =>
        node ? [...inorder(node.left), node.val, ...inorder(node.right)] : [];

    const postorder = (node) =>
        node ? [...postorder(node.left), ...postorder(node.right), node.val] : [];

    const tree = new Node(4, new Node(2, new Node(1), new Node(3)),
                             new Node(6, new Node(5), new Node(7)));
    console.log(preorder(tree));   // [4, 2, 1, 3, 6, 5, 7]
    console.log(inorder(tree));    // [1, 2, 3, 4, 5, 6, 7]
    console.log(postorder(tree));  // [1, 3, 2, 5, 7, 6, 4]
    ```

=== ":material-language-go: Go"

    ```go title="Tree Traversals in Go" linenums="1"
    type Node struct {
        Val   int
        Left  *Node
        Right *Node
    }

    func preorder(node *Node) []int {
        if node == nil {
            return nil
        }
        result := []int{node.Val}
        result = append(result, preorder(node.Left)...)
        result = append(result, preorder(node.Right)...)
        return result
    }

    func inorder(node *Node) []int {
        if node == nil {
            return nil
        }
        result := inorder(node.Left)
        result = append(result, node.Val)
        result = append(result, inorder(node.Right)...)
        return result
    }

    func postorder(node *Node) []int {
        if node == nil {
            return nil
        }
        result := postorder(node.Left)
        result = append(result, postorder(node.Right)...)
        result = append(result, node.Val)
        return result
    }
    ```

=== ":material-language-rust: Rust"

    ```rust title="Tree Traversals in Rust" linenums="1"
    enum Tree {
        Nil,
        Node(i32, Box<Tree>, Box<Tree>),
    }

    fn preorder(tree: &Tree) -> Vec<i32> {
        match tree {
            Tree::Nil => vec![],
            Tree::Node(val, left, right) => {
                let mut result = vec![*val];
                result.extend(preorder(left));
                result.extend(preorder(right));
                result
            }
        }
    }

    fn inorder(tree: &Tree) -> Vec<i32> {
        match tree {
            Tree::Nil => vec![],
            Tree::Node(val, left, right) => {
                let mut result = inorder(left);
                result.push(*val);
                result.extend(inorder(right));
                result
            }
        }
    }

    fn postorder(tree: &Tree) -> Vec<i32> {
        match tree {
            Tree::Nil => vec![],
            Tree::Node(val, left, right) => {
                let mut result = postorder(left);
                result.extend(postorder(right));
                result.push(*val);
                result
            }
        }
    }
    ```

=== ":material-language-java: Java"

    ```java title="Tree Traversals in Java" linenums="1"
    import java.util.ArrayList;
    import java.util.List;

    class Node {
        int val;
        Node left, right;
        Node(int val) { this.val = val; }
        Node(int val, Node left, Node right) {
            this.val = val; this.left = left; this.right = right;
        }
    }

    public List<Integer> preorder(Node node) {
        List<Integer> result = new ArrayList<>();
        if (node == null) return result;
        result.add(node.val);
        result.addAll(preorder(node.left));
        result.addAll(preorder(node.right));
        return result;
    }

    public List<Integer> inorder(Node node) {
        List<Integer> result = new ArrayList<>();
        if (node == null) return result;
        result.addAll(inorder(node.left));
        result.add(node.val);
        result.addAll(inorder(node.right));
        return result;
    }

    public List<Integer> postorder(Node node) {
        List<Integer> result = new ArrayList<>();
        if (node == null) return result;
        result.addAll(postorder(node.left));
        result.addAll(postorder(node.right));
        result.add(node.val);
        return result;
    }
    ```

=== ":material-language-cpp: C++"

    ```cpp title="Tree Traversals in C++" linenums="1"
    #include <vector>

    struct Node {
        int val;
        Node* left  = nullptr;
        Node* right = nullptr;
        Node(int v) : val(v) {}
    };

    std::vector<int> preorder(Node* node) {
        if (!node) return {};
        auto result = std::vector<int>{node->val};
        auto left = preorder(node->left);
        auto right = preorder(node->right);
        result.insert(result.end(), left.begin(), left.end());
        result.insert(result.end(), right.begin(), right.end());
        return result;
    }

    std::vector<int> inorder(Node* node) {
        if (!node) return {};
        auto result = inorder(node->left);
        result.push_back(node->val);
        auto right = inorder(node->right);
        result.insert(result.end(), right.begin(), right.end());
        return result;
    }

    std::vector<int> postorder(Node* node) {
        if (!node) return {};
        auto result = postorder(node->left);
        auto right = postorder(node->right);
        result.insert(result.end(), right.begin(), right.end());
        result.push_back(node->val);
        return result;
    }
    ```

## Technical Interview Context

Trees are one of the most common interview topics — both as explicit problems and as the underlying structure in problems about paths, hierarchies, and search.

??? question "What's the difference between BFS and DFS on a tree?"

    Breadth-first search (BFS) uses a queue, explores level by level, and finds the shortest path in unweighted graphs. Depth-first search (DFS) uses recursion (or an explicit stack) and goes as deep as possible before backtracking. In-order, pre-order, and post-order traversals are all DFS variants.

??? question "What are the time complexities for BST operations?"

    Search, insert, and delete are all $O(\log n)$ on a balanced BST, $O(n)$ worst case on a degenerate tree (e.g., inserting sorted data into a plain BST produces a linked list). Database B-trees maintain balance by construction; plain BSTs don't.

??? question "Find the lowest common ancestor of two nodes in a BST"

    A classic recursive problem, and the BST ordering makes it short: if both values are smaller than the current node, recurse left; if both are larger, recurse right; otherwise the current node is the lowest common ancestor (LCA). In a plain binary tree there's no ordering to steer by, so you search both subtrees and return the node where the two targets are found on different sides.

??? question "Validate that a binary tree is a valid BST"

    Not just "left child < parent < right child" per node. The constraint must hold for every node relative to its entire ancestry. The clean approach: pass a valid range `[min, max]` through the recursion, narrowing it at each step.

## Practice Problems

??? question "Practice Problem 1: Binary Search Tree Search"

    Given this binary search tree, trace the path to find the value 35:

    ```text
           50
          /  \
        30    70
       /  \   / \
      20  40 60 80
         /
        35
    ```

    How many comparisons are needed? How does this compare to linear search?

    ??? tip "Solution"

        **Trace:**

        1. Start at 50 → 35 < 50, go **left**
        2. At 30 → 35 > 30, go **right**
        3. At 40 → 35 < 40, go **left**
        4. Found 35 ✓

        **Comparisons needed:** 4

        **Linear search comparison:** A flat array [50, 30, 70, 20, 40, 60, 80, 35] requires up to 8 comparisons. The BST halved the work. For a million-item tree, the BST advantage grows to roughly 20 vs. 1,000,000 comparisons.

??? question "Practice Problem 2: Tree Depth Calculation"

    How many distinct values can a binary tree of depth 7 distinguish?

    If you're building a decision tree classifier and need to distinguish among 500 categories, what minimum depth is required?

    ??? tip "Solution"

        **Part 1:** A binary tree of depth \(n\) can distinguish \(2^n\) values.

        Depth 7: \(2^7 = 128\) distinct values.

        **Part 2:** Need \(2^n \geq 500\)

        - \(2^8 = 256\) (too small)
        - \(2^9 = 512\) ✓

        **Minimum depth:** 9. With 9 yes/no decision points, you can distinguish among 512 categories, enough to cover all 500.

??? question "Practice Problem 3: Identify the Tree"

    For each of the following, identify what kind of tree is being used and explain the traversal:

    1. A database query `SELECT name FROM products WHERE price < 50` on an indexed `price` column
    2. A browser rendering `document.getElementById('nav').querySelectorAll('a')`
    3. Python's `os.walk('/var/log')` returning all log files
    4. A compiler reporting "SyntaxError at line 14, column 7"

    ??? tip "Solution"

        1. **B-tree index:** the database descends the balanced tree to the first `price` below 50, then reads the matching entries in order. That's $O(\log n + k)$ for $k$ matching rows, instead of $O(n)$ for scanning the table.
        2. **DOM tree traversal:** the browser searches the HTML tree rooted at `#nav`, collecting all `<a>` nodes in document order, a depth-first search.
        3. **File system tree traversal:** `os.walk` performs a depth-first traversal of the directory tree, yielding each directory and its contents.
        4. **AST construction failure:** the parser was building the abstract syntax tree when it encountered an unexpected token. The line/column pinpoints where in the source the tree construction broke down.

## Key Takeaways

| Concept | What It Means for Your Code |
|:--------|:----------------------------|
| **Tree** | Hierarchical structure: JSON, DOM, file systems, ASTs |
| **Binary tree** | Each node has ≤ 2 children; depth $n$ holds $2^n$ leaf values |
| **Binary search tree** | Left < parent < right; enables $O(\log n)$ search |
| **$O(\log n)$** | Doubling the data adds only one more step |
| **Database index** | A B-tree over a column: why indexed queries don't scan every row |
| **AST** | How your compiler understands code structure |
| **In-order traversal** | Visits left → root → right; always yields sorted output on a BST |
| **Pre/Post-order** | Pre-order: parents before children (serialization). Post-order: children before parent (evaluation) |

## What's Next

- **[How Parsers Work](../efficiency/how_parsers_work.md)** — how a parser builds the abstract syntax tree from source text, and why the grammar decides the tree's shape.

## Further Reading

**On This Site**

- **[Big-O Notation](big_o_notation.md)** — Why $O(\log n)$ matters so much for BST search
- **[Recursion](recursion.md)** — Tree operations are naturally recursive; the substitution model applies directly to tree traversal
- **[How Parsers Work](../efficiency/how_parsers_work.md)** — Building abstract syntax trees from source code

**External**

- [*Introduction to Algorithms* (CLRS)](https://en.wikipedia.org/wiki/Introduction_to_Algorithms), Chapter 12 — the definitive treatment of binary search trees, rotations, and balanced variants
- [*Introduction to Computing*](https://computingbook.org/) by David Evans — recursive data structures and their definitions from first principles

---

Trees are the data structure that bridges two of the most important properties in computing: hierarchical organization and fast search. Every time you query an indexed column, parse a JSON document, or navigate a file path, a tree is doing the work. Knowing the formal theory behind them makes the performance characteristics of those operations predictable, which turns observing a system into reasoning about it.
