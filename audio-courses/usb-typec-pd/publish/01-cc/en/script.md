# Episode 1. Type-C CC and orientation

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Every number follows the spec-check table in the show notes.

This album is Type-C and USB PD. This is episode one.

Before SuperSpeed training starts, the plug must settle orientation and who supplies power.

That happens on the CC pins, not on D+ and D−.

## You will learn

A receptacle has two CC pins. The cable connects only one of them to the plug's CC.

The source puts Rp on CC, the sink puts Rd. The connected pin shows which way the plug went in.

Default current is not always 500 milliamps. SuperSpeed single-lane is 900, dual-lane 1.5 amps.

The default pull-up to 3.3 volts is 36 kilohms, not 56 kilohms.

Attach takes 100 to 200 milliseconds to confirm. Detach takes only 10 to 20.

## Chapter: Two CC pins, the cable connects one

CC1 and CC2 on a Type-C receptacle are separate pins.

The source learns plug orientation from which CC pin is pulled down by Rd.

```mermaid
flowchart TB
Src["Source Rp on both CC"]:::host
Cable["Cable connects one CC"]:::hw
Snk["Sink Rd"]:::device
Src --> Cable --> Snk
classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```

The cable plug connects its A5 CC pin to only one of them.

Section 4.5.3.2.2: a source plug ties CC to VBUS through Rp.

A sink plug ties CC to ground through Rd.

A source places Rp on both receptacle CC pins, and watches which one gets pulled down.

The pulled-down pin is the one the cable connected, and that sets the orientation.

If the other pin shows Ra, an electronically marked cable is asking for VCONN.

Ra to ground is 800 ohms to 1.2 kilohms, Table 4-29.

Rd on both sides, or Rp on both sides, is a debug accessory, not a normal device.

Audio Adapter Accessory Mode has been deprecated since version 2.3.

Do not keep using "Ra on both CC pins" as a current test for an audio accessory.

## Chapter: Three Rp levels, and what the resistor connects to

Table 4-27. A source can use a current source, or a resistor.

Default power: a current source of 80 microamps, plus or minus 20 percent.

Pulled up to 4.75 to 5.5 volts, the resistor is 56 kilohms, plus or minus 20 percent.

Pulled up to 3.3 volts, plus or minus 5 percent, it is 36 kilohms, plus or minus 20 percent.

Saying 56 kilohms goes to 3.3 volts is the reverse of this table.

1.5 amps at 5 volts: a current source of 180 microamps, plus or minus 8 percent.

Near 5 volts the resistor is 22 kilohms. To 3.3 volts it is 12 kilohms.

Those two resistors are plus or minus 5 percent.

3.0 amps at 5 volts: 330 microamps. Near 5 volts it is 10 kilohms,

and to 3.3 volts it is 4.7 kilohms.

Section 2.3.4: default current follows the high-power configuration in the USB specs.

A USB 2.0 port gives 500 milliamps. USB 3.2 single-lane gives 900 milliamps,

and dual-lane gives 1.5 amps.

The 1.5 and 3.0 amp levels are mainly for charging. A sink may vary its load up to that value.

The default level is still managed by the host, through low power, high power, and suspend.

You cannot pass 3 amps by making Rp smaller. That needs PD and an e-marked cable. Next episode.

## Chapter: Rd comes in two accuracies

Table 4-28. Rd is nominally 5.1 kilohms in every case.

A plus or minus 20 percent resistor cannot detect the current level.

A plus or minus 10 percent resistor can detect the current level.

A 1.1 volt clamp can also act as Rd, but it blocks PD communication.

Once PD is possible, the clamp must switch to a resistor.

So 5.1 kilohms at 10 percent is the kind that reads current. It is not the only legal Rd.

For Rd in a plug, the clause says 5.1 kilohms, plus or minus 20 percent. Section 4.5.3.2.1.

## Chapter: Why one debounce is long and the other is short

Table 4-34. Confirming attach, tCCDebounce is 100 to 200 milliseconds.

A sink confirming detach uses tPDDebounce, only 10 to 20 milliseconds.

When a sink sees CC go open and stay that long, it decides the partner has left.

The attach window is much longer, so contact bounce settles before it counts as a connection.

A dual-role port toggles source and sink. One round trip, tDRP, is 50 to 100 milliseconds.

The share of time spent advertising as a source is 30 to 70 percent. Table 4-33.

The role swap itself takes no more than 1 millisecond.

A self-powered port entering error recovery stays off for 25 milliseconds.

If the previous state was supplying VCONN, the source stays off for 240 milliseconds.

When a sink sees Rp change, while BMC is on CC or BMC idle cannot be detected,

it waits 10 to 20 milliseconds.

When it can see BMC idle, that wait may be 0 to 5 milliseconds.

Both are called tRpValueChange.

## Recap

The cable connects only one CC. The source uses Rp to see which one Rd pulls down.

The default pull-up to 3.3 volts is 36 kilohms. 56 kilohms goes to around 5 volts.

Default current is 500, 900, or 1.5 amps, depending on SuperSpeed and lane count.

An Rd that reads current levels is plus or minus 10 percent. 20 percent and the clamp cannot.

Attach is 100 to 200 milliseconds. Detach is 10 to 20 milliseconds.

Error recovery while supplying VCONN is 240 milliseconds.

## Next

Next episode covers electronic markers and alternate modes.

Full-featured cables, and cables rated above 3 amps, must be electronically marked.

Once a contract is in place, only the VCONN source can still talk to the cable.
