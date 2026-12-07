# Overnet Naming and Hosting Authority Specification

## Status of This Document

This document defines version 1 of the optional Overnet naming and hosting
authority profile. It is a working draft and an implementation target; its
publication does not imply support in the current reference programs.

Unless marked informative, the requirements below are normative. The capability
identifier is `overnet.naming.v1` and the event-type namespace is `naming`.

## 1. Purpose and Scope

This profile lets independently operated applications agree on the identity and
hosting authority of a named object. It defines:

- names unique within an explicitly trusted namespace;
- atomic registration and persistent reservation of those names;
- signed, verifiable assignments of hosting authority;
- lookup outcomes that distinguish absence from unavailability;
- authorization, history, freshness, and planned hosting transfers;
- a first binding to hosted IRC channels.

Anyone MAY operate a namespace, registrar, hosting service, or relay. There is
no mandatory global namespace or privileged Overnet registrar. Participation in
one shared namespace requires agreement on its trust anchor and naming rules.

The [initial home namespace operating policy](operations/home-namespace.md)
records operator responsibilities and admission and recovery decisions for the
first private deployment. That deployment policy is informative here and does
not impose governance rules on other namespaces.

Version 1 has one active registrar per namespace and one active hosting
authority per object. A service MAY host many objects. This version does not
define automatic registrar failover, registrar key rotation, multiple active
writers for one object, name resale or reclamation, aliases, renaming, a global
search directory, message distribution, or archive durability.

## 2. Relationship to Existing Specifications

The [core](core.md) supplies signed events, native provenance, and the baseline
trust boundary. This profile does not change core event kinds or make generic
relay acceptance proof of naming authority.

`core.adapter_authority` and [provenance verification](core.md#spec-adapter-provenance-verification)
establish which adapter can represent an external origin. They MUST NOT be
interpreted as permission to register a name, redirect a hosted object, or
administer an IRC channel.

This profile reuses [NIP-01 events and signatures](https://github.com/nostr-protocol/nips/blob/master/01.md)
and normal relay queries for carrying evidence. A replaceable event selected by
timestamp is insufficient for exclusive registration, history continuity, or
proof that a result is current. The registrar operations below supply those
additional semantics.

[NIP-05](https://github.com/nostr-protocol/nips/blob/master/05.md) identifies public
keys through DNS-based names; it does not define this profile's object
registration and transfer transaction. A NIP-05 identifier MAY help a person
choose a namespace anchor but MUST NOT silently install or replace that anchor.

[NIP-29](https://github.com/nostr-protocol/nips/blob/master/29.md) continues to
govern hosted IRC membership and moderation. Naming determines which group and
hosting deployment a channel refers to; it does not replace group governance.

<a name="spec-namespace-identity-and-trust"></a>
<a name="3-namespace-identity-and-trust"></a>

## 3. Namespace Identity and Trust

A namespace identifier is `ns:<registrar-pubkey>`, where `registrar-pubkey` is
one 64-character lowercase hexadecimal Nostr public key. The namespace signer
is also its registrar signer in version 1. The identifier is independent of
the registrar's hostname and of a human-readable label such as `overnet`.

A consumer MUST obtain a namespace configuration through explicit deployment
configuration or an explicit user trust decision. It contains:

| Field | Type | Meaning |
|---|---|---|
| `namespace_id` | string | The namespace identifier and pinned registrar key |
| `normalization` | string | One normalization rule from [Names and Object Identity](#spec-names-and-object-identity) |
| `registrar_url` | string | Absolute base URL for [Registrar Operations](#spec-registrar-operations) operations |
| `irc_network` | string | Required for the [IRC Binding: `irc.naming.nip29.v1`](#spec-irc-binding-ircnamingnip29v1) binding; pinned IRC network label |

The normalization rule is immutable for that namespace in this version. A
consumer MUST NOT accept a discovered replacement normalization rule, signer,
or namespace based on a matching label. Reconfiguring the registrar URL MUST
preserve the pinned key and acknowledged history. Redirects do not change the
configured authority.

Distinct namespace keys define distinct namespaces even if their labels and
local names match. Applications displaying or aggregating names from multiple
namespaces MUST preserve that distinction. A configured default namespace MAY
allow a short local name in the user interface.

The registrar is trusted to serialize registrations, enforce its admission
policy, and report its current committed history honestly. Signatures expose
attributable evidence; they do not prevent a compromised registrar from
equivocating or withholding history. Consumers MUST detect observed conflicts
as described in [Consumer Resolution and Caching](#spec-consumer-resolution-and-caching). This version makes no Byzantine-consensus claim.

<a name="spec-names-and-object-identity"></a>
<a name="4-names-and-object-identity"></a>

## 4. Names and Object Identity

### 4.1 Normalization

A namespace MUST select exactly one of these rules:

- `exact-utf8-v1`: a name is 1 to 255 UTF-8 bytes of Unicode scalar values,
  excluding U+0000 through U+001F and U+007F. Its canonical form is unchanged;
  there is no trimming, case conversion, or Unicode normalization.
- `irc-rfc1459-v1`: a name is 2 to 50 ASCII bytes, starts with `#`, and otherwise
  contains printable ASCII except comma, colon, and space. Canonicalization
  maps `A` through `Z` to `a` through `z`, `[` to `{`, `]` to `}`, `\` to `|`,
  and `^` to `~`. No other transformation is performed. This rule covers
  shared channels; local `&` channels are outside it.

Malformed UTF-8 and names outside the selected rule MUST be rejected. Name
equality is byte equality of the canonical UTF-8 forms within the same
namespace. The normalization identifier itself MUST match exactly; unknown
rules are unsupported. Visual resemblance does not establish name equality.

<a name="spec-binding-and-target-identities"></a>
<a name="42-binding-and-target-identities"></a>

### 4.2 Binding and Target Identities

The naming binding's object identifier is:

```text
urn:overnet:name:<registrar-pubkey>:<hex-utf8-canonical-name>
```

Hex encoding is lowercase and encodes every byte of the canonical name.
This unambiguous identifier is used in the naming events' `overnet_oid` and
`d` tags. It identifies the registration, not the hosted application object.

On successful initial registration, the registrar assigns the target:

```text
urn:overnet:object:<registration-request-event-id>
```

The request event ID is the fully verified Nostr ID defined in [Change Request: `naming.change`](#spec-change-request-namingchange).
This target identifier MUST remain unchanged for the entire binding history,
including controller changes, suspension, hosting moves, and retirement. An
application MUST scope any protocol-local identifier, such as a NIP-29 group
ID, to this binding when determining object identity.

Names are permanently reserved once registered in version 1. An empty channel,
expired lookup proof, absent replica record, or retired object MUST NOT make a
name available again. Retirement preserves the history and target identity.

## 5. Signed Record Formats

All records in this section are full signed Nostr events of kind `7800`, with
native Overnet provenance, core version `0.1.0`, and all required core and
mirror tags. Their `overnet_ot` / `o` value is `naming.binding`, and their
`overnet_oid` / `d` value is the [Binding and Target Identities](#spec-binding-and-target-identities) binding identifier. The event type
and its `t` mirror distinguish the records below.

Consumers MUST verify event IDs, signatures, core validity, event-type-specific
structure, and all cross-field relationships before using a record. Decoding a
body or matching a `pubkey` string is insufficient. Bodies reject unknown
fields except within `profile_data`; application profiles define that field's
contents. JSON objects in these signed bodies MUST NOT contain duplicate member
names, including the decoded body of an embedded request. All integers below
MUST be JSON integers in the range 0 through
9007199254740991, subject to the stricter field constraints.

The body-shape schema is [naming-v1.schema.json](../schemas/naming-v1.schema.json).
It does not replace signature verification or the transition rules.

Generic event removal or garbage collection does not release a reservation or
authorize a successor binding. If required history is no longer available,
resolution becomes unavailable. Retirement is expressed by an authorized
binding transition, not inferred from a removed event or missing object view.

<a name="spec-change-request-namingchange"></a>
<a name="51-change-request-namingchange"></a>

### 5.1 Change Request: `naming.change`

A change request is signed by its requesting controller. Its body contains:

| Field | Type | Meaning |
|---|---|---|
| `version` | integer | Exactly `1` |
| `namespace_id` | string | Namespace being changed |
| `name` | string | Already canonical local name |
| `revision` | integer | `1` for registration; previous revision plus one otherwise |
| `previous` | string or null | Previous committed binding event ID; null only at registration |
| `expires_at` | integer | Last acceptable registrar commit time, in Unix seconds |
| `object_type` | string | Hosted application object type, e.g. `chat.channel` |
| `object_id` | string or null | Null at registration; assigned target ID on every update |
| `profile` | string | Application binding profile, initially `irc.naming.nip29.v1` |
| `status` | string | `active`, `suspended`, or `retired` |
| `controllers` | array of strings | Nonempty set of public keys allowed to change this binding |
| `authority` | object | Exactly one assigned authority, as defined below |
| `read_relays` | array of strings | Optional data sources; use an empty array when none are assigned |
| `profile_data` | object | Application routing and bootstrap information |

Every listed field is required. Controller keys MUST be valid lowercase Nostr
public keys, distinct, and sorted in byte order. Possession of any one current
controller key authorizes a binding change in version 1. Threshold control and
recovery overrides are outside this version. Controllers are binding owners;
they do not automatically gain application moderator or reader permissions.

`authority` contains exactly `pubkey` and `relay_url`. The key identifies the
hosting service. The URL is its exact canonical Nostr WebSocket endpoint.
`read_relays` contains distinct canonical WebSocket URLs and MUST NOT contain
the authority URL. Neither being listed as a reader nor possessing a copy of
history grants hosting authority or permission to receive private content.

URLs MUST be absolute, have a host, and contain no userinfo or fragment. Public
registrar URLs MUST use `https` and public relay URLs MUST use `wss`. Explicit
local deployment policy MAY allow `http` / `ws` endpoints. Canonical URLs use
lowercase scheme and DNS host, omit default ports, and include `/` for an empty
path. Other path and query bytes are preserved; authority-bearing comparisons
MUST use exact canonical URL strings, including session delegation checks.

The request MUST have `created_at <= expires_at <= created_at + 300`.
Registration requires `revision = 1`, `previous = null`, `object_id = null`,
`status = active`, and the requester in `controllers`. Its namespace and
canonical name MUST match the event's binding identifier.

The immutable fields on later revisions are `namespace_id`, `name`,
`object_type`, `object_id`, and `profile`. Updates carry the complete resulting
binding, not an implicit merge or patch. The controller list used to authorize
an update is the preceding committed list, never the proposed list.

### 5.2 Registrar Commit: `naming.binding`

A committed binding is signed by the namespace registrar. Its body contains
exactly:

| Field | Type | Meaning |
|---|---|---|
| `version` | integer | Exactly `1` |
| `request` | object | The complete signed `naming.change` event |
| `object_id` | string | Assigned target object identifier |

Its binding identifier MUST equal the request's binding identifier. Its
`created_at` MUST be within the request's validity interval. At revision 1,
`object_id` MUST be derived from `request.id` as in [Binding and Target Identities](#spec-binding-and-target-identities); on later
revisions it MUST equal both the preceding committed target and the request's
`object_id`. The embedded request supplies all remaining binding fields.

On an update the commit timestamp MUST NOT precede its predecessor's timestamp.
The timestamp does not otherwise determine revision order.

The commit MUST contain exactly one `e` tag referencing `request.id`.
Revision order comes from the signed request's `revision` and `previous`,
not relay delivery order, a timestamp contest, or event-ID ordering. Different
valid commits with the same predecessor or revision are a conflict, not a
choice for a deterministic last-writer-wins rule.

### 5.3 Current-Head Proof: `naming.resolution`

A lookup proof is signed by the namespace registrar. Its body contains exactly:

| Field | Type | Meaning |
|---|---|---|
| `version` | integer | Exactly `1` |
| `namespace_id` | string | Queried namespace |
| `name` | string | Queried canonical name |
| `nonce` | string | The requester's unpredictable 32-byte lowercase hex nonce |
| `head` | string or null | Current committed binding event ID; null only when never registered |
| `revision` | integer | Head revision; zero only when `head` is null |
| `expires_at` | integer | Exclusive proof expiry in Unix seconds |

The proof's binding identifier MUST match the namespace and name.
`created_at < expires_at <= created_at + 60` is required. A consumer MUST bind
the nonce to its outstanding lookup, reject a `created_at` later than
`local_now + 2 * epsilon` (the clock-error bound in [Suspension, Transfer, and Retirement](#spec-suspension-transfer-and-retirement)), reject expired
proofs under that section's conservative expiry rule, and consume each nonce
once. A cached proof MAY remain usable until expiry;
its signed nonce does not permit answering another fresh lookup with it.

This attests to the head when the registrar serialized the lookup, not to a
reservation or an assertion that no later commit can occur. A consumer MUST
NOT infer current absence from an empty NIP-01 query, HTTP 404, or a missing
record on a replica. Only a verified fresh null-head proof reports absence.

<a name="spec-registrar-transactions-and-durability"></a>
<a name="6-registrar-transactions-and-durability"></a>

## 6. Registrar Transactions and Durability

The registrar MUST serialize commits and head lookups against one durable
namespace state. After validating an incoming signed request, it MUST first
check for a previously committed result for that exact event ID and return
that result if present. For a new change, it MUST atomically:

1. Verify the request and selected namespace's normalization and profile.
2. Check expiry at the actual commit time and enforce registration policy.
3. Compare `previous` and `revision` with the current committed binding.
4. Verify the requesting key against the prior controller list, or the initial
   registration rule, and validate the application profile's transition.
5. Persist the signed commit, history, reservation, and idempotency result
   before reporting success or serving the new head.

Two concurrent registrations of the same canonical name MUST yield at most one
successful registration. A request with a stale predecessor MUST fail without
changing the binding. A request signed by a newly proposed controller who is
not a current controller MUST fail. An arbitrary registrar-signed reassignment
without the authorized embedded request is not a valid successor.

Repeating the identical signed request MUST return its original commit, even
after request expiry or a later update, without producing another revision.
That historical success MUST NOT be represented as proof that it is still the
current head. If a response is lost, the caller MUST retry the same signed
request or resolve the head; it MUST NOT assume that the operation failed.

A registrar MUST preserve registration reservations, committed histories,
idempotency results, and outstanding proof expiry information across restarts.
It MUST NOT resume from a backup that can forget acknowledged commits or
unexpired proofs. When complete recovery cannot be established, it MUST stop
committing and issuing current-head proofs rather than reset the namespace.

Generic relay storage or NIP-77 synchronization MAY preserve copies of these
events. They do not execute registrar transactions and MUST NOT independently
accept new registrations or act as a registrar after a timeout. Moving the
registrar process in version 1 requires fencing the old process and recovering
its complete durable state with the same key; there is no automatic election.

<a name="spec-suspension-transfer-and-retirement"></a>
<a name="7-suspension-transfer-and-retirement"></a>

## 7. Suspension, Transfer, and Retirement

The initial state is `active`. The allowed transitions are:

| From | To | Conditions |
|---|---|---|
| active | active | Controllers or read sources may change; authority and `profile_data` stay identical |
| active | suspended | Same authority and `profile_data`; stop authoritative writes |
| active | retired | Same authority and `profile_data`; permanently reserve and retire the binding |
| suspended | suspended | Same authority and `profile_data`; controller/read-source changes only |
| suspended | active | Planned activation or hosting transfer after the requirements below |
| suspended | retired | Permanently reserve and retire the binding |
| retired | any | Forbidden in version 1 |

Every transition still requires an authorized request and matching predecessor.
While suspended or retired, resolvers MUST return that status without an active
write route. An application tombstone does not automatically retire a naming
binding; the application's lifecycle and this registration lifecycle differ.

Every active hosting service MUST possess a verified, unexpired current-head
proof for its binding and match the committed authority key and URL. It MUST
stop accepting authoritative writes when the proof expires, reports suspension
or retirement, or selects another authority. Frontends MUST obey the same rule
when sending authoritative writes. A stale cached route is insufficient.

Committing suspension immediately changes newly resolved routes. Previously
issued active proofs may remain usable until expiry; the suspension receipt
alone MUST NOT be interpreted as proof that the old host has already stopped.

After committing suspension or retirement, the registrar MUST stop issuing
active proofs for that binding. Before reactivation at any hosting endpoint,
it MUST wait until all proofs issued for the preceding active assignment have
expired, including the deployment's configured maximum clock uncertainty.
The deployment MUST configure an upper bound `epsilon` in seconds on each
participant's absolute clock error. A host or frontend may use a proof only
while `local_now + epsilon < expires_at`; the registrar may reactivate only
when `local_now - epsilon >= maximum_pre_suspension_expiry`. A participant
that cannot maintain that bound MUST stop authority-bearing operations.
The registrar MUST persist the maximum issued expiry before
returning each proof. Restart MUST NOT shorten this waiting interval.

After this interval, the source is fenced by the expiry requirement. The
destination MUST recover the final accepted application history, preserve the
target identity and application permissions, and satisfy the application
profile's activation checks before the registrar accepts reactivation. An
unrecoverable source, unknown final state, or inability to establish fencing
MUST leave the binding suspended. This version specifies planned moves, not
automatic disaster recovery or active-active hosting.

Existing authenticated sessions MUST NOT carry old endpoint-specific grants
to the new endpoint. Applications MUST establish fresh sessions or grants for
the newly resolved authority. The overlap waiting rule prevents conforming
hosts from simultaneously accepting writes under old and new assignments; it
does not constrain malicious hosts that ignore the protocol.

<a name="spec-registrar-operations"></a>
<a name="8-registrar-operations"></a>

## 8. Registrar Operations

### 8.1 Transport and Envelope

The registrar accepts HTTP POST at
`<registrar_url>/.well-known/overnet/naming/v1`, where the configured base URL
has no query and any trailing slash is removed before appending this path.
The request and response bodies are single UTF-8 JSON objects using the
[program protocol's request/response envelopes](programs/protocol.md#spec-message-model).
HTTP carries the JSON directly, without the stream length prefix, program
handshake, or runtime permissions. The media type is `application/json`.

Well-formed operation responses use HTTP 200 even when `ok` is false. Transport
failures, size limits, rate limits, and HTTP errors convey no naming verdict.
Responses MUST carry the request `id`. Implementations MUST bound message size
and work; exceeding those bounds MUST NOT produce `not_found` or truncate a
history into an apparently complete proof.

Binding records expose names, controller keys, and hosting locations to their
readers. This version provides no encrypted directory or global enumeration
operation. An operator MAY restrict lookup access; a policy-hidden record MUST
produce a denial, not a null-head proof. A resolver maps inaccessible evidence
to `unavailable` rather than asserting that the name is free.

### 8.2 `naming.resolve`

Parameters are exactly `namespace_id`, canonical `name`, and `nonce` as defined
above. A successful result contains exactly:

- `proof`: one complete signed `naming.resolution` event;
- `history`: the complete committed chain, in increasing revision order, from
  registration through the signed head, or an empty array for a null head.

The registrar MUST read the head and generate the proof at one serialized
lookup point. Evidence in `history` MUST match that head. Returning a proof for
an old registration as the current head is forbidden.

Version 1 always returns the complete chain. Later versions may define verified
checkpoints or incremental proofs. An implementation unable to return or
verify a complete chain MUST report unavailability, never accept a partial
chain as a new registration.

### 8.3 `naming.commit`

Parameters contain exactly `request`, the complete signed `naming.change`
event. A successful result contains exactly `commit`, the complete signed
`naming.binding` event produced by [Registrar Transactions and Durability](#spec-registrar-transactions-and-durability). Clients MUST verify the returned
commit and its correspondence to their request. They MUST resolve a fresh
head before using a returned assignment as an active route.

### 8.4 Errors

Malformed envelopes use the applicable `protocol.*` codes. Operation errors
use this vocabulary:

| Code | Meaning |
|---|---|
| `naming.invalid_record` | Invalid signature, structure, canonical form, or cross-field relationship |
| `naming.untrusted` | Namespace is not selected or signer is not the selected authority |
| `naming.unsupported` | Normalization or application binding profile is unsupported |
| `naming.policy_denied` | Registration or resource policy rejects the operation |
| `naming.unauthorized` | Requesting key lacks the required binding or application authority |
| `naming.conflict` | Name is already reserved, predecessor is stale, or conflicting valid histories are observed |
| `naming.expired` | A new commit's request has expired |
| `naming.transition_denied` | A forbidden transition or incomplete transfer/fencing condition |
| `naming.unavailable` | Complete current state, durable recovery, or required service cannot be established |

An error response is not a signed proof of absence. In particular,
`naming.policy_denied` MUST NOT be interpreted as name availability.

<a name="spec-consumer-resolution-and-caching"></a>
<a name="9-consumer-resolution-and-caching"></a>

## 9. Consumer Resolution and Caching

A resolver MUST perform these steps before exposing an active route:

1. Select the locally trusted namespace and normalize the requested name.
2. Make a fresh nonce-bound lookup at the configured registrar, subject to
   permitted reuse of an unexpired previously verified result.
3. Verify the proof and complete history: all signatures and binding IDs, the
   registration constraints, every predecessor/revision, controller
   authorization, immutable field, and application-profile transition.
4. Require the proof to identify the last verified commit and matching revision.
5. Compare with all locally retained verified heads and conflict evidence.
6. Return the verified target, status, authority, and proof expiry.

Historical change requests are checked against their commit time, not current
lookup time; their later expiry does not invalidate a committed registration.
Operational facts such as registrar serialization, past clock bounds, fencing,
and destination provisioning are guaranteed by the trusted registrar/host
roles, not independently proven by the binding signatures. A resolver verifies
the recorded authorization and legal state transitions; it MUST NOT claim to
have cryptographically established those unrecorded operational facts.

The resolver MUST durably retain the highest verified revision and its event
ID for each observed binding before using its authority. A higher head MUST
descend from the retained head. A lower head, a null head for a previously
registered name, different valid commits at one revision, or valid successor
branches from one predecessor MUST produce `conflict`. Forged or incorrectly
signed records MUST NOT create conflict evidence or poison retained heads.

Unrelated forged records from an evidence source MUST be ignored rather than
used to invalidate an otherwise complete verified resolution. If an event
needed to verify the selected proof or chain is forged, that resolution is
`invalid`. An absent required predecessor is `unavailable`.

Conflict evidence MUST survive process restart. Version 1 does not automatically
select a winning branch or silently clear a conflict when one branch vanishes.
Recovery requires an explicit trust/recovery decision outside this profile.
Loss of local checkpoints weakens rollback detection and MUST NOT be presented
as continuous verification. Fresh signed proofs cannot expose a registrar's
equivocation that the consumer has never observed.

Consumers expose these semantic outcomes:

| Outcome | Meaning and permitted use |
|---|---|
| `resolved` | Complete verified active assignment with an unexpired proof; may route |
| `not_found` | Verified fresh null-head proof and no prior registration; may attempt atomic registration |
| `suspended` | Verified current suspension; no active write route |
| `retired` | Verified current permanent reservation; no creation or active write route |
| `untrusted` | No selected trust anchor; no authoritative conclusion |
| `unsupported` | Unknown normalization or binding profile; no authoritative conclusion |
| `invalid` | Invalid supplied evidence; no authoritative conclusion |
| `conflict` | Verified history conflicts with itself or retained evidence; no active write route |
| `unavailable` | Fresh complete evidence could not be obtained, including expiry or transport failure |

Cached historical data MAY be displayed with its stale status. It MUST NOT
authorize registration, hosting, or administrative writes after proof expiry.
Applications MUST NOT fall back from a failed lookup to an unrelated relay,
an independently created local channel, or a same-label namespace.

<a name="spec-irc-binding-ircnamingnip29v1"></a>
<a name="10-irc-binding-ircnamingnip29v1"></a>

## 10. IRC Binding: `irc.naming.nip29.v1`

This optional binding supplements the
[IRC authoritative profile](adapters/irc.md#spec-optional-nip-29-backed-authoritative-moderated-channel-profile).
It requires `irc-rfc1459-v1`, `object_type = chat.channel`, and this exact
profile identifier. `profile_data` contains exactly:

| Field | Type | Meaning |
|---|---|---|
| `network` | string | Nonempty IRC network label, immutable for this binding |
| `group_id` | string | Stable NIP-29 group identifier, immutable for this binding |
| `bootstrap_pubkey` | string | Registration requester's key; immutable initial operator identity |

A namespace presented as one IRC network MUST have one operator-configured
`irc_network` label, immutable in version 1. Its registrar MUST reject registrations with a different
`profile_data.network`, and a frontend MUST verify that label against its
configured IRC view before routing. A matching label alone still does not
establish namespace identity. The label MUST be 1 to 255 UTF-8 bytes and
contain no ASCII control character, space, slash, or colon.

At registration, `group_id` MUST be the deterministic value defined in
[Channel-to-Group Binding](adapters/irc.md#spec-channel-to-group-binding), using `network`
and the canonical channel name. That section defines the exact byte encoding.
`bootstrap_pubkey` MUST equal the registration request's signing pubkey. The
group ID is interpreted within the namespace binding and assigned authority;
equal group strings at other relays do not establish shared ownership.

A hosting service using this binding MUST implement NIP-29 authority for the
assigned group, authenticate its public endpoint with transport security,
and use `authority.pubkey` as its authoritative snapshot identity. An explicitly
allowed local plaintext endpoint relies on the configured local trust boundary
and MUST NOT be presented as cryptographically authenticated transport. Merely
receiving a claimed key in relay metadata is not proof of endpoint identity.
Snapshot signatures MUST be checked against the assigned key. No automatic
addition of a different snapshot signer is permitted in version 1.

An active authority MUST NOT serve the same protocol-local `group_id` for two
different target object IDs. It MUST reject an activation with that collision;
the registrar MUST establish destination acceptance before committing an
initial assignment or reactivation. This version defines that acceptance as
an operator-coordinated provisioning prerequisite, not an automatic allocation
protocol. It MUST be bound to the exact proposed request and destination, not
inferred from a generic healthy listener. Different namespaces MAY choose
different hosting endpoints when their local group IDs collide.

Provisioning prepares a destination to serve the proposed assignment only if
it commits. It does not permit serving the group or seeding its operator before
the host has verified the resulting current binding and proof. Failed
registration attempts MUST NOT modify the winning group's application state.

First `JOIN` may request namespace registration only after `not_found` and
with a complete controller-signed `naming.change`. An authenticated connection
or session grant alone is insufficient. If the client cannot supply that
request, the frontend MUST report that registration is required without
creating a substitute local channel or signing as the user. Browser binding
version 1 therefore uses names provisioned through controller-capable tooling;
see [Named-Channel Provisioning in Version 1](user-agent.md#spec-named-channel-provisioning-in-version-1).
The registrar's atomic result decides who registered the name. Before a new empty
group accepts its initial operator grant or creation metadata, the authority
MUST verify the committed binding and require the effective delegated actor
to equal `bootstrap_pubkey`. Another user's earlier arrival at the relay MUST
NOT grant them ownership. Existing static group contents MUST NOT be silently
adopted as a new registration.

`controllers` govern naming and hosting changes. NIP-29 roles govern channel
membership and moderation. Granting `irc.operator` MUST NOT implicitly add a
binding controller; changing controllers MUST NOT implicitly rewrite NIP-29
roles. Hosting moves preserve those roles. For planned moves, the destination
MUST import the final fenced source history and verify equivalent metadata,
durable membership, roles, and tombstones before activation. A new empty group
is not an acceptable replacement. Fresh session grants MUST use the exact new
authority URL and the normal IRC authentication scope.

Historical snapshots and delegated events MUST be verified in their original
accepted authority context, using the binding history and source's final
accepted state. Import is an explicit recovery operation: replaying old grants
as new live writes at a different URL is not a migration protocol. Historical
signatures and actor attribution MUST be preserved.

Frontends MUST retain `(namespace_id, object_id)` internally and use the
assigned target `object_id` for emitted `chat.channel` object references in
this binding. Existing IRC `network`, channel display, and provenance origin
fields remain presentational/source context; they MUST NOT override the
resolved identity. Legacy `irc:<network>:<channel>` objects remain legacy
objects unless an explicit migration preserves their provenance and binding.

Distinct active frontends for one channel MUST resolve the same namespace and
target and use the assigned authority. Their client-facing server names MAY
differ. `group_host` and a matching network label alone are insufficient to
join this shared namespace. Static deployments that do not implement this
binding retain the existing IRC behavior and MUST NOT advertise this profile.

Naming support does not imply that `overnet.emit_event` publishes ordinary
messages to an external relay, that chat history is persistent, or that two
frontends exchange messages. Implementations MUST advertise and test those
delivery and storage capabilities separately. Replication of private or
restricted content still requires its application's authorization rules.

## 11. Conformance and Fixtures

An implementation MUST identify its supported roles: `registrar`, `resolver`,
or `host`. A generic relay, an event decoder, or a static IRC authority MUST
NOT claim this profile merely because it can store its events.

A registrar conforms by implementing [Namespace Identity and Trust](#spec-namespace-identity-and-trust) through [Registrar Operations](#spec-registrar-operations) and the profiles it
accepts. A resolver conforms by verifying the records and implementing [Consumer Resolution and Caching](#spec-consumer-resolution-and-caching) and the profiles it resolves. A host conforms by enforcing current authority,
expiry/fencing, provisioning, and its application binding. A namespace-aware
IRC deployment needs all three roles, possibly in separate processes.

[Naming fixtures](../fixtures/naming/README.md) specify normalization,
registration, resolution, and transition cases for downstream implementations.
They include semantic projections; they do not excuse signature verification
on real wire events. The repository's fixture validator checks JSON structure;
executable cryptographic and state-machine conformance belongs to the reference
implementation work that follows this specification.

## 12. Deferred Work

- Registrar key rotation, delegated registrar keys, and recovery of lost keys.
- Consensus-backed registrar and hosting implementations and automatic failover.
- Signed automatic destination-provisioning and application-state handoff protocols.
- Controller thresholds, recovery policies, and explicit dispute procedures.
- Renaming, aliases, name reclamation, private directories, and namespace search.
- Pagination, verified checkpoints, batched lookup, and longer-lived authority leases.
- Cross-frontend message transport, retained history, replica admission, and storage guarantees.

These features MUST NOT be inferred from a version 1 capability advertisement.
