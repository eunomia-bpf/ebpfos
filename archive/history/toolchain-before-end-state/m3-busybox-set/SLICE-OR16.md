# Pipe-write slice 16-bit per-CPU OR, 2026-10-03

`ksys_write`'s next preflight stop was the `orw` update of a typed 16-bit
per-CPU global in `raise_softirq`. LLVM 18 does not emit 16-bit BPF atomic
operations. The generic machine importer now lowers this instruction form to
the L1 `atomic_or16` effect after obtaining the native per-CPU pointer via
helper 154. The effect uses one sequentially consistent 16-bit atomic update
and checks that the verifier supplied a two-byte region. It does not split
the source's single update into separate loads and stores.

The matching-image table recognized one additional form. LLVM `opt` verified
the lowered `raise_softirq` IR, and the kernel's Clang/LTO object contains the
16-bit atomic OR. Preflight advanced `ksys_write` from `raise_softirq` to
`__queue_work`. The complete 16-function slice rerun on the pinned image
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`
still produced **4/16 BPF objects and 3/16 stock-verifier admissions** in a
four-vCPU KVM loader batch. Thus this step added **0 compiled and 0 admitted
slice functions**. Raw output: `results/m3-slice-or16-20261003/slice/`.

The new effect was not exercised by that guest: `ksys_write` still stops in
preflight, so no new slice object calls it. A full link of the kernel image
with the effect was attempted, but another workstream's uncommitted function-route
header and generated stub disagree on the result pointer type. The kernel
service object itself compiled successfully. No composed BusyBox execution
claim follows from this synthetic-entry loader run.
