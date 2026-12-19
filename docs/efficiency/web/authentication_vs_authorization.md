---
date: "2026-06-21 12:00"
title: "Authentication vs Authorization: The Real Difference"
description: "Who the caller is versus what the caller may do, and where each check happens: the model behind API keys, sessions, tokens, 401, and 403."
---

# Authentication vs Authorization in APIs, Clearly

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [Web & APIs](client_server_request_response.md){: .pathway-pill } [How APIs Actually Work](https://bradpenney.io/pathways/how-apis-work){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-web: __Web & APIs__ — step 4 of 4

        ---

        ← [Anatomy of an HTTP Request and Response](anatomy_of_request_response.md) · **you are here** · *(last step)* →

        [Start the deep dive →](client_server_request_response.md)

    -   :material-web: __How APIs Actually Work__ — step 7 of 11

        ---

        ← [Seeing API Traffic: `curl -v` and the Network Tab](https://tools.bradpenney.io/essentials/web/inspecting_http_traffic/) · **you are here** · [HTTPS for APIs: Where the Connection Gets Secured](https://networking.bradpenney.io/essentials/tls/https_for_apis/) →

        [Start the pathway →](https://bradpenney.io/pathways/how-apis-work)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Configuring auth is routine work: pasting API keys, generating bearer tokens, wiring up OAuth in a client. What stays muddy is the layer underneath: *where* in the flow each check happens, why two different things both get called "auth," and what "secure an endpoint" is actually deciding.

It comes apart cleanly as **two distinct questions, asked in order, on every request**:

1. **Authentication:** *who is this?* (Can the caller prove an identity?)
2. **Authorization:** *what may they do?* (Given that identity, is this request allowed?)

They sound similar and get abbreviated to the same "auth," which is exactly why they blur. Kept separate, securing an API becomes a clear two-step decision. This page builds the distinction with an analogy, covers the credentials that answer the first question and the models that answer the second, shows where each check physically runs, and ends with the failure mode behind the most common API breach.

This rests on two earlier ideas: [statelessness](http_statelessness.md) (why identity must travel on every request) and [the request anatomy](anatomy_of_request_response.md) (the `Authorization` header it travels in).

## The Distinction in One Analogy

An office building makes the split concrete:

- **Authentication** is the **badge scan at the front door**. It proves the visitor is who they claim to be. Either the badge is valid or it isn't.
- **Authorization** is **which doors the badge opens** once inside. A verified employee still can't open the server room or the finance office.

Authentication happens **first** and is about **identity**. Authorization happens **second** and is about **permission**. A caller can pass one and fail the other: a valid badge (authenticated) that won't open the server room (not authorized).

These two outcomes map onto two status codes:

- `401 Unauthorized` → authentication failed: *the server doesn't know who this is.* (Misnamed; it really means "unauthenticated.")
- `403 Forbidden` → authentication succeeded, authorization failed: *the server knows exactly who this is, and the answer is no.*

## Where You Might Have Seen This

When an API returns `401`, a fresh token usually fixes it: that's an *authentication* problem. When it returns `403` however valid the token is, the caller lacks *permission*, a different problem entirely, and a new token won't help.

## Authentication: Three Ways to Prove Identity

Because HTTP is [stateless](http_statelessness.md), the proof of identity must ride on *every* request, usually in the `Authorization` header or a cookie. Three common credentials, from simplest to richest:

<div class="grid cards two-col" markdown>

-   :material-key: __API Keys__

    ---

    A single long secret string identifying the *caller* (usually an app or service, not a human).

    `Authorization: Bearer sk_live_a1b2c3...`

    Simple to issue and use. But it's a static password: if it leaks, it's fully usable until rotated, and by itself it carries no expiry or fine-grained identity. (Some APIs take keys in their own header, such as `X-API-Key`, instead of `Authorization`.)

-   :material-cookie: __Session IDs__

    ---

    An opaque ID in a cookie pointing to a session record the server stored at login.

    `Cookie: session=9f2b...`

    The server looks it up to learn who the caller is. Easy to revoke (delete the record); the classic choice for browser-based apps. Because browsers attach cookies automatically, cookie-based sessions need protection against **cross-site request forgery** (CSRF), where another site triggers a request that carries the user's cookie: `SameSite` cookies plus an anti-CSRF token, per the [OWASP CSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).

-   :material-passport: __Signed Tokens (JWT)__

    ---

    A self-contained, cryptographically signed JSON Web Token that *carries* the identity (and often permissions) inside it, plus an expiry time (`exp`).

    `Authorization: Bearer eyJhbGc...`

    No server lookup needed: the signature proves authenticity. Fast and scalable, but hard to revoke before expiry, which is why access tokens are kept short-lived (minutes to an hour) and renewed with a refresh token.

</div>

The session-versus-token trade-off (where the state lives, how revocation works) is the same one from [statelessness](http_statelessness.md); here the point is that each is, at its core, *a way to answer "who is this?"* on a stateless protocol.

All three are what the client presents *after* logging in. The login itself is where a human proves identity, and a password alone is the weakest form of that proof. **Multi-factor authentication** (MFA) adds a second factor, such as a one-time code or a hardware key, and **passkeys** replace the password with a public-key credential stored on the user's device: the server holds only the public key, and the private key never leaves the device, so there is nothing to phish or leak from a database. The [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html) covers the login side in depth.

??? tip "OAuth 2.0 and OpenID Connect sit on top of these"

    OAuth 2.0 and OpenID Connect are *orchestration* layers that decide how a client safely *obtains* one of these credentials (typically a signed token) from an identity provider. Worth keeping straight: **OAuth 2.0** is about *authorization*, obtaining an **access token** to call an API on a user's behalf, while **OpenID Connect (OIDC)** layers *authentication* on top, adding an **ID token** that proves *who the user is*. (They're constantly conflated; naming which is which is a reliable interview signal.) Either way, they're machinery for getting the credential, not a fourth kind of proof. However the token was obtained, the API receiving it still has to answer both questions: who is this, and may they do this?

## Authorization: The Check That Decides Yes or No

Once the server knows *who* is calling, authorization decides whether this specific request is allowed. This is almost always **the application's own logic**, because only the application knows its rules:

- *Does this user own order 88, or are they trying to read someone else's?*
- *Is this user an admin, so they may delete other users?*
- *Has this account's plan paid for the feature being requested?*

Two common models come up by name:

- **RBAC (Role-Based Access Control):** permissions attach to *roles* (`admin`, `editor`, `viewer`), and users get roles. "Admins may delete." Simple, and the default for most systems.
- **ABAC (Attribute-Based Access Control):** decisions use *attributes* of the user, resource, and context. "A user may edit a document *if they're in the same department* and *it's during business hours*." More flexible, more complex.

The detail that prevents real breaches: **authorization must check the relationship between *this* user and *this* resource**, not just a generic role. "Is the user logged in?" is not authorization. "Does *this* logged-in user own the order they're requesting?" is.

## The Two Checks in Sequence

Every protected request passes the two gates in order, and fails fast at whichever one stops it.

<figure markdown>
![A request with a credential passes two gates in order. Authentication asks who are you: with no or a bad credential it stops with 401 Unauthorized. Authorization asks may you do this: a known caller who is not allowed stops with 403 Forbidden. Past both gates, the server does the work and answers 200 or 201.](../../images/authentication_vs_authorization/two_gates.svg){ width="900" }
<figcaption>401 means the server does not know who you are; 403 means it knows, and the answer is no.</figcaption>
</figure>

## Where Each Check Physically Happens

This is the part that resolves the muddiness, and it's a real design decision:

- **Authentication is often *offloaded* to the edge.** A [reverse proxy or API gateway](https://networking.bradpenney.io/efficiency/api_gateways/reverse_proxies_and_gateways/) sitting in front of the app can verify a token's signature and reject bad credentials with `401` *before traffic ever reaches application code*. This centralizes credential checking and keeps invalid traffic out.
- **Authorization almost always stays in *the application*.** The gateway can confirm "this is a valid token for user 42," but only the application knows whether user 42 owns order 88. Business-rule permission checks live with the business logic.

So a typical request is authenticated at the gateway and authorized in the service. The split says *where to put which check*, and it prevents the worse mistake: assuming the gateway handled authorization when it only handled authentication.

A related form of offloading is a **sidecar auth proxy**, a small proxy deployed alongside a service that runs the credential checks (and sometimes coarse checks such as group membership) before requests reach the code; [forevd](https://github.com/firestoned/forevd) is one example (the author contributes to it). Gateways, service meshes, and sidecars all overlap here, and in every variant the per-object, business-rule authorization still lives in the service.

## Sending and Checking a Credential

The client side is uniform across languages: attach the credential to every request, and treat `401` and `403` differently.

=== ":material-language-python: Python"

    ```python title="Authenticated request" linenums="1"
    import requests
    resp = requests.get(
        "https://api.example.com/orders/88",
        headers={"Authorization": f"Bearer {token}"},  # (1)!
    )
    if resp.status_code == 401:   # (2)!
        print("Not authenticated: refresh the token")
    elif resp.status_code == 403: # (3)!
        print("Authenticated, but not allowed")
    ```

    1. The proof of identity rides on every call (statelessness demands it).
    2. `401` → the *who are you* check failed.
    3. `403` → identity was fine; the *may you* check failed.

=== ":material-language-javascript: JavaScript"

    ```javascript title="Authenticated request" linenums="1"
    const resp = await fetch("https://api.example.com/orders/88", {
      headers: { Authorization: `Bearer ${token}` },  // (1)!
    });
    if (resp.status === 401) console.log("Not authenticated");  // (2)!
    else if (resp.status === 403) console.log("Forbidden");     // (3)!
    ```

    1. Credential on every request.
    2. Authentication failure.
    3. Authorization failure.

=== ":material-language-go: Go"

    ```go title="Authenticated request" linenums="1"
    req, err := http.NewRequest("GET", "https://api.example.com/orders/88", nil)
    if err != nil {
        return err
    }
    req.Header.Set("Authorization", "Bearer "+token)  // (1)!
    resp, err := client.Do(req) // an *http.Client with a Timeout set
    if err != nil {
        return err
    }
    defer resp.Body.Close()
    switch resp.StatusCode {
    case 401: // (2)!
        fmt.Println("Not authenticated")
    case 403: // (3)!
        fmt.Println("Forbidden")
    }
    ```

    1. Attach the credential.
    2. Authentication failed.
    3. Authorization failed.

=== ":material-language-rust: Rust"

    ```rust title="Authenticated request" linenums="1"
    let client = reqwest::blocking::Client::new();
    let resp = client
        .get("https://api.example.com/orders/88")
        .header("Authorization", format!("Bearer {token}"))  // (1)!
        .send()?;
    match resp.status().as_u16() {
        401 => println!("Not authenticated"),  // (2)!
        403 => println!("Forbidden"),          // (3)!
        _ => {}
    }
    ```

    1. Attach the credential.
    2. `401` → authentication failed.
    3. `403` → authorization failed.

=== ":material-language-java: Java"

    ```java title="Authenticated request" linenums="1"
    HttpRequest req = HttpRequest.newBuilder()
        .uri(URI.create("https://api.example.com/orders/88"))
        .header("Authorization", "Bearer " + token)   // (1)!
        .build();
    HttpResponse<String> resp =
        client.send(req, HttpResponse.BodyHandlers.ofString());
    switch (resp.statusCode()) {
        case 401 -> System.out.println("Not authenticated");  // (2)!
        case 403 -> System.out.println("Forbidden");          // (3)!
    }
    ```

    1. Attach the credential.
    2. `401` → authentication failed.
    3. `403` → authorization failed.

=== ":material-language-cpp: C++"

    ```cpp title="Authenticated request (libcurl)" linenums="1"
    CURL* curl = curl_easy_init();
    struct curl_slist* headers = nullptr;
    headers = curl_slist_append(headers,
        ("Authorization: Bearer " + token).c_str());   // (1)!
    curl_easy_setopt(curl, CURLOPT_URL, "https://api.example.com/orders/88");
    curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
    curl_easy_perform(curl);
    long status = 0;
    curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &status);
    curl_slist_free_all(headers);                  // (4)!
    curl_easy_cleanup(curl);
    if (status == 401) std::cout << "Not authenticated\n";  // (2)!
    else if (status == 403) std::cout << "Forbidden\n";     // (3)!
    ```

    1. Attach the credential.
    2. `401` → authentication failed.
    3. `403` → authorization failed.
    4. Free the header list and the handle; libcurl doesn't do it for you.

## Why This Matters for Production Code

The two-question model prevents three common production mistakes:

- **The top API risk is broken authorization, not authentication.** The [OWASP API Security Top 10](https://owasp.org/API-Security/editions/2023/en/0x11-t10/) ranks *Broken Object Level Authorization* first: an authenticated user requests *someone else's* resource (`GET /orders/89` when they own `88`), and the server returns it because it only checked "logged in," not "owns this." Authentication without per-object authorization is a wide-open door.
- **Never authorize on the client.** A front end that hides admin buttons is UX, not security; the user controls the client and can forge the request. Authorization is a *server* decision, every time. (This is the untrusted-client principle from [the lifecycle](client_server_request_response.md).)
- **Right status code, right diagnosis.** Returning `403` for a missing or expired token (it should be `401`) sends clients to fix permissions when they need a new credential. The one deliberate exception: returning `404` instead of `403` for a resource the caller may not see is legitimate when even confirming that the resource *exists* would leak information (HTTP's own specification allows it, and code hosts do it for private repositories).

## Technical Interview Context

"What's the difference between authentication and authorization?" is nearly guaranteed. The crisp answer: authentication establishes *identity* (who the caller is), authorization establishes *permission* (what they may do), and authentication comes first. The stronger follow-through names *where* each lives (authentication can be centralized at a gateway; authorization belongs with the application that owns the business rules) and cites the classic failure mode: checking that a user is authenticated but not that they're authorized *for the specific resource*, which is the most common API breach in the wild.

## Practice Problems

??? question "Practice Problem 1: Read the Status Code"

    A user reports that one specific endpoint returns `403` for them, but every other endpoint works fine with the same token. Is this an authentication or an authorization problem?

    ??? tip "Solution"

        **Authorization.** The token clearly authenticates them: other endpoints accept it, and a *bad* credential would yield `401` everywhere. A `403` on one endpoint means the server knows who they are and has decided they lack permission *for that specific action*. Issuing a new token won't help; their account needs the right role or ownership of the resource.

??? question "Practice Problem 2: The Dangerous Endpoint"

    An endpoint checks that the request has a valid token, then runs `SELECT * FROM orders WHERE id = :id` using the `id` from the URL and returns it. What's the vulnerability?

    ??? tip "Solution"

        It authenticates but never **authorizes per object**. Any logged-in user can request `GET /orders/<any id>` and receive orders that belong to other people, because the query never checks ownership. This is Broken Object Level Authorization, first on the OWASP API Security Top 10. The fix is to scope the check to the user, `WHERE id = :id AND owner_id = :current_user` (or an equivalent permission check), so identity alone isn't enough: the user must be allowed *this* resource.

??? question "Practice Problem 3: Where Does It Belong?"

    Your platform team offers an API gateway that validates JWT signatures and rejects invalid tokens. A colleague says, "Great, the gateway handles all our auth — we don't need any checks in the service." Are they right?

    ??? tip "Solution"

        Only half right. The gateway handles **authentication**: it confirms the token is valid and tells the service *who* the caller is. It does **not** handle **authorization**, because it doesn't know your business rules (who owns what, which roles may do what). Those permission checks must still live in your service. Assuming the gateway did authorization is exactly how over-permissive APIs ship.

## Key Takeaways

| Concept | What It Means |
| :--- | :--- |
| **Authentication** | *Who is this?* Proving identity; fails with `401` |
| **Authorization** | *What may they do?* Checking permission; fails with `403` |
| **Order** | Authenticate first, then authorize |
| **Credentials** | API keys, session IDs, signed tokens: all answer "who is this?" |
| **Stronger login** | MFA and passkeys protect the moment a credential is issued |
| **Where checks live** | AuthN can be offloaded to a gateway; authZ belongs in your app |
| **Top breach** | Authenticated user accessing another user's object (missing per-object authZ) |

Securing an endpoint is two questions, never one: *who is this* and *what may they do*. Authentication scans the badge; authorization decides which doors it opens, and the doors are checked by the service that owns them, on the server, on every request. Kept distinct and in order, the two questions turn "how do I secure this?" into a checklist.

## What's Next

- **[HTTPS for APIs](https://networking.bradpenney.io/essentials/tls/https_for_apis/)** — identity and permission checks assume the connection carrying the credential is trustworthy; this covers where that trust is established, and where encryption stops in production.
- **[Public-Key Cryptography](../security/public_key_cryptography.md)** — the math behind signed tokens, passkeys, and TLS certificates.

---

## Further Reading

### External Resources

- [OWASP API Security Top 10](https://owasp.org/API-Security/editions/2023/en/0x11-t10/) — broken authorization tops the list for a reason.
- [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) — deny by default, check on every request, and enforce per object.
- [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html) — passwords, MFA, and the login side of identity.
- [FIDO Alliance: Passkeys](https://fidoalliance.org/passkeys/) — how passkeys replace passwords with device-held key pairs.