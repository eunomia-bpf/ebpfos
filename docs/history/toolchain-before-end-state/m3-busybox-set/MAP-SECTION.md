# Native-import map section repair (2026-10-04)

The indirect-call pass added `i_native_calls` to `llvm.used`. LLVM emitted it
in a second `.maps` ELF section with `SHF_GNU_RETAIN`; libbpf then reported
`ebpfos_component_arena BTF data is corrupted` before verifier admission.
The generated map is already referenced by its lookup call, so the pass now
leaves it out of `llvm.used`. In the candidate object, all three maps share
one `.maps` section and libbpf creates `i_native_calls` successfully.

Paired real four-vCPU KVM runs on matching image SHA-256 `bb026ece43b5`
used the same 16 BusyBox pipe-write slice functions and a frozen diagnostic
snapshot of U's still-uncommitted native-callee closure cut. Both arms emitted
**10/16 BPF objects and admitted 3/16 on the stock verifier (+0/+0)**. Six
functions advanced from `libbpf_open_failed` to verifier inspection:
`ksys_write`, `fdget_pos`, `fdget`, `kill_fasync`, `prep_new_page`, and
`__wake_up_common_lock`. Raw coverage and guest logs:
`results/m3-slice-cut-control-full-20261004/` and
`results/m3-slice-cut-mapfix-full-20261004/`.

The committed-closure baseline remains **4/16 compiled, 3/16 admitted**
(`results/m3-slice-p-gsxadd-20261004/`). The diagnostic cut accounts for
the extra six objects; this map repair accounts only for reaching the stock
verifier. `ksys_write` is rejected because the native `fdget_pos` import
returns a `STRUCT`, unsupported by the verifier. Synthetic-entry admission
and arena isolation do not establish composed execution or verification of
the whole BusyBox path.
