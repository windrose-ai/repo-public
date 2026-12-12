# Windrose VDC — vehicle domain controller application layer

This is the application-layer control software for the Windrose Global E700 (WH11)
heavy-duty electric truck's **vehicle domain controller (VDC)** — the ECU that decides
when to connect high voltage, how much torque each of the four drive motors gets, when
to shift the two 2-speed gearboxes, whether the battery is heated or cooled, and how the
truck derates on a fault.

- **Part number:** 2108100X9D01
- **Target:** Infineon AURIX TC297TP
- **This release:** build `V1.1.03L`, GLB (格雷博) e-drive variant, model revision 1.3167
- **Authoring:** control strategy written by Windrose in Simulink; C generated with
  Simulink Coder + the supplier's EcoCoder blockset.

## What's here

| Path | What |
|---|---|
| `model-c/` | The generated C of the application layer (the control strategy itself) |
| `calibration/` | The ASAP2 (`.a2l`) description of every calibration and measurement |
| `docs/` | Plain-language walk-through of the logic, domain by domain |
| `docs/discrepancy-register.md` | Every place the code differs from spec, or is disabled — review this before publishing |

## What is **not** here, and why

The compiled firmware links against the supplier's board-support software (bootloader,
CAN FD UDS, OSEK network management, the TC297 MCAL) delivered as **pre-compiled
libraries**, and against Infineon's low-level driver library (iLLD). None of that is
Windrose's to publish, so it is **excluded**. See [`MANIFEST.md`](MANIFEST.md) for the
exact line between what Windrose authored and what it depends on. As a result the code
here **does not build on its own** — it is published so the control logic can be read,
reviewed, and reused, not recompiled unchanged.

## Status

Internal review copy. Not yet cleared for public release — see `MANIFEST.md` §Open items
(supplier confidentiality agreement, type-approval / UN R155 review, and the diagnostic
hardening listed in the logic docs) before this is made public.
