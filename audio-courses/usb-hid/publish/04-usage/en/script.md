# Episode 4. Usages and collections

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Numbers follow the spec-check table in the show notes.

Last episode grouped the bytes.

This one says what those bytes mean.

## You will learn

A usage is a page plus an id on that page.

A collection wraps usages into one function.

Several top-level collections need report ids.

## Chapter: Page plus id

A usage is not a lone small number.

A usage is a page plus an ID. A top-level collection wraps one function.

```mermaid
flowchart TB
Page["Usage page"]:::note
Id["Usage ID"]:::note
Use["Usage"]:::state
App["Application collection"]:::device
Phy["Physical collection"]:::hw
Page --> Use
Id --> Use
Use --> App
App --> Phy
classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

The lesson teaches it as 32 bits: page in the high half, id in the low half.

The keyboard page and the LED page can reuse an id. The page makes them different.

Do not name a control from the id alone.

## Chapter: Three collections

An application collection is the frame of one function.

A keyboard is one. A mouse is another.

A physical collection means they share one piece of hardware.

A logical collection is only a group inside the descriptor.

One device may have several top-level application collections.

Report ids separate those reports. That is the same rule as last episode.

## Recap

Page first, then the id on that page.

Application collections wrap functions. Physical collections wrap hardware.

Several top-level collections use report ids.

## Next

Next episode walks the eight bytes of a boot keyboard.
