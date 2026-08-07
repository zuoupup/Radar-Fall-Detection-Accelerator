# Voting RTL Verification Report

## Result

**PASS.** The implemented `output_voter` is bit-for-bit consistent with the
frozen software reference on 4,363 deterministic cycles, and the integrated
CDD-to-CNN-to-voter regression produces the expected signed score and final
alarm.  The voter is also retained in the routed netlist and drives both final
top-level outputs.

## Frozen contract

- Stream update: only when the signed NN score is valid.
- Raw class: signed score `> 0` means fall; zero and negative values mean
  non-fall.
- Window/threshold: last five valid NN outputs, fall when at least three are
  fall.
- Warm-up: the first four valid outputs are emitted raw.
- Invalid/CDD-rejected gaps: no output and no history update.
- Reset: clears history, valid count, alarm, and alarm-valid.
- RTL timing: registered alarm one 100-MHz cycle after raw score valid.

The requirement source and conflict resolution are documented in
`reports/manuscript_basis/VOTING_REQUIREMENT_TRACE.md`.

## Unit-level reference match

| Item | Value |
|---|---|
| Reference generator | `algorithm/scripts/voting_reference.py` |
| RTL | `fpga/rtl/output_voter.v` |
| Testbench | `fpga/tb/tb_output_voter.sv` |
| Seed | 260807 |
| Random cycles | 4,096 |
| Total directed + random cycles | 4,363 |
| Vector SHA-256 | `27fe623aff6597bdeb5458f0f314b25c75fa1ec7d426888786d99022e4388474` |
| Simulator | Vivado XSim 2025.1 build 6140274 |
| Result | `TEST_PASS output_voter vectors=4363` |

Directed vectors cover reset during non-empty history, all five-vote counts,
signed scores `-128`, `-7`, `-6`, `-1`, `0`, `1`, `4`, `7`, `9`, and `127`,
valid gaps, first-four warm-up, history rollover, and repeated reset/restart.
No mismatching cycle was observed.

## Integrated system regression

The full-path XSim test streams the frozen 16 x 62 x 50 input through CDD,
Light-STNet, and the voter.  It checks exactly one trigger, all nine CNN FSM
states, the signed raw result, the registered alarm, and event timing.

| Event | Time |
|---|---:|
| `LATENCY_START` | 31.584 us |
| `CDD_TRIGGER` | 496.615 us |
| `NN_INPUT_START` | 496.635 us |
| `CNN_OUTPUT` | 2802.254 us |
| `VOTE_OUTPUT` | 2802.264 us |

Derived intervals are 465.031 us for CDD in the integrated test, 2.305619 ms
for raw CNN processing, 10 ns for the voter update, and 2.770680 ms through
the final voter output.  The expected raw signed score is `-6` (`0xFA`) and the
warm-up alarm is non-fall.  XSim reports:

`TEST_PASS voting_fullpath triggers=1 raw_score=-6 raw_hex=fa alarm=0 state_seen=111111111`

The independent reference checker confirms the CDD displacement of
7.056888942 bins, the trigger decision, the final accumulator/scale result,
and all event values.  Event-trace SHA-256:
`4bf75b6a503c831f93d70ec33cbcb1e496f9f9755fe80c71550d4309b8ff87b9`.

## Stage regressions

- CDD-only behavioral XSim: PASS; 465.030-us stage interval.
- CNN-only behavioral XSim: PASS; one signed `-6` result after 2.305620 ms.
- CDD-only routed SDF port regression: PASS; 496.047 us from the first input
  sample to trigger (a different, explicitly labeled boundary).
- CNN-only full SDF replay was rejected as evidence: Vivado's max-delay BRAM
  back-annotation generated min-delay hold notifiers and progressed too slowly
  for a valid result.  CNN latency therefore comes from cycle-aligned XSim,
  while physical closure comes independently from routed STA (WNS/WHS both
  positive).  No incomplete SDF result is used in the numeric ledger.

## Routed-netlist presence

`VOTER_NETLIST_PRESENCE.rpt` reports `AUDIT_RESULT: PASS`:

- instance `u_output_voter` remains after routing;
- 15 named leaf primitives are present;
- both `fall_alarm` and `fall_alarm_valid` have voter-named fan-in;
- voter utilization is 4 LUTs and 9 flip-flops.

This closes the unit, integration, and implementation-presence checks required
for the paper's claim that voting is part of the FPGA accelerator.
