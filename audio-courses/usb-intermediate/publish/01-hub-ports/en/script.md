# Episode 1. Hub ports and hot-plug

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Numbers follow the spec-check table in the show notes.

This album is the next step after the beginner map.

This episode is the hub: ports, power, and how deep the tree may go.

## You will learn

A hub is itself a device.

Hot-plug is a polled status bit, not a magic event.

Port power can be per port, or ganged.

Tiers and addresses both have a ceiling.

## Chapter: Three pieces

One port faces upstream. Many ports face downstream.

A hub has one upstream port, many downstream ports, and is itself a device.

```mermaid
flowchart TB
Up["Upstream"]:::hw
Rep["Repeater"]:::hw
Ctl["Hub controller"]:::device
Tt["Transaction translator"]:::note
Up --> Rep --> Ctl
Ctl --> Tt
classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
```

The repeater handles the electrical path and connect detect.

The hub controller is the device in the protocol.

It is enumerated from address 0, and it has endpoint zero.

The class code is hex 09.

The third piece is the transaction translator.

Only a high-speed hub has one. The next episode opens it.

## Chapter: How the host learns of a plug

The device pulls a data line up. The downstream port sees it.

The port has a pulldown. The lesson states 15 kilohms.

That figure is the lesson's. This episode invents no section number.

The bit that sets is the connect-change bit, C_PORT_CONNECTION.

The hub driver polls those change bits.

When it sees one, it resets that port, and only then enumerates.

Hot-plug, in the protocol, is that poll.

A change bit clears by writing 1, not by writing 0.

## Chapter: Power and overcurrent

Some hubs switch power per port.

The host can turn one downstream port off.

Some hubs are ganged. Several ports switch together.

Ganged power is cheaper. One bad port can take its neighbors.

Overcurrent sets a bit, and the host can shut the port.

After a successful reset, the port is enabled.

If reset fails, the host tries a few more times, then gives up.

## Chapter: How deep

Including the root hub, the tree is at most 7 tiers.

Between the host and a device, at most 5 non-root hubs.

That limit is propagation delay.

The address is 7 bits. Zero is for a device with no address yet.

So at most 127 addressable devices, and hubs count.

Past the limit, the extra device often fails to enumerate, with no error text.

## Recap

A hub is a device. Class code hex 09.

Hot-plug is a change bit. The host resets only after it sees the bit.

Write 1 to clear a change bit.

Seven tiers, and 127 addresses.

## Next

Next is the translator, so a slow device does not hold the high-speed bus.
