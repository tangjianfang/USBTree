# Episode 6. Mouse, media keys, and the full descriptor

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Numbers follow the spec-check table in the show notes.

The eight keyboard bytes can sit down.

This episode is the mouse, then why media keys change page.

## You will learn

A basic boot mouse report is 3 bytes.

Consumer controls live on another usage page.

The full descriptor stays in the notes.

## Chapter: Three mouse bytes

The boot mouse protocol number is 2.

A boot mouse report starts with buttons, X, and Y.

```mermaid
flowchart TB
B["Buttons"]:::device
X["X"]:::state
Y["Y"]:::state
B --> X --> Y
classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
```

The basic input report is 3 bytes.

Byte 0 is the buttons.

The next two bytes are X and Y.

A wheel is often one more byte.

That byte is not required on every boot mouse.

So the basic format spoken here is 3 bytes.

## Chapter: Media keys are not the keyboard page

Volume, play, and mute are not on the keyboard page.

They are on the consumer usage page.

They are often another top-level collection.

Collections are separated by report id.

The full descriptor is linked in the notes.

This episode does not read every item aloud.

## Recap

Boot mouse: buttons, X, and Y.

Media keys change page, and often change collection.

The descriptor body is in the notes, not in the subtitles.

## Next

The human-interface album ends here.

Connectors and power are the Type-C album.
