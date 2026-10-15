# Checked-call metadata index — 2026-10-15

| Rule / group | Functions newly admitted | Differential test |
|---|---:|---|
| Resolve exact starts/prototypes once; retain callable-ABI membership, full per-call types and live init-text checks | **0 source bodies**; WK pending | Existing ramfs class driver: **192 native/BPF matches**, **576 target refusals**, zero errors; 392 actual old/new C-guard host comparisons agree |

[Kernel5b36c7cb7](https://github.com/eunomia-bpf/ebpfos-linux/commit/5b36c7cb799a421fd7c2fac6aa1bea7b86aa16d6)
applies to every typed dispatcher. It indexes **45,724 starts**, marks three
fixture targets callable, and allocates **782,816 bytes**. Setup: **381–417 ms**;
callback medians: indexed **920–1,280 ns**, linear **4.565–4.607 ms**, native
**50–80 ns**. These are 32 regions per callback, including the native body,
not scheduler/boundary-only costs. Both compiled forms admit at **86 instructions**,
unchanged **1,000,000** limit. Allocation failure refuses; no code/verifier-result cache.

Three separate four-vCPU/1-GiB KVM boots reuse one module/caller/controller:
Linux **7.1.8-00269-gb809cfaaf37b-dirty #63**, GCC 13.3.0/binutils 2.42;
BPF LLVM 18.1.3/v3. This historical image differs from WK's. The test module
models an empty declared-native effects set for three ordinary callbacks;
stronger-effect refusal is tested in the host comparison. Only returns,
position and cursor are compared; read uses NULL/count zero. P registration,
safe component abort, published eBPF entry lifetimes and scheduler admission
remain pending. No full-image/module compilation batch or new KOperation ran.

[Counts](CHECKED-INDEX-20261015-counts.csv), [every case](CHECKED-INDEX-20261015-cases.csv),
[timings](CHECKED-INDEX-20261015-timings.csv), [setup](CHECKED-INDEX-20261015-setup.csv).
Raw: `results/sc-checked-index-20261015/` (compressed KVM outputs/module and
`evidence.tar.gz`: exact source, host controls, failed include build, commands,
report). Canonical IR/BTF/images were not copied. P must carry
`checked_dispatch.c`, `checked_dispatch_types.h` and `checked_dispatch_index.h` together.
