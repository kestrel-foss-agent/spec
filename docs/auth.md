# Overnet Authentication Specification

## Status of This Document

This document defines shared service authentication and session delegation,
together with the local Overnet Authentication Agent, as a companion
specification to the Overnet core and the existing program specifications.

It is a working draft.

Unless stated otherwise, the main body of this document is normative.

## 1. Purpose

This specification defines a shared authentication exchange for Overnet services
and a standard local authentication agent for programs and bridges. Application
companions define how their protocols carry the exchange and what an
authenticated identity is allowed to do.

Its purpose is to make user-scoped authentication, session establishment, delegation, renewal, and approval policy:

- consistent across Overnet programs
- safe for local key custody
- usable from both native Overnet programs and legacy-protocol bridges
- understandable to users
- strict about trust boundaries

This document exists because raw challenge handling, raw signed-event construction, and ad hoc program-local key access are not an acceptable long-term user experience or security model.

## 2. Relationship to Other Specifications

This specification is a companion specification to:

- the Overnet core
- the Overnet Program Runtime specification
- the Overnet Program Protocol specification
- the Overnet Program Services specification
- any companion specification that defines one authenticated program or adapter surface

The Overnet core remains authoritative for:

- identity semantics
- native Nostr verification rules
- event validity
- delegation semantics defined by the core
- replay and authorization safety rules

The Overnet Program Runtime, Program Protocol, and Program Services specifications remain authoritative for:

- the runtime/program boundary
- runtime framing and service methods
- runtime-managed permissions and service behavior

This document is authoritative for:

- the shared challenge/response and session-delegation exchange in [Shared Service Challenge and Response](#spec-shared-service-challenge-and-response) through [Combined Exchange Payload](#spec-combined-exchange-payload)
- the local authentication-agent boundary
- the local authentication-agent trust model
- local authentication approval and policy semantics
- the baseline local authentication-agent protocol
- short-lived authenticated session semantics shared across Overnet programs
- bridge requirements for legacy protocols using the local authentication agent

Application companions remain authoritative for transport bindings, scope values,
and application authorization. The session grants here do not extend the core's
object-scoped removal delegation to other core operations.

Nothing in this specification allows a program, bridge, relay, or remote service to bypass core validation, redefine core identity semantics, or obtain the user's raw private key.

## 3. Design Goals

The Overnet Authentication Agent MUST:

- keep raw private keys local
- isolate keys from ordinary programs and bridges
- support multiple local identities for one user
- support per-user deployment
- support reusable approval policy without becoming a blind signing oracle
- work for both native Overnet programs and legacy-protocol bridge components
- support short-lived remote sessions and renewals
- make first-contact trust and service-identity changes explicit

This specification is designed so that:

- a user may use one local identity across multiple Overnet programs
- different Overnet programs may reuse one consistent local auth story
- bridge components may automate legacy-protocol auth flows without receiving raw key material
- approval prompts are meaningful and reviewable rather than opaque

## 4. Terms

### 4.1 Authentication Agent

An authentication agent is one local component, isolated to a user account or
browser profile, that:

- accesses one or more local identities through configured secret backends
- evaluates approval policy
- signs recognized authentication or delegation artifacts
- returns structured signed results or session artifacts to local clients
- tracks non-secret session state where needed for renewal or revocation

This document also uses the shorter term "auth agent".

### 4.2 Auth-Agent Client

An auth-agent client is one program component that talks to the auth agent
through the local protocol in [Auth-Agent Protocol](#spec-auth-agent-protocol) or a binding that preserves this
document's authentication and approval semantics.

An auth-agent client MAY be:

- a native Overnet program
- a local UI
- a CLI tool
- a bridge component for one legacy protocol
- a web application through the [browser binding](user-agent.md)

### 4.3 Bridge

A bridge is one local component that translates between:

- one external or legacy client/protocol surface
- and the local auth-agent protocol

Examples include:

- an IRC helper
- an IRC client plugin
- a ZNC module
- a mail client helper

### 4.4 Local Identity

A local identity is one named user-controlled signing identity known to the auth agent.

A local identity includes:

- one stable local identity identifier
- one signing backend reference
- one presented public identity
- optional user-facing display metadata

This document does not require one local identity to be the user's only Overnet identity.

### 4.5 Remote Service Identity

A remote service identity is one stable cryptographic identity representing the remote Overnet-capable service being trusted.

A remote service identity is distinct from:

- a hostname
- a transport URL
- a presentational server name
- a user nickname

Locators such as hostnames and URLs are still important, but they are not the primary trust anchor.

When represented as structured data in this document, a remote service identity object SHOULD include:

| Field | Type | Required | Description |
|---|---|---|---|
| `scheme` | string | yes | Service-identity scheme identifier |
| `value` | string | yes | Stable service-identity value |
| `display` | string | no | User-facing service label |

### 4.6 Locator

A locator is one transport or routing reference for a remote service, such as:

- a hostname
- a URL
- a presented network endpoint
- another companion-spec-defined connection reference

### 4.7 Scope

A scope is one structured or string-identified remote auth context to which the request applies.

Examples include:

- `irc://<server_name>/<network>`
- a program-specific namespace
- a companion-spec-defined resource or workspace scope

<a name="spec-action-type"></a>
<a name="48-action-type"></a>

### 4.8 Action Type

An action type identifies what kind of auth-agent approval is being requested.

This document defines the following baseline action types:

- `session.authenticate`
- `session.delegate`
- `session.renew`

Companion specifications MAY define narrower action types so long as they preserve the shared approval and session semantics defined here.

### 4.9 Session

A session is a short-lived authorization context with the identity, caller,
service, scope, approved action or compatible action family, and expiry
bindings defined in [Session Binding](#spec-session-binding).

### 4.10 Session Artifact

A session artifact is one typed output returned by the auth agent for use by a program or bridge.

Examples include:

- one signed Nostr event
- one remote-service session token
- one shared session-delegation grant or companion-spec-defined session artifact

## 5. Architectural Model

### 5.1 Per-User Local Service

An auth agent MAY run as a separate local process or inside a trusted host such
as a browser extension. The separate-process model isolates the agent to a local
user account; the browser model isolates it to a browser profile. Separate
profiles MUST NOT implicitly share identities, approvals, pins, or sessions.

An implementation MUST NOT require one system-wide auth agent shared across all local users.

The host MUST preserve the same key isolation, approval, service-trust, and
session rules in either model. An embedded agent MUST be isolated from ordinary
application content; loading signing code and an identity key into a requesting
website does not satisfy this boundary.

[Auth-Agent Protocol](#spec-auth-agent-protocol) defines the native IPC binding. The [User Agent specification](user-agent.md)
defines the browser binding. An agent hosted entirely inside an extension need
not expose a native socket or require a helper process. Neither binding requires
a particular implementation language, cryptographic library, or repository
layout.

### 5.2 Programs and Bridges Use the Agent

A local program or bridge that needs user-scoped authentication SHOULD use the auth agent rather than reading raw key material directly.

A companion specification MAY require use of the auth agent for specific authenticated surfaces.

### 5.3 The Agent Is Not a Generic Signing Oracle

An auth agent MUST reject unrecognized or semantically opaque requests. It
MUST only approve request types it can structurally validate, explain
meaningfully to the user, and bind to explicit trust and approval policy.
A client's request alone does not authorize signing arbitrary opaque material.

## 6. Local Identity and Secret Backend Model

### 6.1 Multiple Local Identities

An auth agent MUST support more than one named local identity for the same user.

The auth agent MAY automatically choose one local identity only when:

- approval policy already fixes the identity safely
- or exactly one permitted identity is available in the current context

Otherwise the auth agent MUST require explicit identity selection.

### 6.2 Pluggable Secret Backends

The auth agent MUST support a pluggable secret-backend model.

Supported backend types MAY include:

- an internal agent-managed key store
- file-backed secret material
- `pass` or equivalent password-store integrations
- operating-system keychain integrations
- hardware-backed or remote-signing integrations defined later

This document does not require one specific backend.

### 6.3 Key Isolation

The auth agent MUST NOT expose raw private key material to an auth-agent client as part of the baseline protocol.

Programs and bridges MUST receive only:

- structured signed outputs
- opaque local session handles
- non-secret identity metadata

### 6.4 Identity Metadata

An auth agent MAY expose non-secret metadata for each local identity, including:

- local identity identifier
- public key or equivalent public identity
- display label
- default-identity hint
- backend type

The auth agent MUST treat backend-specific secrets, unlock material, and raw private key material as agent-private.

<a name="spec-identity-creation-and-import"></a>
<a name="65-identity-creation-and-import"></a>

### 6.5 Identity Creation and Import

Identity creation and import MUST take place through trusted agent controls or
the configured secret backend's trusted tools. A requesting application MUST NOT
choose new key material for the user or perform identity import through an
authentication request.

For Nostr identities, creation MUST use cryptographically secure randomness.
Import MUST validate the private key and derive its public identity before
accepting it. Malformed imports and mismatched supplied public identities MUST
be rejected without replacing existing identities. Importing an existing key
MUST preserve its public identity; a local label is only display metadata.

Creating another identity or replacing an identity's key MUST NOT inherit the
old identity's approval policies or sessions merely because its label or local
identifier is reused.

<a name="spec-storage-and-unlocking"></a>
<a name="66-storage-and-unlocking"></a>

### 6.6 Storage and Unlocking

Agent-managed persistent private keys MUST use authenticated encryption at rest.
The key needed to decrypt them MUST be protected by a local unlock secret or a
platform secret store, rather than stored unprotected beside the encrypted keys.
External backends remain responsible for protecting their own secret material.

Unlocking belongs to trusted agent or backend interaction. A website request or
remembered application approval MUST NOT itself unlock an identity. A local
unlock secret is not a remote-service password and MUST NOT be sent to an
application or service.

An agent-managed key store MUST start locked after a browser or standalone agent
restart unless an explicitly configured platform backend supplies authorized
access. A transient background reload MAY retain an existing unlock only through
host-protected memory confined to the same user/profile session; that material
MUST be cleared on lock or session exit. It MUST NOT be persisted unencrypted to
resume background execution.

The agent MUST provide a trusted way to lock it. Locking MUST stop new signing,
discard cached unlocked key material, and prevent unfinished requests from
returning signing results. Locking does not revoke artifacts already delivered
to a service.

### 6.7 Backup and Restore

An implementation managing exportable identity keys MUST provide trusted backup
and restore controls. A backup MUST use authenticated encryption and be sufficient
to restore the same public identity in a compatible fresh installation. It MUST
NOT depend only on a wrapping key in the installation being backed up. The implementation MUST
document its backup format and recovery steps. This version does not prescribe
one backup format or recovery service.

Export requires explicit authorization through trusted controls. Backups,
private keys, and unlock material MUST NOT be returned through application APIs,
logged, or automatically uploaded by the agent or binding. Backends that do not
allow key export MUST explain their supported recovery path, if any.

Restoring a key MUST validate it as an import under [Identity Creation and Import](#spec-identity-creation-and-import). Identity restore
MUST NOT restore pending requests, sessions, or remembered application approvals.
A user MUST explicitly choose any replacement of an existing identity. An
identity backup does not promise to back up application data or remotely held
membership and nickname records.

<a name="spec-persistence-and-restart"></a>
<a name="68-persistence-and-restart"></a>

### 6.8 Persistence and Restart

Identity creation and import, and changes to remembered approvals and service
pins, MUST be saved durably before reporting success. On restart the agent MUST
retain those saved identities and trust decisions, subject to [Storage and Unlocking](#spec-storage-and-unlocking)'s
unlock rules. Missing or unreadable state MUST NOT silently cause identity
replacement, discarded pins, or broader approval.

An interrupted approval is not a remembered approval. If the agent cannot
preserve the requesting caller and unfinished operation safely across a restart,
it MUST cancel that operation. Retained session state MUST be checked for expiry
and current policy before reuse; stored artifacts do not authorize new signing.
Browser document lifetime and reconnection are defined by the browser binding.

<a id="6a-reference-implementation-config-example"></a>

For the Perl daemon's implementation-specific configuration, see the
[informative configuration guide](operations/perl-auth-agent.md).

<a name="spec-remote-service-identity-and-trust"></a>
<a name="7-remote-service-identity-and-trust"></a>

## 7. Remote Service Identity and Trust

### 7.1 Primary Trust Anchor

Approval policy SHOULD bind primarily to one remote service identity rather than only to locators such as hostnames or URLs.

A companion specification that uses this auth model SHOULD define:

- how the remote service presents one stable cryptographic identity
- how that identity relates to locators and display names

<a name="spec-provisional-locator-trust"></a>
<a name="72-provisional-locator-trust"></a>

### 7.2 Provisional Locator Trust

Some companion specifications or implementations may not yet define one stable cryptographic remote service identity.

When no stable remote service identity is available:

- the auth agent MAY operate in a provisional locator-trust mode
- the auth agent MUST surface that reduced trust quality clearly
- reusable policy MUST be limited to the exact locator and exact scope approved
- the auth agent MUST NOT silently widen such provisional trust to a broader service identity

### 7.3 First Contact

On first contact with a previously unknown remote service identity, the auth agent MAY allow:

- explicit user verification
- or trust-on-first-use

When trust-on-first-use is used, the auth agent MUST:

- record the learned service identity
- bind it to the approved locator context
- make clear that the service identity has been pinned for future approvals

### 7.4 Pinned Service Identity Mismatch

If a later request presents a different remote service identity for a previously pinned locator or trust record:

- the auth agent MUST reject by default
- the auth agent MUST surface a clear identity-change warning
- the auth agent MUST require explicit re-approval before trusting the new identity

The auth agent MUST NOT silently replace a pinned service identity merely because the hostname or URL matches.

## 8. Approval and Policy Model

<a name="spec-structured-request-context"></a>
<a name="81-structured-request-context"></a>

### 8.1 Structured Request Context

An auth-agent request MUST identify these five dimensions so the agent can
evaluate and explain the requested action:

| Dimension | Meaning |
|---|---|
| Local identity | The requested identity or identity-selection context |
| Requesting program | The program or bridge identity; native caller verification follows [Caller Identity and Administration](#spec-caller-identity-and-administration) |
| Remote service | The cryptographic service identity or provisional locator trust context from [Remote Service Identity and Trust](#spec-remote-service-identity-and-trust) |
| Scope | The remote authentication context to which the request applies |
| Action | The requested action type from [Action Type](#spec-action-type) |

Approval policies and sessions bind these same dimensions as specified below.
This is shared terminology; each method defines its own request fields.

The request MUST also provide one or more locators and any challenge,
delegation, or session parameters required by the shared exchange or companion
specification.

### 8.2 Human-Readable Approval

When approval is required, the auth agent MUST present enough information for an informed user decision.

At minimum, approval UX MUST show:

- the requesting program or bridge identity
- the local identity being used
- the remote service identity when known
- the locator or host information
- the requested scope
- the action type
- the requested duration or expiry when applicable

An auth agent SHOULD avoid exposing only raw protocol fields when a clearer explanation can be generated.

<a name="spec-reusable-policy-unit"></a>
<a name="83-reusable-policy-unit"></a>

### 8.3 Reusable Policy Unit

A reusable approval policy MUST bind all five dimensions in [Structured Request Context](#spec-structured-request-context). It
MUST select one concrete local identity, one requesting program or bridge, one
remote service identity or provisional exact locator trust record, one scope,
and one action type. An implementation MAY bind policy more narrowly, but MUST
NOT broaden it beyond these dimensions.

### 8.4 Headless Behavior

The agent MUST determine whether its environment provides an interactive
approval channel. It MUST NOT treat client-supplied signals, including
interactivity flags, as evidence of user presence or approval.

If no approval UI or TTY is available and no existing reusable policy authorizes the request:

- the auth agent MUST fail closed
- the auth agent MUST NOT silently auto-approve merely because the requesting program is local
- the auth agent MUST NOT auto-approve based on a request-supplied interactivity hint

An operator MAY configure an auth agent to run in an unattended auto-approval mode, in which a request that passes structural validation and service-identity checks is approved without an interactive prompt. This mode:

- MUST be an explicit operator configuration of the agent itself, disabled by default
- MUST NOT be selectable or triggerable by a requesting program or by request content

### 8.5 Approval Reuse

The agent MAY automatically approve a request that exactly matches an existing
reusable policy under [Reusable Policy Unit](#spec-reusable-policy-unit). If any relevant dimension differs, it MUST
treat the request as a new approval decision or reject it.

## 9. Session Model

### 9.1 Short-Lived Sessions

The auth-agent model is session-oriented.

A successful auth flow SHOULD normally result in one short-lived session or session artifact rather than one permanent reusable credential.

<a name="spec-session-binding"></a>
<a name="92-session-binding"></a>

### 9.2 Session Binding

A session MUST bind the same local identity, requesting program, remote service
or exact provisional locator, and scope dimensions as a reusable policy
([Reusable Policy Unit](#spec-reusable-policy-unit)), together with one approved action context and one expiry.

<a name="spec-session-renewal"></a>
<a name="93-session-renewal"></a>

### 9.3 Session Renewal

The agent MAY automatically renew a session only when the request matches
existing policy and preserves the session's local identity, remote service
identity or exact provisional locator context, and scope. For automatic renewal,
the action type MUST be unchanged or explicitly compatible under the companion
specification.
Otherwise the agent MUST prompt again or fail closed.

### 9.4 Session Revocation and Expiry

The auth agent MUST stop using a session after expiry.

The auth agent SHOULD support explicit session revocation or forgetting of cached non-secret session state.

This document does not require one universal remote revocation mechanism, because remote revocation behavior is companion-spec-specific.

<a name="spec-shared-service-challenge-and-response"></a>
<a name="95-shared-service-challenge-and-response"></a>

### 9.5 Shared Service Challenge and Response

Overnet applications MAY use this exchange to authenticate a user. Delegation is
optional and separate from authentication. A protocol binding MUST define its
exact authentication scope and how it carries challenges and signed responses.
Service trust remains subject to [Remote Service Identity and Trust](#spec-remote-service-identity-and-trust); a scope string is not proof of a
service's cryptographic identity.

For this exchange:

- the service MUST issue an implementation-generated challenge token bound to the current client connection or session
- the response MUST be a signed Nostr event of kind `22242`
- the response MUST include first tag `["relay", "<scope>"]` and first tag `["challenge", "<issued_challenge>"]`
- the service MUST validate the signed event under the normal Overnet core verification model and match its scope and challenge to the current connection or session
- on success, the connection or session MUST become bound to the response event's pubkey, and any previously active delegation for that connection or session MUST be cleared
- the service MUST NOT keep a challenge valid after it has been consumed successfully

The `relay` tag in this authentication event identifies the authentication scope;
it is not necessarily a WebSocket relay URL. Protocol bindings supply the scope
value without changing the signed-event format.

<a name="spec-session-delegation"></a>
<a name="96-session-delegation"></a>

### 9.6 Session Delegation

An authenticated user MAY authorize a separate session key to act on their
behalf. A service may hold that delegate key; it does not receive the user's
identity private key. The application binding MUST define the actions covered
by the delegation and the authority endpoint that accepts those actions.

When this shared delegation model is used, the grant MUST be a kind `14142`
Nostr event signed by the already authenticated user's pubkey, with these first
tags:

| Tag | Value |
|---|---|
| `relay` | Exact URL of the authority endpoint accepting delegated actions |
| `server` | Exact authentication scope from [Shared Service Challenge and Response](#spec-shared-service-challenge-and-response) |
| `delegate` | Delegated session pubkey |
| `session` | Session identifier |
| `expires_at` | Expiry as a base-10 unsigned integer Unix timestamp string |

The `relay` and `server` tag names preserve the existing exchange format. Here
`relay` identifies the grant's recipient endpoint, while `server` carries the
service authentication scope. Neither name requires the application to use IRC.

Before using the grant, the implementation MUST verify its signature and match
the authenticated pubkey, authority URL, scope, delegate pubkey, session
identifier, and expiry to the current session. It MUST publish or otherwise
activate only the verified grant it intends to honor for that session. It MUST
stop using a grant that has expired or no longer matches that session's binding.

<a name="spec-delegated-action-verification"></a>
<a name="97-delegated-action-verification"></a>

### 9.7 Delegated Action Verification

The application binding MUST define how a delegated action identifies its acting
user and references its grant. An asserted user identity alone is not proof of
delegation. Before accepting a signed delegated action, the authority endpoint:

- MUST resolve its grant reference to an already accepted, currently retained grant and reject the action if that grant is unknown
- MUST reject the action unless the grant uses the configured grant kind for this binding, `14142` for the shared exchange
- MUST reject the action unless the grant is signed by the asserted acting user's pubkey and its first `delegate` tag equals the action's signing pubkey
- MUST reject the action unless the grant's first `relay` tag equals the authority endpoint's own configured URL
- MUST reject the action unless the grant carries non-empty first `server` and `session` tags
- MUST reject the action if the grant's first `expires_at` tag is missing, is not a base-10 unsigned integer string, or is less than or equal to the action's `created_at`
- for a new live action, MUST also reject it when the authority's current Unix time is greater than or equal to the grant's expiry; backdating `created_at` cannot bypass this check

The authority MUST retain accepted unexpired grants for this lookup even when
Nostr replaceable-event storage replaces an earlier grant from the same user.
One user may have concurrent sessions. A retained grant MAY be dropped after
its expiry; accepting a grant for another session does not itself invalidate it.

Expiry is an exclusive upper bound. The authority MUST use its own clock for
live admission, MUST NOT extend expiry by a client-supplied time or tolerance,
and MUST fail closed if it cannot establish the current time reliably.

Historical verification MAY evaluate a previously accepted action after expiry
only when trusted acceptance history establishes that the action was admitted
before expiry. Such history must come from the authority that admitted it or
an explicitly trusted history source defined by the application binding, and
must bind the exact event ID. An event's `created_at`, a relay delivery time,
or an arbitrary peer's assertion is not that evidence. A new event ID always
requires live admission. Replaying an already accepted event MUST NOT execute
its side effects again. Required grant and acceptance evidence MUST remain
available for historical verification even if removed from the live lookup;
otherwise that verification fails closed.

Successful verification establishes the effective acting pubkey. The application
MUST still enforce the grant's scope and its own authorization rules for the
requested action. It does not grant membership or an application role by itself.

<a name="spec-combined-exchange-payload"></a>
<a name="98-combined-exchange-payload"></a>

### 9.8 Combined Exchange Payload

A protocol binding MAY carry authentication and optional delegation together
using the following JSON objects. These objects are exchanged with the service;
they do not replace the local auth-agent request envelope in [Auth-Agent Protocol](#spec-auth-agent-protocol).

All JSON in this exchange MUST satisfy [Data Type and Encoding Conventions](core.md#spec-data-type-and-encoding-conventions), including rejection
of duplicate members in the outer payload and decoded signed event content.

The service challenge object MUST contain string fields `challenge` and `scope`
from [Shared Service Challenge and Response](#spec-shared-service-challenge-and-response). If delegation is required for that session, it MUST additionally
contain `relay_url`, `grant_kind`, `delegate_pubkey`, `session_id`, and
`expires_at`, describing the grant in [Session Delegation](#spec-session-delegation). `grant_kind` is `14142` for
this shared exchange.

The client response object MUST contain `auth_event`, the signed event from
[Shared Service Challenge and Response](#spec-shared-service-challenge-and-response). If the challenge requests delegation, the response MUST also contain
`delegate_event`, the signed grant from [Session Delegation](#spec-session-delegation). Both fields contain event
objects. The service MUST validate both against the same connection or session
context before accepting the combined exchange.

<a name="spec-auth-agent-protocol"></a>
<a name="10-auth-agent-protocol"></a>

## 10. Auth-Agent Protocol

This section defines the native IPC binding. An embedded agent may invoke the
same operations internally without serializing IPC messages. Public bindings MAY
expose a smaller set of operations and project their results, as the browser
binding does, while preserving the shared authentication and approval rules.

### 10.1 Baseline Transport

For an agent exposing the native binding, the required baseline transport is
one local per-user IPC endpoint.

On systems that support Unix domain sockets suitably, the auth-agent endpoint MUST be one local Unix domain socket.

On systems where Unix domain sockets are unavailable or unsuitable, an implementation MUST provide one semantically equivalent local per-user IPC endpoint.

The auth-agent endpoint MUST be accessible only within the local trust boundary for the current user account.

<a name="spec-caller-identity-and-administration"></a>
<a name="1011-caller-identity-and-administration"></a>

#### 10.1.1 Caller Identity and Administration

The native binding MUST distinguish ordinary application calls from trusted
agent administration. Local socket access and a matching user account do not
by themselves authenticate a program or grant administrative authority.
`program_id` in a request is an assertion, not proof of caller identity.

To reuse program-scoped policy, the agent MUST obtain the caller's program
identity from a trusted binding outside request content, such as a
host-controlled launch channel or platform application identity. That binding
MUST prevent another ordinary application from assuming the identity. The
agent MUST reject a supplied `program_id` that differs from the bound identity
with `auth.policy_denied`. The binding and its trust assumptions MUST be
documented; no particular platform mechanism is required here.

If the binding cannot authenticate a program, the agent MAY allow a fresh,
explicit approval through trusted controls that labels the caller as
unverified. It MUST NOT reuse or create remembered program approval, return a
reusable local session handle, or permit unattended auto-approval for that
caller. Without trusted interactive approval it MUST fail closed. An
operator's auto-approval configuration does not authenticate callers.

All `policies.*` and `service_pins.*` methods require a trusted administrative
caller or an explicit decision through trusted agent controls. An ordinary
request MUST NOT confer that authority on itself. Unauthorized calls MUST fail
with `auth.policy_denied` without changing state or returning administrative
data. Session listing, renewal, and revocation MUST be limited to sessions of
the authenticated calling program; trusted agent administration may manage all
sessions. Knowing another program's handle is not authorization to use it.

### 10.2 Socket Discovery

An auth-agent client SHOULD discover the local auth-agent endpoint via environment variable:

- `OVERNET_AUTH_SOCK`

When the auth-agent endpoint is one Unix domain socket, `OVERNET_AUTH_SOCK` MUST identify the socket path.

Implementations MAY additionally support:

- `OVERNET_AUTH_ENDPOINT`

for platform-specific endpoint discovery on systems where a Unix-socket path is not the natural representation.

Implementations MAY also define one default per-user endpoint location.

### 10.3 Framing and Envelope

The baseline framing and JSON request/response envelope MUST be the same as the Overnet Program Protocol specification, except:

- the transport is the auth-agent local IPC endpoint rather than program stdin/stdout
- no runtime/program initialization handshake is required by this document

This means the auth-agent protocol reuses:

- UTF-8 JSON object payloads
- length-prefixed framing
- `request`, `response`, and `notification` message types
- structured `error` objects

### 10.4 Baseline Methods

This version defines the following baseline auth-agent methods:

- `agent.info`
- `identities.list`
- `policies.list`
- `policies.grant`
- `policies.revoke`
- `service_pins.list`
- `service_pins.set`
- `service_pins.forget`
- `sessions.list`
- `sessions.authorize`
- `sessions.renew`
- `sessions.revoke`

Implementations MAY define additional methods, but they MUST NOT weaken the baseline trust rules defined by this document.

### 10.5 `agent.info`

Discover agent version and capabilities.

Successful result MAY include:

| Field | Type | Required | Description |
|---|---|---|---|
| `protocol_version` | string | yes | Auth-agent protocol version |
| `agent_implementation` | string | no | Implementation identifier |
| `capabilities` | array | no | Supported optional capability tokens |
| `backend_types` | array | no | Supported secret-backend type identifiers |

### 10.6 `identities.list`

List local identities available to the current user and policy context.

Successful result:

| Field | Type | Required | Description |
|---|---|---|---|
| `identities` | array | yes | Available local identity descriptors |

Each identity descriptor MUST include:

| Field | Type | Required | Description |
|---|---|---|---|
| `identity_id` | string | yes | Stable local identity identifier |
| `public_identity` | object | yes | Non-secret public identity descriptor |

The `public_identity` object SHOULD include:

| Field | Type | Required | Description |
|---|---|---|---|
| `scheme` | string | yes | Public identity scheme identifier |
| `value` | string | yes | Public identity value |
| `display` | string | no | User-facing label |

The agent MAY additionally include:

- `is_default`
- `backend_type`
- other non-secret metadata

### 10.7 `policies.list`

Inspect reusable approval policy currently known to the auth agent.

Successful result:

| Field | Type | Required | Description |
|---|---|---|---|
| `policies` | array | yes | Reusable approval policy descriptors |

Each policy descriptor MUST include:

| Field | Type | Required | Description |
|---|---|---|---|
| `policy_id` | string | yes | Stable local policy identifier |
| `identity_id` | string | yes | Bound local identity |
| `program_id` | string | yes | Bound program or bridge identity |
| `scope` | string | yes | Bound scope |
| `action` | string | yes | Bound action type |

Each policy descriptor MAY additionally include:

- `locators`
- `service_identity`

### 10.8 `policies.grant`

Create one reusable approval policy in the local auth agent.

Request parameters MUST include:

| Field | Type | Required | Description |
|---|---|---|---|
| `policy` | object | yes | Requested reusable approval policy |

The `policy` object MUST include:

| Field | Type | Required | Description |
|---|---|---|---|
| `identity_id` | string | yes | Bound local identity |
| `program_id` | string | yes | Bound program or bridge identity |
| `scope` | string | yes | Bound scope |
| `action` | string | yes | Bound action type |

The `policy` object MUST include at least one of:

- `locators`
- `service_identity`

The `policy` object MAY instead use one `service` object carrying those same service constraints.

Successful result MUST include:

| Field | Type | Required | Description |
|---|---|---|---|
| `policy` | object | yes | Stored policy descriptor including `policy_id` |

### 10.9 `policies.revoke`

Remove one reusable approval policy from the local auth agent.

Request parameters MUST include:

| Field | Type | Required | Description |
|---|---|---|---|
| `policy_id` | string | yes | Stable local policy identifier |

Successful result MAY include:

| Field | Type | Required | Description |
|---|---|---|---|
| `policy_id` | string | no | Revoked policy identifier |

### 10.10 `service_pins.list`

Inspect currently pinned remote service identities.

Successful result:

| Field | Type | Required | Description |
|---|---|---|---|
| `service_pins` | array | yes | Locator-to-service-identity pin descriptors |

Each service-pin descriptor MUST include:

| Field | Type | Required | Description |
|---|---|---|---|
| `locator` | string | yes | Bound locator |
| `service_identity` | object | yes | Pinned service identity descriptor |

### 10.11 `service_pins.set`

Pin one remote service identity to one locator explicitly.

Request parameters MUST include:

| Field | Type | Required | Description |
|---|---|---|---|
| `locator` | string | yes | Locator being pinned |
| `service_identity` | object | yes | Stable service identity descriptor |

Successful result MAY include:

| Field | Type | Required | Description |
|---|---|---|---|
| `locator` | string | no | Locator that was pinned |
| `service_identity` | object | no | Stored pinned service identity |

### 10.12 `service_pins.forget`

Remove one pinned remote service identity by locator.

Request parameters MUST include:

| Field | Type | Required | Description |
|---|---|---|---|
| `locator` | string | yes | Locator whose pin is being removed |

Successful result MAY include:

| Field | Type | Required | Description |
|---|---|---|---|
| `locator` | string | no | Locator that was forgotten |

### 10.13 `sessions.list`

Inspect locally tracked session state currently known to the auth agent.

Successful result:

| Field | Type | Required | Description |
|---|---|---|---|
| `sessions` | array | yes | Local session descriptors |

Each session descriptor MUST include:

| Field | Type | Required | Description |
|---|---|---|---|
| `session_handle` | object | yes | Stable local session handle |
| `identity_id` | string | yes | Bound local identity |
| `program_id` | string | yes | Bound program or bridge identity |
| `service` | object | yes | Bound service context |
| `scope` | string | yes | Bound scope |
| `action` | string | yes | Bound action type |
| `renewable` | boolean | yes | Whether renewal is currently permitted |

The session descriptor MAY additionally include:

- `expires_at`

### 10.14 `sessions.authorize`

Evaluate an authentication request, obtain approval if required, and return
one or more signed artifacts or session artifacts.

Request parameters (fields marked `yes` are REQUIRED; `no` are OPTIONAL):

| Field | Type | Required | Description |
|---|---|---|---|
| `program_id` | string | yes | Stable requesting program or bridge identifier |
| `service` | object | yes | Remote service trust context |
| `scope` | string | yes | Requested scope |
| `action` | string | yes | Requested action type |
| `artifacts` | array | yes | Requested artifact descriptions |
| `identity_id` | string | no | Requested local identity |
| `challenge` | object | no | Shared-exchange or companion-spec-defined challenge context |
| `interactive` | boolean | no | Whether prompting is permitted; default `true` |
| `bridge_context` | object | no | Additional non-secret bridge context |

The `service` object MUST include `locators` and SHOULD include
`service_identity` when defined and a `display` label:

| Field | Type | Required | Description |
|---|---|---|---|
| `locators` | array | yes | Non-empty array of locators |
| `service_identity` | object | no | Stable cryptographic service identity when defined |
| `display` | string | no | User-facing service label |

If `service_identity` is absent, the agent MUST apply provisional locator trust
under [Provisional Locator Trust](#spec-provisional-locator-trust).

Each requested artifact description MUST include:

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | string | yes | Requested artifact type |
| `params` | object | no | Type-specific parameters |

The auth agent MUST reject:

- unknown action types
- unknown artifact types
- semantically incomplete requests for the recognized action and artifact combination

Successful result (fields marked `yes` are REQUIRED; `no` are OPTIONAL):

| Field | Type | Required | Description |
|---|---|---|---|
| `identity_id` | string | yes | Local identity used |
| `artifacts` | array | yes | Approved artifacts |
| `session_handle` | object | no | Opaque local handle for later renewal or revocation |
| `service_pin_state` | string | no | `known`, `first_contact`, or `provisional` |

Each returned artifact MUST include:

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | string | yes | Artifact type |
| `format` | string | yes | Artifact value format |
| `value` | object or string | yes | Artifact payload |

Baseline artifact types defined by this document are:

- `nostr.event`
- `session.token`

For `nostr.event`:

- `format` MUST be `nostr.event`
- `value` MUST be one signed Nostr event object

For `session.token`:

- `format` MUST identify one companion-spec-defined token representation
- `value` MUST be one opaque token string or one companion-spec-defined structured token object

An auth agent MAY support additional artifact types defined by a companion specification.

#### 10.14.1 Informative IRC Example

The following is an informative example of one IRC bridge asking for one signed auth event for `OVERNETAUTH AUTH` using provisional locator trust because no stable IRC service identity has yet been established by the companion specification:

```json
{
  "type": "request",
  "id": "irc-auth-1",
  "method": "sessions.authorize",
  "params": {
    "program_id": "irc.bridge",
    "identity_id": "default",
    "service": {
      "locators": [
        "irc://irc.example.test/overnet"
      ],
      "display": "irc.example.test overnet"
    },
    "scope": "irc://irc.example.test/overnet",
    "action": "session.authenticate",
    "challenge": {
      "type": "opaque",
      "value": "6cf8a952df516a8e691c6138496516abe84ccfefa9678f518bb52f70b1ca966f"
    },
    "artifacts": [
      {
        "type": "nostr.event",
        "params": {
          "kind": 22242,
          "tags": [
            ["relay", "irc://irc.example.test/overnet"],
            ["challenge", "6cf8a952df516a8e691c6138496516abe84ccfefa9678f518bb52f70b1ca966f"]
          ]
        }
      }
    ]
  }
}
```

An informative successful response could then include:

```json
{
  "type": "response",
  "id": "irc-auth-1",
  "ok": true,
  "result": {
    "identity_id": "default",
    "service_pin_state": "provisional",
    "artifacts": [
      {
        "type": "nostr.event",
        "format": "nostr.event",
        "value": {
          "id": "190806b6e219eb629d5ea42ea726000b842c83d5ba834510aa238449a94cc5fb",
          "pubkey": "274722f14ff06e2a790322ae1cee2d28c9cb0ffcd18d78d3bc7cca3f19e9764d",
          "created_at": 1744301000,
          "kind": 22242,
          "tags": [
            ["relay", "irc://irc.example.test/overnet"],
            ["challenge", "6cf8a952df516a8e691c6138496516abe84ccfefa9678f518bb52f70b1ca966f"]
          ],
          "content": "",
          "sig": "0d8210fabb59170534aa947572fcbb1f4bc7867afebce8c05e571cbdcfe775191735cd37cae300fecfe92c210b171bb2b36e3b0f5568bad1295c742df10732c4"
        }
      }
    ]
  }
}
```

An IRC bridge MAY then base64-encode the returned `nostr.event` artifact into the exact `OVERNETAUTH AUTH` wire form required by the IRC companion specification.

### 10.15 `sessions.renew`

Renew one still-recognized session context.

Request parameters (fields marked `yes` are REQUIRED; `no` are OPTIONAL):

| Field | Type | Required | Description |
|---|---|---|---|
| `session_handle` | object | yes | Opaque local session handle |
| `challenge` | object | no | New challenge material for renewal |
| `interactive` | boolean | no | Whether prompting is permitted; default `true` |

The auth agent MUST reject renewal when:

- the session handle is unknown
- the session context no longer matches current policy
- the remote service identity or pinned trust context has changed
- the session is no longer renewable under [Session Renewal](#spec-session-renewal)

The successful result shape is the same as `sessions.authorize`.

### 10.16 `sessions.revoke`

Drop one locally cached session context.

Request parameters MUST include:

| Field | Type | Required | Description |
|---|---|---|---|
| `session_handle` | object | yes | Opaque local session handle |

Successful result MAY be empty.

This method revokes or forgets local auth-agent session state. It does not imply one universal remote logout semantics.

### 10.17 Baseline Error Codes

Auth-agent error responses use the shared error object and baseline error code
conventions defined in the [Protocol Error Model](programs/protocol.md#spec-protocol-error-model).
Error codes are namespaced: envelope-level failures use the shared `protocol.`
codes, and auth-domain failures use the `auth.` namespace defined by this
document.

For envelope-level failures the auth-agent protocol MUST use the applicable
baseline `protocol.` codes rather than auth-specific codes:

| Code | Meaning |
|---|---|
| `protocol.invalid_message` | Request envelope is malformed (not an object, wrong `type`, missing `method`) |
| `protocol.unknown_method` | `method` is not recognized in this context |
| `protocol.invalid_params` | `params` is missing required structure |

At minimum, the auth-agent protocol MUST additionally distinguish the
following auth-domain codes:

- `auth.unknown_identity`
- `auth.identity_required`
- `auth.unsupported_action`
- `auth.unsupported_artifact`
- `auth.approval_required`
- `auth.policy_denied`
- `auth.service_identity_mismatch`
- `auth.headless_unavailable`
- `auth.backend_unavailable`
- `auth.internal_failure`

`auth.internal_failure` is the fallback code: an agent that encounters an
unexpected internal failure while handling an otherwise well-formed request
MUST still answer that request with an `auth.internal_failure` error response
rather than leaving the request unanswered.

Companion specifications MAY define narrower codes within the `auth.`
namespace.

## 11. Bridge Model

### 11.1 General Bridge Requirements

A bridge using the auth agent:

- MUST preserve the shared authentication semantics and applicable companion binding exactly
- MUST NOT widen approved scope, service identity, action type, or identity binding
- MUST NOT receive raw private key material
- MAY cache opaque local session handles
- MAY automate remote-protocol auth exchanges when the resulting remote behavior is semantically identical to this specification and the applicable companion binding

### 11.2 Legacy Client UX

For legacy protocols and clients, the auth agent and bridge SHOULD hide raw event construction and opaque challenge handling from the user.

The intended user experience is:

- ordinary login or connect behavior
- rare human-readable approval prompts when trust or policy requires it
- automatic renewal when policy allows it

The intended user experience is not:

- repeated manual construction of raw signed events
- repeated manual copy-and-paste of opaque challenge responses

### 11.3 IRC Compatibility

For IRC companion surfaces that use:

- `OVERNETAUTH`
- SASL `NOSTR`
- relay-backed session delegation

an IRC bridge MAY use the auth agent to produce the required signed artifacts.

When it does so:

- the resulting auth semantics MUST follow [Shared Service Challenge and Response](#spec-shared-service-challenge-and-response) through [Combined Exchange Payload](#spec-combined-exchange-payload) and the [IRC transport binding](adapters/irc.md#spec-authenticated-actor-binding)
- the bridge MUST NOT change the bound pubkey, auth scope, relay URL, session identifier, or expiry semantics
- the bridge MUST NOT expose raw private key material to the IRC client, ZNC, or IRC server
- a returned `nostr.event` artifact MAY be encoded into the bridge's required wire form, such as base64-encoded JSON, so long as the underlying event object is unchanged

## 12. Security Requirements

### 12.1 No Silent Trust Widening

An auth agent MUST NOT silently widen trust across the five dimensions in
[Structured Request Context](#spec-structured-request-context), or across locators within the service context.

### 12.2 Replay Protection

Where the shared exchange or a companion specification uses one challenge or one session-bound request context:

- the auth agent and the consuming program or bridge MUST preserve that challenge or request binding
- the auth agent MUST NOT intentionally strip or loosen replay-relevant fields

The service enforces the shared exchange's challenge-consumption and session
binding rules. Application companions define any additional replay or ordering
rules for their actions, and the agent MUST preserve the information needed to
enforce them.

### 12.3 Auditability

An auth agent SHOULD keep a local audit trail of:

- approvals
- denials
- first-contact trust decisions
- service-identity changes
- session issuance and renewal decisions

This document does not require one specific storage format for audit records.

## 13. Out of Scope for This Version

This version does not define:

- one universal remote service-identity discovery mechanism
- one universal UI model for approvals
- one universal token format for every remote session type
- one universal cross-platform endpoint naming scheme beyond the baseline local IPC requirements above
- one hardware-token integration model
- one global service-identity registry

Companion specifications MAY refine these areas later, but they MUST preserve the trust and approval model defined here.
