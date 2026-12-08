# Overnet FAQ

## What is Overnet?

Overnet is a platform for building a decentralized internet. It gives developers a shared foundation for building apps that anyone can host and that users can sign in to with their own identity.

## What is a decentralized internet, and how is Overnet decentralized exactly?

Today, most sites ask you to make an account or sign in through a company like Google. Either way, someone else controls the account you rely on. And if all your friends are on the same site, it’s hard to leave even if you don’t like how it’s run.

Overnet gives you a digital key you keep yourself. You can use it to sign in to different Overnet services without asking another company to sign you in. Anyone can run one of those services, and each can set its own rules. **You get to choose who runs the services you use without leaving your identity behind.**

## What are some examples of Overnet applications?

These are just a few examples of the many things you could build with Overnet.

- **IRC:** Keep using an IRC client, but sign in with an identity you control instead of making a separate account on each server. Your nickname is still what people see in chat; the server can recognize your identity even if you change it. Try the [local IRC demo](https://github.com/overnet-project/irc-server#quick-start).
- **[Email](https://github.com/overnet-project/email-server) (in development):** Use a familiar mail app like Thunderbird and open your inbox with the same Overnet identity you use elsewhere, rather than keeping a separate password for the mailbox. People can still email you from regular addresses without installing anything or joining Overnet.
- **Git hosting (future):** Imagine following a GitHub issue or reviewing a GitLab merge request from the same Overnet app. With adapters, you could also reply to the issue or post a review, and your contribution would appear on the original platform if you have permission there. Projects could stay where they are, and you could take part from one place. We haven’t built this yet.
- **Private messaging (future):** Imagine a WhatsApp-style app where you can message someone using their Overnet identity instead of exchanging phone numbers. You could choose which relays carry your messages, while end-to-end encryption would keep even the relay operators from reading them.

## How does Overnet work?

Overnet builds on Nostr, which lets people sign messages with their own digital keys and share them through servers called relays. Overnet adds rules that apps can agree on: what those messages mean, how people sign in, and who’s allowed to do what.

That’s the basic idea. The details get more technical, and they’re spelled out in the [Overnet specification](https://github.com/overnet-project/spec).

## Why not just use Nostr? What does Overnet add?

We chose Nostr because it does something important really well: it gives apps a simple way to share signed messages. Overnet builds on that to work with the systems people already use. An **adapter** can connect a protocol, a piece of software, or even an entire platform to Overnet.

Overnet also keeps track of where the data came from and what the adapter could verify. That’s called **provenance**. For example, an app can show that a chat message came from another network and was reported by an adapter, not signed by the original sender.

A decentralized internet still has room for services run by a single company. An adapter lets an Overnet app read from that service and, if the service allows it, send updates back. The company still sets the rules for its own service, but not for the rest of Overnet. People can keep using the tools they know without everyone having to use the same one.

## What’s a relay, and who runs the Overnet network?

A relay is a server where apps can leave signed messages for other apps to pick up. Overnet uses the same relay model as Nostr. Some Overnet apps need a relay that understands extra Overnet rules, so not every Nostr relay can stand in for an Overnet relay.

A message posted to one relay doesn’t automatically appear on every other relay. An app server has a different job: an IRC server, for example, runs the chat rooms and decides who can join them.

A community can run both its own app server and its own relay, or use a relay someone else runs. Volunteers can run relays without running apps. Some relays are public; others serve only a particular app or community. Most users don’t need to run either: they just use the app. If you want to run a relay, see the [relay operator guide](https://github.com/overnet-project/overnet-perl/blob/main/relay-perl/deploy/podman/README.md#install-and-start-the-service-rootless).

## Who can see what I do on Overnet?

On many websites, you have to use an account tied to an email address, a phone number, or another company’s sign-in. Overnet lets you prove it’s you with a key you control. The sign-in itself doesn’t need those personal details, and you can choose which services to use and what else to share with them.

What people can read still depends on the app. A public post is public. A members-only chat room can keep outsiders out, but its server may still be able to read the conversation. Overnet defines end-to-end encryption for private messaging so apps can make messages readable only by the people in the conversation, not by the relays that carry them.

The [Overnet spec](transport.md) also describes how apps can use Tor to hide your IP address from the service you connect to. That’s a separate choice from what you share or which identity you sign in with.

## Who decides what’s allowed on Overnet?

The people who run a service set the rules for that service. An IRC community can decide who can join its rooms and what behavior is allowed. A relay operator can decide what their relay accepts and stores.

There’s no single moderator for all of Overnet. The protocol gives services shared technical rules, but different communities can make different moderation choices. If one service bans you, that ban doesn’t automatically apply elsewhere. You can still use your identity with another service that welcomes you.

## What does Overnet give application developers?

Overnet gives apps a shared way to describe data and check who’s allowed to change it. For example, two apps can agree that an update changes a chat room’s topic rather than adding a chat message. Adapters can translate data from other systems into that same format while keeping track of where it came from.

Overnet also defines a [shared runtime](programs/runtime.md) that handles common jobs like storing data, subscribing to updates, and controlling what a program can access. That lets developers spend more time building what makes their app useful and less time rebuilding the basics.
