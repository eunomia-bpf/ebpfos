# Complete upstream ext4 preparation

Question: does the repaired candidate path produce every discovered ext4/page-cache component?

The frozen c6426300d8 image and the retained 692-component catalog are reused. The per-file upstream pool, header probes and source diffs are unchanged. The exact image candidate control 2226 composes all 692 components with zero failures.

Job 2230 produced 629 entries and 183 producer errors. Each error was SameFileError while copying an old compressed hardlink alias after successful code generation. The retained codegen records were recovered by 2236: 213 additional entries across all 183 components, zero remaining producer failures, and zero repeated C compilation or emission for that recovery. That job's target-binding continuation was stopped when the missing selected-image BTF input was identified. Job 2241 completes binding with that argument supplied, using the existing backend.

| Version | Components | Entry objects | Producer failures | Compiler-native exceptions | Executable bytes |
|---|---:|---:|---:|---:|---:|
| Retained baseline | 692 | 840 | 2 | 0 | 35,818,264 |
| Upstream candidate, 2241 | 692 | 842 | 0 | 0 | 48,409,656 |

The baseline's two historical producer failures stay recorded. CLI previews and the 2241 worker contain zero CC/LD/AR lines. Explicit host producer repairs are separate build jobs. This completes candidate production; whole-component publication, rollback and application correctness remain runtime measurements.
