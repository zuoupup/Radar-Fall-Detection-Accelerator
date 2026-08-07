# Voting Requirement Trace

## Decision

The release voting contract is a **valid-output-driven, sliding 3-of-5 binary majority vote**.  It is recovered from the Light-STNet evaluation code that post-dates the older cascade prototype and is the only local implementation tied to the current `Network9`/Light-STNet training and QAT flow.

The FPGA voter shall therefore implement the following exact behavior:

| Item | Gold requirement |
|---|---|
| Window | Five valid Light-STNet decisions |
| Threshold | Fall when at least three of the five decisions are fall |
| Window movement | Sliding by one valid NN result |
| Class extraction | Fall iff the signed deployed NN score is strictly greater than zero; signed zero is non-fall |
| Warm-up | For history lengths 1--4, pass through the current raw binary decision (`init_mode='raw'`) |
| Update event | Update history and the external decision only on `nn_score_valid` |
| CDD reject / invalid gap | Do not insert a non-fall vote; hold the history and output-valid low |
| Reset | Clear history, count, decision, and decision-valid |
| Tie | Impossible for a full odd-length window; warm-up does not use a tie rule because it passes the raw decision |
| Output | One registered fall/non-fall decision for every valid NN result; from the fifth valid result onward it is the 3-of-5 result |
| Accuracy boundary | The evaluation code computes sample accuracy after this voter, not from raw NN labels |
| Hardware boundary | FPGA top level, immediately after the signed quantized Light-STNet score |
| Hardware latency | One 100-MHz update cycle after the raw NN score-valid event; this is distinct from waiting for five valid inferences to fill the first complete window |

## Primary evidence

### Revised manuscript and figures

The working LaTeX source `ZhangZuo_TVLSI260807.tex` contains the following claims:

- Line 99: a majority-voting mechanism is introduced, consecutive Light-STNet detections are used, and a fall alarm requires at least three fall classifications.
- Line 125: the NN accelerator is followed by output-level voting.
- Line 145: the detailed NN accelerator includes an output voting module.
- Line 154: the top-level FSM is said to execute SCNN, TCNN/FC, and voting stages, with a threshold of at least three among five consecutive outputs.
- `Fig5.svg` labels the block `Vote Decision Mechanism` and shows `Argmax`, `Counter`, `Output Result`, `Fall: cnt >= 3`, and `Non-fall: cnt >= 3`.

The clean and pink revised PDFs place these statements in Sections II-B and III-B.  The initial manuscript already contains the same system-level majority-voting and output-voting claims (`initial_manuscript_layout.txt`, approximately lines 174--181 and the corresponding Section III-B text).  Thus voting is not merely an unmentioned software convenience added after the initial submission.

### Reviewer response

The extracted DOCX text contains these material claims:

- Paragraph P0167 and P0212 call voting an output module inside the NN accelerator.
- Paragraph P0214 states that the top-level FSM executes SCNN, TCNN/FC, and voting stages.
- Paragraphs P0220, P0223, and P0224 describe the released hardware trace as including voting operations.
- Paragraphs P0228--P0251 call the prior `0xFA` raw-score trace a complete released implementation result.

The last group of statements is not supported by the repository audited below: the trace ends at a raw signed CNN score and contains no voting event or final alarm.  These response passages must be corrected after the complete implementation is rebuilt.

### Light-STNet evaluation code

Frozen source: `local_evaluation_snapshot/code/Train_Vote.py`, SHA-256
`95d7954cd8d93b0541f541761bc43a6b9dd5118a01af00399c715e8adc25aa30`.

- Lines 34--66 implement `deque(maxlen=5)`, use `sum(buffer) >= 3`, and explicitly pass the raw prediction while fewer than five values exist.
- Lines 152 and 266 apply the function with `window_size=5`, `threshold=3`, and `init_mode='raw'`.
- Lines 344--345 require an ordered, non-shuffled test loader because voting is temporal.
- Raw classification is `probability > 0.5`.  `Network9.py` applies sigmoid, so the equivalent pre-sigmoid / centered fixed-point hardware test is signed score `> 0`.

Frozen QAT source: `local_evaluation_snapshot/code/qat_vote.py`, SHA-256
`9c15c6b14770f1a091b0431adba428e098b19e3391925e31fba06c70bd9687c3`.
It independently repeats the same window, threshold, sliding, warm-up, and ordered-loader behavior and computes accuracy, precision, recall, specificity, and F1 from the voted predictions.

The deployed reference vector establishes the signed-score interpretation: the final quantized score is signed `-6` (`8'hFA`), corresponding to exported floating value `-0.375`; it is therefore non-fall.  Treating `8'hFA` as unsigned 250 would invert this decision.

## Conflicting historical evidence and resolution

`local_evaluation_snapshot/code/Two-stage.py` (SHA-256
`03928d4e7e9c708a538c24c9358b33580518656c12bf0f2de5676518480cfcdd`) is an older October-2025 cascade prototype.  It starts an NN-working state after CDD, collects exactly five non-overlapping predictions using a probability threshold of 0.80, emits one 3-of-5 result, and resets the counters.  It uses the earlier large RDTNet path rather than the March-2026 Light-STNet `Network9` voting/QAT flow.

This older behavior conflicts with both `Train_Vote.py` and `qat_vote.py` on probability threshold, sliding versus non-overlapping windows, and warm-up output.  Following the master-task rule to prioritize the evaluation code used with the current paper accuracy and model, it is retained as historical evidence but is **not** the gold RTL specification.

## Dataset-order audit

The frozen `test2.txt` has SHA-256
`6dc9e5f26b5a71a72b98ff3ddcf093c6b26c25178bbee499d71f0268bf56dad0`, 1,388 entries (1,038 non-fall and 350 fall).  Its list is lexicographically sorted rather than numerically time-sorted: the audit found 106 sequence-key changes, only two label changes, and 226 within-sequence frame-index regressions.  The published voting script nevertheless consumes this exact global order and does not reset at sequence boundaries.

For faithful reproducibility, the released accuracy audit must report both facts: the RTL matches the code's continuous valid-output stream, but the available test-list ordering is not sufficient evidence for a physically chronological event-level evaluation.  No sequence-aware reset or reordering is silently introduced into the gold result.

## Accuracy-provenance warning

The available checkpoints and exact frozen test list do not reproduce the current Fig. 7 labels `99.71`, `99.28`, and `99.43` as three overall accuracies.  In particular, `99.43%` is exactly the fall-class recall `348/350` in several local records, while the current Table I combines precision, recall, specificity, F1, and overall accuracy values that cannot arise from one confusion matrix.  These manuscript numbers are therefore candidates, not gold values, until the numeric ledger is rebuilt from the frozen scripts and checkpoints.  This discrepancy does not alter the unambiguous 5-sample/3-vote algorithm above.

## Requirement-to-verification mapping

| Requirement | Planned/required proof |
|---|---|
| All 32 five-bit histories | Exhaustive voter unit test |
| Raw warm-up | Directed sequences of lengths 1--4 |
| Sliding eviction | Directed and randomized streams longer than five |
| Signed `8'hFA` handling | Directed negative-score test |
| Exact zero | Directed zero-score non-fall test |
| Valid gaps / CDD rejects | Directed gaps with state-hold assertion |
| Reset during partial/full history | Directed reset tests |
| NN-to-alarm connection | Full CDD-to-Light-STNet regression plus top-level alarm check |
| Synthesis presence | Post-synthesis/post-route hierarchy and schematic/netlist queries |
