# Matching-image BusyBox multiple-root round

The same **1,021** executed BusyBox functions were compiled from the same
linked IR, KOperation table and pinned F/P/U/arena passes, and loaded on the
same kernel image. The generic opt-in `all-bounded` rule assigns each eligible
null entry argument a separate checked 4-KiB map value. Eligibility requires
only fixed-offset scalar loads or bounded stores, with no pointer loads,
calls, dynamic offsets or escapes. The source function bodies and stock
verifier are unchanged.

| Full matching-image set | One bounded root | All bounded roots | Change |
| --- | ---: | ---: | ---: |
| BPF compiled | 101 | 101 | 0 |
| Stock-verifier admitted | 20 | 21 | +1 |
| Invalid-access first failures | 43 | 42 | -1 |
| Unmapped x86 first failures | 897 | 897 | 0 |

Only `shmem_file_open` changed, from scalar invalid-access rejection to
admission. All 1,021 per-function rows were compared; no compilation or
verifier admission regressed. The paired 16-entry map rounds differ only in
`checked_root_mode`. Each completed two real four-vCPU KVM batches with
`F_GUEST_END`. Image SHA-256:
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`;
Ubuntu Clang/LLVM 18.1.3; baseline pass revision `8245772a`; kernel source
gitlink `860ca4a0`.

Raw coverage, compiler and verifier logs:
`results/r-busybox-all-root-fixed-20261002/current/`; paired one-root control:
`results/r-busybox-one-of16-control-20261002/current/`. This is
synthetic-entry load admission, not live component execution or native Linux
pointer identity. Arena compat state provides isolation, not verification.
