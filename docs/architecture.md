# Architecture and Numeric Contract

## Processing sequence

```text
16 x (62 x 50 x uint8 RDM)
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
  grouped 1-D conv/pool -> FC -> int8 score
```

CDD is gated while the neural engine is active so that the replayed NN input is
not counted as a second detector window. `cnn_start` remains asserted from the
single trigger until `dout_valid`.

## CDD contract

- Sample: unsigned 8-bit intensity.
- Frame: 62 rows x 50 columns = 3,100 samples.
- Decision window: 16 frames = 49,600 samples.
- Active pixel: sample >= 85.
- Valid frame: at least 100 active pixels.
- Centroid: active-pixel row-index sum divided by active-pixel count.
- Trigger: valid minimum precedes valid maximum and their displacement is
  strictly greater than 7 bins. RTL uses cross multiplication, avoiding a
  divider.

For the staged vector, the minimum is frame 7, the maximum is frame 14, and the
displacement is 7.056888942 bins.

## Light-STNet contract

The channel lists are:

```text
2-D: 1 -> 4 -> 8 -> 16 -> 32
1-D: 32 -> 32 -> 32
FC : 32 -> 1
```

Activations are 8-bit, weights are signed int4, and fused bias values are signed
12-bit. Each post-layer power-of-two scale is stored as a 3-bit right-shift
count. The 144-bit weight ROM layout is:

- addresses 0--56: 36 int4 weights per word for four 2-D layers;
- addresses 57--88: 24 int4 weights plus 48 zero-padding bits for two 1-D layers;
- addresses 89--121: 32 int4 weights plus 16 zero-padding bits for two FC layers.

The 15-bit bias/scale ROM has 157 entries: `{shift[2:0], bias[11:0]}`.
The eight layers contain 3,876 weights and 157 fused biases, for 4,033 deployed
weight/bias parameters in total.

Eight single-port Ping-Pong banks are each 8 bits x 775 words. The largest map
per bank addresses 0 through 774. Two additional temporal RAMs are 32 bits x
128 words.

## Output interpretation

`dout` is an 8-bit two's-complement quantized score. The staged regression
produces `8'hFA`, which is signed -6; printing the same bits as unsigned gives
250. It must not be interpreted as a class ID of 250.

The exported floating-point reference for the same final sample is -0.375. The
hardware-reference final layer has accumulator -46 and scale 0.125, yielding
`floor(-46 x 0.125) = -6`.

## Latency convention

The testbench reports only active processing intervals and inserts no arbitrary
frame gap. It uses completion of the first CDD frame as the start of the
16-frame-window latency convention. For the staged regression:

- remaining CDD-window interval to trigger: 0.465040 ms;
- NN input start to `dout_valid`: 2.305780 ms;
- first CDD-frame completion to `dout_valid`: 2.770840 ms.

These are simulation intervals at 100 MHz, not wall-clock sensor acquisition
latency and not a power-activity annotation window.
