# Overnet IRC Adapter Specification

## Status of This Document

This document defines the first companion adapter specification for IRC.

It is a working draft. Its purpose is to make the Overnet core adapter model concrete through one real protocol mapping.

Unless stated otherwise, the main body of this document is normative.

## 1. Scope

This specification defines how an IRC adapter exposes IRC data through Overnet semantics.

This first version is intentionally narrow. It defines:

- IRC network and channel identity mapping
- adapted channel message mapping for `PRIVMSG` and `NOTICE`
- adapted direct-message mapping for `PRIVMSG` and `NOTICE`
- adapted channel topic mapping for `TOPIC`
- adapted channel presence mapping for `JOIN`, `PART`, and `QUIT`
- adapted observed channel moderation-action mapping for `KICK`
- adapted network-scoped identity-change mapping for `NICK`
- adapted observed channel mode-change mapping for `MODE`
- an optional derived channel presence state view
- an optional minimal server-side IRC presentation slice for Overnet-backed IRC clients
- optional persistent, key-owned nicknames within an authoritative IRC network
- an optional endpoint-blind E2E direct-message profile for E2E-aware IRC clients
- provenance and limitation requirements for adapted IRC data
- baseline object identifiers for IRC network and channel objects

This version does not yet define:

- user-scoped mode mapping
- derived channel mode state or channel privilege state
- general IRC operator or service authority semantics beyond the optional profiles defined here
- general write-back from Overnet into arbitrary IRC networks
- full IRC-server numerics, listing, and multi-client synchronization semantics

Consistent with the core adapter directionality guidance, an IRC adapter SHOULD aim for bi-directional interoperability where that can be defined honestly and safely.

This version remains intentionally partial in that respect. It defines the IRC-to-Overnet observation mapping in detail and defines only a narrow Overnet-to-IRC presentation slice for IRC clients. It does not yet define general write-back to upstream IRC networks or broader bidirectional synchronization behavior.

Those areas MAY be defined by later revisions of this adapter specification.

## 2. Relationship to the Overnet Core

This specification is a companion adapter specification to the Overnet core.

All core requirements continue to apply unless this document adds more specific requirements.

In particular:

- IRC-adapted events MUST satisfy the Overnet core event format
- IRC-adapted events MUST use `provenance.type` value `"adapted"`
- IRC-adapted events MUST disclose origin and known translation limitations
- IRC-adapted events MUST preserve the distinction between native Overnet authority and adapted IRC authority

### 2.1 Profile Contract

The conformance fixture for the machine-readable profile contract set for the
IRC-adapted event surface defined by this specification is
`fixtures/profile-contracts/valid-irc-adapter-contract-set.json`.

That fixture selects the chat profile contract for shared `chat.*` event and
object types and the IRC adapter profile contract for `irc.*` event and object
types.

That contract set covers the Overnet profile/application semantics of the IRC
mapping. It does not define IRC socket numerics, CAP negotiation, SASL
mechanisms, IRC session lifecycle, or IRC server presentation behavior.

Profile contracts remain optional at the core protocol level. This adapter
specification points to a profile contract set without making profile contracts
mandatory for core-valid Overnet events.

## 3. Protocol Baseline

This specification defines a baseline IRC adapter model for traditional RFC-style IRC networks.

The baseline conformance target is channel-oriented IRC messaging as represented by the conventional IRC command model, without requiring IRCv3 support.

An implementation MAY support IRCv3 features, but IRCv3 behavior is out of scope for this version unless a section of this specification explicitly defines it.

Support for IRCv3-specific enhancements MAY be defined by later revisions of this specification.

### 3.1 Runtime Session Configuration

When the IRC adapter is exposed through the Overnet Program Runtime adapter-session service, the adapter is configured through `adapters.open_session`.

The IRC adapter `config` object MAY include non-secret session parameters such as:

- `network`
- `host`
- `port`
- `tls`
- `nick`
- `username`
- `realname`
- `channels`
- `sasl_mechanism`
- `sasl_username`

When this specification refers to `tls` in IRC program or adapter-session configuration, it means the baseline TLS configuration object defined by the Overnet Program Runtime specification.

For an outbound IRC client implementation, `tls.mode` is `client` when present unless a more specific companion specification states otherwise.

For a listening IRC server implementation, `tls.mode` is `server` when present unless a more specific companion specification states otherwise.

This specification MAY require a narrower subset of baseline TLS fields for a particular IRC deployment model, but it SHOULD reuse the baseline field names unchanged.

Secret-bearing connection or authentication material MUST NOT be supplied as plaintext in ordinary adapter `config`.

Instead, the program MUST supply those values through `adapters.open_session.params.secret_handles`.

This specification defines the following IRC adapter secret input slots:

| Slot | Meaning |
|---|---|
| `server_password` | IRC server password or PASS value when required by the network |
| `nickserv_password` | NickServ or similar account-service password used by the adapter session |
| `sasl_password` | SASL password or equivalent shared secret used during authentication |

If the runtime resolves a supplied IRC secret handle successfully, the runtime MAY expose the resolved value only to the adapter implementation inside the runtime or host boundary.

Any component that receives resolved IRC secret plaintext becomes part of the secret trust boundary for that connection or authentication operation.

An IRC adapter implementation that acts only as a semantic mapper and does not perform live connection or authentication work SHOULD declare the supported secret slots for compatibility, but SHOULD NOT persist, echo, or otherwise expose the resolved plaintext beyond the immediate privileged consumer that performs the secret-bearing operation.

The program MUST NOT receive the resolved plaintext value back through:

- `adapters.open_session`
- any adapter session identifier
- adapter result payloads
- runtime-generated notifications

If the adapter session cannot be opened because a required secret handle is invalid, expired, revoked, unauthorized, or missing, the runtime MUST reject `adapters.open_session`.

## 4. Terminology

The key words IRC network, IRC channel, IRC user, nick, and message in this document have their conventional IRC meanings.

For this specification:

- an IRC network is a distinct IRC service namespace such as `libera.chat`
- an IRC channel is a named IRC channel within one IRC network such as `#overnet`
- an IRC channel message is a `PRIVMSG` sent to a channel target
- an IRC channel notice is a `NOTICE` sent to a channel target
- an IRC direct message is a `PRIVMSG` sent to a non-channel target
- an IRC direct notice is a `NOTICE` sent to a non-channel target
- an IRC channel topic update is a `TOPIC` command sent to a channel target
- an IRC channel join is a `JOIN` observed for a channel target
- an IRC channel part is a `PART` observed for a channel target
- an IRC channel quit is a `QUIT` observed in channel context for a channel target
- an IRC channel kick is a `KICK` observed for a channel target
- an IRC nick change is a `NICK` observed on an IRC network
- an IRC channel mode change is a `MODE` observed for a channel target
- an IRC identity is the best adapter-visible external identity available for the IRC sender at the time of observation

## 5. Adapter Identity and Trust Boundary

An IRC adapter publishes adapted Overnet events under the adapter's native Overnet identity.

The Nostr `pubkey` on an adapted IRC event is the adapter identity, not the IRC sender identity.

The IRC sender identity MUST be carried through provenance using `external_identity` when the sender is attributable.

The adapter MUST NOT present IRC-originated content as native Overnet content.

<a name="spec-adapter-provenance-authority-and-origin-resolution"></a>
<a name="51-adapter-provenance-authority-and-origin-resolution"></a>

### 5.1 Adapter Provenance Authority and Origin Resolution

Overnet core provenance verification ([Adapter Provenance Verification](../core.md#spec-adapter-provenance-verification)) evaluates whether the Nostr pubkey that signed an adapted event is authoritative for the external origin the event claims. This section specializes that model for IRC by defining the authority scope and origin matching for IRC-adapted events.

The authority scope for IRC-adapted events defined by this specification is the IRC network. An IRC adapter authority record ([Adapter Authority Records](../core.md#spec-adapter-authority-records)) for a network:

- MUST set `body.protocol` to `"irc"`
- MUST set `body.origin` to the IRC network identifier `<network>` as used in the `provenance.origin` forms of [Provenance Requirements](#spec-provenance-requirements)
- MUST set `body.origin_match` to `"prefix"`
- MUST list in `body.pubkeys` the adapter Nostr pubkeys authoritative for adapting that IRC network into Overnet

The origin scope separator for the IRC origin space is `/`. Under prefix matching, a network authority record for `<network>` applies to an adapted event whose `provenance.origin` is exactly `<network>` (network-scoped events such as `irc.nick`) or begins with `<network>/` (channel-scoped and direct-message-scoped events, whose origins take the `<network>/<channel>` and `<network>/<nick>` forms defined in [Provenance Requirements](#spec-provenance-requirements)). The separator ensures a record for `irc.libera.chat` does not match an unrelated origin such as `irc.libera.chatnet/#x`.

A consumer that has anchored a network authority record classifies an IRC-adapted event as `authoritative`, `forged`, `unverified`, or `unresolvable` per [The Verification Operation](../core.md#spec-the-verification-operation). An event that claims an IRC origin but is signed by a pubkey outside the anchored network authority record resolves to `forged`.

This outbound provenance authority — which adapter pubkey is authoritative for adapting a network's observed traffic into Overnet — is distinct from the inbound authenticated actor binding of [Authenticated Actor Binding](#spec-authenticated-actor-binding), which binds an IRC client connection to a Nostr pubkey for authoritative writes into a hosted channel. An implementation MUST NOT conflate the two: a connection authorized to write authoritatively into a hosted channel is not thereby authoritative for adapting an external network's traffic, and vice versa.

## 6. IRC Identity Mapping

<a name="spec-external-identity-form"></a>
<a name="61-external-identity-form"></a>

### 6.1 External Identity Form

For IRC-adapted events defined by this specification, `provenance.external_identity` MUST be the IRC nick observed for the sender.

If the adapter can reliably observe additional identity material, it MAY include that information in `body.irc_identity`.

When present, `body.irc_identity` MUST be a JSON object. The following fields are defined by this specification:

| Field | Type | Description |
|---|---|---|
| `account` | string | Authenticated IRC account name for the sender |
| `user` | string | IRC username component from the observed prefix or session metadata |
| `host` | string | IRC host component from the observed prefix or session metadata |

An implementation MUST NOT replace the required `external_identity` nick string with `body.irc_identity` or any implementation-private identity structure.

### 6.2 Identity Stability

IRC nicknames are not stable global identities.

The optional ownership rules in [Optional Persistent Nickname Ownership](#spec-optional-persistent-nickname-ownership) reserve a nickname within one
IRC network for an authenticated public key. They do not make that nickname a
global identity or replace public-key-based channel permissions.

An implementation conforming to this specification MUST treat IRC nick-based identity mapping as potentially unstable and MUST disclose this through provenance limitations when appropriate.

At minimum, an IRC-adapted event defined by this specification MUST include limitation identifier `unsigned`.

An IRC-adapted event defined by this specification MUST include limitation identifier `synthetic_identity` unless the adapter includes a non-empty authenticated IRC account name in `body.irc_identity.account`.

The presence of `user` or `host` information alone does not remove the requirement for `synthetic_identity`.

<a name="spec-object-mapping"></a>
<a name="7-object-mapping"></a>

## 7. Object Mapping

### 7.1 Network Object

An IRC network MAY be represented as an Overnet object of type `irc.network`.

This first version does not require publication of explicit network objects.

When this specification maps a network-scoped IRC event, the object identifier for the IRC network MUST be:

```text
irc:<network>
```

Where `<network>` is the IRC network identifier as used by the adapter.

<a name="spec-channel-object"></a>
<a name="72-channel-object"></a>

### 7.2 Channel Object

An IRC channel MUST be represented as a stable Overnet object of type `chat.channel`.

Except for the optional namespace-aware binding in [Optional Namespace-Aware Hosting Binding](#spec-optional-namespace-aware-hosting-binding), the object
identifier for an IRC channel MUST be:

```text
irc:<network>:<channel>
```

Where:

- `<network>` is the IRC network identifier as used by the adapter
- `<channel>` is the IRC channel name, including its prefix, canonicalized by the RFC1459 folding rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline)

Examples:

- `irc:libera.chat:#overnet`
- `irc:irc.example.org:&staff`

All producers MUST use that folded spelling in object identifiers, cache keys,
and subscriptions, independently of which spelling a frontend first observes.
Original spelling MAY be retained separately for presentation and provenance.
For example, `#OverNet` and `#oVERnEt` both identify `irc:<network>:#overnet`.

For [Optional Namespace-Aware Hosting Binding](#spec-optional-namespace-aware-hosting-binding), the registered name is canonicalized under `irc-rfc1459-v1`
and the assigned target object identifier replaces the baseline channel object
identifier throughout this specification. Presentational spelling MAY be
retained separately. Rendering MUST recover the channel name through the
verified binding, not by parsing the opaque target identifier or trusting an
unverified origin string. Network and direct-message identifiers are unchanged.

### 7.3 Message Modeling

An IRC channel message MUST be represented as an Overnet event on the corresponding `chat.channel` object.

This specification does not define a separate stable Overnet object type for each IRC message.

### 7.4 Direct-Message Object

An IRC direct-message conversation MUST be represented as a stable Overnet object of type `chat.dm`.

The object identifier for an IRC direct-message conversation MUST be:

```text
irc:<network>:dm:<nick>
```

Where:

- `<network>` is the IRC network identifier as used by the adapter
- `<nick>` is the direct-message peer nickname canonicalized by the RFC1459 folding rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline)

Examples:

- `irc:irc.libera.chat:dm:alice`
- `irc:irc.example.org:dm:chanserv`

This direct-message object identifier is adapter-local and directional. This specification does not define a canonical shared conversation identifier across both IRC participants.

## 8. Event Mapping

All mapped Overnet events MUST satisfy the core event tag requirements defined
in [Required Nostr Tags](../core.md#spec-required-nostr-tags), including the
single-letter compatibility mirror tags.

<a id="81-channel-privmsg"></a>
<a id="82-channel-notice"></a>
<a id="83-direct-message-privmsg"></a>
<a id="84-direct-message-notice"></a>

<a name="spec-messages-and-notices"></a>
<a name="81-messages-and-notices"></a>

### 8.1 Messages and Notices

The adapter MUST map each observed message or notice as follows:

| IRC command | Target | `overnet_et` | `overnet_ot` | `overnet_oid` |
|---|---|---|---|---|
| `PRIVMSG` | Channel | `chat.message` | `chat.channel` | Mapped channel object identifier |
| `NOTICE` | Channel | `chat.notice` | `chat.channel` | Mapped channel object identifier |
| `PRIVMSG` | Non-channel | `chat.dm_message` | `chat.dm` | Mapped direct-message object identifier |
| `NOTICE` | Non-channel | `chat.dm_notice` | `chat.dm` | Mapped direct-message object identifier |

Each event MUST use kind `7800` and include `body.text` as a string containing
its message or notice text as observed by the adapter. Object identifiers
follow [Object Mapping](#spec-object-mapping). The body MAY include `irc_identity` under [External Identity Form](#spec-external-identity-form).

For channel `PRIVMSG`, the adapter MAY include additional adapter-defined body
fields when necessary, but they MUST NOT change the required meaning of `text`.

<a id="841-relationship-to-private-messaging-transport"></a>

<a name="spec-relationship-to-private-messaging-transport"></a>
<a name="82-relationship-to-private-messaging-transport"></a>

### 8.2 Relationship to Private Messaging Transport

[Messages and Notices](#spec-messages-and-notices) defines the logical Overnet semantics of IRC direct messages and notices.

If an implementation carries those direct-message semantics across relays or across any boundary where generic relay operators are not intended to read the message body, the implementation SHOULD use the [Overnet Private Messaging Specification](../private-messaging.md).

An implementation claiming support for relay-carried private IRC direct messaging MUST:

- encode the logical item using the private direct-message transport defined by that companion specification
- use `private_type` value `chat.dm_message` or `chat.dm_notice` as appropriate
- use `object_id` value `irc:<network>:dm:<target_nick>`
- preserve IRC provenance according to this specification

A local-only implementation MAY represent those same logical items internally without using the relay-carried private transport defined by that companion specification.

An implementation MAY additionally support an endpoint-blind E2E IRC client profile in which:

- the sending IRC client performs the `NIP-17` encryption locally
- the server receives only the visible kind `1059` wrapped transport plus cleartext routing metadata
- the server or gateway routes that message without decrypting the body
- the receiving IRC client decrypts the body locally

When an implementation supports that endpoint-blind E2E IRC client profile, the implementation MUST apply the opaque endpoint-blind candidate rules defined by the [Overnet Private Messaging Specification](../private-messaging.md).

<a id="85-channel-topic"></a>

### 8.3 Channel `TOPIC`

An IRC `TOPIC` command sent to a channel target MUST be mapped to an Overnet state event with:

- `kind` `37800`
- `overnet_et` value `chat.topic`
- `overnet_ot` value `chat.channel`
- `overnet_oid` value equal to the mapped IRC channel object identifier
- exactly one `d` tag whose value equals `overnet_oid`

The event `body` MUST include:

| Field | Type | Description |
|---|---|---|
| `topic` | string | The current channel topic text as observed by the adapter |

The event `body` MAY include `irc_identity` as defined in [External Identity Form](#spec-external-identity-form).

An empty topic string is valid and represents a channel topic that has been cleared.

An IRC `TOPIC` mapping defined by this specification MUST target a channel object. A `TOPIC` command sent to a non-channel target is invalid for this adapter version.

<a id="86-channel-join"></a>

### 8.4 Channel `JOIN`

An IRC `JOIN` observed for a channel target MUST be mapped to an Overnet event with:

- `kind` `7800`
- `overnet_et` value `chat.join`
- `overnet_ot` value `chat.channel`
- `overnet_oid` value equal to the mapped IRC channel object identifier

The event `body` MAY include `irc_identity` as defined in [External Identity Form](#spec-external-identity-form).

An IRC `JOIN` mapping defined by this specification MUST target a channel object. A `JOIN` command sent to a non-channel target is invalid for this adapter version.

<a id="87-channel-part"></a>

### 8.5 Channel `PART`

An IRC `PART` observed for a channel target MUST be mapped to an Overnet event with:

- `kind` `7800`
- `overnet_et` value `chat.part`
- `overnet_ot` value `chat.channel`
- `overnet_oid` value equal to the mapped IRC channel object identifier

The event `body` MAY include:

| Field | Type | Description |
|---|---|---|
| `reason` | string | Optional IRC part reason text as observed by the adapter |

The event `body` MAY include `irc_identity` as defined in [External Identity Form](#spec-external-identity-form).

An IRC `PART` mapping defined by this specification MUST target a channel object. A `PART` command sent to a non-channel target is invalid for this adapter version.

<a id="88-channel-quit"></a>

### 8.6 Channel `QUIT`

An IRC `QUIT` observed in channel context MUST be mapped to an Overnet event with:

- `kind` `7800`
- `overnet_et` value `chat.quit`
- `overnet_ot` value `chat.channel`
- `overnet_oid` value equal to the mapped IRC channel object identifier

The event `body` MAY include:

| Field | Type | Description |
|---|---|---|
| `reason` | string | Optional IRC quit reason text as observed by the adapter |

The event `body` MAY include `irc_identity` as defined in [External Identity Form](#spec-external-identity-form).

An IRC `QUIT` mapping defined by this specification MUST include a channel target naming the channel context in which the quit was observed. A `QUIT` command sent without a channel target is invalid for this adapter version.

<a id="89-channel-kick"></a>

### 8.7 Channel `KICK`

An IRC `KICK` observed for a channel target MUST be mapped to an Overnet event with:

- `kind` `7800`
- `overnet_et` value `chat.kick`
- `overnet_ot` value `chat.channel`
- `overnet_oid` value equal to the mapped IRC channel object identifier

The event `body` MUST include:

| Field | Type | Description |
|---|---|---|
| `target_nick` | string | The IRC nick that was kicked |

The event `body` MAY include:

| Field | Type | Description |
|---|---|---|
| `reason` | string | Optional IRC kick reason text as observed by the adapter |

The event `body` MAY include `irc_identity` as defined in [External Identity Form](#spec-external-identity-form).

An IRC `KICK` mapping defined by this specification MUST target a channel object. A `KICK` command sent to a non-channel target is invalid for this adapter version.

The adapter input for `KICK` MUST provide the kicked IRC nick separately from the channel target. This specification refers to that value as `target_nick`.

<a id="810-network-nick"></a>

### 8.8 Network `NICK`

An IRC `NICK` observed on an IRC network MUST be mapped to an Overnet event with:

- `kind` `7800`
- `overnet_et` value `irc.nick`
- `overnet_ot` value `irc.network`
- `overnet_oid` value equal to the mapped IRC network object identifier

The event `body` MUST include:

| Field | Type | Description |
|---|---|---|
| `old_nick` | string | The actor's pre-change IRC nick |
| `new_nick` | string | The actor's new IRC nick |

The event `body` MAY include `irc_identity` as defined in [External Identity Form](#spec-external-identity-form).

The adapter input for `NICK` MUST provide the new IRC nick separately from the network identifier. This specification refers to that value as `new_nick`.

`provenance.external_identity` on a mapped `NICK` event MUST be the actor's pre-change nick and MUST match `body.old_nick`.

`NICK` is network-scoped. A conforming mapping MUST NOT treat a nick change as specific to one channel object.

<a id="811-channel-mode"></a>

### 8.9 Channel `MODE`

An IRC `MODE` observed for a channel target MUST be mapped to an Overnet event with:

- `kind` `7800`
- `overnet_et` value `irc.mode`
- `overnet_ot` value `chat.channel`
- `overnet_oid` value equal to the mapped IRC channel object identifier

The event `body` MUST include:

| Field | Type | Description |
|---|---|---|
| `mode` | string | The raw IRC mode change string as observed by the adapter, such as `+o` or `+nt-k` |

The event `body` MAY include:

| Field | Type | Description |
|---|---|---|
| `mode_args` | array of strings | Ordered IRC mode arguments corresponding to the observed mode change |

The event `body` MAY include `irc_identity` as defined in [External Identity Form](#spec-external-identity-form).

An IRC `MODE` mapping defined by this specification MUST target a channel object. A `MODE` command sent to a non-channel target is invalid for this adapter version.

The adapter input for `MODE` MUST provide the raw mode string separately from the channel target. This specification refers to that value as `mode`.

This mapping is observational. It records that an IRC mode change was observed. It does not by itself define canonical channel state, channel privilege state, or native Overnet moderation authority.

<a id="812-derived-channel-presence-state"></a>

<a name="spec-derived-channel-presence-state"></a>
<a name="810-derived-channel-presence-state"></a>

### 8.10 Derived Channel Presence State

An implementation MAY publish a derived channel presence snapshot for an IRC channel as a regular Overnet event with:

- `kind` `7800`
- `overnet_et` value `irc.channel_presence`
- `overnet_ot` value `chat.channel`
- `overnet_oid` value equal to the mapped IRC channel object identifier
- exactly one `d` tag whose value equals `overnet_oid`

A presence snapshot is an immutable observation, published through
`overnet.emit_event` (and the `events` result of `adapters.derive`) when the
program runtime is used. It MUST NOT use kind `37800`: that replacement key is
already used by `chat.topic` for the same adapter and channel. The current
presence view for one selected adapter and channel is its latest validated,
non-removed `irc.channel_presence` event by greatest `created_at`, breaking ties
by smallest lowercase event ID. A different adapter's observation MUST NOT
replace it merely by having a newer timestamp.

This derived state is secondary to the observed IRC event stream defined elsewhere in this specification. It MUST NOT be interpreted as canonical IRC truth beyond the adapter's observed scope.

The event `body` MUST include:

| Field | Type | Description |
|---|---|---|
| `members` | array | Current adapter-observed channel members |
| `partial` | boolean | Whether the derived view is partial |
| `as_of` | integer | Unix timestamp of the newest observed event included in the derivation |

Each `members` entry MUST be a JSON object with:

| Field | Type | Description |
|---|---|---|
| `nick` | string | Current IRC nick for the observed member |

Each `members` entry MAY include:

| Field | Type | Description |
|---|---|---|
| `account` | string | Latest known authenticated IRC account for the member |
| `user` | string | Latest known IRC username for the member |
| `host` | string | Latest known IRC host for the member |
| `last_event_type` | string | Overnet event type of the newest observed event that affected this member's presence state |

The adapted provenance on this derived state MUST:

- use `provenance.type` value `"adapted"`
- use `provenance.protocol` value `"irc"`
- use `provenance.origin` in the `<network>/<channel>` form
- use `provenance.external_scope` value `channel_membership`
- include `unsigned`
- include `irc.ephemeral_presence`
- include `irc.partial_membership` when `body.partial` is `true`

When this derived view is published, the implementation MUST derive it only from observed IRC events. At minimum, `JOIN`, `PART`, `QUIT`, `KICK`, and `NICK` MUST affect the derived membership view in the obvious IRC-semantic direction.

<a id="813-channel-message-example"></a>

### 8.11 Channel Message Example

The following example is informative:

```json
{
  "kind": 7800,
  "tags": [
    ["overnet_v", "0.1.0"],
    ["overnet_et", "chat.message"],
    ["overnet_ot", "chat.channel"],
    ["overnet_oid", "irc:libera.chat:#overnet"],
    ["v", "0.1.0"],
    ["t", "chat.message"],
    ["o", "chat.channel"],
    ["d", "irc:libera.chat:#overnet"]
  ],
  "content": "{\"provenance\":{\"type\":\"adapted\",\"protocol\":\"irc\",\"origin\":\"irc.libera.chat/#overnet\",\"external_identity\":\"alice\",\"limitations\":[\"unsigned\",\"no_edit_history\",\"synthetic_identity\"]},\"body\":{\"text\":\"Hello from IRC!\"}}"
}
```

<a id="814-direct-message-example"></a>

### 8.12 Direct-Message Example

The following example is informative:

```json
{
  "kind": 7800,
  "tags": [
    ["overnet_v", "0.1.0"],
    ["overnet_et", "chat.dm_message"],
    ["overnet_ot", "chat.dm"],
    ["overnet_oid", "irc:irc.libera.chat:dm:alice"],
    ["v", "0.1.0"],
    ["t", "chat.dm_message"],
    ["o", "chat.dm"],
    ["d", "irc:irc.libera.chat:dm:alice"]
  ],
  "content": "{\"provenance\":{\"type\":\"adapted\",\"protocol\":\"irc\",\"origin\":\"irc.libera.chat/alice\",\"external_identity\":\"alice\",\"limitations\":[\"unsigned\",\"no_edit_history\",\"synthetic_identity\"]},\"body\":{\"text\":\"hello in private\"}}"
}
```

<a name="spec-provenance-requirements"></a>
<a name="9-provenance-requirements"></a>

## 9. Provenance Requirements

For every IRC-adapted message, notice, topic update, presence event, network identity-change event, observed mode-change event, or derived channel presence state defined by this specification:

- `provenance.type` MUST be `"adapted"`
- `provenance.protocol` MUST be `"irc"`
- `provenance.origin` MUST identify the IRC source using the event-class-specific form defined by this specification
- `provenance.external_identity` MUST be the IRC nick when the adapted event is attributable to a specific IRC actor
- `provenance.external_scope` MUST be `channel_membership` for derived channel presence state
- `body.irc_identity.account`, when present, MUST be a non-empty string naming the authenticated IRC account
- `body.irc_identity.user`, when present, MUST be a non-empty string
- `body.irc_identity.host`, when present, MUST be a non-empty string
- `body.mode`, when present, MUST be a non-empty string
- `body.mode_args`, when present, MUST be an array of strings
- `provenance.limitations` MUST be present

For channel messages and notices, `provenance.origin` MUST use the form:

```text
<network>/<channel>
```

Example:

```text
irc.libera.chat/#overnet
```

For direct messages and notices, `provenance.origin` MUST use the form:

```text
<network>/<nick>
```

For network-scoped nick changes, `provenance.origin` MUST use the form:

```text
<network>
```

For derived channel presence state, `provenance.origin` MUST use the form:

```text
<network>/<channel>
```

## 10. Required Limitation Disclosure

IRC-adapted messages, notices, topic updates, presence events, network identity-change events, observed mode-change events, and derived channel presence state defined by this specification MUST include:

- `unsigned`
- `no_edit_history`

IRC-adapted messages, notices, topic updates, presence events, network identity-change events, and observed mode-change events defined by this specification SHOULD include:

- `synthetic_identity`

An adapter MAY include additional IRC-specific limitation identifiers using the `irc.` namespace.

This specification defines the following IRC-specific limitation identifier:

| Identifier | Meaning |
|---|---|
| `irc.ephemeral_presence` | Presence or membership state may be partial, transient, or not represented through this adapter mapping |
| `irc.partial_membership` | A derived membership view does not claim complete or authoritative knowledge of all current members |

<a name="spec-authority-and-moderation"></a>
<a name="11-authority-and-moderation"></a>

## 11. Authority and Moderation

In the baseline observational mapping defined by this specification, IRC operator, channel mode, and service authority are not automatically reinterpreted as native Overnet delegation or moderation authority.

Observed IRC moderation actions such as `KICK` and observed channel mode changes such as `MODE` MAY be represented as adapted events, but they MUST NOT be treated as native Overnet authority unless an implementation also claims support for the optional authoritative moderated-channel profile defined in [Optional `NIP-29`-Backed Authoritative Moderated-Channel Profile](#spec-optional-nip-29-backed-authoritative-moderated-channel-profile).

<a name="spec-optional-nip-29-backed-authoritative-moderated-channel-profile"></a>
<a name="111-optional-nip-29-backed-authoritative-moderated-channel-profile"></a>

### 11.1 Optional `NIP-29`-Backed Authoritative Moderated-Channel Profile

This specification also defines an optional profile for implementations that are authoritative for a set of natively hosted IRC channels rather than merely observing an external IRC network.

This profile MUST reuse `NIP-29` group authority as the source of truth for membership, moderation, and channel-flag state. It MUST NOT define a separate generic Overnet-native channel-governance model for those channels.

This profile applies only to channels the implementation hosts authoritatively,
not channels observed on an external IRC network. An implementation claiming
this profile is called an *authoritative implementation* below.

The optional namespace-aware binding in [Optional Namespace-Aware Hosting Binding](#spec-optional-namespace-aware-hosting-binding) adds verifiable name
registration and hosting discovery. Deployments that use only a statically
configured authority relay do not thereby implement a shared namespace.

<a name="spec-authenticated-actor-binding"></a>
<a name="112-authenticated-actor-binding"></a>

### 11.2 Authenticated Actor Binding

For a channel using the profile in [Optional `NIP-29`-Backed Authoritative Moderated-Channel Profile](#spec-optional-nip-29-backed-authoritative-moderated-channel-profile), each registered IRC client connection participating in authoritative membership, moderation, or channel-mode changes MUST be bound to one authenticated Nostr pubkey.

For this profile:

- IRC nick values remain presentational identifiers for the IRC surface
- authoritative membership, roles, invitations, and moderation permissions are determined by the bound Nostr pubkey rather than by nick alone
- an implementation MUST NOT grant authoritative channel privilege based only on an IRC nick string or on RFC1459-style nick comparison

This section does not define one mandatory IRC-side authentication mechanism for establishing that pubkey binding. The required property is that the implementation can reliably associate each authoritative IRC client connection with one authenticated Nostr identity.

<a name="spec-overnetauth-explicit-pubkey-binding"></a>
<a name="1121-overnetauth-explicit-pubkey-binding"></a>

#### 11.2.1 `OVERNETAUTH` Explicit Pubkey Binding

An authoritative implementation MAY expose an explicit registered-client command surface for authoritative pubkey binding:

- `OVERNETAUTH CHALLENGE`
- `OVERNETAUTH AUTH <base64_json_event>`

For this command surface:

- `OVERNETAUTH CHALLENGE` issues one implementation-generated challenge token scoped to the current IRC client connection
- `OVERNETAUTH AUTH <base64_json_event>` submits one signed Nostr event encoded as base64 JSON
- the exchange MUST follow the [shared challenge/response rules](../auth.md#spec-shared-service-challenge-and-response), with scope `irc://<server_name>/<network>` and the current IRC client connection as its session context

For this command surface:

- `<server_name>` is the same presented server name used on the IRC surface for that connection
- `<network>` is the bound IRC network identifier for that server instance
- this scope is the value of the authentication event's `relay` tag, not necessarily a WebSocket relay URL

<a name="spec-session-scoped-delegation-for-relay-backed-authoritative-writes"></a>
<a name="1122-session-scoped-delegation-for-relay-backed-authoritative-writes"></a>

#### 11.2.2 Session-Scoped Delegation for Relay-Backed Authoritative Writes

If an authoritative implementation publishes authoritative `NIP-29` control events through an external relay on behalf of the authenticated IRC user, it MAY use one session-scoped delegated signing key for that IRC client connection.

When this delegation model is used:

- the implementation MUST bind the delegation to one already authenticated authoritative pubkey as established by [Authenticated Actor Binding](#spec-authenticated-actor-binding) or [`OVERNETAUTH` Explicit Pubkey Binding](#spec-overnetauth-explicit-pubkey-binding)
- the grant MUST follow the [shared session-delegation rules](../auth.md#spec-session-delegation), with the authority relay's URL as `relay`, `irc://<server_name>/<network>` as `server`, and the delegate key and session identifier bound to the current IRC client connection
- the grant event MAY include first tag `["nick", "<presentational_nick>"]`

When authoritative `NIP-29` control events are published through such a delegated session key:

- the visible event signer MAY be the delegated session key rather than the authoritative user key
- the implementation MUST preserve the effective acting authoritative pubkey using first tag `["overnet_actor", "<authority_pubkey>"]`
- the implementation MUST preserve a reference to the accepted delegation grant using first tag `["overnet_authority", "<grant_event_id>"]`
- the implementation MUST attach one monotonically increasing per-session first tag `["overnet_sequence", "<positive_integer>"]`
- the implementation MUST reset that per-session sequence when a new delegation grant replaces the old one for that IRC client connection

Before accepting a control event of kind `9000`, `9001`, `9002`, `9009`, `9021`,
or `9022`, an authoritative hosted-channel relay MUST apply the
[shared delegated-action verification rules](../auth.md#spec-delegated-action-verification),
using `overnet_actor` as the asserted acting pubkey, `overnet_authority` as the
grant reference, and the relay's configured URL as the authority endpoint.

Successful relay-side grant verification establishes only that the signing session key may currently act for the `overnet_actor` pubkey. Whether that actor is authorized to perform the specific control action remains governed by the current authoritative group state derived under [Authoritative Source and Derived State](#spec-authoritative-source-and-derived-state).

<a name="spec-optional-sasl-nostr-binding-surface"></a>
<a name="1123-optional-sasl-nostr-binding-surface"></a>

#### 11.2.3 Optional SASL `NOSTR` Binding Surface

An authoritative implementation MAY expose the same authoritative pubkey binding and optional session delegation through IRCv3 capability `sasl` with mechanism name `NOSTR`.

When this optional surface is implemented:

- the resulting authenticated pubkey binding MUST be semantically equivalent to a successful `OVERNETAUTH AUTH`
- when relay-backed delegation is included in the SASL exchange, the resulting delegation state MUST be semantically equivalent to a successful `OVERNETAUTH DELEGATE`
- the implementation MUST NOT silently bind the IRC client connection to a different pubkey or grant shape depending on whether the client used `OVERNETAUTH` or SASL `NOSTR`

For SASL `NOSTR`:

- the client initiates with `AUTHENTICATE NOSTR`
- the server challenge and client response MUST use the [shared combined-exchange payloads](../auth.md#spec-combined-exchange-payload), with the IRC scope and delegation context defined in [`OVERNETAUTH` Explicit Pubkey Binding](#spec-overnetauth-explicit-pubkey-binding) and [Session-Scoped Delegation](#spec-session-scoped-delegation-for-relay-backed-authoritative-writes)
- each payload is one base64-encoded JSON object carried in one or more `AUTHENTICATE <chunk>` lines
- the implementation MUST reassemble standard 400-byte SASL chunks before decoding the final JSON payload

For this optional SASL surface:

- an implementation MAY defer IRC registration completion until SASL negotiation is finished and the client sends `CAP END`
- an implementation MAY continue to support `OVERNETAUTH` alongside SASL `NOSTR`
- this specification does not require support for any other SASL mechanism for authoritative Nostr binding

<a name="spec-local-auth-agent-and-bridge-compatibility"></a>
<a name="1124-local-auth-agent-and-bridge-compatibility"></a>

#### 11.2.4 Local Auth-Agent and Bridge Compatibility

An implementation of the authoritative profile MAY use one local auth-agent or bridge component conforming to the [Overnet Authentication Specification](../auth.md) to automate:

- `OVERNETAUTH CHALLENGE` and `OVERNETAUTH AUTH`
- `OVERNETAUTH DELEGATE`
- SASL `NOSTR`

When such a local auth-agent or bridge is used:

- the resulting authoritative pubkey binding MUST remain semantically equivalent to [`OVERNETAUTH` Explicit Pubkey Binding](#spec-overnetauth-explicit-pubkey-binding)
- the resulting session-scoped delegation MUST remain semantically equivalent to [Session-Scoped Delegation for Relay-Backed Authoritative Writes](#spec-session-scoped-delegation-for-relay-backed-authoritative-writes)
- the resulting SASL `NOSTR` exchange, when used, MUST remain semantically equivalent to [Optional SASL `NOSTR` Binding Surface](#spec-optional-sasl-nostr-binding-surface)
- the local auth-agent or bridge MUST NOT alter the effective auth scope, relay URL, delegate pubkey, session identifier, or expiry semantics
- the local auth-agent or bridge MUST NOT expose raw private key material to the IRC server or to the IRC client surface
- a local auth-agent or bridge MAY translate a returned `nostr.event` artifact into the exact IRC wire form required by `OVERNETAUTH` or SASL `NOSTR`, including base64-encoded JSON, so long as the underlying signed event object is unchanged

<a name="spec-channel-to-group-binding"></a>
<a name="113-channel-to-group-binding"></a>

### 11.3 Channel-to-Group Binding

For each IRC channel using the profile in [Optional `NIP-29`-Backed Authoritative Moderated-Channel Profile](#spec-optional-nip-29-backed-authoritative-moderated-channel-profile), the implementation MUST maintain one stable binding between:

- the IRC channel address within its deployment (`<network>`, `<channel>`)
- the Overnet channel object identifier, `irc:<network>:<channel>` for the
  baseline static profile or the assigned target identifier for [Optional Namespace-Aware Hosting Binding](#spec-optional-namespace-aware-hosting-binding)
- one authoritative `NIP-29` group identifier

For this profile:

- the selected channel object identifier remains the Overnet-side channel
  identity used by this specification; a display-name match cannot merge
  independently registered objects
- the bound `NIP-29` group identifier is the authoritative group-control identifier used by the underlying `NIP-29` events
- the bound `NIP-29` group identifier MAY equal the IRC channel name, but it is not required to do so
- all `NIP-29` events used as authoritative input for that channel MUST refer to the same bound group identifier
- an implementation MAY provision bindings statically, but it MAY also derive them dynamically for hosted authoritative channels
- when a hosted authoritative channel is created dynamically from IRC, the
  implementation MUST bind its selected channel object identifier to one
  deterministic `NIP-29` group identifier derived from the IRC network name
  and the RFC1459-folded channel name
- when the implementation supports dynamic hosted-channel creation, the first authenticated authoritative `JOIN <channel>` on an otherwise unbound and undiscovered channel MAY create that hosted channel
- that creation flow MUST publish initial authoritative group metadata for the newly bound group identifier and MUST seed the creating authenticated pubkey with role `irc.operator`
- when multiple instances expose the same authoritative hosted-channel deployment, they MUST resolve the same deterministic IRC-channel-to-group binding for the same `<network>` and `<channel>` pair
- an implementation MAY discover dynamically created hosted authoritative channels by observing authoritative relay metadata for deterministic group identifiers; support for such discovery MUST NOT require a preconfigured static `channel_groups` entry for every hosted channel

For dynamic creation, the deterministic group identifier MUST be:

```text
irc-<network_hex>-<channel_hex>
```

`network_hex` is the lowercase hexadecimal encoding of the exact IRC network
label's UTF-8 bytes. `channel_hex` is the lowercase hexadecimal encoding of the
RFC1459-folded channel name's UTF-8 bytes, including its channel prefix. Each
byte contributes exactly two hex digits; no Unicode normalization, network
case folding, or locale-dependent conversion is applied. For network `local`
and channel `#OverNet`, the result is `irc-6c6f63616c-236f7665726e6574`.
Statically provisioned group IDs remain permitted as described above; this
formula governs dynamic creation and the naming binding below.

<a name="spec-optional-namespace-aware-hosting-binding"></a>
<a name="1131-optional-namespace-aware-hosting-binding"></a>

#### 11.3.1 Optional Namespace-Aware Hosting Binding

An implementation advertising `irc.naming.nip29.v1` MUST implement the IRC
binding in the [Naming and Hosting Authority Specification](../naming.md#spec-irc-binding-ircnamingnip29v1).
It MUST select an explicitly trusted namespace using `irc-rfc1459-v1`, resolve
the channel through that namespace, and use the assigned stable target object
identifier and current hosting authority. It MUST NOT select authority by a
matching network label, `group_host`, or the first relay to return a group.

For this binding, the first-JOIN creation rules above are conditional on
successful atomic namespace registration. Only the recorded bootstrap identity
may initialize the registered group. Existing registrations, failed lookups,
stale data, and suspended or retired bindings MUST NOT trigger independent
local creation. A naming controller is not automatically an IRC operator, and
granting an IRC role does not grant naming control.

The naming specification's canonical name and target identity MUST be retained
through emitted `chat.channel` references, cache keys, subscriptions, and
routing. Protocol-local group IDs remain scoped to the resolved binding.
Existing `irc:<network>:<channel>` objects and static deployments retain the
baseline semantics unless explicitly migrated; publication of this draft does
not change the current reference programs.

Hosting transfers MUST follow the naming suspension, fencing, history recovery,
and fresh-delegation rules. This capability does not imply persistent chat
history or message delivery between frontends.

<a name="spec-authoritative-source-and-derived-state"></a>
<a name="114-authoritative-source-and-derived-state"></a>

### 11.4 Authoritative Source and Derived State

For a channel using the profile in [Optional `NIP-29`-Backed Authoritative Moderated-Channel Profile](#spec-optional-nip-29-backed-authoritative-moderated-channel-profile), current channel membership, role assignment, and authoritative channel-mode state MUST be derived from the accepted authoritative `NIP-29` event stream rather than from observed IRC `MODE` or `KICK` lines.

At minimum, an implementation claiming this profile MUST be able to derive current authoritative state from the relevant accepted `NIP-29` control events and relay snapshots, including:

- `9000` put-user
- `9001` remove-user
- `9002` edit-metadata
- `9009` create-invite when invite-mediated admission is in use
- `9021` join-request when request-mediated admission is in use
- `9022` leave-request
- the latest relevant relay-signed `39000`, `39001`, `39002`, and `39003` events when they are available

The channel-mode mapping in [Canonical IRC Role and Channel-Mode Mapping](#spec-canonical-irc-role-and-channel-mode-mapping) MUST use the current authoritative
group metadata and role state, not nick-local heuristics.

#### Snapshot Trust

- relay-signed `39001`, `39002`, and `39003` events are authoritative snapshots of current relay state, but they MUST NOT be interpreted as creating a separate non-`NIP-29` authority model
- a `39000`, `39001`, `39002`, or `39003` event is relay-signed only when its signing pubkey is one of the deployment's explicitly configured authoritative snapshot identities; a snapshot-kind event signed by any other pubkey is not an authoritative snapshot
- an authoritative hosted-channel relay MUST reject a published `39001`, `39002`, or `39003` event whose signing pubkey is not one of its configured authoritative snapshot identities, and MUST reject all such published events when it has no configured authoritative snapshot identity
- when deriving current authoritative state, an implementation MUST ignore a stored `39001`, `39002`, or `39003` event whose signing pubkey is not one of the deployment's configured authoritative snapshot identities
- if accepted control-event history and relay-signed snapshots disagree, the implementation MUST prefer the authoritative relay state it actually enforces; a stale or partial snapshot MUST NOT silently widen authority
- `39002` membership snapshots MAY be partial and therefore MUST NOT be treated as exhaustive unless the implementation explicitly knows they are exhaustive for that deployment

#### Delegated Metadata and Bootstrap

- a `39000` group-metadata event MAY additionally be published as a delegated authoritative write carrying the [Session-Scoped Delegation for Relay-Backed Authoritative Writes](#spec-session-scoped-delegation-for-relay-backed-authoritative-writes) delegation tags, because the [Channel-to-Group Binding](#spec-channel-to-group-binding) hosted-channel creation flow publishes initial authoritative group metadata through the delegated session key
- an authoritative hosted-channel relay MUST reject a published `39000` event unless its signing pubkey is a configured authoritative snapshot identity, or the event passes the [Session-Scoped Delegation for Relay-Backed Authoritative Writes](#spec-session-scoped-delegation-for-relay-backed-authoritative-writes) relay-side delegation-grant verification and its effective actor either currently holds role `irc.operator` for the bound group or the bound group has no current durable members
- an authoritative hosted-channel relay MUST reject a delegated `39000` event for a tombstoned group; reactivation flows through the [Authoritative Source and Derived State](#spec-authoritative-source-and-derived-state) `9002` metadata path for a retained operator
- a delegated `39000` event accepted because the group has no durable members
  (creation bootstrap) MUST NOT apply lockout or destructive metadata. It MUST
  NOT carry `["status", "tombstoned"]`, `closed`, or `["ban", "<mask>"]` tags.
  These require an established channel's operator; allowing them at bootstrap
  could permanently lock an unclaimed channel or impose restrictions before
  its first operator arrives.
- when deriving current authoritative state, an implementation MUST ignore a stored `39000` event unless its signing pubkey is a configured authoritative snapshot identity or the event carries well-formed [Session-Scoped Delegation for Relay-Backed Authoritative Writes](#spec-session-scoped-delegation-for-relay-backed-authoritative-writes) delegation tags whose effective actor differs from the event's signing pubkey

#### Deterministic Ordering

The implementation MUST derive state using this total order, independently of
relay delivery or local input order:

1. Collapse duplicate event IDs and group the remaining events by `created_at`.
   Process timestamp groups in ascending order.
2. Within a group, an event has a predecessor when another remaining event has
   the same non-empty first `overnet_authority` value and a smaller valid
   positive integer first `overnet_sequence` value. Both sequence values must
   be valid; events without a valid grant/sequence pair have no predecessor.
3. Among events with no remaining predecessor, choose the lowest phase from
   the table below, then the smallest lowercase Nostr event ID.
4. Remove the chosen event from the group and process it. Repeat steps 2–4
   until the group is empty, then continue with the next timestamp group.

| Phase | Events |
|---|---|
| 0 | `9000`, `9002`, `9009`, and accepted delegated `39000` metadata writes |
| 1 | `9021` |
| 2 | `9001` and `9022` |
| 3 | Relay-signed snapshots `39000`, `39001`, `39002`, and `39003` |

Equal sequence numbers impose no order; phase and event ID break their tie.
Predecessor constraints cannot cycle because sequence only increases within a
grant. Phase is a preference among eligible events, so session ordering can
require a phase-2 event before a phase-0 event. Implementations MUST NOT use a
pairwise comparator that switches between sequence and phase, or use grant ID,
actor nick, or local input position to break ties.

#### Recovery

- authoritative recovery across relay reconnect, replay, duplicate delivery, and process restart MUST be idempotent
- if an implementation has already observed accepted authoritative events for a known hosted channel, a stale empty relay refresh or stale subset of relay history MUST NOT erase that previously observed authoritative state
- a restarted implementation MAY rebuild authoritative channel state from replayed relay history or persisted relay snapshots, but the resulting derived state MUST be equivalent to the state that would have been derived from the same accepted authoritative events before restart
- replayed or duplicate authoritative events MUST NOT cause duplicate user-visible IRC effects for already applied state, including duplicate retained `JOIN` bootstrap, duplicate topic replay, or duplicate ban-list entries

#### Deletion and Reactivation

- hosted authoritative channels remain persistent authoritative objects even when they currently have no present members
- a hosted authoritative channel becoming empty MUST NOT implicitly delete that channel, unbind it, or silently reset its authoritative metadata
- this profile defines explicit hosted-channel deletion as a tombstone carried in authoritative group metadata rather than as an effect inferred from emptiness
- a profile-defined metadata tag `["status", "tombstoned"]` marks a hosted authoritative channel as explicitly deleted while retaining its deterministic IRC-channel-to-group binding
- a tombstoned hosted authoritative channel MUST NOT appear in authoritative hosted-channel discovery or `LIST`
- a tombstoned hosted authoritative channel MUST reject `JOIN` as nonexistent rather than implicitly recreating the channel
- once a hosted authoritative channel is tombstoned, the same deterministic binding MUST remain tombstoned until an explicit reactivation flow changes that state
- this profile defines reactivation through a profile-defined IRC extension command `OVERNETCHANNEL UNDELETE <channel>`
- reactivation MUST remove the profile tombstone tag while keeping the same deterministic IRC-channel-to-group binding
- reactivation MUST restore the previously retained authoritative metadata, role assignments, and durable membership state carried by the authoritative event history rather than requiring a new reseeding flow
- reactivation MUST clear any transient pre-tombstone present-member state and pending invites; clients MUST `JOIN` again after reactivation
- this profile does not define implicit reactivation, automatic expiration, or emptiness-driven deletion for hosted authoritative channels

#### Naming Requirements

For the optional binding in [Optional Namespace-Aware Hosting Binding](#spec-optional-namespace-aware-hosting-binding), all authoritative writes additionally
require the current hosting assignment and unexpired proof required by the
naming specification. The empty-group bootstrap exceptions above MUST also
check its registered `bootstrap_pubkey`. An application tombstone or
`OVERNETCHANNEL UNDELETE` does not retire or reactivate a naming registration;
these lifecycles have separate authorization and MUST NOT free a reserved name.

<a name="spec-reusable-adapter-semantic-derive-operations"></a>
<a name="1141-reusable-adapter-semantic-derive-operations"></a>

#### 11.4.1 Reusable Adapter Semantic Derive Operations

For implementations that expose this profile through the baseline adapter session model, reusable IRC channel semantics SHOULD be exposed through `adapters.derive` operations rather than reimplemented independently in every IRC-facing program.

For this profile:

- programs SHOULD treat the adapter as the semantic authority for authoritative IRC channel policy and derived IRC-facing channel state
- adapters SHOULD return symbolic semantic outcomes rather than pre-rendered IRC numerics or wire lines
- programs remain responsible for IRC command parsing, socket/session management, and mapping symbolic adapter outcomes to IRC numerics and wire output

The following reusable derive operations are defined for this profile:

- `authoritative_channel_view`
  - input MUST include `network`, `target`, and `authoritative_events`
  - input MAY include `actor_pubkey`, `actor_mask`, and deployment-defined view options
  - result MUST expose one stable IRC-facing channel view including:
    - current `channel_modes`
    - current `members`
    - current `present_members`
    - current `pending_invites`
    - current `ban_masks` when present
    - current `topic` and topic actor when present
    - tombstone state when applicable
    - actor-specific admission information when actor input was supplied

- `authoritative_join_admission`
  - input MUST include `network`, `target`, and `authoritative_events`
  - input MAY include `actor_pubkey` and `actor_mask`
  - result MUST expose:
    - `allowed`
    - symbolic `reason`
    - whether the actor is already a durable `member`
    - whether the actor is already `present`
    - `invite_code` when invite-mediated admission is currently available
    - `deleted` when the channel is tombstoned
    - `create_channel` when first authenticated `JOIN` would create a hosted channel under [Channel-to-Group Binding](#spec-channel-to-group-binding)
    - `auth_required` when admission is blocked only because authenticated actor binding is missing

- `authoritative_speak_permission`
  - input MUST include `network`, `target`, `authoritative_events`, and `actor_pubkey`
  - result MUST expose `allowed` and symbolic `reason`
  - the result SHOULD also expose the actor's currently derived channel roles or prefixes when useful for presentation

- `authoritative_topic_permission`
  - input MUST include `network`, `target`, `authoritative_events`, and `actor_pubkey`
  - result MUST expose `allowed` and symbolic `reason`

- `authoritative_mode_write_permission`
  - input MUST include `network`, `target`, `authoritative_events`, `actor_pubkey`, `mode`, and `mode_args`
  - result MUST expose `allowed` and symbolic `reason`
  - when `allowed`, the result SHOULD expose enough derived context for subsequent authoritative mapping without independent program-side reconstruction, such as current `group_metadata`, resolved `target_pubkey`, current target roles, or normalized ban mask information

- `authoritative_channel_action_permission`
  - input MUST include `network`, `target`, `authoritative_events`, `actor_pubkey`, and one action name
  - this operation is intended for actions such as `kick`, `invite`, `delete`, and `undelete`
  - result MUST expose `allowed` and symbolic `reason`
  - when `allowed`, the result SHOULD expose any action-specific resolved context needed for subsequent authoritative mapping, such as `target_pubkey` or current `group_metadata`

- `authoritative_ban_list_view`
  - input MUST include `network`, `target`, and `authoritative_events`
  - result MUST expose the current authoritative IRC ban mask list in stable deterministic order

- `authoritative_list_entry_view`
  - input MUST include `network`, `target`, and `authoritative_events`
  - result MUST expose whether the authoritative hosted channel is currently visible in `LIST`
  - when visible, the result SHOULD expose the canonical channel name plus any stable presentational data needed for `LIST`, such as topic text, derived channel modes, and current visible member count

#### 11.4.2 Symbolic Result Conventions

For the reusable semantic operations in [Reusable Adapter Semantic Derive Operations](#spec-reusable-adapter-semantic-derive-operations):

- symbolic `reason` values SHOULD be stable adapter-level identifiers rather than human-language error text
- programs SHOULD map those symbolic identifiers to IRC numerics and messages appropriate for the client surface
- implementations claiming this profile SHOULD use stable symbolic reasons for at least:
  - `+i`
  - `+b`
  - `+k`
  - `+l`
  - `+m`
  - `+t`
  - `deleted`
  - `not_operator`
  - `not_member`
  - `auth_required`
  - `state_unavailable`

<a name="spec-canonical-irc-role-and-channel-mode-mapping"></a>
<a name="115-canonical-irc-role-and-channel-mode-mapping"></a>

### 11.5 Canonical IRC Role and Channel-Mode Mapping

To provide interoperable IRC behavior without defining a second generic moderation model, this profile reserves the following `NIP-29` role labels for IRC presentation:

- `irc.operator`
- `irc.voice`

For this profile:

- `irc.operator` maps to IRC channel privilege `+o` and presentational prefix `@`
- `irc.voice` maps to IRC channel privilege `+v` and presentational prefix `+`
- if a user has both roles, `@` takes precedence over `+` in IRC presentational contexts such as `353`
- `irc.operator` grants authority to issue `KICK`, to manage `+o`, `+v`, `+i`, `+m`, and `+t`, and to set the channel topic even when `+t` is active
- `irc.operator` also grants authority to manage `+b`, `+e`, `+I`, `+k`, and `+l`
- `irc.voice` grants authority to speak in a `+m` channel but does not by itself grant moderation authority

The following channel-flag mappings are defined by this profile:

- `NIP-29` group metadata flag `closed` maps to IRC channel mode `+i`
- a profile-defined `39000` metadata tag `["mode", "moderated"]` maps to IRC channel mode `+m`
- a profile-defined `39000` metadata tag `["mode", "topic-restricted"]` maps to IRC channel mode `+t`
- a profile-defined repeated metadata tag `["ban", "<irc_mask>"]` maps to the current authoritative IRC ban list exposed through `+b`
- a profile-defined repeated metadata tag `["except", "<irc_mask>"]` maps to the current authoritative IRC ban-exception list exposed through `+e`
- a profile-defined repeated metadata tag `["invite-except", "<irc_mask>"]` maps to the current authoritative IRC invite-exception list exposed through `+I`
- a profile-defined metadata tag `["key", "<opaque_key>"]` maps to IRC channel mode `+k`
- a profile-defined metadata tag `["limit", "<positive_integer>"]` maps to IRC channel mode `+l`
- a profile-defined metadata tag `["status", "tombstoned"]` marks the hosted authoritative channel as explicitly deleted for discovery, `LIST`, and `JOIN` purposes
- authoritative `NIP-29` metadata flag `private` maps to profile-defined `LIST` redaction for non-members rather than to a writable IRC mode letter
- authoritative `NIP-29` metadata flag `hidden` maps to profile-defined `LIST` omission for non-members rather than to a writable IRC mode letter
- authoritative `NIP-29` metadata flag `restricted` maps to request-mediated admission for closed hosted channels and does not by itself suppress `LIST`

For this profile:

- `+n` is treated as an implicit presentational mode for authoritative hosted channels; an implementation MAY include it in `MODE <channel>` replies, but this profile does not define a writable toggle for `+n`
- this profile defines only mask-based `+b` bans
- a matching `+e` mask overrides an otherwise matching `+b` mask for IRC `JOIN` admission
- a matching `+I` mask overrides `+i` admission denial for IRC `JOIN`
- a configured `+k` key denies `JOIN` with symbolic reason `+k` unless the supplied join key matches
- a configured `+l` limit denies `JOIN` with symbolic reason `+l` when the current authoritative present-member count already meets the limit and the joining actor is not already a durable member
- `MODE <channel>` replies for authoritative hosted channels MUST include `+k` and `+l` arguments when those modes are present
- `MODE <channel> +e` with no mask argument MUST render the authoritative exception list through `348`/`349`
- `MODE <channel> +I` with no mask argument MUST render the authoritative invite-exception list through `346`/`347`
- for a `private` hosted channel, non-members MUST still see the channel in `LIST`, but the presented visible-user count MUST be `0` and the presented topic text MUST be empty
- for a `hidden` hosted channel, non-members MUST NOT see the channel in `LIST`
- current durable members of a `private` or `hidden` hosted channel MAY still see the ordinary authoritative `LIST` entry for that channel
- `restricted` hosted channels remain `LIST`-visible unless another visibility rule suppresses them
- this profile still does not define authoritative mappings for secret/private IRC mode letters or other IRC channel modes beyond `+o`, `+v`, `+i`, `+m`, `+t`, `+b`, `+e`, `+I`, `+k`, and `+l`

<a name="spec-authoritative-command-mapping-and-enforcement"></a>
<a name="116-authoritative-command-mapping-and-enforcement"></a>

### 11.6 Authoritative Command Mapping and Enforcement

For a channel using the profile in [Optional `NIP-29`-Backed Authoritative Moderated-Channel Profile](#spec-optional-nip-29-backed-authoritative-moderated-channel-profile), the following IRC commands are defined authoritatively rather than observationally:

- `KICK <channel> <nick> [:reason]`
- `MODE <channel> +o <nick>`
- `MODE <channel> -o <nick>`
- `MODE <channel> +v <nick>`
- `MODE <channel> -v <nick>`
- `MODE <channel> +i`
- `MODE <channel> -i`
- `MODE <channel> +m`
- `MODE <channel> -m`
- `MODE <channel> +t`
- `MODE <channel> -t`
- `MODE <channel> +b`
- `MODE <channel> +b <mask>`
- `MODE <channel> -b <mask>`
- `MODE <channel> +e`
- `MODE <channel> +e <mask>`
- `MODE <channel> -e <mask>`
- `MODE <channel> +I`
- `MODE <channel> +I <mask>`
- `MODE <channel> -I <mask>`
- `MODE <channel> +k <key>`
- `MODE <channel> -k`
- `MODE <channel> +l <count>`
- `MODE <channel> -l`
- `OVERNETCHANNEL DELETE <channel>`
- `OVERNETCHANNEL UNDELETE <channel>`
- `OVERNETCHANNEL INVITES <channel>`
- `OVERNETCHANNEL REQUESTS <channel>`

For this profile:

- an authoritative `KICK` MUST be accepted only from a client whose bound pubkey currently has role `irc.operator`
- an authoritative `KICK` MUST map to the corresponding `NIP-29` remove-user action for the targeted current member
- the target of `MODE +o`, `MODE -o`, `MODE +v`, and `MODE -v` MUST already be a current member of the authoritative channel
- `MODE +o` and `MODE -o` MUST add or remove role `irc.operator` for the targeted current member using the corresponding `NIP-29` user-update surface
- `MODE +v` and `MODE -v` MUST add or remove role `irc.voice` for the targeted current member using the corresponding `NIP-29` user-update surface
- `MODE +i` and `MODE -i` MUST add or remove the authoritative `NIP-29` `closed` metadata flag
- `MODE +m` and `MODE -m` MUST add or remove profile metadata tag `["mode", "moderated"]`
- `MODE +t` and `MODE -t` MUST add or remove profile metadata tag `["mode", "topic-restricted"]`
- `MODE +b <mask>` MUST add one current authoritative ban entry `["ban", "<mask>"]`
- `MODE -b <mask>` MUST remove that current authoritative ban entry when present
- `MODE <channel> +b` with no `<mask>` parameter MUST return the current authoritative ban list rather than mutating channel state
- when a hosted channel is both `closed` and `restricted`, an authenticated client that is not already admitted by current membership, invite, or invite-exception SHOULD have `JOIN` interpreted as a request-mediated `9021` join request rather than as an ordinary `+i` denial
- that request-mediated `JOIN` MUST NOT emit ordinary IRC join bootstrap until the actor is separately admitted
- an implementation SHOULD avoid accumulating duplicate pending join requests for the same pubkey and hosted channel
- `OVERNETCHANNEL DELETE <channel>` is a profile-defined IRC extension command, not a standard IRC command
- `OVERNETCHANNEL DELETE <channel>` MUST update the authoritative group metadata so the bound hosted channel becomes tombstoned according to [Authoritative Source and Derived State](#spec-authoritative-source-and-derived-state)
- only a current `irc.operator` for the hosted authoritative channel MAY issue `OVERNETCHANNEL DELETE <channel>`
- after a hosted authoritative channel is tombstoned, `LIST` MUST omit it and `JOIN` MUST fail as though the channel no longer exists
- `OVERNETCHANNEL UNDELETE <channel>` is a profile-defined IRC extension command, not a standard IRC command
- `OVERNETCHANNEL UNDELETE <channel>` MUST remove the profile tombstone tag for the bound hosted channel without changing its deterministic binding
- only an authenticated client whose authoritative pubkey still retains role `irc.operator` for the tombstoned hosted channel MAY issue `OVERNETCHANNEL UNDELETE <channel>`
- `OVERNETCHANNEL UNDELETE <channel>` MUST restore prior retained metadata and durable membership state while leaving present-member state empty until users `JOIN` again
- this profile does not define any implicit or automatic recreation of a tombstoned hosted authoritative channel through `JOIN`
- `OVERNETCHANNEL INVITES <channel>` MUST return the current targeted authoritative pending-invite set using:
  - one or more `336 <nick> <channel> <target_pubkey> <invite_code>` lines
  - one terminating `337 <nick> <channel> :End of authoritative invite list` line
- only a current `irc.operator` for the hosted authoritative channel MAY issue `OVERNETCHANNEL INVITES <channel>`
- `OVERNETCHANNEL REQUESTS <channel>` MUST return the current pending authoritative join-request set using:
  - one or more `338 <nick> <channel> <requester_pubkey> <actor_mask_or_*>` lines
  - one terminating `339 <nick> <channel> :End of authoritative join request list` line
- only a current `irc.operator` for the hosted authoritative channel MAY issue `OVERNETCHANNEL REQUESTS <channel>`
- unsupported writable mode letters MUST be rejected rather than silently ignored
- when a client lacks the required operator privilege for `KICK`, writable `MODE`, or a topic change blocked by `+t`, the implementation MUST return `482 ERR_CHANOPRIVSNEEDED`
- when a channel is currently `+m` and a client lacking both `irc.operator` and `irc.voice` attempts channel-targeted `PRIVMSG` or `NOTICE`, the implementation MUST reject that send with `404 ERR_CANNOTSENDTOCHAN`
- a `closed` / `+i` channel MUST NOT grant new authoritative membership through ordinary local IRC `JOIN` alone without an invite or other authorized `NIP-29` admission path
- an attempted authoritative `JOIN` whose current IRC user mask matches one current authoritative `+b` entry MUST be rejected with `474 ERR_BANNEDFROMCHAN`
- the IRC user mask evaluated for `+b` matching MUST be the mask the authoritative adapter observed for the joining client connection, not a mask asserted by the joining client; only the authoritative adapter that terminates the IRC connection observes the joining client's real IRC user mask

The mask an authoritative hosted-channel relay sees on a `9021` join request is carried by the publisher and is trustworthy only when the publisher is the authoritative adapter that observed the connection. A relay authorizing join requests published to it does not observe the joining client's network origin and cannot cryptographically verify the asserted mask. Therefore, for a channel with one or more active ban masks:

- relay-side `+b` mask enforcement is best-effort; a publisher that controls its own delegated session key can assert an arbitrary `overnet_irc_mask`, so mask bans MUST NOT be relied on as the authoritative exclusion mechanism
- an authoritative hosted-channel relay MUST NOT treat a `9021` join request that omits a well-formed non-empty `overnet_irc_mask` tag as unbanned; it MUST reject such a request rather than admit an actor whose mask cannot be evaluated against the active bans
- the authoritative, non-evadable exclusion mechanism for a hosted channel is `9001` pubkey removal together with a `closed` channel; operators MUST use pubkey removal, not mask bans alone, when hard exclusion of a specific authenticated identity is required

This profile does not yet require one exact IRC numeric for initial join-request submission; an implementation MAY use a server notice or another stable implementation-defined acknowledgement path.

<a name="spec-authoritative-irc-presentation-extensions"></a>
<a name="117-authoritative-irc-presentation-extensions"></a>

### 11.7 Authoritative IRC Presentation Extensions

An authoritative implementation MUST extend the minimal IRC presentation slice in [Minimal Server-Side IRC Presentation](#spec-minimal-server-side-irc-presentation) as follows:

- `353` name-list output for an authoritative channel SHOULD prefix nicks with `@` or `+` according to the current authoritative role mapping defined in [Canonical IRC Role and Channel-Mode Mapping](#spec-canonical-irc-role-and-channel-mode-mapping)
- `MODE <channel>` query replies for an authoritative channel SHOULD reflect the currently active derived channel flags from [Canonical IRC Role and Channel-Mode Mapping](#spec-canonical-irc-role-and-channel-mode-mapping) in a stable deterministic order
- a successful authoritative change to `+o`, `+v`, `+i`, `+m`, or `+t` MUST be rendered back to joined IRC clients as a corresponding IRC `MODE` line
- a successful authoritative change to `+b` or `-b` MUST be rendered back to joined IRC clients as a corresponding IRC `MODE` line including the affected ban mask
- an authoritative membership removal caused by moderator action SHOULD be rendered back to joined IRC clients as IRC `KICK`
- an authoritative membership removal that is known to correspond to the target user's own accepted leave request SHOULD be rendered as `PART` rather than `KICK`
- when rendering an authoritative `MODE` or `KICK` line, the prefix nick SHOULD use the current presentational nick of the acting authenticated user when the implementation has one; otherwise the implementation MAY use the server name or another stable implementation-defined authoritative prefix
- `MODE <channel> +b` list queries SHOULD be rendered using `367 RPL_BANLIST` for each current authoritative mask and `368 RPL_ENDOFBANLIST` at the end of the list
- `LIST` for authoritative hosted channels SHOULD apply the `private`, `hidden`, and `restricted` presentation rules defined in [Canonical IRC Role and Channel-Mode Mapping](#spec-canonical-irc-role-and-channel-mode-mapping)
- successful request-mediated `JOIN` submission for a `restricted` hosted channel SHOULD be acknowledged through a stable client-visible notice path
- `OVERNETCHANNEL INVITES <channel>` SHOULD be rendered using the `336`/`337` lines defined in [Authoritative Command Mapping and Enforcement](#spec-authoritative-command-mapping-and-enforcement)
- `OVERNETCHANNEL REQUESTS <channel>` SHOULD be rendered using the `338`/`339` lines defined in [Authoritative Command Mapping and Enforcement](#spec-authoritative-command-mapping-and-enforcement)

This profile does not require every authoritative moderation-state transition to be re-emitted as a generic Overnet core event. The authoritative source remains the `NIP-29` group state and its accepted control events.

## 12. Query and Subscription Expectations

An implementation MAY expose IRC-adapted channel messages through ordinary Overnet event query and subscription mechanisms.

This specification does not yet define mandatory backlog depth, replay semantics, or presence synchronization behavior.

If history is partial or live observation begins after the adapter connects, the adapter SHOULD disclose that fact through limitations or deployment-specific capability information rather than implying a complete archive.

<a name="spec-minimal-server-side-irc-presentation"></a>
<a name="13-minimal-server-side-irc-presentation"></a>

## 13. Minimal Server-Side IRC Presentation

This section defines optional server behavior for presenting Overnet-backed
channels to IRC clients. Here, *server* means an implementation claiming this
section; requirements for additional optional features apply only when those
features are supported.

This section does not define:

- full IRC server conformance
- complete numeric reply behavior beyond baseline registration
- operator-service behavior beyond the compatibility queries and optional nickname ownership defined here
- write-back to an upstream IRC network
- multi-server federation

### 13.1 Registration Baseline

The server MUST accept client registration through:

- `NICK <nick>`
- `USER <username> 0 * :<realname>`

The implementation MUST accept those commands in either order.

<a name="spec-capability-negotiation-compatibility-baseline"></a>
<a name="1311-capability-negotiation-compatibility-baseline"></a>

#### 13.1.1 Capability Negotiation Compatibility Baseline

Before registration completes, the server MUST accept:

- `CAP LS`
- `CAP LS <version>`
- `CAP REQ :<capabilities>`
- `CAP END`

For the empty-capability baseline, the implementation advertises no optional IRC capabilities.

When the client sends `CAP LS` or `CAP LS <version>`, an implementation with no optional capabilities enabled MUST reply with:

- `:<server_name> CAP * LS :`

When the client sends `CAP REQ :<capabilities>`, an implementation with no matching optional capabilities enabled MUST reject the request with:

- `:<server_name> CAP * NAK :<capabilities>`

When the client sends `CAP END`, the implementation MAY emit no reply.

This section does not require support for `CAP LIST`, `CAP CLEAR`, or capability enablement.

An implementation MAY advertise additional optional capabilities beyond the empty baseline above when another section of this specification defines them.

<a name="spec-optional-overnet-e2ee-capability"></a>
<a name="13111-optional-overnet-e2ee-capability"></a>

#### 13.1.1.1 Optional `overnet-e2ee` Capability

An implementation of the optional endpoint-blind E2E IRC client profile MUST advertise IRC capability token:

- `overnet-e2ee`

When such an implementation receives:

- `CAP LS`
- `CAP LS <version>`

it MUST include `overnet-e2ee` in the advertised capability list.

When such an implementation receives:

- `CAP REQ :overnet-e2ee`

it MUST reply with:

- `:<server_name> CAP * ACK :overnet-e2ee`

If a `CAP REQ` request mixes `overnet-e2ee` with any unsupported capability token, the implementation MAY reject the entire request with:

- `:<server_name> CAP * NAK :<capabilities>`

#### 13.1.1.2 Optional `OVERNETAUTH` Explicit Binding and Delegation

An authoritative implementation MAY additionally support the explicit registered-client command surface defined in [`OVERNETAUTH` Explicit Pubkey Binding](#spec-overnetauth-explicit-pubkey-binding) and [Session-Scoped Delegation for Relay-Backed Authoritative Writes](#spec-session-scoped-delegation-for-relay-backed-authoritative-writes):

- `OVERNETAUTH CHALLENGE`
- `OVERNETAUTH AUTH <base64_json_event>`
- `OVERNETAUTH DELEGATE`
- `OVERNETAUTH DELEGATE <base64_json_event>`

When `OVERNETAUTH` is supported:

- `OVERNETAUTH CHALLENGE` MUST return one server `NOTICE` or another non-error implementation-defined reply containing the issued challenge token
- `OVERNETAUTH AUTH <base64_json_event>` MUST return one success reply that identifies the newly bound authoritative pubkey when validation succeeds
- `OVERNETAUTH DELEGATE` MAY return relay-backed delegation parameters using a server `NOTICE` or another implementation-defined non-error reply
- `OVERNETAUTH DELEGATE <base64_json_event>` MUST return one success reply when delegation is accepted for the current authenticated IRC client connection
- the implementation MUST reject `OVERNETAUTH DELEGATE` when no current authenticated authoritative pubkey is bound for that IRC client connection

This section does not require one specific success-text wording for the implementation-defined `NOTICE` forms above.

The local agent defined by the [Overnet Authentication Specification](../auth.md) MAY be used to automate this command surface, but any such automation MUST preserve the semantics defined in [Local Auth-Agent and Bridge Compatibility](#spec-local-auth-agent-and-bridge-compatibility).

<a name="spec-optional-sasl-capability-for-authoritative-nostr"></a>
<a name="13113-optional-sasl-capability-for-authoritative-nostr"></a>

#### 13.1.1.3 Optional `sasl` Capability for Authoritative `NOSTR`

An authoritative implementation MAY additionally advertise IRC capability token:

- `sasl`

When this optional capability is implemented:

- `CAP LS` and `CAP LS <version>` MUST include `sasl` in the advertised capability list
- `CAP REQ :sasl` MUST be acknowledged with `:<server_name> CAP * ACK :sasl`
- `AUTHENTICATE NOSTR` MUST begin the SASL exchange defined in [Optional SASL `NOSTR` Binding Surface](#spec-optional-sasl-nostr-binding-surface)
- an unsupported SASL mechanism MUST fail rather than silently falling back to a different mechanism
- the implementation SHOULD emit `903 RPL_SASLSUCCESS` on successful SASL completion
- the implementation SHOULD emit `904 ERR_SASLFAIL` on failed SASL completion
- if the client begins SASL before registration completes, the implementation MAY defer registration completion until SASL finishes and the client sends `CAP END`

This section does not require support for `PLAIN`, `EXTERNAL`, `ECDSA-NIST256P-CHALLENGE`, or any non-`NOSTR` SASL mechanism.

<a name="spec-optional-overnetkey-registration-and-lookup"></a>
<a name="13114-optional-overnetkey-registration-and-lookup"></a>

#### 13.1.1.4 Optional `OVERNETKEY` Registration and Lookup

An implementation of the optional endpoint-blind E2E IRC client profile MUST accept the following registered-client commands after `overnet-e2ee` capability negotiation succeeds:

- `OVERNETKEY SET <pubkey>`
- `OVERNETKEY GET <nick>`

For this profile:

- `<pubkey>` MUST be a 64-character lowercase hex public key string used by the client for `NIP-17` private direct messaging
- `OVERNETKEY SET <pubkey>` associates that public key with the currently registered client nick
- `OVERNETKEY GET <nick>` returns the currently associated public key for that nick when available
- an implementation MAY return the `GET` result using a server `NOTICE` or another implementation-defined non-error reply form
- an implementation MAY allow later `OVERNETKEY SET` commands to rotate the associated public key for the current client

This section does not require persistent long-term key directories, trust-on-first-use policy, or global identity verification beyond the explicit per-client key advertisement described here.

<a name="spec-baseline-command-validation-and-error-numerics"></a>
<a name="1312-baseline-command-validation-and-error-numerics"></a>

#### 13.1.2 Baseline Command Validation and Error Numerics

The server MUST emit at least the following IRC error numerics in the listed situations:

| Numeric | Name | Required situation |
|---|---|---|
| `421` | `ERR_UNKNOWNCOMMAND` | A command name is not recognized by this section's baseline server behavior. |
| `431` | `ERR_NONICKNAMEGIVEN` | A client sends `NICK` without a nickname parameter. |
| `451` | `ERR_NOTREGISTERED` | A client sends `JOIN`, `PART`, `PRIVMSG`, `NOTICE`, `TOPIC`, `NAMES`, `MODE`, `USERHOST`, `WHO`, `WHOIS`, `LUSERS`, `LIST`, `OVERNETKEY`, or `OVERNETAUTH` before registration completes. |
| `461` | `ERR_NEEDMOREPARAMS` | A client sends `USER`, `JOIN`, `PART`, `PRIVMSG`, `NOTICE`, `TOPIC`, `NAMES`, `MODE`, `USERHOST`, `WHO`, `WHOIS`, `OVERNETKEY`, `OVERNETAUTH`, `AUTHENTICATE`, or `CAP REQ` without the required parameter set for that command. |
| `401` | `ERR_NOSUCHNICK` | A client sends direct-message `PRIVMSG`, direct-message `NOTICE`, or `WHOIS` for a nick target that does not match any currently connected nick under the comparison rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline). |
| `403` | `ERR_NOSUCHCHANNEL` | A command in this section requires a channel target but the supplied target is not syntactically a valid IRC channel name. |
| `442` | `ERR_NOTONCHANNEL` | A registered client sends channel `PART`, channel-targeted `PRIVMSG`, channel-targeted `NOTICE`, channel `TOPIC`, or channel `MODE` for a channel that the implementation does not currently treat as joined for that client under the comparison rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline). |

For this baseline:

- `<server_name>` is the same server-presentable name used for numeric `001`
- the target parameter before the command-specific argument SHOULD be the client's current nick when available, or `*` before the client has a registered nick
- `401` uses the form `:<server_name> 401 <target> <nick> :No such nick/channel`
- `403` uses the form `:<server_name> 403 <target> <channel> :No such channel`
- `442` uses the form `:<server_name> 442 <target> <channel> :You're not on that channel`
- `461` uses the form `:<server_name> 461 <target> <command> :Not enough parameters`

An authoritative implementation MUST additionally support:

- `404 ERR_CANNOTSENDTOCHAN` for the `+m` enforcement case defined in [Authoritative Command Mapping and Enforcement](#spec-authoritative-command-mapping-and-enforcement)
- `482 ERR_CHANOPRIVSNEEDED` for the privilege-denial cases defined in [Authoritative Command Mapping and Enforcement](#spec-authoritative-command-mapping-and-enforcement)

An implementation of optional SASL `NOSTR` ([Optional `sasl` Capability for Authoritative `NOSTR`](#spec-optional-sasl-capability-for-authoritative-nostr)) SHOULD additionally support:

- `903 RPL_SASLSUCCESS`
- `904 ERR_SASLFAIL`

<a name="spec-rfc1459-style-comparison-baseline"></a>
<a name="1313-rfc1459-style-comparison-baseline"></a>

#### 13.1.3 RFC1459-Style Comparison Baseline

For this section, implementations MUST compare IRC nick and channel names using the following baseline RFC1459-style case-folding rules:

- ASCII `A-Z` compare equal to `a-z`
- `[` compares equal to `{`
- `]` compares equal to `}`
- `\` compares equal to `|`
- `^` compares equal to `~`

For this baseline:

- nick uniqueness MUST be enforced using that folded comparison
- a nick target used for direct-message delivery or direct-message validation MUST be matched using that folded comparison
- channel membership matching for `JOIN`, `PART`, channel-targeted `PRIVMSG`, channel-targeted `NOTICE`, `TOPIC`, and `NAMES` MUST be performed using that folded comparison
- an implementation MAY preserve a presentational nick spelling or channel spelling for rendered IRC lines, but it MUST NOT treat spellings that compare equal under this section as distinct current IRC identities or distinct current joined channels

For this section, a nick value is unique per current server instance.

The server MUST NOT accept a `NICK` value that is already assigned to another currently connected client connection.

If an unregistered client sends `NICK <nick>` and `<nick>` is already in use, the implementation MUST reject it with:

- `:<server_name> 433 * <nick> :Nickname is already in use`

If a registered client sends `NICK <new_nick>` and `<new_nick>` is already in use, the implementation MUST reject it with:

- `:<server_name> 433 <current_nick> <new_nick> :Nickname is already in use`

For this baseline:

- `<server_name>` is the same server-presentable name used for registration numerics such as `001`
- a failed `433` collision response MUST leave the client's current nick unchanged
- a successful nick change MUST release the client's previous live nick occupancy
- a client disconnect MUST release that client's current live nick occupancy
- a released nick is available for reuse subject to any persistent ownership under [Optional Persistent Nickname Ownership](#spec-optional-persistent-nickname-ownership); changing nick or disconnecting MUST NOT remove such ownership

Once `NICK` and `USER` have been accepted, any CAP/SASL registration deferral
under [Capability Negotiation Compatibility Baseline](#spec-capability-negotiation-compatibility-baseline) has ended, and any applicable nickname ownership check
under [Optional Persistent Nickname Ownership](#spec-optional-persistent-nickname-ownership) has succeeded, the implementation MUST treat that client
as registered and MUST emit at least numeric `001` as a welcome reply.

<a name="spec-optional-persistent-nickname-ownership"></a>
<a name="13131-optional-persistent-nickname-ownership"></a>

#### 13.1.3.1 Optional Persistent Nickname Ownership

An authoritative IRC server MAY support persistent nickname ownership using the
authenticated actor binding in [Authenticated Actor Binding](#spec-authenticated-actor-binding). This is IRC server authorization
state scoped to one configured network, with one authoritative ownership
registry for that network. Frontends sharing it MUST use that same registry;
matching network labels alone MUST NOT merge ownership or establish trust.
A single-server deployment MAY keep the registry in its existing persistent
storage without a separate service.

This feature does not claim support for the [naming and hosting profile](../naming.md),
whose current IRC binding covers hosted channels. It adds no global nickname
namespace or transferable naming record.

##### Registry and identity

Each ownership record binds the RFC1459-folded nickname from [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline) to
one owner identity public key. Presentational spelling MAY be retained, but
case-equivalent spellings MUST address the same record. Only nicknames accepted
by the server's nickname syntax may be claimed.

- The owner MUST be the authenticated identity public key bound to the requesting
  IRC connection, not a public key supplied as a command argument, an
  `OVERNETKEY` advertisement, or a delegated session signing key.
- Authentication MUST follow [Authenticated Actor Binding](#spec-authenticated-actor-binding) and the shared authentication rules.
  The server MUST NOT require a nickname password or the user's private key.
- Claim creation and release MUST be atomic and durably stored before success
  is acknowledged. Concurrent claims for the same folded nick MUST produce at
  most one owner. Repeating a claim by that same owner MUST report success
  without changing ownership.
- Ownership MUST survive nick changes, disconnects, delegation expiry, and
  server restarts. Only an explicit release by the owning identity removes it.
- Unavailable or malformed registry state MUST NOT be treated as an empty
  registry. If current ownership cannot be established, the server MUST refuse
  the affected claim, release, registration, or nickname change.

Network policy MAY restrict new claims. Such a restriction MUST NOT reassign
an existing claim or authorize its release by another identity. Transfers, key
rotation, administrative reassignment, and recovery after loss of the owner's
key are outside this initial feature.

##### NickServ commands

The server MUST reserve `NickServ`, including all case-equivalent spellings,
for its own service and MUST NOT allow clients to use or claim that nick.
Registered clients use ordinary IRC messages:

| IRC command | Meaning |
|---|---|
| `PRIVMSG NickServ :REGISTER` | Claim the connection's current nickname for its authenticated identity. |
| `PRIVMSG NickServ :DROP <nick>` | Release the named nickname, only if the authenticated identity owns it. |

For example, a user already signed in through SASL `NOSTR` can enter
`/msg NickServ REGISTER` in a conventional IRC client. No additional password
or authentication exchange is required. Merely connecting or sending `NICK`
MUST NOT create a persistent claim.

Both operations MUST require a currently authenticated connection. A claim
owned by another identity MUST be refused. Releasing an unclaimed nickname
MUST report that it is unclaimed. Release MUST remove only the ownership
record; it MUST NOT disconnect the current occupant or free live occupancy.

The service name MUST use the comparison rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline), and command
words MUST be ASCII case-insensitive. Unsupported commands and extra arguments,
including password arguments, MUST be rejected without changing ownership.
The server MUST handle these service messages locally, not forward them to an
ordinary client or emit them as adapted direct-message events. It MUST reply
with a service `NOTICE` identifying the nickname and either success or the
reason for refusal, such as authentication required, owned by another identity,
not owned by the requester, unclaimed, invalid command, or registry unavailable.

##### Nickname use and authentication order

A claimed nickname MUST be usable only by a connection authenticated as its
owner. Ownership checks MUST apply before registration completes, on later
`NICK` changes, and when the connection's authenticated identity changes.
Frontends MUST also enforce changes to registry ownership so that a new claim
cannot leave a non-owner active under that nickname.
Existing live-nick collision rules still apply: a second connection MUST NOT
displace an existing occupant, even when both authenticate as the same owner.

An initial `NICK` commonly precedes SASL. The server MUST allow authentication
negotiation to finish before deciding whether an otherwise available claimed
nickname belongs to that client. Until ownership is proved, that requested
nickname MUST remain pending: it MUST NOT appear as an active user, authorize
messages or channel activity, or occupy the nick so as to block a proven owner.

When registration would otherwise complete, a pending nickname whose owner
does not match the authenticated identity MUST be refused without sending
`001`. A later unauthorized `NICK` change MUST leave the current nick unchanged.
These ownership refusals MUST use numeric `433` with the baseline target and
nickname parameters and explanatory text such as `Nickname is reserved`.
An unauthenticated client can instead register with an unused, unclaimed nick,
authenticate using `OVERNETAUTH`, and then request its owned nick.

If an authenticated binding is cleared or changed to a different identity,
the server MUST move the connection to an unused, unclaimed nick or disconnect
it before exposing further activity under a nick owned by the previous
identity. A nickname reservation itself MUST NOT authenticate a connection or
grant channel membership, moderation rights, or session delegation.

#### 13.1.4 Registration Reply Prelude Compatibility

After registration completes, the server MUST emit at least the following numeric reply prelude in this order:

- `:<server_name> 001 <nick> :Welcome to Overnet IRC`
- `:<server_name> 005 <nick> CASEMAPPING=rfc1459 CHANTYPES=#& NETWORK=<network> :are supported by this server`
- `:<server_name> 422 <nick> :MOTD File is missing`

For this baseline:

- `<server_name>` is the same server-presentable name used elsewhere in this section
- `<nick>` is the client's current registered nick
- `<network>` is the current IRC network identifier presented by the implementation
- this section standardizes only the listed `005` tokens; implementations MAY advertise additional compatible tokens
- this baseline uses `422 ERR_NOMOTD` rather than requiring a full `375` / `372` / `376` MOTD sequence

#### 13.1.5 Minimal Channel MODE Query Compatibility

After registration completes, the server MUST accept the following read-only `MODE` queries:

- `MODE <nick>`
- `MODE <channel>`

For this baseline:

- when the client sends `MODE <nick>`, `<nick>` MUST match the client's current nick under the comparison rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline)
- for a self `MODE <nick>` query, the implementation MUST reply with:
  - `:<server_name> 221 <nick> +`
- `<channel>` MUST be treated as a channel target using the comparison rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline)
- the client MUST already be joined to that channel under the comparison rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline)
- for a joined-channel `MODE <channel>` query, the implementation MUST reply with:
  - `:<server_name> 324 <nick> <channel> +n`
- `<channel>` in that reply SHOULD use the implementation's current presentational channel spelling for the joined channel

This baseline does not require support for:

- any channel mode change command carrying mode arguments
- any additional mode numerics such as topic-lock or creation-time reporting

The authoritative moderated-channel profile in [Optional `NIP-29`-Backed Authoritative Moderated-Channel Profile](#spec-optional-nip-29-backed-authoritative-moderated-channel-profile) extends this baseline with the writable `MODE` surface defined in [Authoritative Command Mapping and Enforcement](#spec-authoritative-command-mapping-and-enforcement).

#### 13.1.6 Minimal USERHOST, WHO, and WHOIS Query Compatibility

After registration completes, the server MUST accept:

- `USERHOST <nick> [<nick> ...]`
- `WHO <channel>`
- `WHOIS <nick>`

For this baseline:

- `USERHOST` nick matching MUST use the comparison rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline)
- for each nick in the request that matches a currently connected nick, the implementation MUST include one reply fragment of the form:
  - `<display_nick>=+<username>@<host>`
- the implementation MUST reply to `USERHOST` with:
  - `:<server_name> 302 <requesting_nick> :<fragment> [<fragment> ...]`
- if none of the requested nicks match a currently connected nick, the implementation MAY reply with an empty `302` trailing parameter
- `WHO <channel>` channel matching MUST use the comparison rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline)
- the client MUST already be joined to that channel under the comparison rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline)
- for each currently visible nick on the channel, the implementation MUST emit one `352` reply of the form:
  - `:<server_name> 352 <requesting_nick> <channel> <username> <host> <server_name> <display_nick> H :0 <realname>`
- after the `352` replies, the implementation MUST emit:
  - `:<server_name> 315 <requesting_nick> <channel> :End of /WHO list.`
- `<channel>` in `352` and `315` SHOULD use the implementation's current presentational channel spelling for the joined channel
- when the implementation does not have authoritative IRC-side values for `<username>`, `<host>`, or `<realname>`, it MAY use stable implementation-defined presentational placeholder values
- `WHOIS` nick matching MUST use the comparison rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline)
- for a `WHOIS <nick>` query whose nick matches a currently connected nick, the implementation MUST emit:
  - `:<server_name> 311 <requesting_nick> <display_nick> <username> <host> * :<realname>`
  - `:<server_name> 312 <requesting_nick> <display_nick> <server_name> :<server_description>`
  - `:<server_name> 318 <requesting_nick> <display_nick> :End of /WHOIS list.`
- `<display_nick>` in those replies SHOULD use the implementation's current presentational nick spelling for the matched nick
- when the implementation does not have authoritative IRC-side values for `<username>`, `<host>`, or `<realname>`, it MAY use stable implementation-defined presentational placeholder values for `WHOIS` in the same way as for `WHO`
- `<server_description>` MAY be a stable implementation-defined presentational description string

For the `<host>` presented in `USERHOST`, `WHO`, and `WHOIS` replies, and in any authoritative IRC user mask derived under [Authority and Moderation](#spec-authority-and-moderation):

- an implementation that terminates the client transport connection SHOULD treat the client's real network transport address, such as its IP address, as private and SHOULD NOT expose it as the presented host unless an operator explicitly configures the implementation to do so
- such an implementation SHOULD instead present a stable cloaked host that does not reveal the underlying transport address
- a cloaked host SHOULD be stable for a given client transport identity so that host presentation and mask matching remain consistent for that identity across queries and reconnections

This baseline does not require support for:

- `WHO` against non-channel masks
- `WHOX`
- multi-target `WHOIS`
- away-state reporting
- hopcount semantics beyond the literal `0` used in this section
- additional `WHOIS` numerics such as channel membership, idle time, account status, secure transport, or operator state

#### 13.1.6.1 Optional Account-Aware Identity Compatibility

An authoritative implementation MAY expose the authenticated authoritative pubkey binding as IRC-facing account identity.

When this optional account-aware identity surface is implemented:

- the visible IRC account name MUST equal the currently bound authoritative pubkey hex string for that client connection
- when no authoritative pubkey is currently bound for that client connection, the IRC account state MUST be treated as logged out
- a successful `OVERNETAUTH AUTH` or SASL `NOSTR` authentication MUST update that IRC account state for the client connection without inventing any separate account namespace

For IRCv3 capability negotiation:

- the implementation MAY advertise `account-tag`
- the implementation MAY advertise `account-notify`
- if `account-tag` is acknowledged, the implementation MUST also behave as if `message-tags` were enabled for that client connection

For `account-tag`:

- when a client connection has enabled both `message-tags` and `account-tag`, the implementation MUST attach IRCv3 message tag `account=<pubkey_hex>` to commands sent by currently authenticated IRC clients
- when the sending IRC client is not currently authenticated, the implementation MUST NOT attach the `account` tag

For `account-notify`:

- when a client connection has enabled `account-notify`, the implementation MUST emit `ACCOUNT` updates for currently visible clients on shared channels, including the client's own later account changes
- when an authenticated IRC client binds a new authoritative pubkey, the implementation MUST emit:
  - `:<nick>!<username>@<host> ACCOUNT <pubkey_hex>`
- when an authenticated IRC client clears its authoritative binding, the implementation MUST emit:
  - `:<nick>!<username>@<host> ACCOUNT *`

For `WHOIS`:

- if the queried nick currently has an authenticated authoritative pubkey bound, the implementation MAY additionally emit:
  - `:<server_name> 330 <requesting_nick> <display_nick> <pubkey_hex> :is logged in as`

#### 13.1.7 Minimal LUSERS Compatibility

After registration completes, the server MUST accept:

- `LUSERS`

For this baseline, the implementation MUST emit at least the following numeric replies:

- `:<server_name> 251 <nick> :There are <users> users and 0 services on 1 server`
- `:<server_name> 252 <nick> 0 :operator(s) online`
- `:<server_name> 253 <nick> 0 :unknown connection(s)`
- `:<server_name> 254 <nick> <channels> :channels formed`
- `:<server_name> 255 <nick> :I have <clients> clients and 1 server`

For this baseline:

- `<users>` is the number of currently registered IRC clients
- `<clients>` is the number of currently connected IRC clients
- `<channels>` is the number of channels the implementation currently exposes in its server-side presentation state
- this section does not require support for additional LUSERS numerics such as `265` or `266`

#### 13.1.8 Minimal TOPIC Query Compatibility

After registration completes, the server MUST accept:

- `TOPIC <channel>`

For this baseline:

- `<channel>` MUST be treated as a channel target using the comparison rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline)
- the client MUST already be joined to that channel under the comparison rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline)
- if the implementation has a current `chat.topic` state available for that channel, it MUST reply with:
  - `:<server_name> 332 <nick> <channel> :<topic>`
- if the implementation does not have a current topic for that channel, it MUST reply with:
  - `:<server_name> 331 <nick> <channel> :No topic is set`
- `<channel>` in those replies SHOULD use the implementation's current presentational channel spelling for the joined channel

This baseline does not require support for:

- topic-setter metadata numerics such as `333`

#### 13.1.9 Minimal LIST Compatibility

After registration completes, the server MUST accept:

- `LIST`
- `LIST <target>`

For this baseline:

- the implementation MUST emit:
  - `:<server_name> 321 <nick> Channel :Users Name`
- for each currently exposed channel in the server-side IRC presentation state that matches the request, the implementation MUST emit:
  - `:<server_name> 322 <nick> <channel> <visible_users> :<topic>`
- after the `322` replies, the implementation MUST emit:
  - `:<server_name> 323 <nick> :End of /LIST`
- `<visible_users>` is the number of currently visible nicks that the implementation currently presents for that channel
- `<topic>` MAY be empty when the implementation does not have a current topic for that channel
- when `LIST <target>` is used and `<target>` is syntactically a channel name, matching MUST use the comparison rules in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline)
- when `LIST <target>` is used with a non-channel target or implementation-defined filter syntax, the implementation MAY ignore the filter and behave like bare `LIST`
- `<channel>` in `322` SHOULD use the implementation's current presentational channel spelling

This baseline does not require support for:

- channel masks or numeric filters beyond the optional behavior above
- secret/private channel visibility rules
- channel creation time or topic-setter metadata

### 13.2 Channel Association and Join Bootstrap Baseline

After registration, the server MUST accept:

- `JOIN <channel>`
- `NAMES <channel>`

For the configured IRC network view served by the implementation, a baseline
channel name `<channel>` MUST map to Overnet object identifier:

```text
irc:<network>:<channel>
```

using the same object identifier rules defined elsewhere in this specification.

For the optional namespace-aware binding in [Optional Namespace-Aware Hosting Binding](#spec-optional-namespace-aware-hosting-binding), that mapping MUST
instead use the registered target object identifier under [Channel Object](#spec-channel-object).

If a registered client joins a channel name that the implementation chooses to expose, the implementation MUST treat that client connection as subscribed to the corresponding `chat.channel` object for the purpose of server-side presentation.

After a successful channel join, the server MUST emit at least the following bootstrap lines to the joining client:

- `:<nick> JOIN <channel>`
- one or more `:<server_name> 353 <nick> = <channel> :<space-separated nicks>` lines
- one terminating `:<server_name> 366 <nick> <channel> :End of /NAMES list.` line

For this baseline:

- `<nick>` is the joining client's current IRC nick
- `<server_name>` is the same server-presentable name used for registration numerics such as `001`
- the `353` nick list MUST include at least the nicks of the client connections that the implementation currently treats as joined to that channel for presentation purposes
- the `353` nick list MUST include the joining client's current nick

For a channel using the authoritative moderated-channel profile in [Optional `NIP-29`-Backed Authoritative Moderated-Channel Profile](#spec-optional-nip-29-backed-authoritative-moderated-channel-profile), the `353` nick list SHOULD additionally apply the prefix rules defined in [Authoritative IRC Presentation Extensions](#spec-authoritative-irc-presentation-extensions).

If the implementation has a current `chat.topic` state available for that channel at join time, it MUST replay that topic to the joining client using the `chat.topic` render form defined in [Outbound Presentation Baseline](#spec-outbound-presentation-baseline) before the terminating `366` line.

When a registered client sends `NAMES <channel>` for a valid IRC channel name, the implementation MUST emit one or more `353` lines followed by one terminating `366` line using the same minimal name-list rules defined above.

<a name="spec-outbound-presentation-baseline"></a>
<a name="133-outbound-presentation-baseline"></a>

### 13.3 Outbound Presentation Baseline

Every outbound IRC line, including numerics and extensions, MUST pass these
serialization checks before emission:

- Prefix and middle-parameter values MUST be nonempty, contain no ASCII control
  character (`U+0000`–`U+001F` or `U+007F`) or space, and MUST NOT begin with `:`.
  Nick fields MUST also satisfy the server's nickname syntax; a nick-only
  prefix MUST NOT contain `!`, `@`, or `:`. A field must not supply its own IRC
  framing or separators.
- Trailing text, including messages, topics, reasons, and encoded extension
  payloads, MUST NOT contain NUL, CR, or LF.
- The serializer MUST insert command separators and exactly one terminating
  CRLF itself. It MUST NOT concatenate unchecked fields into a line.
- If any field cannot be represented under these rules, the implementation
  MUST suppress that entire line and make the rendering failure available to
  the local caller or operator without logging private message content. It
  MUST NOT silently strip characters, truncate the field, or emit additional
  lines from the field. The original Overnet event remains unchanged.

These checks take precedence over the field-substitution rules below. Valid
UTF-8 text, including non-ASCII text in trailing parameters, is preserved.

For a registered client, the server MUST render the following Overnet data to IRC lines when the corresponding audience conditions in this section are satisfied:

| Overnet semantic item | IRC line form |
|---|---|
| `chat.message` event | `:<nick> PRIVMSG <channel> :<text>` |
| `chat.notice` event | `:<nick> NOTICE <channel> :<text>` |
| `chat.dm_message` event | `:<nick> PRIVMSG <target_nick> :<text>` |
| `chat.dm_notice` event | `:<nick> NOTICE <target_nick> :<text>` |
| `chat.topic` state | `:<nick> TOPIC <channel> :<topic>` |
| `chat.join` event | `:<nick> JOIN <channel>` |
| `chat.part` event | `:<nick> PART <channel>` or `:<nick> PART <channel> :<reason>` |
| `chat.quit` event | `:<nick> QUIT` or `:<nick> QUIT :<reason>` |
| `irc.nick` event | `:<old_nick> NICK :<new_nick>` |

For this baseline:

- `<channel>` MUST be the IRC channel name obtained under [Channel Object](#spec-channel-object): from the
  baseline `irc:<network>:<channel>` identifier or the verified naming binding;
  a known presentational spelling MAY be used if it folds to that same name
- the recipient MUST be selected by RFC1459-folded comparison of its registered
  nick with the suffix of `irc:<network>:dm:<nick>`; rendered `<target_nick>`
  MUST use that recipient's current presentational nick
- `chat.message` rendering uses `body.text`
- `chat.notice` rendering uses `body.text`
- `chat.dm_message` rendering uses `body.text`
- `chat.dm_notice` rendering uses `body.text`
- `chat.topic` rendering uses `body.topic`
- `chat.part` rendering uses `body.reason` as the trailing parameter when it is present and non-empty
- `chat.quit` rendering uses `body.reason` as the trailing parameter when it is present and non-empty
- `irc.nick` rendering uses `body.old_nick` as the prefix nick and `body.new_nick` as the new nick parameter
- for `chat.message`, `chat.notice`, `chat.topic`, `chat.join`, `chat.part`, and `chat.quit`, the implementation MUST emit those lines only to client connections currently joined to that channel
- for `chat.dm_message` and `chat.dm_notice`, the implementation MUST emit those lines only to client connections selected by that folded nickname comparison
- for `irc.nick`, the implementation MUST emit the line only to client connections that currently share at least one joined channel with the nick change according to the implementation's current presentation membership view

The authoritative moderated-channel profile in [Optional `NIP-29`-Backed Authoritative Moderated-Channel Profile](#spec-optional-nip-29-backed-authoritative-moderated-channel-profile) adds the `MODE`, `KICK`, and prefixed-`353` presentation rules defined in [Authoritative IRC Presentation Extensions](#spec-authoritative-irc-presentation-extensions).

<a name="spec-optional-endpoint-blind-e2e-dm-presentation"></a>
<a name="1331-optional-endpoint-blind-e2e-dm-presentation"></a>

#### 13.3.1 Optional Endpoint-Blind E2E DM Presentation

An implementation of the optional endpoint-blind E2E IRC client profile MAY render a relay-carried private direct message without decrypting it.

For this profile:

- the runtime-visible private-message item MUST use the opaque endpoint-blind form defined by the [Overnet Private Messaging Specification](../private-messaging.md)
- the rendered IRC line MUST use the same `PRIVMSG` or `NOTICE` command that corresponds to `private_type`
- the trailing parameter MUST use the form:
  - `+overnet-e2ee-v1 <base64_json_transport>`
- `<base64_json_transport>` MUST decode to the visible wrapped transport event object only
- the sender nick used in the IRC prefix MUST come from cleartext presentational metadata such as `sender_identity`, not from decrypted message content
- the implementation MUST NOT decrypt the message body in order to produce that IRC line

This profile is intended for E2E-aware IRC clients or local proxies that decrypt the wrapped event after receipt.

### 13.4 Sender Presentation Baseline

When rendering `chat.message`, `chat.notice`, `chat.dm_message`, `chat.dm_notice`, `chat.topic`, `chat.join`, `chat.part`, or `chat.quit` through this section, the implementation MUST derive an IRC-presentable nick string for `<nick>`.

If `content.provenance.external_identity` is present and is a non-empty string, the implementation MUST use that value as the rendered IRC nick.

If `content.provenance.external_identity` is not available, this version does not define a canonical nick-synthesis rule. In that case, the implementation MAY:

- suppress the render for that item, or
- use a deployment-defined presentational nick

If the implementation uses a deployment-defined presentational nick, it MUST NOT imply authenticated IRC authority, stable global identity, or native IRC authorship that the Overnet data does not actually establish.

When rendering `irc.nick`, the implementation MUST use `body.old_nick` and `body.new_nick` as the authoritative IRC nick values.

If `content.provenance.external_identity` is present on an `irc.nick` event, it MUST equal `body.old_nick`.

### 13.5 Relationship to Existing Inbound Mapping

This section defines only the minimal server-side presentation of Overnet data to IRC clients.

Inbound IRC client commands such as `PRIVMSG`, `NOTICE`, `TOPIC`, and `JOIN` continue to use the IRC-to-Overnet mapping rules defined earlier in this specification when the implementation chooses to expose that behavior.

For a channel using the authoritative moderated-channel profile in [Optional `NIP-29`-Backed Authoritative Moderated-Channel Profile](#spec-optional-nip-29-backed-authoritative-moderated-channel-profile), inbound `KICK` and the writable `MODE` commands defined in [Authoritative Command Mapping and Enforcement](#spec-authoritative-command-mapping-and-enforcement) MUST use the authoritative `NIP-29` mappings from [Authoritative Command Mapping and Enforcement](#spec-authoritative-command-mapping-and-enforcement) rather than the observational adapted-event mapping defined earlier in this specification.

For this baseline:

- an inbound channel-targeted `PRIVMSG` or `NOTICE` continues to map to the corresponding `chat.channel` object
- an inbound non-channel `PRIVMSG` or `NOTICE` MUST map to the corresponding directional `chat.dm` object
- for an inbound non-channel `PRIVMSG <target_nick> :<text>`, the mapped `overnet_oid` MUST be `irc:<network>:dm:<target_nick>`
- for an inbound non-channel `NOTICE <target_nick> :<text>`, the mapped `overnet_oid` MUST be `irc:<network>:dm:<target_nick>`
- `<target_nick>` in those object identifiers MUST be RFC1459-folded, regardless
  of the recipient's current presentational spelling; presentation recovers the
  registered nick using the folded lookup in [Outbound Presentation Baseline](#spec-outbound-presentation-baseline)

If the implementation carries that direct-message item across relays as a private message, it SHOULD apply the [Overnet Private Messaging Specification](../private-messaging.md) rather than publishing the plaintext direct-message body as an ordinary public Overnet core event.

<a name="spec-optional-endpoint-blind-e2e-inbound-dm-profile"></a>
<a name="1351-optional-endpoint-blind-e2e-inbound-dm-profile"></a>

#### 13.5.1 Optional Endpoint-Blind E2E Inbound DM Profile

An implementation of the optional endpoint-blind E2E IRC client profile MUST additionally recognize the following IRC direct-message body form:

- `+overnet-e2ee-v1 <base64_json_transport>`

For this profile:

- the command MUST be an inbound non-channel `PRIVMSG` or `NOTICE`
- the sending client and target client MUST both have successfully negotiated `overnet-e2ee`
- the sending client and target client MUST both have an active `OVERNETKEY` association
- `<base64_json_transport>` MUST decode to the visible kind `1059` wrapped transport event object
- the implementation MUST derive `private_type` from the IRC command rather than from decrypted message content
- the implementation MUST derive `object_id` from the IRC target nick using `irc:<network>:dm:<target_nick>`
- the implementation MUST validate the visible wrapped transport against the target client's advertised key and against the sending client's negotiated E2E session state
- the implementation MUST emit the resulting relay-carried private message using the opaque endpoint-blind candidate form defined by the [Overnet Private Messaging Specification](../private-messaging.md)
- the implementation MUST NOT decrypt the wrapped message body in order to accept, route, or relay it

If any of those conditions are not met, the implementation MUST reject or suppress the E2E delivery attempt using an implementation-defined error or notice path rather than silently treating the ciphertext body as ordinary plaintext chat content.

## 14. Conformance Requirements

An implementation claiming conformance with this IRC adapter specification MUST, at minimum:

- map IRC channel `PRIVMSG` to `chat.message` events on `chat.channel` objects
- map IRC channel `NOTICE` to `chat.notice` events on `chat.channel` objects
- map channel `TOPIC` to `chat.topic` state events on `chat.channel` objects
- map direct-message `PRIVMSG` to `chat.dm_message` events on `chat.dm` objects
- map direct-message `NOTICE` to `chat.dm_notice` events on `chat.dm` objects
- map channel `JOIN` to `chat.join` events on `chat.channel` objects
- map channel `PART` to `chat.part` events on `chat.channel` objects
- map channel-context `QUIT` to `chat.quit` events on `chat.channel` objects
- map channel `KICK` to `chat.kick` events on `chat.channel` objects
- map network `NICK` to `irc.nick` events on `irc.network` objects
- map channel `MODE` to `irc.mode` events on `chat.channel` objects
- use the channel object identity rules in [Channel Object](#spec-channel-object) and direct-message
  identifiers in the `irc:<network>:dm:<nick>` form
- emit adapted provenance with protocol `irc`
- include the required limitation identifiers defined by this specification
- preserve the distinction between adapter identity and IRC sender identity
- resolve IRC origin authority as defined in [Adapter Provenance Authority and Origin Resolution](#spec-adapter-provenance-authority-and-origin-resolution) before presenting any IRC-adapted event as carrying authoritative external attribution, per [Consumer Conformance Obligations](../core.md#spec-consumer-conformance-obligations)

An implementation MAY additionally claim support for the optional derived channel presence state defined in [Derived Channel Presence State](#spec-derived-channel-presence-state).

An implementation MAY additionally claim support for the optional minimal server-side IRC presentation slice defined in [Minimal Server-Side IRC Presentation](#spec-minimal-server-side-irc-presentation).

An implementation MAY additionally claim support for the optional `NIP-29`-backed authoritative moderated-channel profile defined in [Optional `NIP-29`-Backed Authoritative Moderated-Channel Profile](#spec-optional-nip-29-backed-authoritative-moderated-channel-profile).

An implementation MAY additionally claim `irc.naming.nip29.v1` only when it
implements [Optional Namespace-Aware Hosting Binding](#spec-optional-namespace-aware-hosting-binding) and the naming specification's applicable roles.

An implementation claiming that support MUST, at minimum:

- bind each authoritative IRC channel to one stable `NIP-29` group identifier as defined in [Channel-to-Group Binding](#spec-channel-to-group-binding)
- bind each authoritative participating IRC client connection to one authenticated Nostr pubkey as defined in [Authenticated Actor Binding](#spec-authenticated-actor-binding)
- derive authoritative membership, roles, and channel-mode state from the authoritative `NIP-29` group state rather than from nick-local heuristics
- support reserved role labels `irc.operator` and `irc.voice` with the semantics defined in [Canonical IRC Role and Channel-Mode Mapping](#spec-canonical-irc-role-and-channel-mode-mapping)
- map authoritative metadata flag `closed` to IRC channel mode `+i`
- apply the authoritative `private`, `hidden`, and `restricted` visibility and request-mediated-admission rules defined in [Canonical IRC Role and Channel-Mode Mapping](#spec-canonical-irc-role-and-channel-mode-mapping)
- support profile metadata tags `["mode", "moderated"]` and `["mode", "topic-restricted"]` for IRC channel modes `+m` and `+t`
- support repeated profile metadata tags `["ban", "<irc_mask>"]` for IRC channel mode `+b`
- accept authoritative `KICK`
- accept authoritative writable `MODE` for `+o`, `-o`, `+v`, `-v`, `+i`, `-i`, `+m`, `-m`, `+t`, `-t`, `+b`, and `-b`
- accept profile-defined `OVERNETCHANNEL INVITES <channel>` and `OVERNETCHANNEL REQUESTS <channel>`
- enforce `+m` against senders lacking both `irc.operator` and `irc.voice`
- enforce `+t` against topic changes from senders lacking `irc.operator`
- emit `336`, `337`, `338`, `339`, `367`, `368`, `404`, `474`, and `482` in the situations defined in [Authoritative Command Mapping and Enforcement](#spec-authoritative-command-mapping-and-enforcement)
- render authoritative `MODE` and `KICK` changes back out through the IRC presentation surface according to [Authoritative IRC Presentation Extensions](#spec-authoritative-irc-presentation-extensions)

An implementation MAY additionally claim support for persistent nickname
ownership under [Optional Persistent Nickname Ownership](#spec-optional-persistent-nickname-ownership). It MUST, at minimum:

- provide the password-free `NickServ` claim and release commands using the authenticated identity key
- atomically enforce one owner per case-folded nickname and retain claims across disconnects and restarts
- reject unauthenticated claims, another identity's claim or release attempt, and use of a claimed nick by a non-owner
- allow the owner to prove identity through SASL before deciding a pending nickname request, without granting pending requests live occupancy
- preserve live-nick collision checks and prevent identity changes from retaining another identity's nick
- refuse affected operations when authoritative ownership state is unavailable, rather than treating names as unclaimed

An implementation MAY additionally claim support for relay-carried private direct messaging through the [Overnet Private Messaging Specification](../private-messaging.md).

An implementation claiming that support MUST apply the binding rules defined in [Relationship to Private Messaging Transport](#spec-relationship-to-private-messaging-transport).

An implementation MAY additionally claim support for the optional endpoint-blind E2E IRC client profile defined in [Optional `overnet-e2ee` Capability](#spec-optional-overnet-e2ee-capability), [OVERNETKEY Registration and Lookup](#spec-optional-overnetkey-registration-and-lookup), [Endpoint-Blind E2E DM Presentation](#spec-optional-endpoint-blind-e2e-dm-presentation), and [Endpoint-Blind E2E Inbound DM Profile](#spec-optional-endpoint-blind-e2e-inbound-dm-profile).

An implementation claiming that support MUST, at minimum:

- advertise IRC capability token `overnet-e2ee`
- acknowledge `CAP REQ :overnet-e2ee`
- accept `OVERNETKEY SET <pubkey>`
- accept `OVERNETKEY GET <nick>`
- associate one current `NIP-17` recipient pubkey with each E2E-capable registered client connection
- accept inbound non-channel `PRIVMSG` and `NOTICE` bodies in the `+overnet-e2ee-v1 <base64_json_transport>` form
- validate the visible wrapped transport against the target client's advertised key and the sending client's negotiated E2E session state
- emit relay-carried private direct messages using the opaque endpoint-blind private-message candidate form rather than decrypting them
- render opaque relay-carried private direct messages back to E2E-aware IRC clients using the same `+overnet-e2ee-v1 <base64_json_transport>` trailing parameter form
- avoid decrypting the wrapped message body merely to route or present that message through the IRC server surface

An implementation claiming support for that optional server-side slice MUST, at minimum:

- accept `NICK` and `USER` registration and emit at least numeric `001`
- accept `CAP LS`, `CAP REQ`, and `CAP END` before registration and emit the baseline `CAP` replies defined in [Capability Negotiation Compatibility Baseline](#spec-capability-negotiation-compatibility-baseline)
- enforce unique current nick values per currently connected client connection
- emit `433` `ERR_NICKNAMEINUSE` for initial or post-registration nick collisions
- emit baseline validation numerics `421`, `431`, `451`, `461`, `401`, `403`, and `442` in the situations defined in [Baseline Command Validation and Error Numerics](#spec-baseline-command-validation-and-error-numerics)
- compare nick and channel names using the baseline RFC1459-style case-folding rules defined in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline)
- map `JOIN <channel>` into the corresponding channel object scope selected
  under [Channel Object](#spec-channel-object) for client presentation
- accept `NAMES <channel>` and emit the minimal `353`/`366` sequence
- emit channel join bootstrap consisting of `JOIN`, `353`, and `366`
- replay a known current `chat.topic` state to the joining client before completing the minimal join bootstrap
- render `chat.message` events as channel `PRIVMSG`
- render `chat.notice` events as channel `NOTICE`
- render `chat.dm_message` events as direct-message `PRIVMSG`
- render `chat.dm_notice` events as direct-message `NOTICE`
- render `chat.topic` state as channel `TOPIC`
- render `chat.join` events as channel `JOIN`
- render `chat.part` events as channel `PART`
- render `chat.quit` events as `QUIT`
- render `irc.nick` events as `NICK`
- use `provenance.external_identity` as the rendered nick when it is available
- use `body.old_nick` and `body.new_nick` when rendering `irc.nick`

## 15. Open Issues

The following IRC adapter topics remain open:

- richer compatibility guidance for IRC clients that do not support custom SASL mechanisms such as `NOSTR`
- IRCv3-specific enhancements beyond `account-tag`, `account-notify`, `message-tags`, `server-time`, and basic account-aware identity refinement
- broader network-specific case-mapping negotiation beyond the baseline RFC1459-style comparison defined in [RFC1459-Style Comparison Baseline](#spec-rfc1459-style-comparison-baseline)
- additional user-scoped mode mapping beyond `+o` and `+v`
- additional authoritative channel-mode mapping beyond `+i`, `+m`, `+t`, `+b`, `+e`, `+I`, `+k`, and `+l`
- richer approval UX for pending join requests whose requesting pubkey does not currently correspond to a locally connected IRC nick
- recovery or override semantics when no retained operator can issue `OVERNETCHANNEL UNDELETE <channel>`
- richer server numerics, listing, and channel-bootstrap semantics beyond the minimal `JOIN`/topic/`NAMES` bootstrap defined here
- richer direct-message session semantics beyond target-directed `PRIVMSG` and `NOTICE` presentation
- interaction between relay-carried encrypted direct-message transport and richer IRC direct-message session semantics
- write-back and bidirectional synchronization semantics beyond the minimal server-side presentation slice
- discovery and distribution of IRC network authority records ([Adapter Provenance Authority and Origin Resolution](#spec-adapter-provenance-authority-and-origin-resolution)), including how a consumer obtains a candidate network authority record before deciding whether to anchor it
