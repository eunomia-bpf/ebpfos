# BusyBox entry-root retry on the matching image

The committed generic entry-root pass at `3ef31045` was retried on the 69
remaining pointer-type and invalid-access failures. The linked IR, image,
machine table, KOperation IDs, F/P/U passes and ABI pass stayed fixed relative
to the prior full ABI arm; only the entry-root pass advanced from `90eb351a`.
All 69 emitted BPF objects. In a real four-vCPU KVM guest, three previously
rejected functions passed the stock verifier: `place_entity`,
`rcu_segcblist_accelerate`, and `set_tracefs_inode_owner`. Each was previously
classified as `verifier_invalid_access` under the same ABI pass.

| Same 993 BusyBox-executed functions | BPF compiled | Stock verifier pass |
| --- | ---: | ---: |
| Prior selected set | 254 | 94 |
| Selected root retries plus prior set | **254** | **97** |
| Change | **0** | **+3** |

The new selector keeps only retry objects that the guest admitted; all other
rows and objects come from the prior selected set. It checks the same image,
IR, base compiler revision, machine table and KOperation IDs. The root-retry
stage is available through `M2_ROOT_RETRY_REVISION` in `run-current.sh`.
The runner pins unrelated cttz and dynamic-memset retries off for this census.

Raw retry coverage, objects, logs and complete KVM serial output are in
`results/m2-root-layout-20261003/retry/`; selected 993-row coverage and
objects are in `results/m2-root-layout-20261003/merged/`. The guest reached
`F_GUEST_END` and QEMU exited 0. It reported RCU stalls during verbose
verifier output and then completed the batch. The matching Linux 7.1.8 image
SHA-256 is `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`;
Ubuntu clang/LLVM is 18.1.3. The selected set combines individually loaded
objects and was not batch reloaded. These are synthetic-entry admissions, not
composed BusyBox execution. Arena compatibility provides isolation, not
verification.
