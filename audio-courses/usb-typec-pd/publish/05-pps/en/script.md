# Episode 5. PD timers, including PPS

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Numbers follow the spec-check table in the show notes.

A fixed contract can sit still.

PPS cannot. It has to be renewed.

## You will learn

The sink must repeat the request inside a limit.

The source has a longer timeout.

Both numbers are in Table 7.10.

## Chapter: Two clocks

tPPSRequest is the sink's clock.

PPS stays up only while requests keep arriving inside the timeout.

```mermaid
flowchart TB
Req["Request again"]:::device
Win["Inside tPPSRequest"]:::state
Tout["tPPSTimeout elapsed"]:::error
Exit["Leave PPS"]:::note
Req --> Win
Win --> Req
Tout --> Exit
classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
classDef error fill:#fff1f2,stroke:#e11d48,color:#881337,stroke-dasharray:4 3
classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
```

The maximum is 10 seconds. A new request must go out inside that.

tPPSTimeout is the source's clock.

Minimum 12 seconds, typical 13.5, maximum 15.

If no new request arrives, PPS ends.

The source is PD R3.3 Table 7.10.

Do not substitute tSenderResponse.

## Chapter: Another row on the table

The source also repeats its capabilities, on a 100 to 200 millisecond step.

That timer is tTypeCSendSourceCap. It is not PPS.

The names look alike. The windows do not.

If you hear seconds, ask whether it is PPS.

## Recap

Repeat the request within 10 seconds.

If the source still has not heard one between 12 and 15 seconds, PPS ends.

A millisecond reply is not this clock.

## Next

Type-C and PD end here.

The SuperSpeed link is another album.
