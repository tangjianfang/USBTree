---
title: "SMP Security and Pairing"
layer: 枝干/无线关联
section: BLE-低功耗蓝牙
doc-path: 50-枝干-无线关联/BLE-低功耗蓝牙/06-SMP安全与配对.md
---
# SMP Security and Pairing

> 🌿 Knowledge-tree location: trunk → branch [wireless] → sub-branch [BLE] → leaf [06 SMP security and pairing]
> ⬆️ Parent: [00 BLE overview](00-BLE概述.md)

---

The Security Manager Protocol (SMP) runs on L2CAP fixed channel **0x0006**. It is responsible for pairing, encryption setup, and key distribution. In the USB world, "trust is plug and play"; in the BLE world, "pair first, encrypt next, and only then talk about sensitive data" — that is the fundamental difference between the two trees' security models.

## 1. The three phases of pairing

```mermaid
flowchart LR
    P1["Phase 1<br/>exchange pairing features<br/>Pairing Request/Response"] --> P2["Phase 2<br/>key generation<br/>(method decided by IO capability × algorithm)"]
    P2 --> P3["Phase 3<br/>key distribution<br/>LTK/IRK/CSRK…"]
    P3 --> ENC["Link-layer encryption<br/>LL_ENC_REQ handshake"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class P1,P2,P3,ENC state
```

### 1.1 Phase 1: Pairing Request / Response (fixed length, 7 bytes)

| Offset | Length | Field | Notes |
|---|---|---|---|
| 0 | 1 | Opcode | 0x01 (Request) / 0x02 (Response) |
| 1 | 1 | IO Capability | See the table in 1.2 |
| 2 | 1 | OOB data flag | 0x00 none / 0x01 present (NFC and similar, 4.x; extended in 5.x) |
| 3 | 1 | AuthReq | See below |
| 4 | 1 | MaxEncKeySize | 7–16 bytes |
| 5 | 1 | Initiator Key Distribution | Bitmap (keys the initiator wants to receive after encryption) |
| 6 | 1 | Responder Key Distribution | Bitmap (keys the responder wants to receive after encryption) |

**AuthReq bitmap**: bit0–1 Bonding (0 none / 1 bonding), bit2 **MITM** (man-in-the-middle protection required), bit3 **SC** (Secure Connections), bit4 Keypress, bit5 CT2.

Key-distribution bitmap: bit0 LTK/EncKey, bit1 IRK/IdKey, bit2 CSRK/SignKey (legacy also includes EDIV+Rand; the address is distributed with the IRK).

### 1.2 IO capabilities and pairing methods

Five IO capabilities (IO Capability, a 1-byte value):

| Value | Capability | Example |
|---|---|---|
| 0x00 | DisplayOnly | Can only display a 6-digit number |
| 0x01 | DisplayYesNo | Can display and confirm yes/no |
| 0x02 | KeyboardOnly | Can only type |
| 0x03 | NoInputNoOutput | Has nothing (most bands/tags) |
| 0x04 | KeyboardDisplay | Can do both |

**Method decision (whether an MITM method is chosen)**:

| Combination (initiator × responder) | Legacy Pairing | LE Secure Connections |
|---|---|---|
| Either side is NoInputNoOutput | Just Works (no MITM) | **Numeric Comparison is unavailable**; still Just Works |
| DisplayOnly × KeyboardOnly | Passkey Entry | Passkey Entry |
| DisplayYesNo × DisplayYesNo | Passkey Entry (may fall back with no MITM) | **Numeric Comparison** (both sides compare a 6-digit number) |
| Has a keyboard × has a display | Passkey Entry | Passkey Entry or Numeric Comparison |
| OOB available | OOB (whether it is MITM depends on the OOB channel) | OOB |

The kernel of the rule: **MITM protection must come from "a secret outside the channel" (a human eye reading digits, typing on a keyboard, NFC). Software alone cannot create it out of nothing.** That is also why "Just Works is insecure but usable" — compared with USB connecting with no authentication, BLE at least makes "whether to authenticate" an explicit option in the protocol.

## 2. Legacy Pairing vs LE Secure Connections

| Dimension | LE Legacy (4.0/4.1) | LE Secure Connections (4.2+) |
|---|---|---|
| Core algorithm | Custom functions c1/s1 (assembled from AES-128) | **ECDH P-256** elliptic-curve Diffie-Hellman (FIPS 186 curve) |
| Temporary key TK | Assembled by the pairing method (a passkey enters the computation directly) | There is no TK; the passkey is used only by the f4/f5/f6 check functions |
| Passive sniffing | **Breakable**: capturing the pairing can be enough to compute STK/LTK (the tool Crackle does exactly this) | Not breakable (ECDH negotiates in secret; a listener sees only public keys) |
| Man in the middle | No protection under Just Works | Protected under Numeric Comparison/OOB |

Legacy flow (brief): confirmation value c1 / random Mrand cross-check (Pairing Confirm 0x03 + Pairing Random 0x04) → both sides each compute an **STK** (short-term key) → encrypt the link → distribute the **LTK** (long-term key) while encrypted.

SC flow (brief):

```mermaid
sequenceDiagram
    autonumber
    participant I as Initiator
    participant R as Responder
    I->>R: Pairing Request (SC=1)
    R->>I: Pairing Response (SC=1)
    I->>R: Pairing Public Key (PKax, ECDH public key)
    R->>I: Pairing Public Key (PKbx)
    Note over I,R: Each side computes DHKey = ECDH(SKa, PKb)
    I->>R: Pairing Confirm (f4)
    R->>I: Pairing Random (Nb)
    I->>R: Pairing Random (Na)
    I->>R: Pairing DHKey Check (f6)
    R->>I: Pairing DHKey Check (f6)
    Note over I,R: Check passes → LTK is derived from DHKey (no distribution)
```

## 3. Setting up encryption (link-layer view)

Once the LTK is ready, LLCP finishes the job (at the level of field names; details are in Core Spec Vol 6 Part B):

```
LL_ENC_REQ  (Rand + EDIV[legacy] + SKDm + IVm)
LL_ENC_RSP  (SKDs + IVs)
→ both sides combine SKD=SKDm‖SKDs and IV=IVm‖IVs, and derive the session key from the LTK
LL_START_ENC_REQ → LL_START_ENC_RSP (switch to encryption; every packet after that carries a 4-byte MIC)
```

- Legacy: LTK → (mixed with SKD) → STK → session key; SC: the session key is derived from the LTK directly.
- **MIC**: the 4-byte integrity code of CCM mode; tampering drops the packet (see section 7 of [02 Link layer and physical layer](02-链路层与物理层.md)).

## 4. Phase 3: key distribution (Encrypt Information, while encrypted)

| SMP Opcode | PDU | Contents |
|---|---|---|
| 0x06 | Encryption Information | LTK (16 B) |
| 0x07 | Master Identification | EDIV (2 B) + Rand (8 B) (legacy index) |
| 0x08 | Identity Information | IRK (16 B) |
| 0x09 | Identity Address Information | Identity address (type + 6 B) |
| 0x0A | Signing Information | CSRK (16 B, for signed writes) |
| 0x0B | Security Request | The peripheral urges the host to pair (used on its own) |

In SC mode the LTK is derived from DHKey and is not distributed by 0x06/0x07; IRK/CSRK/address are still sent.

## 5. Security levels (Mode 1)

| Level | Name | Meaning |
|---|---|---|
| Level 1 | No Security | A bare connection, such as a beacon |
| Level 2 | Unauthenticated pairing with encryption | Just Works encryption (stops eavesdropping, not a man in the middle) |
| Level 3 | Authenticated pairing with encryption | Passkey/NC/OOB; stops MITM |
| Level 4 | Authenticated LE Secure Connections | SC + authentication; the recommended floor today |

GATT attribute permissions turn people away on that basis: if the permission is insufficient, ATT returns `Insufficient Authentication (0x05)`, and the client should start SMP (see [04 ATT and GATT](04-ATT与GATT.md)).

## 6. Reconnecting after bonding

- The persisted-key list: LTK (+EDIV/Rand), IRK + identity address, CSRK, and (on the peripheral) the database hash / CCCD memory.
- Recognizing a reconnect: advertising uses an **RPA**, and the host resolves it with the IRK (the flow is in [05 GAP and connection management](05-GAP与连接管理.md)); or ADV_DIRECT_IND is used for directed high-duty-cycle reconnection.
- Right after reconnect, the LTK is used with LL_START_ENC to restore encryption, with no new pairing — the "works as soon as it powers on" feel of a keyboard or mouse depends entirely on bonding.

## 7. Known weaknesses and good practice

| Weakness | Notes | Countermeasure |
|---|---|---|
| Just Works | No MITM: an attacker can sit in the middle and answer for both sides | Products that need security use Numeric Comparison/OOB; add a confirm key in hardware |
| Fixed passkey | A keyboard that only shows a fixed 6 digits ("000000") is as good as nothing | Use a dynamic passkey or SC |
| Legacy can be broken passively | Capturing the pairing can recover the keys (one command in the tool Crackle) | Force LE Secure Connections (4.2+; chips support it across the board now) |
| Pairing-dialog phishing | Induce the user to tap "pair" on the attacker's device | User education + the OS showing the device name/icon for a check |
| Advertising privacy | A static address can be tracked | Enable RPA (15-minute rotation) |

**BLE Mesh, in passing**: the security model of Bluetooth Mesh (2017) is independent of SMP — provisioning uses its own elliptic-curve procedure, and application data is encrypted with a two-layer **Application Key / Network Key** system that is not reused with point-to-point pairing. See the Mesh Profile Specification.

## Related nodes

- [02 Link layer and physical layer](02-链路层与物理层.md) — what CCM/MIC looks like on the air
- [04 ATT and GATT](04-ATT与GATT.md) — permissions and Insufficient Authentication
- [05 GAP and connection management](05-GAP与连接管理.md) — IRK/RPA and the bonding lifecycle
- [07 HOGP — HID over GATT](07-HOGP-HIDoverGATT.md) — HOGP's requirement for an encrypted link
