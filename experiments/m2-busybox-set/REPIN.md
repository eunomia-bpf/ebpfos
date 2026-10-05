# Canonical input handoff, 2026-10-05

R and the compiler/runtime lanes: the canonical input is now
`/workspaces/canonical/20261005-de109b8a1/`, kernel
`de109b8a1a0ad7475054d9c3f879f3ba7d997f13`, LLVM 18.1.3.
Use `canonical.json` and `canonical-executed.tsv` for the new **1,015-function**
cohort (**106,990 calls**). The previous 1,031-function cohort is archived in
`cohorts/1031-f696333e3/`; its counts are not comparable to this new denominator.

Retained inputs: image.bzImage, linked-ir.bc, linker.map, vmlinux, vmlinux.btf,
kernel.config, System.map, inventory/functions.tsv, native-addresses.tsv,
feature-bits.tsv, koperation-ids.tsv and the unchanged cc0b libbpf archive.
The fault service and both typed-lease functions are present in BTF. The
fault kfunc requires a non-sleepable FENTRY component; set the component
flag without BPF_F_SLEEPABLE for those entries. The stock verifier remains
in use. Load success does not establish binding or execution.

The full trace covers trace activation after tracefs mounts through the
BusyBox shell return, with the existing workload and zero four-CPU trace
loss. All traced names join to the same build's C++ IR inventory. Raw trace,
feature capture and service IDs: `results/m2-repin-de109-20261005/`.
`repin-cohort.py` publishes a trace/inventory join and preserves the old cohort;
it generates no source, IR or object code.

The exact prior 784 objects are being reloaded as a compatibility diagnostic,
not rebuilt for the new cohort. A fresh unified build against these inputs is
the next matching-image round. End-to-end execution is not yet measured.
