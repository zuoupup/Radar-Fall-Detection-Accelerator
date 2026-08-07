# Architecture and Numeric Contract

## Processing sequence

```text
16 x (62 x 50 x uint8 RDM)
            |
            v
  centroid-displacement detector (CDD)
            |
       trigger only if
  ordered displacement > 7 range bins
            |
            v
  replay the accepted 16-RDM window to Light-STNet
            |
  2-D conv/pool -> temporal reshape ->
  grouped 1-D conv/pool -> FC -> signed int8 score
            |
            v
  valid-output sliding 3-of-5 voter -> fall_alarm
```

CDD is gated while the CNN engine is active so replayed CNN input is not counted
as a second detector window. A CDD rejection creates no voter input; only a
valid CNN score advances the voting history.

## CDD contract

- sample: unsigned 8-bit intensity;
- frame: 62x50 = 3,100 samples;
- decision window: 16 frames = 49,600 samples;
- active pixel: sample >= 85;
- valid frame: at least 100 active pixels;
- centroid: active-pixel row-index sum divided by active-pixel count;
- trigger: valid minimum precedes valid maximum and displacement is strictly
  greater than 7 bins.

RTL implements the final comparison by cross multiplication without a divider.
For the public vector, the minimum is frame 7, maximum is frame 14,
displacement is 7.056888942 bins, and CDD triggers once.

## Light-STNet and quantization contract

```text
2-D channels: 1 -> 4 -> 8 -> 16 -> 32
1-D channels: 32 -> 32 -> 32
FC:            32 -> 1
```

Activations are 8-bit, weights are signed int4 in the deployed configuration,
and fused biases are signed 12-bit. The executable QAT configuration uses one
weight scale per output channel; “per-channel” is therefore the release and
manuscript terminology. Per-tensor checkpoint results are ablations.

The hardware ROM stores 144-bit weight words and 15-bit `{shift[2:0],
bias[11:0]}` entries. The eight layers contain 3,876 weights and 157 fused
biases. Eight feature Ping-Pong banks are each 8x775; two temporal RAMs are
32x128.

## Score and voter contract

The raw hardware score is signed two's-complement. The public regression
produces `8'hFA`, signed -6; it must not be interpreted as unsigned class 250.
The reference final accumulator is -46 with scale 0.125, yielding floor(-5.75)
= -6. A strictly positive signed score produces raw fall.

`output_voter` implements:

- five valid decisions in a sliding history;
- fall threshold of three;
- raw pass-through for the first four valid decisions after reset;
- no history or count update while `nn_score_valid` is low;
- reset-cleared history, count, alarm, and valid;
- one registered 100-MHz cycle from raw valid score to final alarm valid.

The software accuracy code thresholds its floating probability at 0.5 before
applying the same binary voter. That floating threshold and the centered signed
hardware-score threshold are the corresponding pre- and post-quantized class
boundaries.

## Latency contract

Processing latency excludes sensor acquisition gaps and inter-window idle time:

- CDD-only: first completed RDM to trigger = 465.030 us;
- CNN-only: accepted CNN input start to raw score valid = 2.305620 ms;
- full accepted path: common CDD latency origin through registered voter valid
  = 2.770680 ms;
- voter update = 10 ns.

Per 16-RDM decision these are 29.06, 144.10, and 173.17 us/RDM. The first
complete five-sample vote appears on the fifth valid CNN output; its wall-clock
warm-up depends on accepted-event spacing and is not folded into the per-window
processing latency.

## Power/energy contract

CDD-only, CNN-only, and full accepted-path values come from three independent
implemented designs with the same Vivado version, part, 100-MHz PLL boundary,
and default-vectorless methodology. Each total includes its own device-static
power over its measured interval. Standalone totals are not additive.

Every manuscript energy bar uses `P_total x processing_latency`, divided by 16
RDMs. The workload average is analytical:

```text
[(1-p) E_CDD + p E_full] / 16,  p = 3439/8055
```

`E_full` already contains CDD, CNN, voter, one PLL, and one static term. Idle
acquisition energy is excluded. See
[`POWER_ENERGY_BOUNDARY_DEFINITION.md`](../reports/manuscript_basis/POWER_ENERGY_BOUNDARY_DEFINITION.md).
