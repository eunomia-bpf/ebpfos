# Image sources through the candidate path

Question: are the upstream preparation failures release incompatibilities or candidate-path defects?

Setup: all image ext4 and page-cache sources go through the exact candidate per-file selection, header probe, frontend, units extractor and unchanged component linker. Every file selects c6426300d8. The same 692-component catalog and flags are used. Composition-only control retains each output compressed, with no runtime packaging or image rebuild.

| Control | Composed components | Producer-failed components |
|---|---:|---:|
| Original candidate path, job 2163 | 433 | 259 |
| External declaration metadata and source-name repair, 2166 | 618 | 74 |

The original candidate path reproduces lock-primitive mismatches on identical sources. Its extractor materialized source prototypes for definitions and variadic functions but dropped ordinary external declarations. The generic repair retains the genuine frontend C prototype for every materialized declaration; the linker's comparison stays unchanged. Only the host units extractor is rebuilt in job 2164, one CXX object and executable. This removes the lock-primitive classes in the same-source control.

The image's source-name reader also identifies ext4_update_super.20087 and init_once.20843 as the promoted identities of ext4_update_super and init_once in super.c. Candidate preparation restores these names through the existing LLVM source-name tool using declaration/file/line/unit identities, and both previously absent inputs are emitted. Source-name restoration does not guess numerical suffixes or change C source.

The remaining 74 identity failures are 45 WARN static-call source types, nine init_user_ns data types, 15 private string data types, three ext4 trace static-call types and two mb_cache_entry_create ABI mismatches. classes.csv retains exact messages. They are still candidate-path defects or incomplete source adaptation, not evidence of an upstream release difference. Existing baseline preparation has two failures; 618 successful components therefore do not yet qualify the complete candidate path. Job 2173 reruns the actual upstream candidate from its retained directory; separate diagnostics target the remaining identity classes.

Raw limitation: the 2166 retry used the old pipeline log writer and overwrote 2163 per-component compose.log files. Its original result JSON, all 259 failure-index records and worker output remain, but the complete original logs are unavailable. The shared pipeline writer now appends command boundaries and preserves previous failure records; later preparation archives old metadata/logs before replacement. No missing raw log is described as retained.

Conclusion: the identity control establishes a producer correctness fault. The old 2075 failures remain measured outcomes, with their earlier frozen-release-limit attribution withdrawn.
