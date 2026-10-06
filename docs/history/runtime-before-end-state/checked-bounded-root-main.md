# Matching-image BusyBox bounded-root round

The full saved BusyBox set joins **1,021** executed functions to the same
linked IR and kernel image as the preceding round. The new opt-in
`--checked-root-bytes 4096 --checked-root-mode first-bounded` rule first tries
the existing fixed-offset output binding, then a direct scalar-read input
binding. It refuses pointer loads, calls, escapes and dynamic offsets. The
source function bodies, F/P/U/arena passes, KOperation table and stock verifier
are unchanged.

| Same-image full set | No root | 4-KiB output-only root | 4-KiB bounded root |
| --- | ---: | ---: | ---: |
| BPF compiled | 101 | 101 | 101 |
| Stock-verifier admitted | 12 | 14 | 20 |
| Invalid-access first failures | 51 | 49 | 43 |
| Unmapped x86 first failures | 897 | 897 | 897 |

The six additional admissions are `bprm_stack_limits`, `entity_lag`,
`fast_mix`, `is_valid_gup_args`, `pcpu_block_update`, and `vm_stat_account`.
The two 4-KiB rounds differ only in `checked_root_mode`; all 1,021 rows were
compared. No BPF compilation or verifier admission regressed. Both guest
batches in each round brought up four CPUs and reached `F_GUEST_END`. Image SHA-256:
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`;
Clang/LLVM 18.1.3; baseline pass revision `8245772a`; kernel source gitlink
`860ca4a0`.

Raw coverage, compiler and verifier logs:
`results/r-busybox-bounded-root-20261002/current/`. The paired 4-KiB
output-only control is `results/r-busybox-output4k-control-20261002/current/`.
The earlier 16-byte output-only round is
`results/r-busybox-root-main-20261002/current/`. This measures
synthetic-entry load admission, not live component execution or Linux object
ownership. Arena compat state provides isolation, not verification.
