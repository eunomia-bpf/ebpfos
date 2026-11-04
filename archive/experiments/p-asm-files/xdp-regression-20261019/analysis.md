| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Apply landed scalar-alias rule b927f8734 to the new WK regression | Restored1; control lost0; new links0 | Exact saved2 inputs, only arg-packets.so changes, same KVM image; existing six4096-pair family windows reused |

Raw: `results/p-xdp-regression-20261019/`. [Paired outcomes](outcomes.csv): __bpf_trace_xdp_devmap_xmit rejects R2-is-not-scalar before and passes complete-load verification after; sched_process_fork remains admitted. [Counts](counts.csv), [tool/image identities](identities.csv). [Current regression coverage](current-regressions.csv) checks all9 current P/V names: eight retain the exact input hashes of the earlier pushed recovery, one is newly replayed here. No other class or whole-image batch was run. No new live link, trace-callback execution or individual-function equivalence is claimed. The [reused family differential](family-kvm.csv) is native-backend userspace ABI/state comparison in KVM, not execution of this BPF callback.

After c9236b736 pushed, [archive verification](retained-archive.csv) checked every raw/build member before [retirement](retirement.csv); no canonical inputs were copied. The compressed replay archive retains both real KVM arms.
