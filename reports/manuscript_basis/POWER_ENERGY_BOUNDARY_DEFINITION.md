# Power and Energy Boundary Definition

## Runnable stage boundaries

- **CDD-only** contains the PLL/reset synchronizer, streaming `bdd` CDD, frame
  controller, and pixel controller.  It contains no CNN or voter logic.
- **CNN-only** contains the PLL/reset synchronizer and `CNN2D`, with an
  independent `cnn_start` input.  It contains no CDD or voter logic.
- **Full accepted path** contains one PLL, CDD, CNN, and the registered 5-of-3
  output voter.  Its latency ends at `fall_alarm_valid`, not at the raw score.

The PLL is required in each standalone implementation to preserve the same
external-100-MHz to internal-100-MHz clock-management boundary as the complete
accelerator.  Consequently, standalone totals are valid runnable-design
estimates but **must not be added**: doing so would duplicate PLL and static
power.  The hierarchy-only 0.004-W CDD value is not a runnable CDD total.

## Energy convention

Every Fig. 7 energy bar uses total on-chip energy, `P_total x active processing
latency`, including device static during that interval.  Each decision consumes
16 RDMs.  Inter-window idle/acquisition energy is excluded.  The workload
average is an analytical path-weighted value:

`E_avg = [(1-p) E_CDD,total + p E_full,total] / 16`, with `p=3439/8055`.

`E_full` already contains CDD, CNN, and voter.  CNN-only is shown only because
an independent implemented power report exists; it is not used in `E_avg`.

## Latency convention

- CDD-only: end of the first completed RDM through CDD trigger, 465.030 us.
- CNN-only: accepted CNN input start through raw valid score, 2.305620 ms.
- Full: common `LATENCY_START` through registered voter-valid output,
  2.770680 ms.
- Voter update: one 100-MHz cycle (10 ns) after raw score valid.
- Voting warm-up: first four valid outputs are passed raw; the first complete
  5-of-3 decision occurs on the fifth valid CNN output.  Invalid/CDD-rejected
  gaps hold history and create no vote.  Wall-clock event delay therefore
  depends on accepted-event spacing and is not equated to processing latency.
