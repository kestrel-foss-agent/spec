# Overnet Client Transport

Working draft. Requirements are normative unless marked informative.

## 1. Scope

This companion defines a client Tor transport profile for connections to
Overnet services. It does not change identity, authentication, authorization,
or service protocols. Using Tor does not require a service to publish an onion
address. A client can use a service's existing public HTTPS endpoint.

The profile covers remote requests that the client makes for the selected
Overnet service. It does not cover other browser tabs, applications, or
connections made independently by a website. A client MUST NOT represent such
traffic as protected by this profile. The client MUST make the scope of its
transport selection visible to the user.

## 2. Tor transport

When Tor is selected, the client MUST route all in-scope service requests
through Tor. This includes challenge retrieval, authentication submissions,
and other service operations made by the client. The requirement applies to
new connections, retries, reconnects, and every redirect the client follows.
The client MUST NOT resolve an in-scope service hostname using the local
network or contact that service directly.

If Tor cannot start, the gateway is missing or unreachable, or the selected
transport cannot carry a request, the client MUST report that the request
cannot be sent and MUST NOT send it directly. Only an explicit user change
to the transport selection can allow a direct connection. On a change to Tor,
the client MUST stop using any existing direct connection for in-scope
requests.

For HTTPS, the client MUST verify the certificate for the intended service
hostname. Tor does not permit bypassing certificate verification or
downgrading to plaintext. A selected transport that cannot carry a required
protocol MUST reject that operation rather than bypass the selection.

## 3. Browser gateway (informative)

A browser client without raw TCP sockets may use a gateway to reach Tor
relays. It can accept a user-configured KPS address of the form
`ip:port:certhash`; the certificate hash identifies the gateway peer.
The gateway connection is a bootstrap and relay-access path, not a request
to the Overnet service. The client builds and uses the Tor circuit locally.
KPS is one implementation mechanism, not an Overnet wire requirement.

The gateway can observe the client's network address and its connections
to Tor relays. A public service contacted through Tor sees an exit address,
not the client's direct address on that connection. Transport selection does
not hide a public key or other identity data shared with the service, and
does not make application content end-to-end encrypted between users.

## 4. Implementation checks (informative)

- With Tor selected, make an HTTPS request to a controlled public service and
  verify that it sees a Tor exit address.
- Interrupt the transport before a request and after a successful connection.
  Verify that neither retries nor reconnects contact the service or resolve
  its hostname on the direct network.
- Verify that an invalid service certificate fails and a redirect does not
  bypass the Tor route or downgrade HTTPS.
- Start with a direct connection already open, select Tor, and verify that
  subsequent in-scope requests do not use that direct connection.
