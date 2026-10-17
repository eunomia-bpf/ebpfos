# Compiled steps for the two nested strcspn scans

**Question.** Can cutting both backedges of the saved Linux `strcspn` LLVM
body admit finite steps under stock limits, while preserving its reads and
cached values across a pending return?

**Setup.** Select only WK function 20773. A C++ LLVM transform spills values
used across blocks and PHIs into a full-width scalar record, cuts both loop
backedges and dispatches resumption to their original headers. It retains the
source instructions, including its existing byte-read global. Compile native
original/step/group bodies and test them in KVM; separately load the BPF
original and transformed globals in stock KVM. Inputs are allocated strings;
the BPF load wrapper owns a private continuation record.

**Result.** The unchanged 63-slot root rejects at `infinite loop detected at
insn 29`. The 123-slot compiled step and its four-/sixteen-call groups admit
with 184/199/247 processed instructions and 13/15/21 total states. All use
zero BPF stack bytes. The simple spilling scheme stores 184 bytes. All 6,348
native comparisons match the byte-set oracle and the original's exact address
and byte read sequence, across 279,483 pending returns. Six staged argument
and reject-byte changes also match. Restarting the fresh entry produces
2,403 cycles on immutable inputs and a wrong answer in all three reject-byte
mutation controls.

**What it teaches.** Nested source loops can become independently verified
compiled steps without a finite string-length bound. Carrying cursor PHIs
alone is insufficient: an outer header's loaded values and the first reject
byte must survive inner-header resumption. A pending result carries no source
answer. This is a scoped compiler experiment, not a WK fix, BPF execution,
runtime cost measurement, typed kernel pointer-authority proof or completed
same-CPU re-entry runtime.

**Raw path.** `results/proto-strcspn-compiled-steps-20261011/`, including all
host failures, seven stock loads and four native KVM runs, compressed.
[Analysis](analysis.md) and adjacent CSVs retain the key measurements.

Reproduce the final form with:

```sh
python3 experiments/proto/archive/loops/strcspn-compiled-steps/run.py --out results/<fresh-name>
python3 experiments/proto/archive/loops/strcspn-compiled-steps/extract.py --raw results/<fresh-name> --out /tmp/<fresh-extract>
```

The runner reads the selected cache unit and canonical BTF/image in place,
reuses the earlier prototype's frozen driver, loader and KVM transport, and
never compiles a whole image. The extractor also accepts the published
multi-attempt raw directory. `--native-only` is the diagnostic retry used after
removing purity attributes from the native observation hook and correcting
the relocated-address check; its BPF objects
were byte-identical to the ones already admitted.
