# Naming and Hosting Authority Fixtures

These fixtures accompany [Naming and Hosting Authority v1](../../docs/naming.md).
They are specification vectors for the reference implementation work; the
current repository validator checks their JSON structure, not their semantic
outcomes.

Each file has the usual `description`, `input`, and `expected` fields.
`input.cases` and `expected.cases` are paired by their unique `id`, not by an
implicit array position.

## Body Shapes

`body-shapes.json` contains actual decoded body values. Each input case names a
`definition` in the `$defs` of
[naming-v1.schema.json](../../schemas/naming-v1.schema.json). The expected
`schema_valid` verdict tests only that definition. A valid shape does not prove
a valid event signature, UTF-8 byte length, canonical URL, permissible
transition, or authority.

The registration body is also an informative complete payload example. Its
hexadecimal keys are test values, not identities to trust in a deployment.

## Semantic Scenarios

The other files use `input.model = naming-semantic-v1`. Their `context` applies
to each case; a case supplies the specific operation, state, and evidence that
exercise the requirement. They describe test scenarios, not a network API or
objects that production code may accept in place of signed events.

- Labels such as `alice`, `registrar`, `host-a`, `commit-1`, and `nonce-current`
  are test-harness identities or references. A driver substitutes distinct
  suitable keys, valid event hashes, and nonces when constructing wire tests.
- `head`, `request`, `candidate`, `history`, and `proof` are semantic projections
  of verified events or durable state. Fields immaterial to a case are omitted;
  a driver constructs complete records satisfying the specification's other
  requirements. Controller and target identity relationships must be preserved.
- `wire_validation` / `history_validation` describe harness preconditions.
  `signature_valid = false` requires the harness to supply a failing signature
  result or an actually forged wire event. None of these switches is a field
  that a remote peer can assert as proof of validation.
- Proof times are Unix seconds. Unless a case supplies a stricter clock error
  bound, use zero error for deterministic boundary tests.
- A concurrent-registration case accepts either winner; exactly one request
  may commit. A driver must actually race or interleave the requests to test a
  registrar's atomicity rather than merely run two independent empty states.
- Provisioning and final-history flags stand for operator-established
  prerequisites required by version 1. They do not specify an automatic
  provisioning or state-transfer protocol.
- Expected `checkpoint`, conflict retention, and unchanged-head fields are
  state assertions, including persistence across restart where indicated.

| File | Covered requirements |
|---|---|
| `normalization.json` | RFC1459 folding, exact names, UTF-8 byte limits, malformed input, unsupported rules |
| `registration.json` | Concurrent claims, namespace scope, prior-controller authorization, stale revisions, idempotency, retirement, durable recovery |
| `resolution.json` | Fresh positive and negative proofs, nonce and expiry, incomplete history, rollback, equivocation, forged evidence, retained conflicts |
| `transfer.json` | Suspension, proof expiry and clock bounds, identity-preserving transfer, final-state recovery, replica isolation, terminal retirement |
| `irc-binding.json` | Bootstrap ownership, independent naming/moderation rights, group collisions, legacy migration, shared identity, application tombstones |

Downstream suites should test these semantic requirements along with full
signature and core-envelope validation, permission enforcement, actual storage
failures, and process/network boundaries. Passing the shape or scenario-file
integrity checks alone is not naming-profile conformance.
