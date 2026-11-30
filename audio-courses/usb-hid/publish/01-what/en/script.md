# Episode 1. Where HID sits

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Numbers follow the spec-check table in the show notes.

This album is the human interface class, six episodes.

This one only places the class and the three pipes.

## You will learn

HID is a class on an interface, not a new plug.

The class code is hex 03.

Input, output, and feature do not share one pipe.

## Chapter: It lives on the interface

Enumeration order does not change.

It is still device, configuration, then interface.

The class code is hex 03.

Keyboards, mice, and gamepads are usually this class.

Subclass 0 does not support the boot protocol.

Subclass 1 is the boot interface.

Protocol 1 is a keyboard. Protocol 2 is a mouse.

Those protocol numbers matter only when the subclass is 1.

## Chapter: Three reports, three paths

An input report is state the device gives the host.

Input uses interrupt. Feature reports use the control pipe only.

```mermaid
flowchart TB
In["Input report"]:::device
Out["Output report"]:::state
Feat["Feature report"]:::note
IntIn["Interrupt IN"]:::hw
Ctrl["Default control pipe"]:::host
In --> IntIn
Out --> Ctrl
Feat --> Ctrl
classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
```

It uses the interrupt IN endpoint.

An output report may use control, or interrupt OUT.

A feature report is configuration, not a key stream.

The lesson says feature reports use only the control pipe.

The requests are GET_REPORT and SET_REPORT.

Report type 3 is feature.

## Chapter: Not Bluetooth

The same report model can move onto Bluetooth.

That is another album.

The captures and endpoints in this episode are USB.

## Recap

Class code hex 03, on the interface.

Subclass 1 is what makes a boot keyboard or boot mouse.

Feature reports do not ride the interrupt stream.

## Next

Next episode is the class descriptor and the class requests.
