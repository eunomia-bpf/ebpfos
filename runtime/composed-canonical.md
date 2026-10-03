# Canonical-set function routing, 2026-10-03

The canonical BusyBox set contains 999 functions, with 260 BPF objects and
101 stock-verifier admissions in the latest matching-image census. This route
trial starts from its kernel revision `515e6c58c` and adds the L1 function
route implementation at kernel commit `058d3fb9f`; the source function bodies
are unchanged. Its own linked LTO IR and BTF were saved with the route image
under `/tmp/r-canonical-route-20261003/`. The image SHA-256 is
`33e1beddc37949ce4b92333953e6c33fec992fe38b9ac9b67e4df8b3c5d12542`.

`runtime/select_verified_routes.py` joined the 101 admitted names to the
route image's BTF. It selected **93** scalar/pointer ABIs for generated
stubs. Five by-value struct ABIs and three missing BTF functions remain
unsupported (`results/r-canonical-route-20261003/selection-image/`). The
generated C compiled, and all 93 saved signatures matched the final image's
BTF. This is ABI eligibility, not provider admission or live execution.

The closure splitter extracted source and referenced globals from the route
image's own LTO IR. `entry.py` linked ten of those units to real-argument
entries. All ten passed the stock verifier and ran in a real four-vCPU,
3-GiB KVM guest. The workload was the usual BusyBox pipe and file read plus
creation and read of a fresh `/testnull` character-device inode. Native and
substituted output was exactly `EBPFOS\nhello from the initramfs\n`, with
`first_divergence=-1`, zero native fallbacks and zero trace drops/overruns.
Raw: `results/r-canonical-route-20261003/ten-const/console.log`.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 24 |
| `__x64_sys_rseq` | 7 |
| `arch_cpu_idle_exit` | 57 |
| `calc_wheel_index` | 5 |
| `d_op_flags` | 10 |
| `exact_match` | 1 |
| `inode_just_drop` | 11 |
| `rw_verify_area` | 52 |
| `set_normalized_timespec64` | 16 |
| `sigaction_compat_abi` | 16 |

Thus **10/101 canonical verifier admissions took part**, all ten exercised,
with **199 compiled calls** in this command window. The canonical compilation
and standalone verifier metric stays **260/999 and 101/999** (**+0/+0**).
Previously the route had only been measured on an older 1,021-function image;
its 13-provider result is not comparable to this image. The remaining 91
admissions are not claimed as composed. `irq_fpu_usable` and
`rcu_is_cpu_rrupt_from_idle` stopped at BPF
codegen on this direct entry path. Their raw diagnostics are under
`results/r-canonical-route-20261003/build-failures/`.
Arena compat isolation is not verification.

The first real-argument `__accumulate_pelt_segments` entry retained a
constant table as a BPF map relocation and failed stock admission. `entry.py`
now optionally runs the existing generic `ebpfos-lower-const-tables` compiler
pass before BPF codegen. It compiles the unchanged source lookup into a
bounded selection over the same table values. The one-provider KVM trial then
admitted and executed 22 calls; in the ten-provider window it executed 24.
This moves canonical-set composed participation from **9 to 10**, adding one
exercised function. The earlier nine-provider window had 176 calls and is
not directly comparable to the new 199-call window. Raw:
`results/r-canonical-route-20261003/{one-closure,const-table-one,nine-strict,ten-const}/`.
