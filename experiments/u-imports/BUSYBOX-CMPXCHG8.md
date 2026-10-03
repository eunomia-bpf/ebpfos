# Per-CPU byte compare-exchange on the matching BusyBox set

The generic U machine pass lowers the exact x86 `cmpxchgb` per-CPU form to
`bpf_this_cpu_ptr` followed by `bpf_ebpfos_effect_atomic_cmpxchg8`. For a
per-CPU pointer loaded from a native object, the stock verifier must establish
the BTF `percpu` pointer type before helper 154 accepts it. The L1 kfunc
performs byte compare-exchange and returns the old byte; the pass reconstructs
the original old-value and success outputs. Kernel commit: `a3b0d77f4`.

The Clang/LLVM 18.1.3 LTO IR and four-vCPU BusyBox trace come from the same
kernel build. Image SHA-256:
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The 993 exact-joined traced functions were compiled in paired full runs using
the same image, IR, form table, entry mode, and pinned non-U passes. Each arm
completed two stock-verifier KVM batches with `F_GUEST_END`, QEMU exit 0, and
the same guest image hash.

| 993 executed functions | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Control | 156 | 58 |
| Byte compare-exchange | 159 | 59 |
| Change | +3 | +1 |

`try_grab_folio` is the new admission. `mod_node_page_state` and
`folio_add_new_anon_rmap` newly compile but reject at synthetic entry-pointer
accesses. For `mod_node_page_state`, the first access is to the per-CPU field
at offset 4160 of a 4096-byte synthetic map value. The verifier resolves the
new kfunc in the object before rejecting that root. Two other roots with the
same byte form still have later compilation stops. These are probe admissions,
not composed BusyBox replacement or execution of the copied function bodies.
Arena compat isolation is not verifier admission.

Raw trace, form inventory, coverage tables, per-function compiler failures,
and guest logs: `results/u-busybox-cmpxchg8-20261003/{trace,control,candidate}/`.
Large image and linked IR are kept outside `results/` under
`/tmp/u-busybox-ipi-20261003/` while needed for reruns.
