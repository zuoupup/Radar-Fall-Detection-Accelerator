# Third-Party and Redistribution Notices

## CNN2D source provenance

The earlier CNN2D working tree identified during the source audit records the
remote `git@github.com:ljj05170930/CNN2D`, commit
`4f9a975a0adc84b82551dc053af84dd1e6439052`, and an MIT license with copyright
`(c) 2026 Ljj05170930`. The original notice is preserved verbatim in
[`licenses/CNN2D-MIT.txt`](licenses/CNN2D-MIT.txt).

A pre-format audit found that twenty-three of the twenty-four Verilog files were
byte-identical to the corresponding earlier CNN2D files; the release staging
then normalized line endings and removed trailing whitespace without changing
logic. `CNN_top.v` adds the PLL/reset integration and input masking used by the
current full-path wrapper. The MIT notice must be retained in any redistribution
of the covered CNN2D source.

## Xilinx/AMD IP and reports

This staging directory does not redistribute encrypted Xilinx IP products.
The Vivado Tcl script regenerates standard Clocking Wizard and Block Memory
Generator IP using a separately licensed Vivado installation. Historical
Vivado reports retain their original AMD/Xilinx copyright headers.

## Custom quantization source

The local custom quantization implementation and its QAT orchestration script
are intentionally excluded from the public file set. The published exported
parameters and dependency-free hardware-reference checks do not contain that
implementation.

## Data and models

No original radar dataset or model checkpoint is staged. The included sample is
a small algorithm-to-RTL regression vector that the owner has confirmed is
cleared for public redistribution.
