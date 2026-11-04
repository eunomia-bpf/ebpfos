# Function compilation units and shared reuse

Question: can the configured whole-program LTO input feed independent compiler processes, preserve emitted instructions, and reuse unchanged units and verifier results across runs and configurations?

## Setup

The production entry remains `python3 tools/compiler.py whole-kernel compile-source`. The existing `units` tool lazily reads the configured LTO input in one producer, retains each function's referenced declarations, globals and private dependencies, and streams independent bitcode files. Compiler workers consume those files through the existing lowering passes and modified upstream LLVM 18.1.3 BPF backend. They do not open the whole-image module. The default worker count follows CPU affinity; this workspace exposes 16 CPUs. Jobs started with at least 6 GiB available memory.

Inputs are the configured `01-minimal` and `02-network` images under `/workspaces/IMAGE-inputs`, resolving to the retained rung inputs. Minimal includes its separate configured startup C modules, `gdt_idt.pi.bc` and `map_kernel.pi.bc`, through repeated `--source` arguments. The reusable producer/backend is under `/workspaces/UNITS-inputs/compiler`; canonical image inputs are borrowed. The focused KVM controls use `/workspaces/IMAGE-inputs/dynamic-callee-guest/native.bzImage`, the production BPF backend, loader and upstream verifier/JIT. Tool/input hashes and LLVM identity are retained in `results/units-20261031/`.

One current build directory, `/workspaces/UNITS-inputs/build`, is reused between configurations. The shared content cache is `/var/tmp/ebpfos-source-cache`. Source splits are keyed by actual input, extractor, LLVM and extraction options. Terminal compilation results include source IR, actual pass/backend binaries, LLVM, options and consumed native-layout dependencies. Backend receipts can reuse identical final IR across configurations. Successful opt intermediates are not cached. Final IR, object bytes and raw logs use the existing shared `CompileResults` and `Cache` implementations.

AOT export uses that same cache implementation: the actual object, entry/target plan, stack inputs, native image, verifier image, production exporter and load settings enter its verdict key. Missing objects share the existing production KVM guest. Cached verdicts retain their raw diagnostics and relocatable JIT export; changed image or compiler inputs invalidate the relevant result.

## Results

| Check or run | Result | Wall time | Peak sampled job RSS |
|---|---|---:|---:|
| Focused terminal-storage, source-cache and shared-cache controls | 51 tests and 16 subtests pass | 11.12 s | — |
| Lazy/eager/default extraction, including local metadata | Pass | — | — |
| Independent asm, static-state and per-CPU BPF instruction comparison; native/BPF bit-count KVM control | Pass | 9.45 s | — |
| Production AOT cold/warm verdict and JIT-export KVM control | Pass | 6.47 s | — |
| Minimal configured LTO, completed through the source command | Complete | 5,373.07 s | 18.53 GiB |
| Minimal separate startup source group, same command | Complete | 2.42 s | 0.15 GiB |
| Network LTO reuse diagnostic, intentionally stopped after reuse | 704 backend result hits; 98 written by the completed minimal run | 728.17 s | 7.73 GiB |

The minimal LTO and startup groups ran sequentially, for 5,375.49 seconds of recorded compiler job time; their maximum sampled job RSS is 18.53 GiB. This is source compilation completion, including real compiler failures, rather than a claim that every function emitted or passed verification. No coverage census was run.

The second-rung diagnostic reused 704 retained backend results from the first rung: 98 were originally produced by the completed minimal run, and 606 by its earlier interrupted attempts. The original cached command headers identify those earlier producers. This demonstrates cross-rung reuse; it is not a completed network compilation. The diagnostic was stopped explicitly once reuse was established, releasing its processes and preserving `complete: false` in its resource/cache receipts.

The byte comparison compiles each asm/static/per-CPU function independently as well as in the whole module. It compares root instructions and the private assembly helper's instructions; only layout-relative BPF call displacement is normalized. A split/rejoin check also compares the entire emitted text. The synthetic per-CPU address is not executed. The bit-count product is loaded, verified and executed against native C in real KVM. Source scratch removal and backend retry preserve durable source bytes and an earlier hard-linked snapshot. Changed IR, compiler and options miss the cache; unchanged IR with irrelevant BTF changes retains the IR-only receipt. Corrupt cached source bytes trigger regeneration and preserve the invalid observation.

The explicit diagnostic interruption exposed cancellation receipts being cached as compiler failures. The shared command and terminal caches now exclude SIGINT, SIGTERM, forced-kill and timeout outcomes, including receipts written by earlier producers. Focused controls verify that these outcomes are executed again. The affected interrupted entries were removed with their original bytes retained under the raw run; this does not erase any compiler decision.

The operator's disk cleanup retired superseded UNITS per-rung outputs and test builds. Compressed completed manifests, timings and extraction logs remain under `results/units-20261031/retired-builds/`; raw KVM controls remain in the same run directory. Existing cache collection retired optional intermediate blobs while preserving terminal inputs, objects, logs and active readers. The cache replaces retired builds rather than accumulating one build per rung. After this report and its extracts were pushed, the stopped network diagnostic and completed test work were also retired. The sole build directory is empty and ready for reuse. Final disk use is 81% for the workspace and 84% for the node; canonical inputs, compiler/exporter, terminal cache and every raw result remain.

## Limits

The minimal run already had cache data from interrupted attempts; it is not a cold baseline. Its extractor predates the final immutable-type sharing and fast successful exit. The network reuse diagnostic uses those improvements; its memory figure covers the diagnostic prefix only. It does not establish the final producer's full-rung peak. These runs therefore do not isolate a causal speed or memory improvement against the earlier 23.6 GB report. Job memory is the sum of process-tree RSS sampled each second, so shared pages may be counted more than once and short peaks can be missed. Source compilation does not establish whole-image boot or verified coverage. The focused KVM controls establish only their stated inputs and comparisons. One final control retry met a leftover host fixture directory before guest launch; clearing that completed scratch made the identical control pass. Both the setup failure and passing retry remain raw. The final AOT cold/warm cache control also passes.

Cached backend failures are reusable compiler decisions, not successful eBPF output. Reuse counters must be read with that scope. Cache storage is regenerable; durable source and final compilation inputs remain regular workspace files while a consumer needs them. Deleting a current build before its consumer retains those inputs would still be wrong.

## MEASURE and IMAGE handoff

Keep calling the same command. Use the current `units` producer with the established compiler passes/backend; the retained `/workspaces/UNITS-inputs/compiler` combines that producer with the same passes/backend used here. For example:

```sh
python3 tools/compiler.py whole-kernel compile-source \
  --compiler /workspaces/UNITS-inputs/compiler \
  --native /workspaces/IMAGE-inputs/02-network/native.vmlinux \
  --source /workspaces/IMAGE-inputs/02-network/linked-ir.bc \
  --output /workspaces/IMAGE-inputs/build \
  --cache /var/tmp/ebpfos-source-cache
```

Omit `--jobs` for CPU-affinity workers, or set the existing recipe's jobs field to the available CPUs; a recipe explicitly passing `--jobs 2` continues to request two workers. Use each rung's own `--native`, its whole LTO `--source`, and repeated `--source` for separate configured startup modules. No measurement-framework change is needed.

The cache is enabled by default at `/var/tmp/ebpfos-source-cache`; `--cache` or `EBPFOS_SOURCE_CACHE` selects the shared location. AOT export uses the same default and accepts `--cache`. Keep one output/build directory under your reusable workspace inputs. Let AOT preparation retain its source/final IR and object inputs before replacing that build; archive the small receipts, then retire superseded expanded outputs. Repeat runs reuse the completed split and terminal outcomes. A different rung reuses identical backend inputs, while changes to actually consumed layout or verifier image data invalidate their results.

## Conclusion

The existing source command compiles function units in separate processes, caches their terminal results and demonstrates reuse across configurations. A configured rung completed end to end; focused instruction comparisons and real KVM cache controls pass. The final producer's full-network performance remains unmeasured. AUDIT-009's durable source-input fix is complete; its separate report is [durable-inputs/analysis.md](durable-inputs/analysis.md).

A subsequent compiler follow-up removes the extractor's eager fallback for
function-alias modules through the existing per-unit value mapper. Focused
unit/host memory and split-product KVM controls pass; the
[follow-up report](../../archive/experiments/p-compiler/lazy-function-aliases/analysis.md) retains its
limits and the pinned producer path. It does not establish the cause or
recovery of the filesystem/isolation SIGKILLs. The active measurement producer
and inputs were left intact; future producer snapshots can include this change.

IMAGE's frozen `/workspaces/IMAGE-inputs/compiler-20261031-lazy` now includes
that extractor and the generic header-snapshot repair (`0079bbe44a`); its
[snapshot report](../aot/a3d/rung1/compiler-snapshot/analysis.md) supplies focused
unit and real KVM evidence. The current source driver also retains the first
extractor exit while attempting later independent modules (`2979174d95`). Its
[PoC](../../archive/experiments/p-compiler/module-extraction-isolation/analysis.md) preserves incomplete
status and cache semantics and executes the later module's compiled programs
in KVM. The [current handoff](../p-compiler/measure-handoff.md) distinguishes the
source compiler profile from the packager profile. Neither repair attributes
the interrupted runs or establishes their recovery; no original rung was
replayed for these changes.
