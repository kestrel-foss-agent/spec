# Perl Authentication Agent Configuration

This informative guide describes the JSON configuration file used by the
`core-perl` authentication daemon in
[overnet-perl](https://github.com/overnet-project/overnet-perl).
The [authentication specification](../auth.md) defines the protocol requirements;
this configuration format is implementation-specific.

Example:

```json
{
  "daemon": {
    "endpoint": "/tmp/overnet-auth.sock"
  },
  "identities": [
    {
      "identity_id": "default",
      "backend_type": "pass",
      "backend_config": {
        "entry": "overnet-priv-key"
      },
      "public_identity": {
        "scheme": "nostr.pubkey",
        "value": "274722f14ff06e2a790322ae1cee2d28c9cb0ffcd18d78d3bc7cca3f19e9764d"
      }
    }
  ],
  "policies": [
    {
      "identity_id": "default",
      "program_id": "irc.bridge",
      "locator": "irc://irc.example.test/overnet",
      "scope": "irc://irc.example.test/overnet",
      "action": "session.authenticate"
    },
    {
      "identity_id": "default",
      "program_id": "irc.bridge",
      "locator": "irc://irc.example.test/overnet",
      "scope": "irc://irc.example.test/overnet",
      "action": "session.delegate"
    }
  ]
}
```

`program_id` names the client program the policy authorizes, and it is matched
exactly against the authenticated caller binding required by [auth.md §10.1.1](../auth.md#1011-caller-identity-and-administration).
This configuration example assumes that binding exists; supplying the same
string in a request is not sufficient. The value above authorizes the IRC auth
bridge; a different client requires its own policies, so the local IRC proxy —
which authorizes as
`irc.proxy` — is not covered by these. An agent with no matching policy has no
way to ask a person for approval and refuses the request, so a `program_id` that
does not name the client actually connecting presents as an approval failure
rather than as a configuration mismatch.

Both actions are required for a client that delegates: `session.authenticate`
alone admits the client and then refuses the delegation it needs to act on an
authoritative channel.

The reference implementation currently recognizes:

- `daemon.endpoint`
- `daemon.socket_mode`
- `identities`
- `policies`
- `service_pins`
- `sessions`
