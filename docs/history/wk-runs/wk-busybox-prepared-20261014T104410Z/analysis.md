# Prepared BusyBox batch

This partial batch loads 256 already prepared root objects from
`results/wk-busybox-open-scope-20261014T093522Z` using its frozen compiler/loader, matching image,
four guest CPUs, 4,096 MiB and unchanged verifier limits. No source unit is
compiled or changed. The parent remains active and can reuse the exact P9
receipts; no total admission or closure result is claimed. Entries never run.
Raw: `results/wk-busybox-prepared-20261014T104410Z/`. [Key counts](counts.csv). **37/256 selected own bodies admitted**; closure remains unmeasured. Every terminal triplet and named success replays from compressed raw. [Named verdicts](functions.csv), [normalized causes/owners](causes.csv). This selection is prepared-object availability, not a representative sample or full cohort result.

Actual compiler `9f631f46a`, L1 image `2ffcf02c2e54`, BTF `bfa8c9a99cbd`;
four CPUs / 4,096 MiB and unchanged limits. **64 prior receipts reused,
192 new loads in one KVM batch**, no recompilation. All64 preceding selected
names are contained and retain their own-body flags; this expands prepared
availability, not the complete 1,012-root denominator. All **256** parent ELF
and object-specific authority/protocol keys independently match
(`parent-reuse-audit.json.gz`), so the parent can reuse these exact receipts.

The same selected names had 37
own-body admissions in completed scope `065004Z`: **0 gained,
0 lost**. [Named changes](cohort-changes.csv). Compiler/image/BTF
and boundary differ; no isolated rule attribution is available. Missing
admission by owner: {'SC': 29, 'U': 21, 'V': 169}. Outcomes: {'admitted': 37, 'not_checked': 56, 'rejected': 163}; not-checked
bodies are unmeasured. Actual entry/BusyBox execution and complete closure
remain untested. Generated child guest files retire only after this analysis
and every extract are pushed; compressed KVM triplets and receipts remain.

Current diagnostic replay corrects 1 cause rows without changing any of the 256 measured flags or the 37 admissions. The same callback-linkage message in `__hrtimer_setup` is retained with its instruction and V owner; prior extracts/readback remain compressed in `terminal-diagnostics/`. No new compiler or KVM invocation is made.
