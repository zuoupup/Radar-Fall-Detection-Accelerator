# Architecture and Numeric Contract

## Processing sequence

```text
16 × (62 × 50 × uint8 RDM)
            |
            v
  centroid-displacement detector (CDD)
            |
       trigger only if
  ordered displacement > 7 bins
            |
            v
  replay the same 16 RDMs to Light-STNet
            |
  2-D conv/pool -> temporal reshape ->
  grouped 1-D conv/pool -> FC -> signed score
            |
            v
  registered final classification
```

CDD is gated while the neural engine is active so that replayed NN input is not
counted as a second detector window. A CDD rejection does not invoke the NN.

## CDD contract

- sample: unsigned 8-bit intensity;
- frame: 62 rows × 50 columns = 3,100 samples;
- decision window: 16 frames = 49,600 samples;
- active pixel: sample ≥ 85;
- valid frame: at least 100 active pixels;
- centroid: active-pixel row-index sum divided by active-pixel count;
- trigger: valid minimum precedes valid maximum and displacement is strictly
  greater than 7 bins. RTL uses cross multiplication instead of a divider.

For the staged regression, the minimum is frame 7, the maximum is frame 14, and
the displacement is 7.056888942 bins.

## Light-STNet contract

```text
2-D: 1 -> 4 -> 8 -> 16 -> 32
1-D: 32 -> 32 -> 32
FC : 32 -> 1
```

Activations are 8-bit, weights are signed int4, and fused biases are signed
12-bit. Weight scaling is group-wise, with one scale factor shared by the
weights in each convolution group. The corresponding 3-bit group-scale code
is stored beside each bias in a 15-bit record. The 144-bit weight-ROM layout is:

- addresses 0–56: 36 int4 weights per word for four 2-D layers;
- addresses 57–88: 24 int4 weights plus 48 zero-padding bits for two 1-D layers;
- addresses 89–121: 32 int4 weights plus 16 zero-padding bits for two FC layers.

The bias/scale ROM has 157 entries. Eight layers contain 3,876 weights and 157
biases, for 4,033 deployed weight/bias parameters. Eight Ping-Pong banks are
8 × 775 bits/words, and two temporal RAMs are 32 × 128.

## Final result interface

The NN produces a signed 8-bit score with a valid pulse. The staged regression
produces `8'hFA`, which is signed −6; it must not be interpreted as class ID
250. The `output_voter` module implements the manuscript's ordinary registered
3-of-5 final-decision rule, advancing only on valid NN results. This block is
part of the complete path and is not treated as a separate performance result.

## Latency contract

The event trace uses active-processing intervals at 100 MHz:

- `LATENCY_START`: 31.584 us;
- `CDD_TRIGGER`: 496.615 us;
- `NN_INPUT_START`: 496.635 us;
- signed NN score valid: 2802.254 us;
- final registered result valid: 2802.264 us.

Thus CDD takes 0.465031 ms in the integrated trace, NN execution takes
2.305619 ms, and the complete path takes 2.770680 ms. Independent stage reports
use 0.465030 ms for CDD-only and 2.305620 ms for CNN-only.

These are processing intervals, not sensor acquisition wall time.

## Power and energy contract

| Boundary | Total | Dynamic | Static | Latency |
|---|---:|---:|---:|---:|
| CDD-only | 0.213 W | 0.107 W | 0.106 W | 0.465030 ms |
| CNN-only | 0.269 W | 0.163 W | 0.106 W | 2.305620 ms |
| Complete accepted path | 0.265 W | 0.159 W | 0.105 W | 2.770680 ms |

Each boundary is independently runnable and includes its own PLL and static
term. Standalone totals are not additive. With 4,616 rejected and 3,439
accepted decisions, the analytical average is 23.14 uJ/RDM. Inter-window idle
energy is excluded.
