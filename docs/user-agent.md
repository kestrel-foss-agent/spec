# Overnet User Agent Specification

Working draft, 2026-09-11. Requirements below are normative unless marked
informative. This draft defines browser binding version 1; it is an
implementation target, not a claim that existing clients implement every rule.

## 1. Purpose

A person should be able to install an Overnet browser extension, create or import
an identity, open an application link, approve access, and use the application.
Reopening it after a reboot should not require a terminal, configuration edits,
or manually starting helpers.

The extension may host the authentication agent itself or connect to a separate
local agent. Applications supply their own interfaces and communicate with their
services using the relevant protocols. An independently developed application
using this binding MUST work without adding application-specific code to the
extension or joining an extension-maintained client list. User-controlled access
policy still applies.

Browser integration is optional. Native clients and other integrations can use
the same shared authentication semantics. This document does not require a
particular browser, implementation language, library, or repository layout.

The [Client Transport specification](transport.md) defines the privacy boundary
when an Overnet client sends remote service requests through Tor. Signing an
artifact in the browser agent does not determine how an application sends it.

## 2. Responsibilities

The [Authentication Specification](auth.md) remains authoritative for identities,
key isolation, service trust, approval, the shared challenge/response and
delegation exchange, and session semantics. Its [Identity Creation and Import](auth.md#spec-identity-creation-and-import) through [Persistence and Restart](auth.md#spec-persistence-and-restart) define identity
creation/import, unlocking, backup/restore, and persistence. This document adds a
browser binding to those rules.

The browser establishes the caller and provides a trusted route to the agent.
The agent validates the request, obtains approval where needed, and produces
signed artifacts. The application carries those artifacts to its service; the
service verifies them and enforces application authorization.

The [IRC companion](adapters/irc.md) carries the exchange through IRC commands
and SASL. Other applications bind the same exchange to their own protocols. A
service may hold a delegated session key while the user's identity private key
stays in the local agent. Delegation remains optional.

Informative implementation boundaries:

| Component | Responsibility |
|---|---|
| Shared protocol code | Event formats, verification, and construction of recognized authentication and delegation artifacts |
| Authentication agent | Identities, approval policy, service trust, and authorized signing |
| Browser integration | Host the agent or connect to it; establish the caller; supply trusted interaction and local storage access |
| Application SDK | A convenience wrapper around the public browser messages |

These responsibilities can be modules in one implementation. Protocol rules do
not depend on browser UI or storage APIs. Applications own their connections,
data, and behavior. This binding does not expose a generic signing API, route all
application traffic, or expose the [program runtime](programs/runtime.md).

<a name="spec-named-channel-provisioning-in-version-1"></a>
<a name="21-named-channel-provisioning-in-version-1"></a>

### 2.1 Named-Channel Provisioning in Version 1

The public browser binding does not authorize or sign `naming.change` records.
For applications using the optional naming profile, browser version 1 operates
on names already registered through a controller-capable client or trusted
administrative tooling. Such tooling uses the controller's signing authority;
a web service MUST NOT request the user's private key to provide it.

Authentication and session delegation do not substitute for a controller's
signature. When a namespace-aware IRC frontend has verified `not_found`, a
first `JOIN` without the required signed registration request MUST report that
registration is required and MUST NOT create a local substitute channel. Existing named channels remain
usable subject to their normal application permissions. This limitation does
not prevent static IRC channel creation or authenticated NickServ claims,
which do not use `naming.change`.

Any future browser naming operation requires an explicit extension of the
public binding with its own approval semantics. A request for such an operation
in version 1 MUST fail with `protocol.unknown_method`; it MUST NOT be translated
into authentication or generic signing.

<a name="spec-caller-and-approval-boundary"></a>
<a name="3-caller-and-approval-boundary"></a>

## 3. Caller and Approval Boundary

This binding supports top-level HTTP and HTTPS documents. The browser integration
MUST derive the caller's origin from browser-provided document information. It
MUST reject opaque origins and requests from subframes. The origin is the
serialized scheme, host, and port; paths and display names do not distinguish
applications.

The requesting program identity used for agent policy MUST be derived from the
local browser profile and actual origin, with distinct callers remaining
distinct. This mapping MUST be stable when remembered approval is offered. An
implementation MAY further restrict a decision to one request or document. The
page MUST NOT supply its own `program_id`, profile, caller origin, local identity
selection, or approval decision. Remembered policy MUST also bind the identity,
service, scope, and action as required by [Reusable Policy Unit](auth.md#spec-reusable-policy-unit).

Identity selection, creation/import, unlocking, backup/restore, approval, and
policy administration MUST occur through trusted agent controls. Page content
MUST NOT authorize these operations or impersonate their controls within the
agent. Approval MUST identify the actual origin and show the requested identity,
service trust context, scope, and any delegation and expiry. The agent MUST
validate those values and enforce current policy at authorization time.

A page-supplied scope or service address is not proof of service identity.
Provisional locator trust MUST follow [Provisional Locator Trust](auth.md#spec-provisional-locator-trust). Existing service pins
MUST NOT be bypassed by omitting identity evidence; a provider that cannot
establish the pinned service identity MUST refuse the request.

The binding MUST associate every request with the actual originating document,
as well as its profile and origin. A new document at the same URL or origin MUST
NOT receive the old document's pending results. Trusted UI decisions MUST be
bound to that same request and become unusable when it ends.

## 4. Browser Messages

Applications and the binding exchange plain JSON-compatible objects using
`window.postMessage(message, location.origin)` in the requesting document.
Both receivers MUST check `event.source === window`, the actual origin, the
message type, and the request ID. The browser integration MUST independently
establish the caller under [Caller and Approval Boundary](#spec-caller-and-approval-boundary); page message fields are not caller proof.

Requests have this envelope:

```json
{
  "type": "overnet:request",
  "id": "request-1",
  "method": "authenticate",
  "challenge": {
    "scope": "https://lists.example/family",
    "challenge": "service-issued-nonce"
  }
}
```

`id` MUST be a non-empty string of at most 128 characters, unique to an operation
within that document. `cancel` reuses the ID of the operation it cancels. Duplicate
requests with an ID already in progress MUST be ignored, without replacing that
operation or authorizing it twice. Providers MUST bound message sizes and the
number of pending requests; a valid new request exceeding the pending limit
receives `browser.busy`.

A successful reply has `type: "overnet:response"`, the same `id`, and a `result`
object. A failed reply has the same type and ID, a non-empty human-readable
`error` string, and a `code` from [Errors](#spec-errors), with no `result`. Providers MUST
return at most one terminal reply per accepted operation. Messages without a
valid request envelope or ID MUST be ignored; unsupported methods in otherwise
valid requests receive `protocol.unknown_method`.

These messages are visible to scripts in the same document. Discovery and reply
envelopes are not cryptographic proof that an extension or service is trusted.
The service MUST verify the signed artifacts against its current challenge and
session as specified in [Shared Service Challenge and Response](auth.md#spec-shared-service-challenge-and-response) through [Combined Exchange Payload](auth.md#spec-combined-exchange-payload).

### 4.1 Discovery

`provider.info` requires no challenge and MUST NOT prompt or disclose local
identities, keys, policies, pins, or sessions. Its result is:

```json
{ "version": 1, "methods": ["authenticate"] }
```

`version` identifies this browser binding, not the underlying agent or service
protocol. `methods` lists application operations; the control methods
`provider.info` and `cancel` are required by version 1 and are implicit. Discovery
reports binding availability, not whether an identity is configured or unlocked,
or whether the next request will be approved.

### 4.2 Authentication

`authenticate` requires `challenge`, the combined service challenge object from
[Combined Exchange Payload](auth.md#spec-combined-exchange-payload). It MUST include `scope` and `challenge`. If any of the five
delegation fields is present, all five MUST be supplied and validated. A provider
MAY impose narrower duration and resource limits, but MUST reject a request it
cannot honor rather than silently changing its scope or grant parameters.
Requested delegation MUST still be unexpired when signing occurs. The values
used for signing MUST be the validated values authorized by policy or shown in
the trusted approval controls for that request.

The binding translates this into the recognized authentication action and, when
requested, delegation action under the agent's `sessions.authorize` semantics.
It MUST obtain authority for both actions before returning a combined result.
It MUST NOT expose raw signing or accept additional page fields as authority to
change the caller, identity, or approved actions.

The result MUST contain `auth_event` and, only when requested, `delegate_event`,
as defined in [Combined Exchange Payload](auth.md#spec-combined-exchange-payload). Both MUST be signed by the same selected user
identity and match the approved challenge and session. Failure or denial of any
requested part MUST return an error with no partial result.

Only these public signed artifacts are returned. Agent identity lists, private
keys, backend details, and local session or renewal handles MUST NOT be exposed
to the page. Version 1 exposes no `sessions.renew` or `sessions.revoke` method.
For a new service connection or challenge, the application calls `authenticate`
again; matching remembered policy may authorize it without another prompt.

### 4.3 Cancellation and Lifetime

`cancel` names a pending operation in the same document using its original ID.
It MUST end that operation with `browser.cancelled`, close or invalidate its
approval controls, and suppress any later result. Cancellation of an unknown or
finished operation has no effect and receives no separate reply. If completion
has already won the race, cancellation does not retract that result.

The provider MUST expire an unfinished authentication operation no later than
120 seconds after accepting it, with `browser.timeout`. Denial, navigation away,
document closure, and loss of the document's binding connection MUST invalidate
the pending approval and prevent delivery of later results. A closed document
cannot receive an error; a replacement document MUST NOT receive it either.

An application MUST also use finite local timeouts, since a missing, disabled,
or restarted extension may not reply. On timeout or loss of its service
connection it MUST cancel any pending request, discard late replies, and use a
new request ID and current service challenge when retrying. Cancellation stops
local work or result delivery; it does not promise remote revocation of an
artifact already delivered.

<a name="spec-errors"></a>
<a name="44-errors"></a>

### 4.4 Errors

Error messages MUST be safe to show to the requesting application and MUST NOT
include secret-backend diagnostics, local paths, unlock material, or keys. The
`error` string preserves the initial browser integration's display behavior;
applications use `code` for programmatic handling.

| Code | Meaning |
|---|---|
| `protocol.unknown_method` | The requested browser method is unsupported |
| `protocol.invalid_params` | The challenge or method parameters are malformed or incomplete |
| `auth.policy_denied` | The user or policy refused the requested access |
| `auth.approval_required` | No matching approval is available and trusted approval cannot be obtained |
| `auth.identity_required` | No identity has been selected or configured for this request |
| `auth.service_identity_mismatch` | The request cannot satisfy an existing service pin |
| `auth.backend_unavailable` | The agent cannot access the selected identity, including a locked backend that remains locked |
| `auth.internal_failure` | An unexpected agent failure prevented completion |
| `browser.busy` | The provider cannot accept another pending request |
| `browser.cancelled` | The pending operation was cancelled |
| `browser.timeout` | The pending operation expired |
| `browser.unavailable` | The binding cannot reach or resume its agent |

The applicable existing `auth.*` codes retain their meanings from auth.md.
Applications MUST handle unrecognized error codes as failure, not success.

## 5. Identity Management and Restart

Browser integration MUST provide trusted controls for the identity lifecycle
defined in [Identity Creation and Import](auth.md#spec-identity-creation-and-import) through [Persistence and Restart](auth.md#spec-persistence-and-restart), including creation/import, unlocking and
locking, and backup/restore for agent-managed exportable keys. Those controls
are separate from the website API. User-managed identity backups MUST remain
usable after losing the original browser profile.

Saved identities, remembered approvals, and service pins MUST survive ordinary
browser restarts. Private keys and unlock material MUST NOT enter website
storage or automatic browser synchronization. After extension suspension or
restart, locked state and expired sessions MUST be handled under auth.md; memory
contents alone are not durable identity storage.

Pending requests and approvals MUST NOT be restored into a new document. If the
provider cannot resume an operation with its original caller and decision
intact, it MUST cancel it. A remembered approval may authorize a fresh request
only after the identity is available and current trust and scope checks pass.

The integration MUST make its agent available without requiring the person to
start helpers manually. The first implementation target hosts the agent inside
the extension and requires no separate language runtime or native connector.
Private-network reachability still belongs to the deployment.

## 6. Implementation Checks

The first milestone is an existing web IRC interface using the shared exchange
with an extension-hosted agent. A user creates or imports an identity, opens the
application link, approves sign-in, and uses chat. Application-side messages and
server authentication remain compatible with the current browser integration.
The underlying signing implementation is checked against the applicable shared
auth and core fixtures; browser behavior requires additional integration checks.

The implementation checks MUST cover:

- creation/import, lock/unlock, and backup/restore preserving the public identity;
- restart preserving identity and saved trust, without replaying old approvals;
- discovery without prompting or leaking identity metadata;
- authentication alone and authentication with delegation, including denial
  without partial results;
- rejection of malformed challenges, expired grants, and unsatisfied service pins;
- origin and profile isolation, including a forged page-supplied caller identity;
- cancellation, timeout, navigation, and stale approval controls producing no
  late artifacts for a replacement request or document;
- reopening after a reboot without terminal commands or helper setup.

Then exercise the same published binding with one unrelated application on a
different origin. It MUST work with the same unchanged extension, and approval
for either application MUST NOT authorize the other. Ordinary application links
are sufficient; no new application discovery format or application registry is
required for these milestones.
