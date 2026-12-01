# An operand-free mnemonic made a multiline parser skip the next instruction

Correct JIT bytes can still produce incorrect derived instruction counts when a text parser crosses line boundaries. An operand-free instruction consumed the next push in the original report. [Retained correction](../../experiments/proto/archive/loops/bpf-loop-bound-exit/inspection-correction.csv).

## What happened

On 2026-10-10, [1910951f](https://github.com/eunomia-bpf/ebpfos/commit/1910951f) published the loop control, original report and separate post-run inspection.

The [PX2 loop-bound prototype](../../experiments/proto/archive/loops/bpf-loop-bound-exit/analysis.md)
queried real stock JIT function bytes through public program information,
then disassembled them with GNU objdump. The KVM run and code bytes were
valid, but initial reporting counted only three pushes in runtime entries
and four in early-exit entries. The saved disassembly contains four and
five, respectively.

## Root cause

The regex parsed a mnemonic followed by `\s*(.*)` over the whole text with
multiline matching. Because `endbr64` has no operands, `\s*` consumed its
newline, and `(.*)` captured the next `push %rbx` line as an argument.
The next instruction therefore disappeared from the parsed operations.
Correctly retrieved code and function lengths did not protect the derived
instruction-category counts from this reporting bug.

## Decision and rule location

The runner's parser now processes one line at a time and uses horizontal
whitespace `[ \t]`. The [post-run inspection](../../experiments/proto/archive/loops/bpf-loop-bound-exit/inspect.py)
recounts the saved JIT/native disassembly and writes the corrected CSVs;
[inspection-correction.csv](../../experiments/proto/archive/loops/bpf-loop-bound-exit/inspection-correction.csv)
retains original and corrected push/pop/call/branch counts for all 12
entries. Push counts increase by one in every entry; pop/branch/call and
all native-function counts remain unchanged. Actual JIT entry lengths
remain 242/274 bytes, independently supplied by the kernel.

No guest rerun was needed: this is postprocessing of the same retained
bytes, not new execution. Raw `results/proto-bpf-loop-bound-exit-20261010/`
keeps the executed `run.py.gz` and initial `results.json.gz` unchanged;
`run-postrun.py.gz`, `inspect.py.gz` and `inspection.json.gz` separately
retain the repaired parser and corrected analysis. The six other executed
source snapshots still match the committed sources; committed `run.py`
contains only the post-run parser repair. The prototype README and its
17 adjacent CSVs cite this raw run and total 569,243 bytes.

This repair changes no compiler/verifier semantics, load verdict or the
12,288 BPF/2,048 native final-value checks. It adds no product gate or
provenance machinery. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution
reporting; [design Measurement](../../docs/design.md) owns measured scope.

## Options and trade-offs

Repeating the guest would spend effort without repairing the parser and would create a new measurement cohort. Recounting retained bytes with a line-local parser repairs the actual reporting bug cheaply and preserves the executed source, original failure and code sizes. A structured instruction decoder could avoid text-format assumptions but requires more reporting code; it would still need to handle every mnemonic and instruction boundary correctly. None of these options changes Linux semantics or stock admission. The changed register-save counts are evidence about this code, not execution speed. [Original and corrected inspection](../../experiments/proto/archive/loops/bpf-loop-bound-exit/analysis.md).

## Notice it early

Compare category counts with a short saved disassembly containing an operand-free mnemonic followed by a push. Keep kernel-reported byte length separate from text-derived categories and retain the original report when correcting postprocessing. The published inspection catches every affected entry without rerunning execution. [Correction table](../../experiments/proto/archive/loops/bpf-loop-bound-exit/inspection-correction.csv).

## Related lessons

[instruction-count overlap](overlapping-jit-sequence-counts.md),
[bounded log previews](bounded-log-previews.md).
