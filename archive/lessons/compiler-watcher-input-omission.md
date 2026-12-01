# The watcher missed sources already included in the compiler build

A correct compiler cache key cannot trigger a rebuild if the change watcher never observes the changed source. The watch set and the build dependency set must cover the same actual product inputs; naming one source directory does not establish that coverage.

## What happened

On 2026-10-10 [27cbae8c](https://github.com/eunomia-bpf/ebpfos/commit/27cbae8c) found that `build_all` compiled `tools/ownership/btf_model.cpp` into the real linker, and Clang dependency output included `btf_model.h`, while `source_key` scanned only componentizer C++/headers and WK Python. Changing either ownership file alone therefore never reached the correctly keyed build/preparation cache.

The watcher now includes both used files. A recorded regression changes each independently, confirms unrelated prose leaves the key unchanged, and passes all 72 WK tests. Host evidence: `results/wk-watcher-input-control-20261010/result.json.gz`, actual Clang dependency output and omitted paths; [the frozen report](https://github.com/eunomia-bpf/ebpfos/blob/27cbae8c/experiments/wk-whole-kernel/STATUS.md). The fix takes effect on watcher reload. It did not alter the active frozen batch, stock semantics or measured admissions, and this lesson workstream did not rerun the tests.

## Root cause

The watcher used directory membership instead of the linker's actual source dependencies. This is an observed missed trigger, distinct from an incorrectly keyed cached verdict or an invalid compiler build.

## Options and trade-offs

Hashing every repository file catches these inputs but can rebuild on unrelated documentation and waste shared CPU/memory. Watching only componentizer files is cheap but missed real linked code. Adding the two actual dependencies is a small targeted repair; deriving a complete watch set from the build graph would cost more orchestration work and needs coverage of source additions as well. None changes Linux behavior, verifier acceptance or runtime performance. Correctly rebuilding changed compiler code supports [Design P2/P9 Measurement](../../docs/design.md), while offline reuse still needs actual stock evidence.

## Decision and rule location

[WK source_key](../../tools/eval/whole_image/run.py) now watches the ownership implementation/header used by its build. [Design Measurement](../../docs/design.md) owns content-based compiler and admission reuse; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest frozen-run identities. This repairs the observed omission without adding a runtime identity gate.

## Notice it early

Compare the watch set with actual compiler dependency output. Change one source or included header outside the main directory at a time and verify that rebuild scheduling changes; retain a prose-only control so unrelated edits do not trigger product work.

## Related lessons

[Offline cache validity](offline-cache-validity.md), [frozen compiler header layout](../../docs/dev/lessons/frozen-compiler-header-layout.md), [shared build races](shared-build-output-races.md), [unwired regression tests](unwired-regression-tests.md).
