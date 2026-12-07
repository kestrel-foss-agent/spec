# Overnet Program Runtime: Live Handoff

This is a working draft companion to the [Program Runtime](runtime.md).
Live handoff is optional. The baseline runtime protocol, lifecycle,
and program-owned networking remain unchanged.

## Scope

Live handoff replaces an opted-in program on a healthy host while the
runtime keeps serving the same network endpoint and retains established
client connections. An update is explicit; the handoff is automatic.
The operator does not need to drive individual handoff steps. This
document does not define an operator interface, deployment format,
worker control messages, or how the runtime itself is upgraded.

A *client session* here is a connection, or a logical session on a
connection, managed by the runtime. It is not the [runtime
session](runtime.md#spec-session) between the runtime and one program
instance. The runtime holds the client transport outside the replaceable
program, and the program supplies the application state needed to resume
processing that session. A program that owns its transport or cannot
resume its state cannot claim this guarantee simply because its listener
can be reopened.

## Handoff

1. **Prepare.** The runtime starts and initializes a candidate instance
   without changing the serving instance. Before quiescing the old instance,
   it verifies that both versions opt in to handoff and that the candidate
   is ready to stage state in a compatible format. The state format and
   compatibility check may be implementation-defined, but missing support
   or an unknown format MUST be treated as incompatible.
2. **Quiesce.** At a bounded request or other documented work boundary,
   the runtime stops dispatching to the old instance and allows work it
   has already dispatched to settle before capturing transferable state.
   Settled work must be reflected in the captured state, and any resulting
   output still awaiting delivery must be retained in sequence. The old
   instance MUST NOT process further work or change that state while it
   is staged. The runtime retains the connections and preserves any
   complete admitted work awaiting dispatch. It MAY
   apply normal admission limits and backpressure, but MUST NOT drop a
   connection or silently discard admitted work to complete an update.
3. **Stage and switch.** The candidate validates and stages the required
   state without becoming a serving instance. Only after the candidate
   can continue from the boundary does the runtime switch dispatch
   ownership and release waiting work in the original per-session order.
   Only one generation may process live work or commit associated effects
   for the same sessions and shared writable state. New connections are
   accepted within the same admission limits during the update; their
   work may wait briefly at the switch boundary without requiring a retry
   or reconnect. Retire the old instance using normal orderly shutdown.

The runtime MUST use one monotonic deadline for the attempt; the switch
must occur strictly before it. A handoff MUST NOT proceed across work
with an uncertain outcome and MUST NOT replay pending requests across
generations. The runtime MUST bound retained work by count or size and
limit a service's writable state to one handoff attempt at a time.
When admission limits are reached, it may backpressure or reject work not
yet admitted under the normal service policy, or abort the handoff.
Only per-session ordering is guaranteed unless the application provides
stronger ordering. This is not an availability guarantee under overload
or an exactly-once guarantee across host or worker crashes.

## Failure and authority

If the candidate cannot start, rejects or cannot restore state, or misses
the deadline before ownership changes, the runtime MUST leave or return
dispatch to the old instance and preserve admitted work and connections.
It MUST report that the handoff failed instead of silently restarting
the service. The result MUST distinguish the serving version from the
attempted version and distinguish a successful switch from a failure
before it. After a switch, reactivating the old version is a new handoff
and is only safe if it can accept the current state.

State is application-defined data, not a grant of authority. Transfers
MUST be scoped to the service and authorized instances, bounded in size,
and checked before use. The runtime MUST reject malformed, incompatible,
or oversized state before switching. A candidate MUST NOT serve clients,
publish effects, or bypass runtime validation or permission checks
before it owns dispatch. Retained client sessions MUST NOT acquire broader authority
from the update. A state transfer MUST NOT grant reusable instance
secrets or handles to the candidate.

## Conformance scenarios

Tests SHOULD depend only on a synthetic stateful program, not any
application protocol. Verify that:

- An existing connection continues during a successful switch and a new
  connection joins during the update. Numbered requests and application
  state counters show which generation served each request, with no loss,
  duplication, or state reset.
- Deterministic checkpoints put requests on both sides of the dispatch
  boundary. An unresolved request delays the switch without being
  duplicated; admission saturation bounds the queue without losing
  admitted work. Simultaneous updates cannot produce two serving versions.
- Unready or exited candidates, missing capability, malformed or
  incompatible state, and reaching the deadline before the switch leave
  the old generation serving. No case silently degrades into a restart.
- A failure after the switch does not cause an automatic replay or
  reactivation of an older version with incompatible state.
