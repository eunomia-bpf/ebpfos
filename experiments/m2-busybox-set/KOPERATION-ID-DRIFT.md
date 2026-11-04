# Cross-image KOperation admission is not semantic compatibility

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The unchanged d93 real-entry object for `flush_tlb_one_user` (ID 2521) was
loaded, without binding or execution, in stock four-vCPU KVM on 5ed and 6566.
5ed rejected `kfunc btf_id 29797 is not registered as a KOperation`.
6566 accepted it: `Func#2 ('flush_tlb_one_user') is safe for any args that
match its prototype`, eight verifier instructions, `LOAD_RESULT 0`.

The actual C/libbpf descriptor inventories show why:

| Image | INVLPG descriptor | compiler_barrier descriptor |
| --- | ---: | ---: |
| Producer d93 | 29797 | 29794 |
| New 6566 | 29800 | 29797 |
| New a306 | 29801 | 29798 |

The object still carries the producer's numeric ID 29797. On 6566 that ID
names a registered **different operation**; raw stock admission therefore
establishes neither the intended INVLPG effect nor semantic compatibility.
No provider was executed in this compatibility load. The observed +1 raw
admission is not a source-typing, compiler or composed-function gain.
hrtimer_active and mnt_get_write_access instead become KOperation-ID rejects.

Q/R/I: compile with the actual executed image's descriptor inventory; retain
source cohort identity separately from runtime BTF/symbols/IDs, as the unified
native-round orchestration already does. These old bytes are not suitable for
composition on 6566. M2 has not rewritten ELF, descriptor operands or kernel
code, added an admission gate, or changed verifier semantics.

Raw evidence: `results/m2-repin-6566-20261005/current/` contains both images'
per-case logs, report/changes.tsv and the full gzip-framed guest console.
Persistent inventories: `/workspaces/canonical/20261005-d93da09c4/koperation-ids.tsv`
and `/workspaces/canonical/20261005-6566d5b6e/koperation-ids.tsv`.

On a306 the old INVLPG ID 29797 instead names cmp_mask. The same object
rejects EINVAL before instruction verification (zero processed instructions);
12 of the 147 controls now admit, versus 13 on 6566. No semantic admission
loss is inferred from this metadata drift. Raw case and unchanged-object
comparison: results/m2-repin-a306-20261005/current/flush_tlb_one_user.log
and current/report/changes.tsv. The actual a306 descriptor table is retained
at /workspaces/canonical/20261005-a306306fe/koperation-ids.tsv.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/m2-repin-6566-20261005/current/`, `results/m2-repin-a306-20261005/current/flush_tlb_one_user.log`, `results/m2-repin-12cafe-20261005/`, [results/m2-repin-260-20261005.tar.gz](../../results/m2-repin-260-20261005.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#koperation-id-drift).
