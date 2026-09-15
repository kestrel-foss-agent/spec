# Overnet Specification

This repository contains the draft specifications for Overnet.

GitHub: <https://github.com/overnet-project/spec>

Overnet is a higher-level protocol and application platform built on top of [Nostr](https://nostr.org/).
It is intended to support systems such as chat, email, code hosting, marketplaces, and websites, while emphasizing freedom, decentralization, self-hostability, and interoperability.

This repository contains the Overnet Core draft and companion specifications
for relays, private messaging, authentication, browser clients, naming, profile
contracts, IRC, and program runtimes, with shared conformance fixtures.

In this specification family:

- adapter specifications define how external systems map into Overnet semantics
- Overnet programs are runnable implementations that consume or produce Overnet data

## Status

This repository is in active development.

The current specifications should be treated as working drafts.
They are being revised alongside early implementation work in the sibling repositories:

- [overnet-perl](https://github.com/overnet-project/overnet-perl)
- [overnet-burner](https://github.com/overnet-project/overnet-burner)
- [irc-server](https://github.com/overnet-project/irc-server)

The current document is useful as:

- a statement of the intended architecture
- a development target for early implementation work
- a basis for review and discussion

It should not yet be treated as a stable interoperability standard.

See [docs/status.md](docs/status.md) for more detail.

## Repository Layout

- [docs/core.md](docs/core.md)
  - the main Overnet Core Specification draft
- [docs/status.md](docs/status.md)
  - current stability, scope, and unresolved areas
- [docs/decisions.md](docs/decisions.md)
  - major design decisions and rationale
- [docs/adapters/](docs/adapters/)
  - companion adapter specifications
- [docs/programs/](docs/programs/)
  - companion Overnet program runtime, protocol, and services specifications
- [docs/profile-contracts.md](docs/profile-contracts.md)
  - optional machine-readable profile contract format
- [docs/relay.md](docs/relay.md)
  - publication, queries, subscriptions, and author-scoped object reads
- [docs/private-messaging.md](docs/private-messaging.md)
  - relay-carried encrypted direct messages
- [docs/auth.md](docs/auth.md)
  - shared service authentication, session delegation, and the local authentication agent
- [docs/user-agent.md](docs/user-agent.md)
  - the browser authentication binding and client identity-management requirements
- [docs/naming.md](docs/naming.md)
  - namespace registration, verifiable hosting authority, resolution, and planned transfers
- [docs/operations/home-namespace.md](docs/operations/home-namespace.md)
  - operating policy for the initial private home namespace
- [schemas/](schemas/)
  - JSON schemas for machine-readable specification artifacts
- [fixtures/](fixtures/)
  - conformance fixtures, examples, and test inputs/outputs

## Current Scope

The current focus is making the core and companion drafts consistent and
interoperable, with IRC as the first complete application integration.

The current documents and fixtures cover:

- the Overnet core event and provenance model
- core validation rules and shared core fixtures
- removal and delegation baseline semantics
- generic adapter fidelity requirements
- the first IRC adapter specification and IRC fixture corpus
- the first draft Overnet Program Runtime specification
- the first draft Overnet Program Protocol specification
- the first draft Overnet Program Services specification
- the draft Overnet Authentication specification, including the shared exchange and local agent
- the User Agent draft for the browser binding to a separate or extension-hosted authentication agent
- the first draft Overnet Profile Contract format
- the first draft Naming and Hosting Authority profile, including its optional IRC binding
- initial auth-agent protocol and bridge fixtures
- [audit regression scenarios](fixtures/audit/README.md) for authorization and interoperability boundaries

The naming profile is an implementation target. It scopes unique names to an
explicitly trusted namespace and starts with one active registrar per namespace.
It does not imply that the current relay or IRC programs implement name
resolution, persistent chat history, or message delivery between frontends.

Application-specific behavior and additional adapters are still expected to be defined in companion specifications rather than folded into the core.

The [User Agent draft](docs/user-agent.md) defines a small browser binding for
discovery, authentication, and cancellation. The agent may run inside an
extension or as a separate local process. The first browser milestone is
existing webchat working with an extension-hosted agent, local identity controls,
and no native helper; a second independent application checks reuse of the same
public API. Shared authentication rules remain in [auth.md](docs/auth.md).

This repository now contains initial working drafts for both the Overnet Program Runtime and Overnet Program Protocol.

## Planned Companion Specifications

Over time, this repository is expected to grow to include documents such as:

- email adapter specification
- GitLab adapter specification
- chat profile
- email profile
- code hosting profile
- storage and replication profiles

These names are provisional and should not be treated as final.

## Development Approach

This specification family is being developed through a combination of:

- core design work
- early implementation work
- conformance-oriented thinking
- iterative revision based on real adapter and application requirements

The intent is not to freeze the entire design prematurely.
Instead, the goal is to develop a coherent core, pressure-test it through implementation and adapters, and refine it as needed.

## Contributing

Discussion, review, criticism, issue reports, and pull requests are welcome.

If you think something in the spec is ambiguous, inconsistent, too broad, too narrow, or likely to break under implementation pressure, please open an issue.

Small clarifications and focused pull requests are especially helpful while the specification is still evolving.

## Related Repositories

- [overnet-perl](https://github.com/overnet-project/overnet-perl)
- [overnet-burner](https://github.com/overnet-project/overnet-burner)
- [irc-server](https://github.com/overnet-project/irc-server)

## AI Usage

This code was developed in part with AI tooling such as Claude Code and Codex. We want to be upfront about that.

## License

This repository is licensed under the GNU General Public License, version 3.
See [LICENSE](LICENSE).
