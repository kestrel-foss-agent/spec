# Initial Home Namespace Operating Policy

**Version:** 1, recorded 2026-09-05.

This policy records the operating decisions for the first Overnet IRC namespace
on the home server. It applies to that private deployment. Other Overnet
namespaces choose their own operators and policies.

The [naming specification](../naming.md) defines protocol validity; this document
defines local responsibilities and admission rules within it. Naming support is
still an implementation target. Recording this policy does not deploy services
or give the current static IRC setup shared namespace guarantees.

## 1. Ownership and Responsibilities

The home-server owner is the namespace administrator and initially operates both
the registrar and the authoritative hosting service.

| Role | Responsibility and limits |
|---|---|
| Namespace administrator | Holds the registrar key, admits creators and hosts, maintains this policy, handles reports, and coordinates recovery. |
| Registrar operator | Runs one active registrar, preserves its complete durable state, and commits only valid, authorized changes. |
| Hosting operator | Runs the assigned host, enforces current authority and channel permissions, and preserves application state for planned moves. |
| Channel controller | Authorizes changes to the channel's binding, including controllers, suspension, retirement, and hosting moves. |
| Channel operator | Manages IRC membership and moderation under the IRC profile. This role alone cannot change the naming binding. |

One person may hold several roles, using separate registrar, hosting, and
controller keys. Namespace administration does not automatically make that
person a controller or moderator of every channel.

## 2. Deployment Boundary and Trust

Services are reachable only through loopback and the trusted home LAN. Guest
networks and other untrusted segments are excluded. This boundary applies to
both IPv4 and IPv6, with no public port forwarding, public tunnel, or public
service discovery. Participation is limited to the owner and invited users.

The namespace uses `irc-rfc1459-v1` normalization and the
`irc.naming.nip29.v1` binding. It starts with one registrar, one approved home
hosting service, and no additional read relays (`read_relays = []`).

Before the first registration, the administrator records the actual
`namespace_id`, `registrar_url`, immutable `irc_network` label, authority public
key and exact canonical relay URL in deployment configuration. Frontends receive
the same pinned namespace configuration directly from the administrator; a
matching network name or discovered relay is insufficient to establish trust.

Local `http` and `ws` endpoints are permitted only when explicitly configured
within the boundary above. This is a local transport exception, not encrypted
or cryptographically authenticated transport. Extending access beyond the home
LAN requires a revised operating policy and deployment design.

## 3. Registration and Hosting Admission

Initially, only the owner's explicitly enrolled creator public keys may register
channels. The administrator may enroll additional invited creators by recording
their public keys in the admission configuration. Joining an existing channel
does not itself grant registration permission.

For an admitted creator, the first valid request committed atomically by the
registrar wins the canonical name. An earlier conversation, failed attempt, or
earlier arrival at a host does not reserve it. Names stay reserved after
inactivity, suspension, retirement, or loss of controller keys.

The initial requester must be a controller and is the recorded bootstrap actor
for the channel's initial operator grant. Later IRC moderation and binding
control remain separate. Any one current controller can authorize a binding
change in v1; listing multiple controllers does not require their joint consent.

Only administrator-approved hosting keys and endpoints may be assigned. Before
initial assignment or reactivation, the hosting operator confirms preparation
for the exact signed request and destination, including absence of a group-ID
collision. This confirmation is recorded locally against the request event ID;
it is the manual provisioning prerequisite from the naming specification, not
a new wire protocol. The host activates only after verifying the committed
binding and a fresh authority proof. Existing static groups require an explicit
migration; they are not silently adopted by a new registration.

## 4. Disputes and Service Decisions

Users report naming disputes and operational problems directly to the
administrator through their existing private contact channel. The administrator
reviews the signed binding history, explains the decision to affected users,
and records the outcome in the local operations log.

An existing valid registration is not reassigned because another user prefers
the name. Transfers, suspension, and retirement require a valid request from a
current controller. There is no administrative ownership override or name
reclamation procedure in v1, including when all controller keys are lost.

The administrator may deny new registrations or stop providing local service
to address abuse or an incident. Stopping service does not change the binding's
signed status or transfer ownership. Restricted lookup access produces a denial,
not a claim that the name is available. Ordinary channel moderation remains the
responsibility of its IRC operators.

## 5. Keys, Backups, and Recovery

The administrator keeps the registrar signing key accessible only to the
registrar and authorized maintenance, with an encrypted offline backup made
before first use. Hosting operators and controllers maintain protected backups
of their own keys. Enrolling a creator records only their public key. Private
keys and backup secrets are kept outside source control and logs.

The registrar durably records each acknowledged transaction and issued-proof
expiry information. The administrator takes a consistent encrypted backup at
least daily and before planned maintenance, stored separately from the server.
Recovery material includes registrar histories, reservations, idempotency
results, proof-expiry state, configuration, and resolver checkpoints and conflict
records. Hosting-state backups preserve accepted application history and roles;
this policy does not imply that persistent chat storage is already implemented.

Restore is tested in isolation before admitting additional creators. Before
resuming service, the operator establishes that the recovered registrar state
includes all acknowledged commits and outstanding proof information and that
the previous registrar cannot still write. A periodic backup alone is not proof
of complete recovery. If complete recovery cannot be established, registration
and current-head proof issuance remain stopped; the namespace is not reset.

If a key is lost, recovery uses a protected copy only with the complete required
state. If the registrar key is compromised, the operator stops the affected
services and informs participants to disable trust in that namespace. V1 has
no in-protocol key revocation or rotation. A replacement registrar key defines
a new namespace requiring explicit participant trust; it does not preserve the
old channel identities automatically. Suspected signed conflicts remain blocked
while investigated; clearing resolver checkpoints is not a recovery procedure.

## 6. Outages and Planned Moves

The owner accepts downtime for this first deployment; there is no automatic
registrar election or host promotion. Hosts and frontends stop authoritative
writes when they cannot obtain a usable proof. Proofs last at most 60 seconds,
subject to the configured clock-error bound. The operator records and monitors
that bound; a participant unable to maintain it stops authority-bearing work.

A planned hosting move follows the naming specification: obtain a controller's
signed suspension, wait out prior authority proofs with the clock margin,
establish that the source has stopped writes, recover its final application
state and permissions at the approved destination, then commit a controller's
authorized reactivation. Sessions are renewed for the new endpoint. Unknown
final state leaves the binding suspended.

## 7. Policy Maintenance

The administrator maintains this versioned document and records admission
changes, provisioning confirmations, incidents, and recovery results in a local
operations log without private keys or message contents. Changes affecting
participants are communicated before they take effect. Policy revisions cannot
rewrite committed ownership or bypass protocol authorization.

Before public operation, revisit key recovery, operator succession, admission
and dispute handling, availability, and actual message delivery and retention.
Public access is a separate deployment milestone.
