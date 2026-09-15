# Overnet Specification Status

## Current State

The Overnet specification family is in active draft development.

### Specification Audit Corrections (2026-09-15)

The spec-only audit corrections tighten removal scope, live grant expiry,
native caller identity, authoritative replay ordering, safe IRC serialization,
and JSON/reference validation. Presence snapshots now use regular kind `7800`
events; topics retain kind `37800`. Object reads require an explicit author.
Authority records use a distinct `urn:overnet:adapter-authority:` identifier,
and IRC channel/DM identifiers use RFC1459-folded names. Dynamic group IDs now
have an exact shared construction. Browser v1 explicitly requires
pre-provisioned names when using the naming profile.

These are draft interoperability changes, not an implementation-status claim.
The [audit regression scenarios](../fixtures/audit/README.md) track each finding.
Implementers must coordinate deployment of the changed kinds, IDs, and
object-read request shape; old signed events MUST NOT be edited or silently
reinterpreted under new identifiers. Any migration must retain verified legacy
history in an explicit legacy context and publish newly signed records where
needed. Deployments MUST NOT silently merge distinct old objects merely because
their labels now fold alike. Legacy presence snapshots cannot recover a topic
already discarded by replaceable storage; a fresh topic observation is needed.

The dated implementation notes below are historical observations. This audit
did not re-verify implementation conformance.

### Browser Client and Embedded Agent (2026-09-11)

The [Authentication Specification](auth.md) now permits an agent hosted inside
a trusted browser extension as well as a separate local process. Native socket
transport is a binding, not a requirement for every agent. The shared rules now
also cover identity creation/import, encrypted agent-managed storage, unlocking,
backup/restore, and durable identity and trust state across restarts.

The [User Agent draft](user-agent.md) defines browser binding version 1:
`provider.info`, `authenticate`, and `cancel`. It preserves the existing shared
challenge and signed result objects, and the initial browser integration's
string error field, while adding machine-readable error codes. It defines caller
isolation, trusted interaction, cancellation, timeouts, and restart behavior.
Local session handles and administrative operations remain private to the agent.

The local `overnet-client` implementation now hosts a TypeScript agent in the
Firefox extension. It implements encrypted identity storage and backup/restore,
local locking, remembered approvals, and the public browser binding. An isolated
Firefox check completed authentication and IRC registration against debserver
using the existing Kiwi plugin, without native messaging. A separate SDK sign-in
example verified responses at its service and exercised independent origins,
denial, remembered access, and browser restart with a locked identity.

This is the first browser implementation, not full native-agent IPC or Overnet
core conformance. Service trust remains provisional; existing pins that cannot
be satisfied are rejected. Signed Firefox distribution and other browser targets
remain release work. The previous Perl agent and connector remain available for
native clients and migration. Repository organization, TypeScript, and the
choice of Nostr library are implementation decisions, not protocol rules.

### Persistent IRC Nickname Ownership (2026-09-11)

The [IRC specification](adapters/irc.md#13131-optional-persistent-nickname-ownership)
now defines optional persistent nickname ownership within one configured IRC
network. `NickServ REGISTER` and `DROP` use the connection's authenticated
identity key, with no nickname password. Claims survive disconnects and restarts;
SASL completes before a pending claimed nickname is admitted. The rules also
cover case folding, atomic claims, owner-only release, and identity changes.

This is an implementation target, not a feature of the currently deployed IRC
server. It does not extend the naming specification's hosted-channel binding
or give nicknames global identity semantics.

### Shared Authentication (2026-09-10)

The [Authentication Specification](auth.md#95-shared-service-challenge-and-response)
now owns the shared challenge/response, optional session grants, and grant
verification rules extracted from IRC. The local auth-agent API remains in the
same document. IRC defines its commands, SASL framing, scope values, and
application authorization while reusing the shared exchange. Event kinds, tags,
and payload fields are preserved; other application bindings can reuse them.

### User Agent Draft (2026-09-10)

The initial draft proposed a browser binding to the existing authentication
agent. The 2026-09-11 update above defines the first public binding and permits an
embedded agent. Authentication, approval, delegation, and session semantics
remain defined in [auth.md](auth.md).

### Naming and Hosting Authority Draft (2026-09-05)

The [Naming and Hosting Authority Specification](naming.md) now defines an
optional first version of shared namespace registration and routing authority:

- unique canonical names within an explicitly trusted namespace;
- one active registrar per namespace, with durable atomic registration;
- immutable target identity and signed, controller-authorized binding history;
- fresh signed lookup proofs, explicit absence, and conflict/rollback handling;
- one active host per object and planned suspension/transfer rules;
- optional runtime service methods and the `irc.naming.nip29.v1` binding;
- body schemas and semantic conformance fixtures.

The core reference library now includes signed naming-record and complete-history
verification, the IRC binding's recorded constraints, fresh-proof checks, and a
verification wrapper with single-use nonces and required persistence callbacks.
Its tests execute the normalization and resolution scenarios with real signed
events, including rollback and conflict retention across restart. This is not
full naming-profile conformance: network resolution, durable backend integration,
registrar transactions, and relay/IRC adoption remain follow-up work. Current
static IRC deployments retain their existing profile and do not acquire shared
namespace guarantees automatically.

The [initial home namespace operating policy](operations/home-namespace.md)
records ownership, admission, hosting approval, dispute handling, and recovery
responsibilities for the first LAN deployment. It does not enable naming support
or change the protocol's authorization rules.

Automatic failover, registrar key rotation, multi-writer operation, and complete
message distribution and storage remain outside this version. The older
component inventory below describes earlier checkpoints and is not a complete
implementation-status matrix for this new profile.

At the earlier implementation checkpoint, the project had:

- a materially specified core event model
- a shared core fixture corpus
- a working core validator/reference implementation in the sibling `core-perl` repository
- a first companion adapter specification for IRC
- a first draft companion specification for the Overnet Program Runtime
- a first draft companion specification for the Overnet Program Protocol
- a first draft companion specification for Overnet Program Services
- a draft companion specification for shared Overnet authentication and the local agent
- an initial auth-agent fixture set covering authorize, renewal, pinning, and IRC bridge equivalence
- a working IRC adapter implementation in the sibling `adapter-irc-perl` repository

That checkpoint also distinguished between:

- adapter specifications, which define source-system mapping semantics
- Overnet programs, which are runnable implementations of the core and any companion specifications they support

This is still pre-stable work. The documents are useful for implementation and review, but they should not yet be treated as frozen interoperability standards.

## Areas with Defined Draft Rules

The following areas have concrete draft rules and fixture coverage, while
implementation conformance remains a separate question:

- core event envelope structure
- provenance requirements for native and adapted data
- required object tags and duplicate-tag handling
- state-event requirements for kind `37800`
- removal semantics
- baseline delegation semantics for removal
- general adapter fidelity principles
- first-pass IRC mapping semantics for observed IRC events
- first-pass Overnet Program Runtime architecture
- first-pass Overnet Program Protocol framing and envelope rules
- first-pass Overnet Program service method definitions
- first-pass auth-agent trust and session semantics

These areas may still change. Fixture coverage does not by itself establish
security, interoperability, or implementation conformance.

## Current Specification Coverage

### Core

The core currently defines and/or constrains:

- event kinds `7800`, `37800`, and `7801`
- required Overnet tags
- JSON `content` envelope with `provenance` and `body`
- native versus adapted provenance
- removal structure and baseline authorization
- narrow delegation semantics for delegated removal

### IRC Adapter

The IRC adapter specification currently covers:

- channel `PRIVMSG`
- channel `NOTICE`
- direct-message `PRIVMSG`
- direct-message `NOTICE`
- channel `TOPIC`
- channel `JOIN`
- channel `PART`
- channel-context `QUIT`
- channel `KICK`
- network-scoped `NICK`
- channel `MODE` as an observed raw mode-change event
- optional identity enrichment fields

The observational mapping preserves source IRC semantics. Separate optional
sections now define presence snapshots, authoritative NIP-29 membership and
moderation, server presentation, session delegation, and persistent nickname
ownership. The naming companion adds optional hosted-channel registration and
transfer. Claiming the observational baseline does not imply those profiles.

The project now has initial draft runtime, protocol, and services specifications for Overnet programs, but they should still be treated as early design work rather than stable execution standards.

## What Is Not Stable Yet

The following areas should still be treated as open design territory:

- broader application profile semantics
- additional adapter families
- storage/replication profiles
- richer authority and moderation models
- deployment validation of the specified presence and authoritative recovery rules
- mature and implementation-tested service-level semantics for Overnet program APIs
- mature and implementation-tested auth-agent semantics, service identity discovery, and cross-program session UX
- relay/query capability details beyond the current baseline
- user-scoped IRC mode mapping
- cross-implementation conformance of the specified IRC privilege and membership rules
- IRC write-back and synchronization behavior

## Near-Term Direction

The most likely near-term work is one or more of:

- coordinating draft wire-format migrations and explicit compatibility boundaries
- implementing and testing the corrected authorization, ordering, and state rules
- extending Overnet core only where the adapter and implementation work expose real gaps
- choosing the next major proof-point after IRC

## Interpretation Guidance

When the core and a companion adapter spec interact, use this priority:

1. the Overnet core remains authoritative for shared protocol rules
2. the adapter specification is authoritative for source-system-specific mapping rules
3. the fixtures define the concrete conformance target under the current draft

If an implementation and a companion specification disagree, the implementation should be corrected rather than silently becoming the de facto specification.
