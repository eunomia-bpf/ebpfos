# Assembly batch

All **120 real assembly catalog rows** (66 attributed, 54 decoded extents)
are attempted together: **29 lifted / 47 weak C-body alias obligations /
44 unavailable**. Static-call trampolines belong to SC.

Configured-image full WK run **`p-mc-configured-20261008T233556Z` is active**:
39 matching KOperation descriptors, fresh compiler binaries and a frozen
source snapshot; all **21,292 prepared functions** are being compiled.
Stock admission and closure-complete are pending. This is a separate image
baseline; no admission delta against canonical Linux is claimed.

Last completed canonical WK `191144`: **13,758 compiled / 2,347 own-body
admitted / 2,194 closure-complete of 20,965**. Current file-body replay:
**27/29 compiled, eight named own bodies admitted**, unchanged. All-eBPF
boot/BusyBox remains untested.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Run the existing file and inline MC lifters through WK with matching U L1 BTF/image; freeze compiler sources and isolate P outputs | Pending full stock-KVM batch; all 120 file rows attempted, 29 lifted | Existing local arithmetic/exchange families: 1,024 separate native/eBPF KVM pairs each, zero differences. No instruction rule changes in this run |
| Discard caller-range assumptions and earlier spill trials | **+0** lifted/compiled source bodies; no trial code shipped | Compiler diagnostics only for caller ranges; earlier paired stock loads retain the same eight source admissions |
| Shared YMM byte-shuffle scratch and SHA register-alias coverage (already committed) | **+0** matched source admissions; 27/29 compile, eight admit | One representative family each: **1,024 native/eBPF KVM pairs, zero differences**, canonical stock admission |

Open core bodies require exception/machine-check recovery (nofault copies,
`copy_mc_enhanced_fast_string`), CPU storage identity (`_prb_read_valid`:
`cpu_number`; `native_sched_clock`: `cyc2ns`) or P7/P8 task-stack context
(`__switch_to_asm`). `cpu_number`'s source address is also serialized into
BPF instruction data by `bpf_do_misc_fixups`; a scalar GS read alone does
not close its storage uses. These requirements remain open. SHA-RORX and
BLAKE AVX-512 still exceed the unchanged BPF stack limit.

Evidence: active `results/p-mc-configured-20261008T233556Z/` (compiler/source
snapshots, matching input hashes and compressed per-function outputs);
`results/p-core-gs-20261008.tar.gz` (discarded caller-range trial and CPU
storage uses); `results/p-shuffle-xmm-20261008.tar.gz` (discarded spill trials
and paired stock replay); `results/p-shuffle-final-kvm-20261008.tar.gz` and
`results/p-sha-alias-kvm-20261008.tar.gz` (instruction-family differentials).
Local-operation differentials: `results/p-local-arithmetic-kvm-20261008.tar.gz`,
`results/p-local-exchanges-kvm-20261008.tar.gz`. Canonical IR/BTF/images are
referenced, never copied into outputs.

Rerun the configured baseline: `python3 experiments/p-asm-files/run-configured-image.py
--kernel-build .build/u-endstate-kernel --jobs 8 --load-jobs 3`.
