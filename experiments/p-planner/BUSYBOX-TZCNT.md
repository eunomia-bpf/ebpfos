# BusyBox TZCNT KOperation (2026-10-03)

The exact x86 `tzcnt $1,$0` form already had a descriptor-backed `kop_tzcnt64`,
but the table generator preserved its older `count_trailing_zeros` IR rule.
That rule produces LLVM's `CTTZ_ZERO_UNDEF` selection, which the BPF backend in
LLVM 18.1.3 rejects. The generator now selects `kop_tzcnt64` for this exact
form. The generated table differs in one of 958 rows (form 298); no kernel or
verifier code changed. The KOperation returns 64 for zero and the trailing-zero
count otherwise, matching x86 TZCNT.

The full 999-function set comes from a real four-vCPU KVM BusyBox trace on the
matching Clang/LLVM 18.1.3 Linux 7.1.8 image, SHA-256
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`.
The image, linked IR, BTF IDs, trace, source units, and compiler plugins are
the same as `BUSYBOX-BYTE-ATOMICS.md`; only the generated P table row differs.
All three candidate guest batches ended with `F_GUEST_END` and QEMU exit 0.
Raw coverage, compiler logs, guest logs, and both tables are in
`results/p-tzcnt-20261003/full/`; the matching trace is in
`results/p-atomicxor8-20261003/trace/`.

| Matching-image full set | BPF compiled | Stock verifier admitted |
| --- | ---: | ---: |
| Prior byte-atomic candidate | 237/999 | 78/999 |
| TZCNT candidate | 248/999 | 80/999 |
| Net change | +11 | +2 |

The two new admissions are `sched_use_asym_prio` and `pcpu_block_update`.
Eleven former LLVM-error rows compiled; other full-run row movement includes
one gained and one lost BPF object unrelated to TZCNT. To isolate that
variation, the 13 changed rows were replayed in paired arms with identical
extracted units and the same P plugin: the old table compiled 1/13 and
admitted 0/13; the new table compiled 12/13 and admitted 2/13. The one
formerly compiled row, `___task_rq_lock`, compiled in both paired arms and
was denied by unresolved external BTF in both. The extra `_raw_read_lock`
object in the full candidate failed in both paired arms. Raw paired evidence:
`results/p-tzcnt-20261003/paired-changed/`.

The pipe-write slice stays at 4/16 compiled and 3/16 admitted. These are
standalone synthetic-entry load probes; neither the native BusyBox call path
nor a composed replacement was executed in BPF. Arena compat isolation is
not verification.
