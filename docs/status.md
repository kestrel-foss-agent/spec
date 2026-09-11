# Overnet Specification Status

## Current State

The Overnet specification family is in active draft development.

### Shared Authentication (2026-09-10)

The [Authentication Specification](auth.md#95-shared-service-challenge-and-response)
now owns the shared challenge/response, optional session grants, and grant
verification rules extracted from IRC. The local auth-agent API remains in the
same document. IRC defines its commands, SASL framing, scope values, and
application authorization while reusing the shared exchange. Event kinds, tags,
and payload fields are preserved; other application bindings can reuse them.

### User Agent Draft (2026-09-10)

The [User Agent draft](user-agent.md) proposes a small browser binding to the
existing authentication agent. Authentication, approval, delegation, and session
semantics remain defined in [auth.md](auth.md).

The new work is identifying the calling web application, keeping agent
interaction trusted, and restricting each application to its own requests and
sessions. The exact binding remains a design target. The first implementation
test is an existing IRC interface and an unrelated application working in the
same browser, including reopening after a reboot.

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

At the current checkpoint, the project has:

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

At this checkpoint, the specification also distinguishes between:

- adapter specifications, which define source-system mapping semantics
- Overnet programs, which are runnable implementations of the core and any companion specifications they support

This is still pre-stable work. The documents are useful for implementation and review, but they should not yet be treated as frozen interoperability standards.

## What Is Relatively Solid

The following areas are now comparatively mature for this stage:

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

These areas may still change, but they are now backed by fixtures and implementation pressure rather than only abstract design.

## What Exists Today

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

The IRC adapter is deliberately preserving observed IRC semantics rather than defining derived state or native Overnet moderation semantics.

The project now has initial draft runtime, protocol, and services specifications for Overnet programs, but they should still be treated as early design work rather than stable execution standards.

## What Is Not Stable Yet

The following areas should still be treated as open design territory:

- broader application profile semantics
- additional adapter families
- storage/replication profiles
- richer authority and moderation models
- derived state from adapted event streams
- mature and implementation-tested service-level semantics for Overnet program APIs
- mature and implementation-tested auth-agent semantics, service identity discovery, and cross-program session UX
- relay/query capability details beyond the current baseline
- user-scoped IRC mode mapping
- derived IRC channel privilege or membership state
- IRC write-back and synchronization behavior

## Near-Term Direction

The most likely near-term work is one or more of:

- stabilizing docs and repo boundaries across the current repositories
- deciding whether IRC should remain observation-focused or start deriving richer state
- extending Overnet core only where the adapter and implementation work expose real gaps
- choosing the next major proof-point after IRC

## Interpretation Guidance

When the core and a companion adapter spec interact, use this priority:

1. the Overnet core remains authoritative for shared protocol rules
2. the adapter specification is authoritative for source-system-specific mapping rules
3. the fixtures define the concrete conformance target under the current draft

If an implementation and a companion specification disagree, the implementation should be corrected rather than silently becoming the de facto specification.
