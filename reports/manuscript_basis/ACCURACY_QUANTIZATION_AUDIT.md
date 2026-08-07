# Accuracy and Quantization Audit

## Finding

The current manuscript values `99.71%` (floating point), `99.43%` (deployed
W4), and the claimed 0.28-percentage-point degradation are not jointly
reproducible from the frozen evaluation code, checkpoints, and 1,388-entry test
list.  They must not remain in the revised paper as though they came from the
released artifacts.

The executable QAT configuration also sets `cfg.per_channel = True`; it does
not share one scale across every output channel in a convolution group.
Accordingly, the manuscript's “group-wise quantization” description conflicts
with the actual checkpoint/evaluation implementation.  The truthful release
terminology is **per-output-channel (per-channel) weight quantization**, with a
per-tensor configuration retained as an ablation.

## Frozen evidence

| Evidence | SHA-256 |
|---|---|
| `qat_vote.py` | `9c15c6b14770f1a091b0431adba428e098b19e3391925e31fba06c70bd9687c3` |
| `test2.txt` | `6dc9e5f26b5a71a72b98ff3ddcf093c6b26c25178bbee499d71f0268bf56dad0` |
| FP32 epoch197 checkpoint | `25b18b94662a68f7f90c222722700663b3062ce853f9729a66374be6c7b58fc7` |
| A8/W8 per-channel checkpoint | `b55057e7edc945b9d6db47e3ef5a82d97a4a5cdb0ec5ae1548c678604db97f85` |
| A8/W4 per-channel checkpoint | `b3a15b13e155055fa7be1d6b872fd5ce58f396b016802d3ef2ab718ae74ab8b5` |
| A8/W8 per-tensor checkpoint | `805e67124113bbe60bfb010487cd0147c61f06809e8dea2e7c6c4841ac5db814` |
| A8/W4 per-tensor checkpoint | `eeecc120ddbc679107025131a33158a83487c7e99c337729b5ce89338d92782b` |

The evaluation code uses `shuffle=False` and then performs one global 5-of-3
vote over the loaded sample list, with raw warm-up for the first four samples.
This is the same valid-output-stream contract implemented in RTL.  The list is
lexicographically ordered rather than reconstructed in numeric wall-clock
order: it contains 106 source-sequence changes and 226 within-sequence numeric
index regressions.  Therefore, the metric is labeled **test-list-stream voted
accuracy**, not continuous-sequence event accuracy.  The separate 15-minute
experiment remains the evidence for continuous event-level behavior.

## Reproduced results

| Configuration | Correct | Accuracy | Precision | Recall | Specificity | F1 | TP/TN/FP/FN |
|---|---:|---:|---:|---:|---:|---:|---:|
| FP32 epoch197 | 1376/1388 | 99.135447% | 97.206704% | 99.428571% | 99.036609% | 98.305085% | 348/1028/10/2 |
| A8/W8 per-channel | 1385/1388 | 99.783862% | 99.713467% | 99.428571% | 99.903661% | 99.570815% | 348/1037/1/2 |
| A8/W4 per-channel | 1385/1388 | 99.783862% | 99.713467% | 99.428571% | 99.903661% | 99.570815% | 348/1037/1/2 |
| A8/W8 per-tensor | 1386/1388 | 99.855908% | 100.000000% | 99.428571% | 100.000000% | 99.713467% | 348/1038/0/2 |
| A8/W4 per-tensor | 1386/1388 | 99.855908% | 100.000000% | 99.428571% | 100.000000% | 99.713467% | 348/1038/0/2 |

At two-decimal display precision, the per-channel W8 and W4 checkpoints both
give 99.78%, and the per-tensor W8/W4 checkpoints both give 99.86%.  Thus the
available evidence supports **no W8-to-W4 voted-accuracy loss at the displayed
precision**, not a 0.28-point loss.  QAT checkpoints can outperform their
initial FP32 checkpoint because they include additional fine-tuning; this is
reported as an observed checkpoint result rather than attributed solely to
quantization.

## Manuscript/release decision

- Rename the implemented quantizer from group-wise to per-channel throughout
  the title, abstract, method, Fig. 3, Fig. 7, conclusion, and response letter.
- Use 99.14% for the released FP32 checkpoint in Table III.
- Use the deployed A8/W4 per-channel row (99.78/99.71/99.43/99.90/99.57%) in
  the network performance table and abstract.
- Plot the exact W8/W4 per-channel and per-tensor voted accuracies in Fig. 7.
- Publish the evaluation code, selected checkpoints, test-list manifest, and
  prediction CSVs; state that the dataset itself is not redistributed.
- Keep software/RTL voter parameters and warm-up behavior identical.

This correction removes a paper-code contradiction and prevents the released
repository from appearing to substantiate values that its own code cannot
reproduce.
