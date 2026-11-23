# Image sources through the candidate path

Question: are the upstream preparation failures release incompatibilities or candidate-path defects?

Setup: all image ext4 and page-cache sources go through the exact candidate per-file selection, header probe, frontend, units extractor and unchanged component linker. Every file selects c6426300d8. The same 692-component catalog and flags are used. Composition-only control retains each output compressed, with no runtime packaging or image rebuild.

| Control | Composed components | Producer-failed components |
|---|---:|---:|
| Original candidate path, job 2163 | 433 | 259 |
| External declaration metadata and source-name repair, 2166 | 618 | 74 |
| Storage and source metadata repair, 2202 | 640 | 52 |
| Complete producer repair, 2226 | 692 | 0 |

The original candidate path reproduces lock-primitive mismatches on identical sources. Its extractor materialized source prototypes for definitions and variadic functions but dropped ordinary external declarations. The generic repair retains the genuine frontend C prototype for every materialized declaration; the linker's comparison stays unchanged. Only the host units extractor is rebuilt in job 2164, one CXX object and executable. This removes the lock-primitive classes in the same-source control.

The image's source-name reader also identifies ext4_update_super.20087 and init_once.20843 as the promoted identities of ext4_update_super and init_once in super.c. Candidate preparation restores these names through the existing LLVM source-name tool using declaration/file/line/unit identities, and both previously absent inputs are emitted. Source-name restoration does not guess numerical suffixes or change C source.

The intermediate 74 and 52 failures were also producer faults. The repaired host adapter preserves external prototypes, namespaces translation-unit-private unnamed constants by their LLVM source filename, and uses the existing narrow-integer extension normalization even when a declaration lacks debug scope. Already-bound storage declarations use their original ELF/BTF binding. Updated host linker headers are linked into the existing tool build, rather than leaving stale copied headers beside the new source.

Job 2226, trial 1795425632858761223, completed all 692 components with zero producer failures. Its composition products are retained as zstd. CLI preview and worker CC/LD/AR counts are 0/0/0; the explicitly requested host tool repair jobs are separately recorded. The frozen kernel, Native, AOT image, compiler backend, verifier, JIT and applications were reused. Actual upstream preparation is job 2230, trial 1795426617920328888, using the retained directory and all 692 components. Its runtime publication and application results remain separate from this identity control.

Raw limitation: the 2166 retry used the old pipeline log writer and overwrote 2163 per-component compose.log files. Its original result JSON, all 259 failure-index records and worker output remain, but the complete original logs are unavailable. The shared pipeline writer now appends command boundaries and preserves previous failure records; later preparation archives old metadata/logs before replacement. No missing raw log is described as retained.

Conclusion: the identity control establishes a producer correctness fault. The old 2075 failures remain measured outcomes, with their earlier frozen-release-limit attribution withdrawn.
