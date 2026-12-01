# Atomic effects for component tracing entries

The typed-export cohort uses non-sleepable TRACING/FENTRY programs. Its
stock-load table records `bpf_ebpfos_effect_atomic_and8` as one of two
native-kfunc permission failures. Kernel `9eb477b43` registers the existing
atomic and byte-compare-exchange kfunc sets for this component program type.
The same component filter and standard typed, sized-pointer checks still
apply; no verifier rule or budget changed. The broader non-sleeping effect
set was not extended to FENTRY, which can run in contexts where those
effects have not been shown safe.

A four-vCPU KVM guest loaded `tracing_atomic_probe.bpf.c`, a FENTRY program
that calls the sized `atomic_and8` service on its own stack byte. On the new
image, the ordinary program was denied with `calling kernel function ... is
not allowed` (`-EACCES`), while the component program passed the stock
verifier (`fd` load result 0). Neither program was attached or executed. The
prior image denied the component's call; that initial probe returned a
nonzero FENTRY value, so the final zero-return probe is the admission check.

Raw output: `results/u-tracing-atomic-20261005/guest/{baseline,after-final}.log`,
`kernel-build.log`, image hashes, and the compiled BPF object. The full image
build initially stopped on another workstream's uncommitted `typed_entry.c`; after
that file was corrected, the same U kernel build linked and booted. The
image includes concurrent shared-checkout work, while the atomic registration
itself is committed separately in the kernel branch.

The latest matching-image typed-export set remains **784/1,031 compiled, 6
stock admitted, composed execution unmeasured**. Its two native-permission
first failures have not been rerun on a matching image with this kernel
change, so no cohort admission delta is claimed. This focused test proves
permission and verifier behavior for the generic atomic set only.
