# Overnet Specification

Overnet is a protocol and application platform built on [Nostr](https://nostr.org/)
for applications such as chat, email, code hosting, marketplaces, and websites.
It emphasizes software freedom, decentralization, self-hosting, and interoperability.

These specifications are working drafts for implementation and review, not a
stable interoperability standard. The current focus is consistency across the
core and companions, with IRC as the first complete application integration.
See [status](docs/status.md) for milestones, implementation notes, and open work.

Adapter specifications define mappings from external systems. Overnet programs
are runnable implementations that consume or produce Overnet data.

## Documents

| Document | Defines |
|---|---|
| [Core](docs/core.md) | Event and object model, provenance, trust, and shared conformance rules |
| [Relay](docs/relay.md) | Publication, queries, subscriptions, and author-scoped object reads |
| [Private messaging](docs/private-messaging.md) | Relay-carried encrypted direct messages |
| [Authentication](docs/auth.md) | Shared sign-in, session delegation, and the local authentication agent |
| [User agent](docs/user-agent.md) | Browser binding and client identity-management requirements |
| [Client transport](docs/transport.md) | Tor transport selection, failure behavior, and privacy boundaries |
| [Naming](docs/naming.md) | Namespace registration, hosting authority, resolution, and planned transfers |
| [Profile contracts](docs/profile-contracts.md) | Optional machine-readable profile descriptions |
| [IRC](docs/adapters/irc.md) | IRC mappings, authoritative channels, and server presentation |
| [Program runtime](docs/programs/runtime.md) | Runtime responsibilities, program lifecycle, and permissions |
| [Program live handoff](docs/programs/live-handoff.md) | Optional transfer between running program versions |
| [Program protocol](docs/programs/protocol.md) | Framing, messages, and handshake |
| [Program services](docs/programs/services.md) | Runtime service methods |
| [Design decisions](docs/decisions.md) | Rationale and alternatives |
| [Home namespace policy](docs/operations/home-namespace.md) | Operating policy for the initial private deployment |
| [Perl agent configuration](docs/operations/perl-auth-agent.md) | Implementation-specific daemon configuration |

[JSON schemas](schemas/) and [fixtures](fixtures/) support conformance work.
The [audit regression scenarios](fixtures/audit/README.md) cover authorization
and interoperability boundaries. Fixture coverage does not establish full
implementation conformance.

## Contributing

The drafts evolve through implementation, adapter requirements, and review.
Discussion, criticism, issue reports, and focused pull requests are welcome at
[overnet-project/spec](https://github.com/overnet-project/spec).

From the repository root, run the same structural fixture and schema check
used in CI:

```sh
perl tools/validate-fixtures
```

The checker covers JSON structure and the repository's fixture conventions.
A pass does not verify signatures, run the companion implementations, or
establish interoperability.

Use stable, descriptive links when referring to a numbered section. Give the
target an explicit anchor such as `<a name="spec-event-publication"></a>` on
a line before its heading, then link to `#spec-event-publication` rather than
putting the section number in the fragment or the link text. Keep existing
anchors when renaming or renumbering a section. Numbered aliases are kept for
old inbound URLs, not for new links within the repository.

CI checks local Markdown paths, heading fragments, duplicate explicit anchors,
and number-based section references. Run it locally with Python 3 and Pandoc:

```sh
python3 tools/check-spec-links.py
```

## Related Repositories

- [overnet-perl](https://github.com/overnet-project/overnet-perl): Perl core,
  relay, and shared protocol implementation
- [overnet-client](https://github.com/overnet-project/overnet-client): browser
  extension, authentication agent, and web SDK
- [irc-server](https://github.com/overnet-project/irc-server): IRC adapter and
  server
- [email-server](https://github.com/overnet-project/email-server): email server
  implementation and local mail labs
- [overnet-burner](https://github.com/overnet-project/overnet-burner):
  scenario-based testing and reports

## AI Usage

This code was developed in part with AI tooling such as Claude Code and Codex. We want to be upfront about that.

## License

This repository is licensed under the GNU General Public License, version 3.
See [LICENSE](LICENSE).
