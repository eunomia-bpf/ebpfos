# Loaded-pointer per-CPU reads in the BusyBox set

The generic machine rule now sends `movw`, `movl`, and `movq` per-CPU reads
through the existing current-CPU helper (154) when the base is a pointer
loaded from native state. Byte reads already used this path. Helper 154 and
the stock verifier must prove `MEM_PERCPU`; a scalar cannot be reclassified
as a pointer. The source load and width are preserved, and the native pointer
is not converted to an integer address.

The latest complete same-image S shallow control has **221/993 BPF compiled
and 63/993 stock-verifier admitted** at
`results/s-busybox-pointer-fields-20261003/candidate-shared/coverage.tsv`.
R's prior byte-write rule adds three BPF objects, and its separate typed
entry retry adds three admissions (224/66 union before this rule). The
retained form inventory has 17 preflight-cleared roots with a 64-bit read,
27 with a 32-bit read, and 29 in their union; no 16-bit read. Every one
failed BPF compilation in the S control. None of R's 90 typed-entry retry
units contains these read forms.

All 29 affected source closures were recompiled with the one new rule.
`___task_rq_lock` and `get_fs_type` newly emit BPF; 25 retain another
codegen blocker. `lru_activate` and `lru_add` also emit BPF, as they already
did with R's preceding byte-write rule, so they are not counted twice.
Both newly emitted objects were presented to the loader in a real four-vCPU
KVM guest. Libbpf stopped before the verifier because the native
`__SCT__tp_func_contention_begin` tracepoint trampoline lacks BTF. Thus
this rule changes the matching set by **+2 compiled / +0 admitted**. The
differential union of R's verified changes is **226/993 compiled, 66/993
admitted**. This count combines the complete control with exhaustive
affected-root reruns; it is not a new 993-root guest census.

Raw coverage and guest output: `results/r-percpu-read-20261003/first17/`
and `results/r-percpu-read-20261003/extra12/`. Both guests recorded four
CPUs, `F_GUEST_END`, QEMU exit 0, Linux 7.1.8's stock verifier, and the
matching image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
Clang/LLVM is Ubuntu 18.1.3. The existing image and one linked IR file were
reused; intermediate IR and guest initramfs stayed outside `results/`.
These synthetic-entry probes did not execute compiled BusyBox calls.
