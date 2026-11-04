# Shared source header dependency repair

Question: can source-only consumers reuse binding shapes without acquiring a libbpf build dependency?

Central full test `20261030T1738Z` found that the operations-table fixture stopped during compilation: `btf/source_bindings.h` unconditionally included `bpf/btf.h`, while its existing standalone build only supplied LLVM headers. This regression came from VERIFIER's shared-reader refactor `7f454703e4` and remained in `8b9070bb54`.

The existing header now exposes the BTF-dependent include and `BTFBindings` API only when its caller explicitly defines `EBPFOS_BTF_BINDINGS`. `binding_points.cpp`, which already builds against libbpf, opts in before including it. Source-only readers retain the same source-type API and build commands. No new implementation or module is introduced.

Setup: Clang/LLVM 18, the central full-test virtual environment, and the existing operations-table tests. The narrow selected sources and committed test were also exported as compiler inputs under `/var/tmp/verifier-header-dependency-source`, excluding pending entry-context changes. Real KVM runs the same BTF/source reader against the retained Linux 7.1.8 image `/workspaces/ptview-inputs/bzImage` and its own `/sys/kernel/btf/vmlinux`; the current `runtime/tests/binding_source.c` supplies the source-only shape controls. The retained image identity is SHA256 `4614ffdc4138fe7da7af76978483884c64fff64c3cd4afa57267bd740d58bc0b`. The sole workspace build directory is `/workspaces/VERIFIER-inputs/build`.

| Check | Result | Evidence |
| --- | --- | --- |
| Exact coordinator pytest command | Pass, 11.82 s | `results/verifier-shared-header-dependency/unit-requested.log` |
| Committed operations-table tests against the narrow selected source inputs | Pass, 11.18 s | `results/verifier-shared-header-dependency/unit-selected.log` |
| Selected BTF reader static build | Pass | `results/verifier-shared-header-dependency/build-btf.log` |
| Real KVM BTF/source discovery | Pass, 15.02 s | `results/verifier-shared-header-dependency/kvm.log` and guest raw output |

The exact requested command was `/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tools/componentizer/tests/test_operations_tables.py`. It ran before commit. The selected-source check used the same committed fixture and its original standalone compiler command, with no libbpf include path. Static LLVM linking retains the existing glibc name-service warnings; they do not prevent the guest discovery run.

Limits: this is a build dependency repair. KVM executes metadata discovery, not operations-table callbacks, BPF bodies or a context-admission proof. Pending REVIEW-003/004 context changes and earlier pointer-storage work are excluded from this commit. No kernel/gitlink, verifier, runtime call-path or formal changes; no full suite, census, readback, audit, coverage or whole-image gain claim.

Conclusion: source-only consumers compile without libbpf, and the explicitly enabled BTF API still works in KVM. The central setup regression is repaired independently of the remaining context work.
