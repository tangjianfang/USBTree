# Epics · upgrade-proposal register

> 1.4.0 protocol: a round only proposes, it does not execute; `proposed → approved | rejected` is decided by the user. After approval it follows an independent spec→plan flow, and a slice may be injected back into Tier 4.

## EP-1 · Obtaining the PD specification itself and tabulating it in full

- **type**: refactor (material-completion type)
- **trigger**: (a) cannot fix — the EPR message numbers, the PPS Power Limited bit, and the full PD timer table of `30/08-USBPD消息全表` cannot be verified because **the PD specification itself is gated by the Adopters Agreement** (evolve #21/#35/#37 marked “see specification §6.x” across several rounds)
- **hypothesis**: once the PD 3.1/3.2 original text is in hand, the EPR message table and the full timer table can be made authoritative within ≤2 rounds, removing this knowledge base’s largest dependence on a “second-hand source”
- **sketch**: the user downloads the PDF from usb.org as an Adopter → place it in `80-参考资料/usb-core/` → `tools/spec_extract.sh` extracts it → 30/08 replaces each table with the kernel’s wording → COVERAGE is updated
- **verification**: validate 8/8 + every PD table row marked with a specification table number
- **rollback**: not needed (pure addition)
- **estimate**: 2 rounds
- **status**: **completed** (2026-09-05: found the public usb.org direct link USB_PD_R3.2_V1.2_2.zip, cached it, and backfilled EPR message numbers 0x09/0x0A/0x0B; exact timer min/max are in the cached Table 7.10)

## EP-2 · Caching the GATT Supplement and Assigned Numbers

- **type**: refactor (material-completion type)
- **trigger**: (a)+(f) — `skills/usb-spec-lookup` and `50/04-ATT与GATT` need the full table of standard characteristic/descriptor UUIDs; the GATT Supplement lands as a JS dynamic download (evolve #21 blocked), and Assigned Numbers is a Web DB
- **hypothesis**: after the GATT Supplement PDF is downloaded manually in a browser (and Assigned Numbers pages are exported as needed), `50/04-ATT与GATT` can gain a “full standard service/characteristic UUID table” leaf
- **sketch**: browser download → into `80-参考资料/bluetooth/` → spec_extract extracts it → a new leaf or an expansion of document 04
- **verification**: validate + a sample UUID comparison
- **rollback**: not needed
- **estimate**: 2 rounds
- **status**: **completed** (2026-09-10: the current GSS PDF entered the cache through an Azure blob direct link (btprodspecificationrefs.blob.core.windows.net; the body no longer contains UUID numbers); the full UUID table is now machine-generated from the SIG’s official YAML repository (bitbucket.org/bluetooth-SIG/public, assigned_numbers/uuids) as [BLE/16 Standard UUID tables](../50-枝干-无线关联/BLE-低功耗蓝牙/16-标准UUID全表.md) (declared 4 / services 76 / characteristics 511 / descriptors 24, anchors 0x2A00/0x1800/0x2902 checked and passed); the quick-reference section of 04 ATT and GATT now cross-references the full table. The cache index and `tools/spec_fetch.sh` have registered `bluetooth/GATT_Specification_Supplement.pdf`)

## EP-3 · Automated guard for the naming convention (long term)

- **type**: innovate
- **trigger**: (e) — the mapping between USB-IF marketing names (5G/10G/20G/40G/80Gbps) and specification names is scattered across 01 / 03 version comparison / the cheat sheet and elsewhere, and has been at risk of drifting; validate cannot check semantics
- **hypothesis**: make “specification name ↔ marketing name ↔ rate” a single source of truth in `graph/naming.yaml` plus a validate check, so hand-copied drift in several places is impossible
- **sketch**: data file → a new validate check → each document cites it instead of copying it again
- **verification**: the new validate check + a sample comparison
- **rollback**: keep the old table for one edition
- **estimate**: 3 rounds
- **status**: **completed** (324f950: `graph/naming.yaml` as the single source of truth + `tools/gen_naming.py` rewrites the naming block of the cheat sheet + `tools/validate.sh` check 9 read-only freshness check. The status still said approved before; it is now aligned with the implementation)

## EP-4 · Engineer communication console (Communication Console)

- **type**: innovate
- **trigger**: (f) user instruction — the current tools face production-line acceptance, and the four high-frequency operations an engineer does every day (find a device / open a channel / send and receive / parse) have no tool behind them (the user’s words: how long does it take to pick among a thousand paths)
- **hypothesis**: a unified IChannel abstraction (HID/serial/WinUSB/MSC, four channels) + instant-filter device discovery + a multi-session send/receive console + pluggable parse panels, covering 90% of an engineer’s daily debug operations (benchmarked against Bus Hound + a serial assistant)
- **sketch**: the full design is in the usb-labs repository `apps/设计-工程师通信控制台.md` (three-region layout / IChannel abstraction / interaction list / slices S1–S6)
- **verification**: each slice is accepted by a real-device send/receive (S2 acceptance criterion: locate the target device within 3 seconds of typing a keyword)
- **rollback**: an independent new page, with no effect on production-test mode
- **estimate**: 6–8 rounds
- **status**: approved (triggered by a user instruction)
