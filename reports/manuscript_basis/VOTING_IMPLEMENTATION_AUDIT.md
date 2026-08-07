# Voting Implementation Audit

## Classification: D

The manuscript explicitly places output voting inside the FPGA accelerator, but commit
`91a575a6d45875f91ebb1f585096f865102e887e` does not implement or verify it.  This is master-task classification **D: manuscript claims FPGA voting, existing implementation and reports do not contain it**.

## Repository source audit

| Evidence | Finding |
|---|---|
| `git show 91a575a:fpga/rtl/CNN_top.v` | Instantiates PLL, `bdd`, and `CNN2D`; directly connects `CNN2D.dout/dout_valid` to the external outputs.  No voter or final alarm exists. |
| `git show 91a575a:fpga/rtl/CNN2D.v` | Drives `dout_valid` at `LAYER7` and emits the raw 8-bit quantized final-layer score. |
| Baseline `fpga/rtl/*.v` search | No module or state implements vote, majority, history, decision count, or fall alarm. |
| `git show 91a575a:fpga/scripts/create_project.tcl` | Adds all baseline `fpga/rtl/*.v`; there is no omitted voter file in the project file set. |
| `git show 91a575a:fpga/tb/tb_fullpath_latency_aligned.sv` | Requires one raw output equal to `8'hFA`; it never checks a voted decision or alarm. |
| `git show 91a575a:algorithm/scripts/verify_fullpath_reference.py` | Recomputes raw final-layer score `-6`/`0xFA` and checks only `CNN_OUTPUT`, not a vote event. |
| Baseline event trace and release logs at commit `91a575a` | End at `CNN_OUTPUT`/`TEST_PASS`; no voter update or final alarm is present. |

## Implemented-netlist audit

The existing post-route hierarchical utilization report contains:

- `CNN_top`: 6,471 LUTs, 6,092 FFs, 7 DSPs;
- `u_CNN2D`: 6,207 LUTs, 5,917 FFs;
- `u_bdd`: 263 LUTs, 169 FFs, 7 DSPs;
- no voter instance, voting hierarchy, decision counter, or alarm register.

The absence is consistent across RTL, project file set, simulation trace, hierarchy, and published report artifacts.  It is therefore not a naming ambiguity, an optimized-away duplicate, or a packaging-only omission.

## Consequences

1. The old 0.265-W report is a candidate for the pre-voting design only; it cannot be called the complete voting-inclusive gold implementation.
2. The prior 6.471K-LUT/6.092K-FF hierarchy and latency ending at raw `0xFA` are likewise pre-voting candidates.
3. The existing implementation Tcl contains a hard-coded gate requiring total power to round to 0.265 W.  That gate predetermines an old result and must be removed before a clean rebuild.
4. The response-letter waveform text incorrectly describes the raw-score trace as executing voting and must be replaced with evidence from the complete rebuild.
5. A complete synthesizable voter must be connected after the signed NN score, made the true top-level output, verified independently and end-to-end, and then used for every final utilization/timing/power number.

## Required correction wording boundary

The engineering record must state the classification above directly.  The manuscript and response should use one restrained reproducibility correction, without repeatedly attributing every numerical change to the small voter:

> The open-source RTL and the FPGA project were completed to match the output-voting stage described in the manuscript, and all revised FPGA results were regenerated from this complete Vivado 2025.1 ZC702 implementation.

No claim will be made that the old implementation already contained voting, and no resource or power delta will be attributed to voting without a controlled comparison.

## Post-audit disposition

The pre-voting numeric gate was removed while the complete design was rebuilt.
After the clean voting-inclusive run independently established its own
0.265/0.159/0.105-W result, the release script was frozen to those new report
values as a regression check. That post-result guard does not reuse or certify
the old pre-voting report. The current
`reports/rebuild/vivado_fullpath_events.csv` is the replacement gold trace and
contains both `CNN_OUTPUT` and the one-cycle-later `VOTE_OUTPUT` event.
