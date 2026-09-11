# Overnet User Agent Draft

Initial design draft, 2026-09-10.

## 1. Purpose

A person should be able to install an Overnet browser, open an application link,
approve access, and start using the application. Reopening it after a reboot
should not require a terminal, configuration edits, or manually starting helpers.

The browser provides an existing web engine and a connection to the local
authentication agent. Applications supply their own interfaces and communicate
with their services using the relevant protocols.

An independently developed application using supported protocols should work
without a browser update or inclusion in a browser-maintained client list.
The browser is optional; other browsers, integrations, and native clients can
use the same published contracts.

## 2. What We Already Have

The [Authentication Specification](auth.md) defines:

- local identities, private-key isolation, and secret backends;
- service identity, trust, and pinning;
- understandable approval and reusable policy;
- shared service challenge/response and optional session delegation;
- scoped authentication requests, signed artifacts, session handles, renewal,
  and local revocation.

Those rules remain authoritative. This document does not define another
authentication system, permission model, or session protocol.

The [IRC companion](adapters/irc.md) carries the shared authentication exchange
through IRC commands and SASL. Other applications can bind the same exchange to
their protocols. A service can hold its own delegated session key while the
user's identity key stays in the local agent; sign-in does not require delegation.

The [program runtime and services](programs/runtime.md) remain available to
implementations that need them. Hosting a web interface does not require
exposing the entire runtime to it.

## 3. The Missing Piece: A Browser Binding

The auth agent currently accepts requests from local programs and bridges.
A web application needs a safe way to make those same requests.

The proposed addition is a small browser binding to the existing
`sessions.authorize`, `sessions.renew`, and `sessions.revoke` operations.
It preserves their request semantics, results, and errors. Exact JavaScript
names and transport details should be settled through a small working trial.

The browser binding needs to do five things:

1. **Identify the calling application.** The browser establishes the caller from
   its actual origin and local user profile. A page cannot choose another
   application's `program_id` or inherit a shared browser-wide approval. The
   mapping into agent policy must be defined before exposing this binding.
   Different paths or display names on one origin are not separate identities.
2. **Keep approval trusted.** Identity selection, unlocking, and approval belong
   to the agent's trusted interaction path. The browser may provide that UI, but
   application content cannot approve itself or alter the decision.
3. **Expose only the necessary operations.** A page cannot access raw keys, the
   local IPC endpoint, policy administration, service-pin management, or another
   application's identities and sessions.
4. **Keep requests and sessions with their caller.** The browser restricts use of
   returned session handles to the originating application instance. Navigation
   or closure prevents a replacement page from receiving an old request's result
   or using its local session access.
5. **Preserve the existing guarantees.** The agent still validates recognized
   authentication semantics and rejects opaque signing requests. The binding
   does not widen approved authority. Local revocation still does not promise
   remote revocation of an artifact already issued.

Applications continue to own their service communication and application logic.
This draft adds no generic browser API for executing application operations,
routing all traffic, or managing application storage. If a client needs a
protocol bridge, that integration should be reusable independently of the
browser and preserve the protocol's existing semantics.

## 4. The Normal Experience

For an invitation to family chat:

1. The person opens the application's link.
2. The browser loads its interface. The application requests authentication for
   the intended service using the existing auth-agent request model.
3. Trusted controls let the person create or select a local identity and approve
   the actual requested access. Opening the link alone grants nothing.
4. The application or its protocol bridge uses the returned artifacts to
   authenticate. The service separately decides membership and other permissions.
5. On reopening, the application reconnects through the same binding. Existing
   reusable policy can avoid another approval prompt; changed trust or scope
   still requires the agent's existing checks.

The browser integration should make its local agent and any required helpers
available without asking the person to launch them manually. Private-network
reachability still needs to be provisioned by the deployment.

An existing web IRC interface can use the binding directly or through an
appropriate protocol integration. We do not need to write its conversation UI.
An arbitrary desktop IRC client does not become a web application automatically.

## 5. First Implementation Test

Build the smallest browser-to-agent integration and try it with an existing IRC
interface and one unrelated application. Use ordinary application links for
this trial; a new discovery format is not a prerequisite.

The trial succeeds when:

- both applications work in the same unchanged browser;
- the user's private identity key stays in the local auth agent;
- approval for one application cannot authorize the other;
- denying access, navigating during approval, and changing service identity
  preserve the existing auth guarantees;
- reopening after a reboot works without terminal commands.

That trial should determine the small public browser binding we need to
standardize. Broader browser features can follow demonstrated needs.
