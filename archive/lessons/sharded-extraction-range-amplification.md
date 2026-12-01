# A global extraction range became a small per-shard workload

Fresh image readers bound retained LLVMContext metadata, but a range bound applied before shard filtering can create many more parses than its name suggests.

## What happened

On 2026-10-10 [439f16f4](https://github.com/eunomia-bpf/ebpfos/commit/439f16f410a4bfacbbcccaa6517dda4b5a8d11cb)
published the measured launcher/control change below. The later
[7baeb0bd publication repair](https://github.com/eunomia-bpf/ebpfos/commit/7baeb0bd6307ea5b3de2f55c503fd82008453409)
changes CSV line endings only, preserving parsed fields and the failed check;
the existing [CSV-writer lesson](csv-writer-git-whitespace.md) owns that recurrence.

The October 10 [current-source compiler checkpoint and CSV](../history/wk-runs/wk-20261010T162136Z-compiler-checkpoint.md) checked all 21,320 terminal outcomes and recorded 13,964 compiled originals (+32, no losses), with admission/closure pending. Its 1,737.819-second cache clock includes image setup, extraction and compilation. The launcher actually ran 672 extraction processes: each 512-entry global window was read by sixteen shards, selecting about 32 bodies per reader.

The [range comparison and CSV](../history/wk-runs/wk-20261010T162136Z-extraction-window.md) use the same generated prepared input and frozen extractor, with 305 real unit-reader calls and zero lowering/codegen/KVM calls. For 4,096 functions, 512-entry windows use 128 readers and 2,048-entry windows use 32. Host phase clocks, including unit hashing/compression, are 177.175728 and 101.778108 seconds; child user CPU sums are 1,633.783585 and 831.834098 seconds. Peak single-reader RSS rises from 812,968 to 1,020,100 KiB. One sequential pair amid other workstreams' work limits causal speed attribution.

The larger-range arm then covers every 21,320 function in 176 readers. Every unit byte hash matches the actual completed compiler row, every graph row matches the inventory, and the paired subset's full unit records agree. The two new extraction phase clocks sum to 515.217388 seconds (8.59 minutes), with a highest single-reader peak of 1,071,652 KiB. This is host extraction only, not an incremental compiler/stock-verdict clock or a new admission result. Pure pass changes with reused extraction records receive no benefit from the range change. The completed single-plugin rerun remains 25.34 minutes; the few-minute target is not established.

Raw `results/wk-20261010T162136Z/extraction-window-control/` retains the sources, complete compressed per-function hash table, measurements, commands, stdout/stderr and manifests. The first `/usr/bin/time` wrapper was absent and failed with 127 before a reader ran; it is retained separately. Python `os.wait4` measures the actual subsequent children. All 116 WK host tests pass, including cached-success/failure preservation during partial resume with one and sixteen workers. Generated unit payloads remain compressed until the analysis/CSV are pushed.

## Root cause

[batch_units.cpp](../../tools/componentizer/whole_kernel/batch_units.cpp) checks the global inventory index against `Start`/`Count` before `index % Shards`. [run.py](../../tools/eval/whole_image/run.py) restarted each shard after only 512 global entries. That bounded each sixteen-shard reader to about 32 clones while repeating the same image/metadata setup. The selected per-reader work was smaller than the launcher's global range; it was not a 512-body context.

## Options and trade-offs

Keeping the old range minimizes retained per-reader IR but repeats parsing. One unbounded reader per shard saves setup while allowing LLVMContext growth to accumulate. The chosen bounded larger ranges retain fresh readers and exact content keys, trading a measured increase in single-reader RSS for fewer parses. A global window of `min(2048, max(512, 128 * shards))` preserves the previous range below four workers, allows up to 128 bodies per reader from four workers onward, and caps the global window at 2,048. Sixteen-worker full-inventory byte/graph equality supports this scheduling choice; it does not prove future toolchain behavior or total-host peak memory.

## Decision and rule location

This is a bounded host scheduling choice under [Design P9 and Compilation](../../docs/design.md),
not a C++ lowering or runtime storage change. Exact emitted-unit/graph equality
supports unchanged Linux compiler inputs, while stock admission remains a
separate phase. Neither a smaller reader count nor the extraction-only clock
establishes complete changed-rule time or compiled runtime performance.

The range calculation lives in the existing extraction launcher. Compiler passes, loaded bodies/prototypes, guest configuration and verifier limits are unchanged. Existing extraction records remain reusable because the complete measured outputs match. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence, honest scope and publication-before-cleanup; no new gate or verifier rule is added.

## Notice it early

Count actual emitted roots per process and total image parses, rather than treating a global index range as a per-shard bound. Compare complete unit bytes and graph coverage, including the final short range, and measure memory as well as time. Keep a failed measurement wrapper distinct from execution of its intended subject.

## Related lessons

[Unused context metadata names](context-metadata-kind-cache-invalidation.md), [explicit unit selection](scoped-unit-selection.md), [offline cache evidence](offline-cache-validity.md).

The [October 29 L2 repair](../../experiments/v-linking/l2-fix/analysis.md) repeats the retained-context failure in the component extractor itself. Keeping one LLVMContext for the whole image ended in SIGKILL. The extractor now destroys its cloned modules and source context, then reparses after 512 eligible components. A fixture compares emitted bitcode across that reset; the complete W2 preparation finishes. This bounds retained batches, rather than establishing a fixed memory limit or a whole-image equivalence proof. Raw failures and resource measurements remain under `results/compfix-l2/`.

The [October 29 component census](../../experiments/wk-whole-kernel/census-by-component/analysis.md)
repeats retained-context growth in a component extractor that clones the full
source image for each component. The initial unbounded extractor was stopped
before memory exhaustion; this is an interrupted host job, not a compiler
refusal or an OOM result. The evaluation scheduler now releases the context
after each 256-component group, preserving each component whole and retaining
completed groups for explicit same-run recovery. The catalog, source-image
compiler and one-object-per-component packaging remain unchanged.

The [October 30 startup source controls](../../experiments/aot/a3d/rung1/startup-source/analysis.md)
address debug graph copying directly in the shared unit extractor. Its outputs
use the source LLVMContext, so immutable types and compile units can be shared
while function scopes and values are remapped. Attach only the live compile
units in the output. This avoids retaining a full cloned type graph for each
root. Same-spelled local record layouts, shared globals and the real startup
AOT KVM comparison pass. The earlier broad extraction was interrupted before
completion, not rejected by LLVM or killed by an observed OOM. These controls
establish source behavior for the tested class, not a whole-image memory bound.
