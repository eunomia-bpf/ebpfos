# Refreshed-guest partial compilation snapshot

Raw: `results/wk-20261011T235356Z/partial-compilation/`. [CSV extract](wk-20261011T235356Z-partial-compilation.csv).

The live full watcher has observed 12,060 original attempts: 10,099 emit and 1,961 refuse. 8,905 of the fixed 20,965 originals were not yet observed in this snapshot. Ten auxiliary attempts all emit; auxiliaries remain outside the original denominator. The compressed rows and actual original-name membership retain the population join. The reader excluded 0 in-flight gzip reads. These are partial compiled-body outcomes, with no new own-body admission, closure-complete result, or projected full count.

`analyze.py.gz` reproduces the counts from the frozen `rows.jsonl.gz`, `original-names.json.gz` and `in-flight-reads.json.gz`; `analysis.log.gz` retains its executed output. Reproduce from the repository root with `gzip -cd results/wk-20261011T235356Z/partial-compilation/analyze.py.gz | python3`. The CSV includes compiler-stage refusals as a partial breakdown; the normalized-cause ranking and blocking-callee table in STATUS remain the last completed full measurements. No whole-image verdict delta is inferred.

The selected guest is U's fixture-free L1 image recorded in the live full identity. Canonical source IR/BTF are unchanged, while guest descriptor BTF changes `f1a04c508003`→`ed0d10932447`. This is an actual compilation input: the type-pass environment reads `EBPFOS_TYPE_BTF`, and existing cache tests require a miss when consumed BTF changes. No cache identity is weakened. Real compiled callee bodies and unchanged verifier configuration/limits remain in use; loads are pending.

The snapshot observer performs zero compiler and KVM calls. Both watchers continue; later completed compilation and named KVM verdicts supersede these partial figures. Canonical IR/BTF/images are read in place, with no copies. Compressed snapshot bytes remain until their analysis and extract are pushed.
