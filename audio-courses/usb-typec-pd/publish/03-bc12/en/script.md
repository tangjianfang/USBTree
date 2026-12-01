# Episode 3. BC 1.2 and three charger ports

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Every number follows the spec-check table in the show notes.

This album is Type-C and USB PD. This is episode three.

Type-C advertises current on CC. Older Type-A ports have no CC.

BC 1.2 puts charger advertising on D+ and D−. This episode covers only its three port types.

## You will learn

Standard downstream, charging downstream, and dedicated charging ports have different limits.

Primary detection: the device puts 0.5 to 0.7 volts on D+,

and checks whether D− rises above 0.25 to 0.4 volts.

A dedicated charging port joins D+ and D− through at most 200 ohms, so D− follows D+ up.

Only secondary detection tells a dedicated charging port from a charging downstream port.

A device may draw up to 1.5 amps from a charger port. The port itself may be rated up to 5 amps.

## Chapter: First ask whether the port still carries data

A standard downstream port is an ordinary host or hub port.

Primary detection watches D-. Secondary detection separates a dedicated port from a charging port.

```mermaid
flowchart TB
Pri["Primary: source D+"]:::host
Hi{"D- above VDAT_REF?"}:::decision
Sec["Secondary: source D-"]:::hw
Sdp["SDP"]:::note
Pri --> Hi
Hi --> Sec
Hi --> Sdp
classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
```

Once configured and not suspended, a device may draw up to 500 milliamps: ICFG_MAX in Table 5-2.

On a SuperSpeed port, that limit becomes 900 milliamps.

The unit load also changes from 100 milliamps to 150 milliamps.

A charging downstream port is still a host or hub port, but it also charges under this spec.

Its rated current, ICDP, is 1.5 to 5.0 amps. The 5 amps is a safety limit

taken from USB 2.0.

A dedicated charging port does not act as a host. Its rated current, IDCP, is 0.5 to 5.0 amps.

A portable device drawing from a charger port is limited by IDEV_CHG, at most 1.5 amps.

A port that can supply 5 amps does not mean every device may draw 5. The device limit is 1.5.

## Chapter: Primary detection compares voltages; it does not measure a short

Section 3.2.4: during primary detection, the device turns on VDP_SRC,

and compares D− against VDAT_REF.

VDP_SRC and VDM_SRC are both 0.5 to 0.7 volts, Table 5-1.

VDAT_REF is 0.25 to 0.4 volts.

A dedicated charging port must join D+ and D− through RDCP_DAT.

That resistance is at most 200 ohms, Table 5-3.

So the voltage on D− comes close to the 0.5 to 0.7 volts on D+,

and rises above VDAT_REF.

A standard downstream port has a 14.25 to 24.8 kilohm pull-down on D−, so D− cannot rise.

If primary detection fails, it is a standard downstream port, with normal configured current.

The device may also compare D− against VLGC, so it does not mistake a PS/2 port for a charger.

VLGC is 0.8 to 2.0 volts. Below 0.8 volts is VLGC_LOW.

"Check whether the two wires are shorted" describes how a dedicated port is built.

The device's actual test is whether D− crosses VDAT_REF.

## Chapter: Secondary detection separates the two charger ports

Primary detection can only say: this is a dedicated port or a charging downstream port.

If the device is not ready to be enumerated yet, it must run secondary detection.

Secondary detection turns off the source on D+, puts VDM_SRC on D− instead,

and compares D+ against VDAT_REF.

D+ above the threshold means a dedicated port: the short carries D−'s voltage back to D+.

D+ below the threshold means a charging downstream port, which does not short the two lines.

Section 1.4.4: when no peripheral is connected yet, a charging downstream port

that sees D+ above VDAT_REF and below VLGC

must output VDM_SRC on D−.

Once a peripheral connects, until it disconnects, the port must not drive that voltage again.

So read a capture by phase. After enumeration starts, the 0.6 volts on D− should be gone.

Data contact detect uses IDP_SRC, 7 to 13 microamps.

The sink currents for comparison, IDP_SINK and IDM_SINK, are 25 to 175 microamps.

Too much sink current drags the charger's 0.5 volts below threshold, and detection always fails.

## Chapter: Type-C, and proprietary protocols

If a Type-C port also implements BC 1.2, and can supply at least 1.5 amps,

it must advertise Type-C 1.5 amp current.

Section 4.6.2.2: after entering the attached source state, it must advertise within tVBUSON.

tVBUSON is 0 to 275 milliseconds. Miss it, and only default current may be advertised.

Doing only BC, without advertising on CC, is not enough on Type-C.

Proprietary fast charging pulls D+ and D− to other voltages, or runs signaling over them.

Those voltages are not in BC 1.2 Table 5-1. They belong to each vendor's private protocol.

If an analyzer shows D+ sitting near 2 volts,

it has already left VDP_SRC's 0.5 to 0.7 volts.

First confirm you are still in BC primary detection, then look into proprietary protocols.

## Recap

A standard port allows 500 or 900 milliamps. A charging downstream port is rated 1.5 to 5 amps.

A dedicated charging port is rated 0.5 to 5 amps.

The device draw limit is 1.5 amps, which is not the same number as the port's 5 amps.

Primary detection checks whether D− rises above 0.25 to 0.4 volts.

A dedicated charging port lifts it through a link of at most 200 ohms.

Secondary detection watches D+. High is a dedicated port, low is a charging downstream port.

Proprietary protocol voltages are not in this table.

## Next

Next episode is the PD contract.

The source repeatedly sends Source Capabilities on CC,

every 100 to 200 milliseconds.

The first power object must be the 5 volt fixed supply. An explicit contract waits for PS_RDY.
