---
id: 02-alt-emarker
module: pwr-typec
title: Episode 2. Alternate mode and the e-marker
cover: Alt mode
sources:
  - 30-枝干-接口与供电/05-AlternateMode与E-marker.md
---
# Episode 2. Alternate mode and the e-marker

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- CC answered orientation and current.
- Display, or higher power, is a separate talk.

### You will learn

- Alternate mode carries another protocol.
- It starts after PD. It is not there at plug-in.
- The lesson requires a marker for the higher current.

### Chapter: A mode is not a second USB device

```diagram
caption: 交替模式要先有 PD 契约，标记线才谈更高电流
caption_en: Alternate mode starts after a PD contract. A marked cable is required for the higher current.
mermaid: |
  flowchart TB
  Pd["PD contract"]:::state
  Alt["Alternate mode"]:::host
  Mark["E-marker"]:::hw
  Fall["No marker, lower current"]:::note
  Pd --> Alt
  Pd --> Mark
  Mark -.-> Fall
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
```

- Alternate mode lets the same plug carry another protocol.
- Display is the usual example.
- It is not a second USB device appearing on the bus.
- The lesson's order is: PD first, then the mode.
- Without that step, do not hunt for it in the enumeration log.

### Chapter: Electronic marker

- The lesson says a cable above 60 watts, or one that wants 5 amps, needs a marker.
- With no marker, the source falls back to 3 amps.
- The lesson gives no spec table number for that sentence.
- Treat it as a knowledge-tree rule. Do not invent a section.
- The marker chip is powered from VCONN.
- VCONN is not the same rail as VBUS.

### Recap

- Alternate mode comes after PD.
- The lesson says a high-power cable needs a marker, or the source falls back to 3 amps.
- There is no spec table number. Do not invent one.

### Next

- Next leaves Type-C for the older BC 1.2 charger detect.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Alternate mode follows a PD contract | Knowledge-tree alternate mode | Not a second device at plug-in | 知识树 |
| An e-marker is for the higher-power cable | Knowledge-tree e-marker | The lesson says above 60 W or 5 A | 知识树 |
| No marker, the source falls back to 3 A | Knowledge-tree e-marker | No spec table number. None is invented | 知识树 |
| VCONN powers the marker | Knowledge-tree e-marker | Not the same rail as VBUS | 知识树 |
| Proprietary divider voltages are not spoken | Album scope | Apple divider and QC timings stay off the recording | 知识树 |

## Show notes

- [Alternate mode and e-marker](../../../../30-枝干-接口与供电/05-AlternateMode与E-marker.md)
