# BusyBox external-BTF retry on the matching image

The M2 census now retries only functions whose ordinary object first failed
with `unresolved_external_btf`. The generic `--prune-dead-entry` compiler rule
removes unreachable definitions after entry optimization. The selector admits
an alternate only after it passes the stock guest verifier, then assembles
the full set from ordinary and admitted alternate objects. Reachable code is
retained; the rule does not change the verifier or its limits.

| Same 993 traced functions | BPF objects | Stock verifier pass |
| --- | ---: | ---: |
| Ordinary entry-context census | 252 | 89 |
| Selected external-BTF retry | 252 | 94 |
| Change | 0 | +5 |

The ordinary census had 78 external-BTF failures. All 78 retry objects
compiled. Five passed, 70 still failed external BTF, two reached invalid
access failures, and one reached a pointer-type failure. The selected new
admissions are `__ptrace_may_access`, `mlock_future_ok`, `d_instantiate`,
`inode_update_time`, and `__legitimize_mnt`; there were no lost admissions.

Raw ordinary coverage and three completed four-vCPU guest runs:
`results/m2-context-link-20261003/full/`. Raw retry coverage, compiler logs,
and the completed four-vCPU guest run (78 case ends, QEMU exit 0):
`results/m2-btf-retry-20261003/retry/`. Selected coverage and objects:
`results/m2-btf-retry-20261003/merged/`. Both arms use image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`,
Ubuntu clang/LLVM 18.1.3, and Linux 7.1.8. The selected set was assembled
from individually KVM admitted objects; it was not separately reloaded as one
guest batch. These are synthetic checked-entry admissions, not composed
BusyBox execution. Arena compatibility isolates components; it does not
verify them.

`experiments/m2-busybox-set/run-current.sh` now runs this targeted retry and
selection after the ordinary census. Large generated assembly and the retry
guest initramfs were removed after the completed run; the cited raw coverage,
object files, compiler diagnostics, and guest log remain.
