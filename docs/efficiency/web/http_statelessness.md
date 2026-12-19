---
date: "2026-06-21 12:00"
title: "HTTP Statelessness Explained: Sessions vs Tokens"
description: "HTTP servers keep no memory between requests. Why statelessness exists, what it costs, and how sessions and tokens put the memory back."
---

# Why HTTP APIs Forget You: Statelessness Explained

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [Web & APIs](client_server_request_response.md){: .pathway-pill } [How APIs Actually Work](https://bradpenney.io/pathways/how-apis-work){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-web: __Web & APIs__ — step 2 of 4

        ---

        ← [Client and Server: The Request/Response Lifecycle](client_server_request_response.md) · **you are here** · [Anatomy of an HTTP Request and Response](anatomy_of_request_response.md) →

        [Start the deep dive →](client_server_request_response.md)

    -   :material-web: __How APIs Actually Work__ — step 4 of 11

        ---

        ← [From URL to Endpoint: How an API Gets Exposed](https://networking.bradpenney.io/essentials/http/from_url_to_endpoint/) · **you are here** · [Anatomy of an HTTP Request and Response](https://cs.bradpenney.io/efficiency/web/anatomy_of_request_response/) →

        [Start the pathway →](https://bradpenney.io/pathways/how-apis-work)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Every API request has to *re-introduce itself*, a cost so routine that most API work absorbs it without naming it. The token gets attached again. The user ID gets passed again. The filters get re-sent again. It looks redundant: surely the server remembers the request from two seconds ago?

It doesn't. **By design, the server forgets the client the instant it answers.** That property is called *statelessness*, and it's one of the load-bearing decisions behind how the web scales. It also settles a whole category of "where does this data live?" questions that make API design feel muddy.

This follows directly from [the request/response lifecycle](client_server_request_response.md): if each request is an independent round trip, what, if anything, survives between them? This page defines statelessness, shows what it buys and what it costs, compares the two ways of rebuilding memory (sessions and tokens), and separates conversational state from stored data.

## What "Stateless" Actually Means

**A stateless protocol is one where each request contains everything the server needs to handle it, and the server keeps no memory of previous requests.**

Every request starts from zero. The server reads it, does the work, sends a response, and discards all knowledge of the client. The next request, even from the same client one millisecond later, arrives at a server with total amnesia.

HTTP, the protocol almost every web API rides on, is stateless ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html) defines it that way), and that single property shapes everything built above it. Cookies, specified separately in RFC 6265, are the standard mechanism layered on top to carry state across requests.

## Where You Might Have Seen This

API clients attach the same `Authorization: Bearer <token>` header to *every* call to the same API. That isn't redundancy: it compensates for a server that genuinely doesn't remember the previous request.

## Why Would Anyone Design It to Forget?

Forgetting sounds like a downgrade, but it's what lets the modern web scale. Three payoffs:

<div class="grid cards two-col" markdown>

-   :material-arrow-expand-horizontal: __It scales horizontally__

    ---

    If the server remembers nothing, then **any** server can handle **any** request. You can run 50 identical copies behind a load balancer, and it doesn't matter which one a request lands on. No request "belongs" to a particular machine.

-   :material-restart: __It survives restarts__

    ---

    Because nothing important lives in a server's memory between requests, you can kill and replace a server mid-traffic. The next request just goes elsewhere. This is what makes rolling deploys and autoscaling safe.

-   :material-bug-outline: __It's simpler to reason about__

    ---

    Each request is self-contained, so you can replay it, log it, cache it, or debug it in isolation. There's no hidden "session memory" silently changing the outcome.

</div>

!!! tip "The trade-off in one line"

    Statelessness moves the burden of memory **from the server to the request**. The server forgets, so the *request* must remember: it has to carry its own context every time.

## The Cost: Every Request Re-Proves Itself

If the server forgets who the client is, "being logged in" can't be something the server *remembers*. It has to be something the client *proves again on every request*, which is exactly why authentication shows up on every call (the topic of [authentication vs authorization](authentication_vs_authorization.md)).

Consider logging in:

1. The client sends `POST /login` with a username and password.
2. The server verifies them and responds `200 OK`.
3. The client then sends `GET /orders`.

By step 3, the server has **completely forgotten** step 1. So how does it know you're allowed to see orders? Something from step 2 must travel *with* the request in step 3. That "something" is the heart of web sessions, and there are two classic ways to provide it.

## Rebuilding Memory: Sessions vs Tokens

Both approaches solve the same problem, *carrying proof of identity on every request*, but they store the "memory" in opposite places. It's a genuine design fork, so it's worth seeing them side by side. (The security mechanics are covered in depth in [authentication vs authorization](authentication_vs_authorization.md); here we focus on *where the state lives*.)

=== ":material-cookie: Server-Side Sessions"

    The server *does* keep memory after all, but in a shared store (a database or cache), not in the server process. On login it creates a **session record** and hands the client a small opaque **session ID**, usually in a cookie set with three attributes that matter: `HttpOnly` (page scripts can't read it), `Secure` (sent only over HTTPS), and `SameSite=Lax` or `Strict` (not sent on most cross-site requests, which blunts cross-site request forgery).

    ![Sessions. 1, the client posts to /login on Server 1. 2, the server stores a session record in a shared session store, mapping 7f3a… to user 42. 3, the client receives a cookie with the session ID. 4, its next request, GET /orders with the cookie, lands on Server 2. 5, that server looks the session up in the shared store: a lookup on every request, at every server. Revoking access means deleting the record.](../../images/http_statelessness/sessions.svg){ width="900" }

    *The server remembers you, in a store every server can read.*

    - **The memory lives:** server-side, in a shared store.
    - **The client carries:** a meaningless ID, like a coat-check ticket.
    - **Trade-off:** easy to revoke (delete the record), but every request costs a lookup in the shared store.

=== ":material-key-chain: Self-Contained Tokens"

    The server keeps **no** per-user memory. On login it hands the client a **signed token** (often a JSON Web Token, JWT) that *contains* the user's identity and is cryptographically signed so it can't be forged. The signature is either a keyed hash with a shared secret (HMAC) or, as in the figure, a public-key signature that any server can check with the issuer's public key.

    ![Tokens. 1, the client posts to /login on Server 1. 2, the server signs a token containing the user's identity with its private key. 3, the client stores the token. 4, its next request, GET /orders with the token, lands on Server 2. 5, that server checks the signature with the issuer's public key, fetched once from a JWKS endpoint, with no store and no lookup. The catch: revoking a token before it expires needs a blocklist.](../../images/http_statelessness/tokens.svg){ width="900" }

    *The client carries proof of who it is, and any server can check it without asking anyone.*

    - **The memory lives:** in the token itself, held by the client.
    - **The client carries:** the actual proof, like a signed passport.
    - **Trade-off:** no lookup needed (fast, truly stateless), but hard to revoke before it expires.

    Where a browser keeps the token matters. `localStorage` is readable by every script on the page, so a single cross-site scripting (XSS) bug can steal it; the [OWASP HTML5 Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html) advises against storing session identifiers there. An `HttpOnly` cookie or the page's memory is safer. The usual answer to the revocation problem is to keep access tokens short-lived (minutes) and pair them with a longer-lived **refresh token**, which the client exchanges for a new access token and which the server *can* revoke centrally.

The deep symmetry: **sessions keep the state on the server and give the client a pointer; tokens keep the state in the request and give the server a way to verify it.** Statelessness is preserved either way, because the *server process* still starts each request from zero.

??? tip "The fine print on stateless tokens"

    Two practical caveats sit behind "no lookup." First, to verify a public-key signature a server needs the issuer's **public key**, which it fetches once and caches from a standard **JWKS** (JSON Web Key Set) endpoint. Second, "no lookup" only covers *verifying identity*; **revoking** a token before it expires (a logout, a compromised account) requires either a central blocklist check, usually in something fast like Redis, or waiting out a short expiry. Both quietly reintroduce a little of the state tokens were meant to avoid.

## A Note on "Stateless" vs "Stateful Data"

A frequent confusion: "If APIs are stateless, how does my bank remember my balance?" Statelessness is about the **protocol's memory of the conversation**, not about whether *data* persists. The balance lives in a database: durable application state, supposed to persist. What's stateless is the *request handling*: the server doesn't remember that the same user asked about the balance 10 seconds ago. Every request re-establishes who you are, then reads the durable data fresh.

| | Conversational state | Application data |
| :--- | :--- | :--- |
| **Example** | "This client is logged in as Alice" | Alice's account balance |
| **Where it lives** | In the request (token) or shared store (session) | In the database |
| **HTTP's stance** | Forgotten between requests (stateless) | Untouched by HTTP; persists normally |

## Why This Matters for Production Code

Statelessness decides three things in production:

- **It dictates the scaling story.** Stashing "logged-in user" in a single server's local memory breaks statelessness: that user is now stuck to that one server, and a restart logs them out. Keep session state in a shared store or in tokens, and any server can serve any request.
- **It explains "it works on one server but not behind the load balancer."** A classic bug: login works in development (one server) but randomly fails in production (many servers) because session state was kept in local memory and the load balancer routed the next request to a different machine. *Sticky sessions* (session affinity, where the load balancer pins each client to one server) hide the bug and are a stopgap: a restart or scale-down still logs those users out, and load spreads unevenly. The fix is shared or self-contained state.
- **It frames the revocation problem.** "How do I log someone out immediately?" is easy with sessions (delete the record) and genuinely hard with self-contained tokens (a signature can't be withdrawn before the token expires). Knowing this *before* choosing saves a painful retrofit.

!!! tip "Where this shows up: Kubernetes"

    Statelessness is the assumption [Kubernetes](https://k8s.bradpenney.io/day_one/what_is_kubernetes/) is built around for ordinary workloads. It treats app instances as [disposable Pods](https://k8s.bradpenney.io/essentials/pods/) it can kill and reschedule at will, with a [Service](https://k8s.bradpenney.io/essentials/services/) load-balancing requests across the interchangeable replicas. That works because no request "belongs" to a particular instance: if a Pod vanishes mid-traffic, the next request simply lands on another.

## Technical Interview Context

"Is HTTP stateless, and what does that imply?" is a staple. The complete answer has two moves. First, define it precisely: each request is independent and the server keeps no memory of prior requests. Second, and this is the part that signals depth, explain the *consequence*: statelessness is what enables horizontal scaling and resilience, but it pushes the burden of identity onto every request, which is why sessions or tokens exist. Bonus points for naming the revocation trade-off between server-side sessions (easy to revoke, needs a lookup) and signed tokens (no lookup, hard to revoke).

## Practice Problems

??? question "Practice Problem 1: The Disappearing Login"

    A developer stores the logged-in user in a Python dictionary in the web server's memory. It works perfectly in local testing. In production behind a load balancer with three servers, users get randomly logged out. Why?

    ??? tip "Solution"

        The dictionary lives in **one server's local memory**, which violates statelessness. The load balancer sends each request to whichever server is free. When a request lands on a server that didn't handle the login, that server has no record of the user, so it treats them as logged out. The fix is to keep session state in a **shared store** (so any server can find it) or use **self-contained tokens** (so no server needs to remember). Local memory is the trap.

??? question "Practice Problem 2: Where Did the State Go?"

    With self-contained signed tokens, where is the "this user is an admin" fact physically stored while the user is active, and who can read it?

    ??? tip "Solution"

        It's stored **inside the token, held by the client**. The server doesn't keep it. Anyone holding the token (including the user) can *read* its contents, because a JWT payload is Base64-encoded, not encrypted, but they **can't change it** without invalidating the signature. So the token is readable but tamper-evident: the client carries the claim, and the server trusts it only because the signature proves a trusted issuer created it. (That's also why secrets never belong in a JWT payload.)

??? question "Practice Problem 3: Logout Now"

    Security asks you to forcibly log out a compromised account *immediately*. Which is easier to satisfy: server-side sessions or self-contained tokens, and why?

    ??? tip "Solution"

        **Server-side sessions**, by far. You simply delete the session record from the shared store; the next request fails its lookup and the user is out. With **self-contained tokens**, the proof lives in the client's token and the server isn't consulting a store, so a valid token keeps working until it expires, unless extra machinery is added (short lifetimes plus refresh tokens, or a denylist), which partly reintroduces the state you were trying to avoid. This trade-off is the price of pure statelessness.

## Key Takeaways

| Concept | What It Means |
| :--- | :--- |
| **Stateless** | Each request is self-contained; the server keeps no memory of prior requests |
| **Why** | Any server can handle any request → horizontal scaling and restart resilience |
| **The cost** | Identity must be re-proven on every request (hence tokens/cookies everywhere) |
| **Sessions** | State on the server (shared store); client holds an opaque ID; easy to revoke |
| **Tokens** | State in the request (signed token); no server lookup; hard to revoke early |
| **State ≠ data** | Statelessness is about conversation memory, not durable database data |

Statelessness is the quiet decision that lets the web scale to billions of requests: forget everyone, and any server can serve anyone. The price is that *remembering* becomes the request's job, which is why every call carries its own proof of identity. Deciding early *where* that memory lives prevents a whole class of "works on one server" production mysteries.

## What's Next

- **[Anatomy of an HTTP Request and Response](anatomy_of_request_response.md)** — exactly what's inside each self-contained request and response: methods, status codes, headers, and body.

---

## Further Reading

### Related Reading

- **[What Is Kubernetes? (k8s.bradpenney.io)](https://k8s.bradpenney.io/day_one/what_is_kubernetes/)** — the platform that treats stateless app instances as disposable and self-healing.
- **[Pods Deep Dive (k8s.bradpenney.io)](https://k8s.bradpenney.io/essentials/pods/)** — why Kubernetes can delete and recreate your app's instances at will.
- **[Services: Stable Networking for Pods (k8s.bradpenney.io)](https://k8s.bradpenney.io/essentials/services/)** — one stable endpoint load-balancing across interchangeable replicas.

### External Resources

- [MDN: HTTP cookies](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Cookies) — the classic carrier for session IDs.
- [RFC 7519: JSON Web Tokens](https://datatracker.ietf.org/doc/html/rfc7519) — the specification behind self-contained tokens.