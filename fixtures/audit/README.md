# September 2026 Spec Audit Regression Scenarios

These vectors record the specification corrections from the 2026-09-15 audit.
They describe semantic conformance cases, not a new application protocol or
claims that an implementation has passed them. The repository fixture validator
checks file structure; downstream tests must execute the scenarios against
their own implementations.

Each JSON file has `description`, `input`, and `expected`. The input model is
`spec-audit-v1`; input and expected cases are paired by their unique `id`.
Only fields material to a case are shown. Unless a case says otherwise, its
events have valid signatures, satisfy the surrounding profile, target one
common object, and have the necessary permissions and available evidence.

- Labels such as `alice`, `adapter`, `G`, and `A` stand for distinct keys,
  grants, or events. A driver constructs complete valid wire objects. Event-ID
  ordering cases require a driver to preserve the indicated lexical ordering.
- `core_valid`, `authorized`, `authenticated`, `admin`, and trusted-history
  values are harness-established facts. They are not remotely supplied proof.
  Negative cases must actually supply invalid evidence or fail the relevant
  trusted binding. `input.caller` in the existing `fixtures/auth/` vectors is
  likewise trusted transport context, separate from the serialized request.
- A harness must establish trusted acceptance history for the exact event ID
  before exercising a historical replay case. Setting a flag in an action
  received from a peer is never sufficient.
- Object-read `states` stand for validated kind `37800` events on the requested
  object; removal targets and grant evidence must be constructed consistently.
  `discarded_required_evidence` exercises a known gap in retained history,
  rather than absence of any known state.
- `raw_json` is input text to the relevant JSON decoder. A harness must not
  decode and re-encode it before testing duplicate-member rejection. Its
  `json_valid` outcome tests this common boundary rule, not all profile fields.
- Ordering cases marked `input_permutations: all` must produce the same output
  for every input permutation. They should also be repeated after replay and
  restart when verifying an implementation's recovery behavior.
- Browser naming cases test the explicit v1 boundary. Existing named channels
  and NickServ claims have different authorization from naming registration.

| Audit finding | Correction and vector | Normative document |
|---|---|---|
| 1 | [Target/removal/grant scope](01-removal-scope.json) | [Removal and Tombstones](../../docs/core.md#spec-removal-and-tombstones) |
| 2 | [Live expiry and trusted replay](02-grant-expiry.json) | [Delegated Action Verification](../../docs/auth.md#spec-delegated-action-verification), [Removal and Tombstones](../../docs/core.md#spec-removal-and-tombstones) |
| 3 | [Native caller and administration](03-native-caller.json) | [Caller Identity and Administration](../../docs/auth.md#spec-caller-identity-and-administration) |
| 4 | [Causal ordering with eligible-event selection](04-authoritative-order.json) | [Authoritative Source and Derived State](../../docs/adapters/irc.md#spec-authoritative-source-and-derived-state) |
| 5 | [Independent topic and presence storage](05-presence-storage.json) | [Derived Channel Presence State](../../docs/adapters/irc.md#spec-derived-channel-presence-state) |
| 6 | [IRC serialization](06-irc-serialization.json) | [Outbound Presentation Baseline](../../docs/adapters/irc.md#spec-outbound-presentation-baseline) |
| 7 | [Author-scoped state and exact removals](07-object-read.json) | [Derived Object Reads](../../docs/relay.md#spec-derived-object-reads) |
| 8 | [Distinct authority identifiers](08-authority-identifiers.json) | [Adapter Authority Records](../../docs/core.md#spec-adapter-authority-records) |
| 9 | [Canonical IRC IDs and folded delivery](09-irc-folding.json) | [Channel Object](../../docs/adapters/irc.md#spec-channel-object), [Outbound Presentation Baseline](../../docs/adapters/irc.md#spec-outbound-presentation-baseline) |
| 10 | [Duplicate JSON members](10-json-members.json) | [Data Type and Encoding Conventions](../../docs/core.md#spec-data-type-and-encoding-conventions) |
| 11 | [Exact dynamic group IDs](11-group-identifiers.json) | [Channel-to-Group Binding](../../docs/adapters/irc.md#spec-channel-to-group-binding) |
| 12 | [Reference shape and multiplicity](12-profile-references.json) | [Profile-Aware Event Validation](../../docs/profile-contracts.md#spec-profile-aware-event-validation) |
| 13 | [Browser v1 provisioning boundary](13-browser-naming.json) | [Named-Channel Provisioning in Version 1](../../docs/user-agent.md#spec-named-channel-provisioning-in-version-1) |
| 14 | [Network regex escaping](14-network-pattern.json) | [IRC contract fixture](../profile-contracts/valid-irc-adapter-contract.json) |
| 15 | Updated current scope and historical-status labels; no executable scenario | [Status](../../docs/status.md), [Core open issues](../../docs/core.md#spec-open-issues-and-future-work) |

The changed presence kind, authority identifiers, IRC identifier folding, and
object-read `author` parameter require coordinated adoption. The
[status document](../../docs/status.md#specification-audit-corrections-2026-09-15)
records the compatibility boundary. Never rewrite a signed fixture or deployed
event and treat its old signature as valid: wire-test drivers must sign the
constructed events anew, and deployments must publish new signed records.
