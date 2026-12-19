---
date: "2026-06-21 12:00"
title: "HTTP Request and Response Anatomy: Methods to Body"
description: "Methods, paths, headers, bodies, and status codes: the parts of every HTTP exchange, and how they spell out the contract an API promises."
---

# Anatomy of an HTTP Request and Response

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [Web & APIs](client_server_request_response.md){: .pathway-pill } [How APIs Actually Work](https://bradpenney.io/pathways/how-apis-work){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-web: __Web & APIs__ — step 3 of 4

        ---

        ← [Why HTTP APIs Forget You: Statelessness](http_statelessness.md) · **you are here** · [Authentication vs Authorization in APIs](authentication_vs_authorization.md) →

        [Start the deep dive →](client_server_request_response.md)

    -   :material-web: __How APIs Actually Work__ — step 5 of 11

        ---

        ← [Why HTTP APIs Forget You: Statelessness](https://cs.bradpenney.io/efficiency/web/http_statelessness/) · **you are here** · [Seeing API Traffic: `curl -v` and the Network Tab](https://tools.bradpenney.io/essentials/web/inspecting_http_traffic/) →

        [Start the pathway →](https://bradpenney.io/pathways/how-apis-work)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Strip away the libraries and an HTTP request is a few lines of text in a rigid shape: a method, a path, some headers, maybe a body, answered by a status code and the same shape in reverse. Everyday API work touches every part (reading a `404`, setting `Content-Type`, putting JSON in the body), but what each part is *for* usually goes unexamined, and that gap opens the moment someone defines endpoints for others to build against.

There are only a handful of parts, each with a fixed job, and together they spell out [the API contract](../../essentials/what_is_an_api.md): the contract is written, quite literally, in these slots. This page takes the request apart piece by piece, then the response and its status codes, and maps the whole thing back onto the contract.

This is the detailed view of each arrow in [the request/response lifecycle](client_server_request_response.md).

<figure markdown>
![A raw HTTP request and response, side by side with a server. The request: POST /orders HTTP/1.1 is the method and path; Host: api.example.com, Authorization: Bearer abc123 and Content-Type: application/json are headers; a blank line ends the headers; the body is {"product_id": 7, "quantity": 2}. The response has the same shape: HTTP/1.1 201 Created is the status; Content-Type: application/json and Location: /orders/88 are headers; then a blank line and the body {"id": 88, "product_id": 7, "quantity": 2, "status": "pending"}.](../../images/anatomy_of_request_response/messages.svg){ width="900" }
<figcaption>Both directions use the same four parts. The blank line is how a parser knows the headers are over.</figcaption>
</figure>

## A Request Has Four Parts

In HTTP/1.1, a request is text with a rigid structure. Here's a real one:

```http title="A raw HTTP request" linenums="1"
POST /orders HTTP/1.1
Host: api.example.com
Authorization: Bearer abc123
Content-Type: application/json
Content-Length: 32

{"product_id": 7, "quantity": 2}
```

Four parts:

- **The method** (`POST`): *what kind of action* is wanted.
- **The path** (`/orders`): *which resource* the action targets.
- **The headers** (`Host`, `Authorization`, `Content-Type`, `Content-Length`): *metadata about the request*. `Content-Length` gives the body's size in bytes (32 here), so the server knows where the message ends; HTTP clients compute it automatically.
- **The body** (`{"product_id": 7, ...}`): *the data being sent* (not every request has one).

The empty line matters: it's how the parser knows the headers are over. On the wire, every line ends with a carriage return and line feed (`\r\n`). That's the HTTP/1.1 form; HTTP/2 and HTTP/3 carry the same parts as binary frames, with the method and path sent as pseudo-headers (`:method`, `:path`), so the anatomy below holds for every version even though the bytes differ.

## Where You Might Have Seen This

Every request built in Postman is these four parts in a graphical interface: the method dropdown, the URL bar, the Headers tab, and the Body tab. `curl -v` shows the same parts as text.

## The Method: What Action

The method (or "verb") tells the server what *kind* of operation the client intends. Methods map cleanly onto the things any API does to a resource:

| Method | Intent | Example |
| :--- | :--- | :--- |
| `GET` | Read; must not change server state | `GET /orders/88` |
| `POST` | Create something new | `POST /orders` |
| `PUT` | Replace a resource wholesale | `PUT /orders/88` |
| `PATCH` | Modify part of a resource | `PATCH /orders/88` |
| `DELETE` | Remove a resource | `DELETE /orders/88` |

Two properties matter enough to design around:

- **Safe:** `GET` must not change server state. A `GET` that deletes something is a contract violation that eventually causes damage, because web crawlers and link prefetchers issue `GET`s freely.
- **Idempotent:** calling it repeatedly has the same effect as calling it once. `GET`, `PUT`, and `DELETE` are idempotent; `POST` generally isn't (two `POST /orders` calls make two orders). This decides whether a client can safely *retry* after a timeout. The production fix for non-idempotent `POST`s is an **idempotency key**: the client sends a unique key with the request (often in an `Idempotency-Key` header), and the server recognizes a retry by it and returns the original result instead of acting twice.

!!! tip "Idempotent ≠ identical response"

    Idempotent means the *server state* ends up the same, not that every call gets the same response. `DELETE /orders/88` typically returns `204` the first time and `404` the second (it's already gone): the resulting state is identical, the status code isn't.

## The Path: Which Resource

The path names the *thing* being acted on. Good APIs treat paths as **nouns** (resources), with the method supplying the verb:

- `GET /users/42/orders`: "read the orders belonging to user 42"
- `POST /users/42/orders`: "create a new order for user 42"

`POST /createOrder` works mechanically but fights the design: the verb belongs in the method, not the path. Combine method and path and the result reads as a sentence: `DELETE /orders/88` is "delete order 88."

## Headers: Metadata About the Message

Headers are key-value pairs that describe the message without being the message. They're how the request and response negotiate *how to talk*. The ones that come up constantly:

| Header | Direction | What it does |
| :--- | :--- | :--- |
| `Content-Type` | both | Declares the body's format (`application/json`) so the other side parses it correctly |
| `Authorization` | request | Carries the credential proving who's asking |
| `Accept` | request | "Send me back *this* format" |
| `Cache-Control` | response | How long this response may be reused |
| `Set-Cookie` | response | Hands the client a cookie (e.g., a session ID) |

A request that sends JSON but omits `Content-Type: application/json` is a common cause of "the server rejected my perfectly good body": it sent the data without telling the server how to read it.

## The Body: The Payload

The body is the actual data. Requests that *send* data (`POST`, `PUT`, `PATCH`) carry a body; `GET` and `DELETE` usually don't. Responses carry a body too: the requested resource, or an error explaining what went wrong. The body's format is whatever `Content-Type` promised, which for most APIs is JSON.

## A Response Has the Same Shape — Plus a Status Code

The server answers with a mirror structure, led by the part you read first:

```http title="A raw HTTP response" linenums="1"
HTTP/1.1 201 Created
Content-Type: application/json
Content-Length: 63
Location: /orders/88

{"id": 88, "product_id": 7, "quantity": 2, "status": "pending"}
```

- **Status code** (`201 Created`): the headline, what happened.
- **Headers** (`Content-Type`, `Content-Length`, `Location`): metadata about the answer; `Location` points at the newly created resource.
- **Body:** the resulting resource, or an error.

### Status Codes Come in Families

There's no need to memorize dozens of codes: learn the five *families* by their first digit, then a handful of specifics.

| Family | Meaning | Common codes |
| :--- | :--- | :--- |
| `1xx` | Informational | (rare) |
| `2xx` | Success | `200 OK`, `201 Created`, `204 No Content` |
| `3xx` | Redirection | `301 Moved Permanently`, `304 Not Modified` |
| `4xx` | **Client** error: the request was wrong | `400`, `401`, `403`, `404`, `429` |
| `5xx` | **Server** error: the server failed | `500`, `502`, `503`, `504` |

The single most useful distinction is **`4xx` vs `5xx`**: a `4xx` says "fix the request" (bad input, missing auth, wrong URL), while a `5xx` says "the server failed; a retry might succeed" (safe for idempotent requests). Confusing the two, such as returning `500` when the user simply sent bad input, sends everyone debugging in the wrong direction.

A few worth knowing well:

- `400 Bad Request`: malformed input.
- `401 Unauthorized`: not authenticated (the server doesn't know who's asking), and the response should say how to authenticate in a `WWW-Authenticate` header. *Misnamed; it really means "unauthenticated."*
- `403 Forbidden`: authenticated but not allowed. (The `401`/`403` split is exactly [authentication vs authorization](authentication_vs_authorization.md).)
- `404 Not Found`: no such resource.
- `429 Too Many Requests`: rate-limited, often with a `Retry-After` header saying when to try again.
- `500 Internal Server Error`: unhandled server-side failure.
- `502 Bad Gateway`, `503 Service Unavailable`, `504 Gateway Timeout`: common when something *in front of* the app (a proxy or gateway) got a bad answer from it, has no healthy backend, or gave up waiting; see [reverse proxies and API gateways](https://networking.bradpenney.io/efficiency/api_gateways/reverse_proxies_and_gateways/).

## This Is the Contract, Made Concrete

Recall the three parts of [the contract](../../essentials/what_is_an_api.md): address, request shape, response shape. The anatomy *is* those parts:

- **Address** = method + path.
- **Request shape** = headers + body.
- **Response shape** = status code + headers + body.

Designing an endpoint comes down to deciding, for each operation: which method and path, which headers and body the client must send, and which status codes and body come back. Written down, those decisions are the contract (and an OpenAPI document is exactly that, in a machine-readable format).

## Why This Matters for Production Code

Each part of the anatomy carries production weight:

- **Right method, right semantics.** Using `GET` for reads (safe, cacheable) and `POST` for creates matters in practice: caches, proxies, and browsers make real decisions based on the method.
- **Honest status codes are an API's error language.** Returning `200 OK` with `{"error": "..."}` in the body forces every client to parse the body to learn it failed, defeating every tool that keys off status. Return `4xx`/`5xx` so failures are visible to monitoring, retries, and humans.
- **Headers are where security and content negotiation live.** Many "why won't this request work?" mysteries turn out to be a missing or wrong header (`Content-Type`, `Authorization`, `Accept`) rather than a broken body.

## Technical Interview Context

Expect "what's the difference between `PUT` and `PATCH`?" or "when would you return `401` vs `403`?" The reliable approach is to anchor answers in *properties*: `PUT` replaces and is idempotent, `PATCH` partially updates and may not be; `401` means unauthenticated (the server doesn't know who's asking), `403` means authenticated but forbidden (it knows, and the answer is no). If asked about retries, connect them to idempotency: a client can safely retry an idempotent request after a timeout, but retrying a `POST` risks creating duplicates.

## Practice Problems

??? question "Practice Problem 1: Pick the Method"

    You're designing an endpoint to mark a single order as cancelled, changing only its `status` field. Which method fits best, and why not `GET`?

    ??? tip "Solution"

        `PATCH /orders/88` is the best fit: it modifies *part* of an existing resource. `PUT` would imply replacing the entire order. `GET` is wrong because it's **safe** (it must not change state), and tools like crawlers and prefetchers fire `GET`s freely, so a state-changing `GET` can be triggered accidentally.

??? question "Practice Problem 2: 4xx or 5xx?"

    A client sends a request with an expired token. A teammate returns `500`. Why is that wrong, and what should it be?

    ??? tip "Solution"

        An expired token is a **client problem** (the request's credential is no longer valid), so it belongs in the `4xx` family, specifically `401 Unauthorized` (unauthenticated). Returning `500` falsely signals a *server* failure, which will trigger the wrong alerts, encourage pointless retries, and send on-call engineers hunting for a bug that doesn't exist. The status code family is a promise about *whose fault it is*.

??? question "Practice Problem 3: The Silent Failure"

    An API returns `200 OK` with body `{"success": false, "error": "not found"}` whenever a resource is missing. What problems does this create?

    ??? tip "Solution"

        It lies to every consumer that reads the status code. Monitoring sees only `200`s and reports the API as 100% healthy while users hit failures. Caches may store the "success" response. Generic HTTP clients and retry logic can't tell it failed without parsing the body. The correct design returns `404 Not Found` so the failure is visible at the protocol level: the status code is the API's primary error signal, and overriding it with `200` blinds the whole ecosystem.

## Key Takeaways

| Concept | What It Means |
| :--- | :--- |
| **Four request parts** | Method, path, headers, body |
| **Method = verb** | `GET`/`POST`/`PUT`/`PATCH`/`DELETE`; mind *safe* and *idempotent* |
| **Path = noun** | Name resources; let the method supply the action |
| **Headers = metadata** | `Content-Type`, `Authorization`, `Accept` carry the "how" |
| **Status families** | `2xx` ok, `3xx` redirect, `4xx` your fault, `5xx` server's fault |
| **Anatomy = contract** | Address + request shape + response shape, made concrete |

An HTTP message is four parts with fixed jobs (an action, a target, some metadata, and a payload), answered by a status code, more metadata, and a payload. That structure is the vocabulary an API contract is written in, and with the anatomy in hand, "designing an endpoint" becomes "deciding what goes in each slot."

## What's Next

- **[Authentication vs Authorization in APIs](authentication_vs_authorization.md)** — what goes in the `Authorization` header, and how servers decide between `401` and `403`.
- **[Seeing API Traffic: `curl -v` and the Network Tab](https://tools.bradpenney.io/essentials/web/inspecting_http_traffic/)** — every part on this page, on real, live traffic.

---

## Further Reading

### Related Reading

- [What an API Actually Is](../../essentials/what_is_an_api.md) — the contract these four parts spell out.
- [Client and Server: The Request/Response Lifecycle](client_server_request_response.md) — the round trip each message belongs to.
- [Authentication vs Authorization in APIs](authentication_vs_authorization.md) — the `401` vs `403` distinction, in depth.

### External Resources

- [MDN: HTTP request methods](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods) — the authoritative list with semantics.
- [MDN: HTTP response status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status) — every code, grouped by family.
- [MDN: HTTP headers](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers) — the full header reference.