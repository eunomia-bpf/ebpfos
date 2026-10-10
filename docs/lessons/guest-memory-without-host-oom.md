# A guest memory panic did not increment the host OOM counter

A healthy host counter cannot establish that every stock-verifier guest has enough memory. Incomplete guest output remains a missing measurement even when QEMU exits successfully.

## What happened

On 2026-10-10, WK completed all 21,322 preparations for `wk-20261010T001808Z`: 14,077 original/auxiliary bodies compiled and 14,004 load candidates. Exact-object lookup reused 10,208 raw verdicts; 3,796 loads needed KVM. Guest 15 used four vCPUs, 4 GiB RAM and four concurrent loaders. Its serial recorded `xargs: '/one' terminated by signal 9`, followed by `Kernel panic - not syncing: System is deadlocked on memory`. QEMU returned 0, but the stream lacked both the result end marker and completion marker.

The host cgroup's `oom_kill` counter remained 11 before and after this failure. [Original compressed serial](../../results/wk-20261010T001808Z/kvm/15.serial.gz) and [observed guest/host facts](../../results/wk-20261010T001808Z/guest-memory-observation.json.gz) retain the evidence. This was a stock admission batch; source entries were never executed. The complete full-run admission delta and single-pass timing were still pending when this observation was recorded.

## Cause and limits

The guest explicitly reported a memory deadlock; that failure belongs to the guest's memory domain, while the inspected counter belongs to the host. The incomplete stream does not establish which allocation or individual source function caused it. QEMU's zero return code also does not establish completed measurement.

## Decision and trade-offs

The existing batch collector retains incomplete serials and retries only loads lacking complete raw records, using individual-load guests on its second attempt. Completed groups remain reusable. Individual retries reduce loader overlap but cost more guest boots; their outcome still needs measurement. Increasing every guest's RAM would consume more shared host memory without identifying this failure's allocation. Stock verifier semantics and proof budgets remain unchanged.

[Design Measurement](../design.md) and [AGENTS.md](../../AGENTS.md) own honest admission evidence. Inspect guest serial and completion independently of host counters; keep interrupted loads unmeasured until complete records exist.

## Related lessons

[Host group OOM](workspace-group-oom.md), [guest output attribution](guest-output-attribution.md), [deferred BPF destruction](deferred-bpf-object-destruction.md), [offline cache validity](offline-cache-validity.md).
