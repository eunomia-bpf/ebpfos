# Checked NULL failure exits

| Rule / group | Functions | Advanced / admitted / lost | Differential |
|---|---:|---|---|
| Stock exception when native x86 ORC supports it; existing terminal exit otherwise |45 compatibility|0 /0 /0|4,096 native fork-PID matches; NULL→`-EFAULT`; three negative controls refuse|
| Prior native-object argument demand, WK113914→123955 |5|1 /1 /0|Prior4,096 native-call interface matches retained|

WK now admits `__cond_resched_lock`, matching the earlier isolated repair. Its total190→198 contains combined changes; only the matching one-function class gain is reported here. Two rwlocks stop earlier in callers and receive no advancement credit. [WK rows](NULL-EXCEPTION-EXIT-20261015-wk.csv).

The NULL-use pass keeps every static proof and comparison. On an actual x86 ELF with nonempty native ORC tables it imports the exact stock `bpf_throw(u64)` prototype; kernel registration, callback and live-resource checks remain ordinary verifier obligations. Failure throws `-EFAULT`, with a structural BPF exit after the nonlocal call. Optimization-only effects on exceptional callers are invalidated. Unsupported images and address-taken callback closures retain the existing UD2 encoding and Linux exception dependencies. Direct and transitive callback controls refuse a stock-exception-only image. No kernel, per-CPU, KOperation or pointer-contract change.

All45 current-image objects equal both arms and prior KVM bytes:4 admissions retained,0 extra checks/slots. These are reused exact receipts, not90 fresh loads. The separate borrowed ORC image executes the generated typed-container interface on actual task objects;4,096 reads match native fork PIDs and NULL aborts before later writes. The old container rule and private-map input refuse; an acquired task reference refuses with `bpf_throw would lead to reference leak`. This completes representative differential evidence for the prior container-read rule; no original scheduler execution or new WK acceptance is claimed.

[Per-function checks/costs](NULL-EXCEPTION-EXIT-20261015-costs.csv): the ORC interface has3 existing checks (2 comparisons,1 constant failure), costing11 slots versus host-only unchecked code. Runtime cycles unmeasured.16 source controls pass each mode. Initial ungated JIT, final-call, transport and incomplete native-prototype failures are retained without positive credit. [Original compatibility](NULL-EXCEPTION-EXIT-20261015.csv), [counts](NULL-EXCEPTION-EXIT-20261015-counts.csv).

Raw `results/v-null-exception-exit-20261015/` retains compressed logs, selected IR, frozen tools and failed/final controls. Images5b663475275d (compatibility) and af0d0727a7a3 (ORC) are borrowed in place. WK full-run acceptance and common in-place execution remain separate.
