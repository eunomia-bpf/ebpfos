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
image's own LTO IR. `entry.py` linked nine of those units to real-argument
entries. All nine passed the stock verifier and ran in a real four-vCPU,
3-GiB KVM guest. The workload was the usual BusyBox pipe and file read plus
creation and read of a fresh `/testnull` character-device inode. Native and
substituted output was exactly `EBPFOS\nhello from the initramfs\n`, with
`first_divergence=-1`, zero native fallbacks and zero trace drops/overruns.
Raw: `results/r-canonical-route-20261003/nine-strict/console.log`.

| Provider | Compiled calls |
| --- | ---: |
| `__x64_sys_rseq` | 7 |
| `arch_cpu_idle_exit` | 57 |
| `calc_wheel_index` | 7 |
| `d_op_flags` | 10 |
| `exact_match` | 1 |
| `inode_just_drop` | 11 |
| `rw_verify_area` | 51 |
| `set_normalized_timespec64` | 16 |
| `sigaction_compat_abi` | 16 |

Thus **9/101 canonical verifier admissions took part**, all nine exercised,
with **176 compiled calls** in this command window. The canonical compilation
and standalone verifier metric stays **260/999 and 101/999** (**+0/+0**).
Previously the route had only been measured on an older 1,021-function image;
its 13-provider result is not comparable to this image. The remaining 92
admissions are not claimed as composed. The closure-entry attempt for
`__accumulate_pelt_segments` was rejected due an unresolved constant-table
BPF map; `irq_fpu_usable` and `rcu_is_cpu_rrupt_from_idle` stopped at BPF
codegen on this direct entry path. Their raw diagnostics are under
`results/r-canonical-route-20261003/{one-closure,build-failures}/`.
Arena compat isolation is not verification.
