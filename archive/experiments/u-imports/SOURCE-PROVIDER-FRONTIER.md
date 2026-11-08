# Source-bearing compiled-provider frontier (2026-10-04)

The pinned 1,031-function cut has 891 compiled BPF objects. The latest
matching-image four-vCPU KVM run admitted 224 synthetic entries. The
source-body audit found 117 entries with reachable retained source ranges,
106 map/constant probes, and one object without a syscall entry. The prior
208-admission run had 101 source-bearing entries, the same 106 probe-only
entries, and the same one missing entry. Thus the global-data probe fix
increased source-bearing admissions by 16, not merely map-only probes.

`provider_frontier.py` now requires this audit when selecting compiled
providers. An admitted diagnostic probe cannot stand in for the callee's
source body. It also retains earlier source-bearing targets across retries,
so resolving one denied import does not restore a previously replaced native
call. Of 11 denied-call edges to admitted names, only four point to
source-bearing exports: `can_vma_merge_right`, `vfree`,
`__kmalloc_noprof`, and `get_pid_task`.

The newly exposed `kvfree` root compiled with the admitted `vfree` source
body but the stock verifier next denied `vfree_atomic`. Adding its separately
admitted source body compiled again; the stock verifier then denied `kfree`.
`kfree` has no compiled BPF export in this cohort (`llvm_error`), so the
provider chain stops there. Neither retry was selected. Their compiled
objects each have seven native call sites, versus two in the selected native
cut object; runtime `D_L` was not measured.

| Pinned cut result | Before selector | After selector |
| --- | ---: | ---: |
| Compiled | 891 | 891 |
| Stock-admitted synthetic entries | 224 | 224 |
| Source-bearing admissions | 117 | 117 |
| Denied native kfunc first failures | 165 | 165 |
| Exclusive map / unregistered effect first failures | 0 / 0 | 0 / 0 |

The selected object set and matching image are unchanged, so the table cites
the completed nine-batch KVM cohort in
`results/u-global-data-probe-20261004/full891/`. The two focused provider
retries and their four-vCPU guest failures are in
`results/u-source-provider-20261004/`. The latest separate composed run is
26 functions, 23 exercised; composition was not rerun with these rejected
provider variants. Arena compatibility provides isolation, not verification.
