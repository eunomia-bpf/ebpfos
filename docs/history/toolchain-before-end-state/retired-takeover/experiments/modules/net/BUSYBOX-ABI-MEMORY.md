# BusyBox memory-intrinsic compiler retry

The generic arena ABI pass at `d6a4982e` lowers dynamic `llvm.memset` and
`llvm.memcpy` to byte loops before BPF codegen. The M2 runner can pin that ABI
pass separately with `M2_ABI_REVISION`, and can retry only existing
`builtin_memcpy` failures with `M2_ABI_RETRY_REVISION`. The selector keeps an
alternate object only when it compiles; every emitted object still goes
through the stock verifier in the matching guest.

| Same 993 BusyBox-executed functions | BPF compiled | Stock verifier pass |
| --- | ---: | ---: |
| Prior selected set | 252 | 94 |
| New ABI pass applied to the full set, unselected | 252 | 89 |
| Selected memory retries plus prior set | **254** | **94** |
| Change from prior selected set | **+2** | **0** |

The full paired compiler run holds the IR, image, F/P/U passes, root pass,
machine table and KOperation IDs fixed at the preceding census revisions;
only the arena ABI pass advances from `90eb351a` to `d6a4982e`.
`prepend_name` and `prepend_path` now emit BPF. The unselected full arm also
loses two BPF objects (`___task_rq_lock`, `uprobe_munmap`) that previously
stopped at external BTF. The selector retains those older objects. The new
`prepend_name` object fails verifier memory access checking; `prepend_path`
stops at unresolved external BTF. There are no new verifier admissions.

Raw paired coverage, compiler logs, emitted objects, and three completed
four-vCPU KVM guest logs (100, 100, 52 cases; QEMU exit 0 each):
`results/m2-context-link-20261003/full/` and
`results/m2-memory-20261003/full/`. The selected coverage and objects are in
`results/m2-memory-20261003/merged/`; the preceding BTF-selected set is in
`results/m2-btf-retry-20261003/merged/`. Both arms use Ubuntu clang/LLVM
18.1.3 and Linux 7.1.8 from image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The selected set combines individually KVM-checked objects; it was not
reloaded as a single batch. These are synthetic-entry admission results,
not composed BusyBox execution. Arena compatibility provides isolation, not
verification.

The full candidate was run with `--abi-revision d6a4982e --no-lower-cttz` and
the same flags as the prior census. The latter flag disables an unrelated
compiler retry. Generated assembly and guest initramfs files were removed
after the completed run to conserve shared disk.
