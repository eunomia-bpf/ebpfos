# PoC8: plain original, routed original and native-label controls

Four real KVM boots compare ordinary `mprotect` RW calls through the same no-hook memory predicate with unchanged policy. Plain compiled code is the real original C body; routed original includes the current-task helper,typed TGID load and branch but selects the same real original body. Both active boots load three copies of each form before measurement and retain all six until final restoration. Both sham boots load the same six bodies and cold-open the same journals but leave the actual entry native for every label. No observer is attached. Order is sham-forward,active-reverse,sham-reverse,active-forward;the two form orders also alternate by resident copy.

Each form window is bracketed by native-before and native-after windows. Every window contains63 fresh three-page mappings,prefaulted with17/29/43 and made read-only in the middle outside timing. One `clock_gettime(CLOCK_MONOTONIC)` helper brackets exactly one ordinary RW syscall;the whole native caller,kernel work and timer cost remain inside. Empty clock brackets are recorded separately and never subtracted. Mapping enumeration before timing warms metadata;fresh allocation does not mean cold caches. All data regions merge to one VMA and release fully.

The recorded match key is page size,data virtual address,guest map limit,total process maps,and three data-region VMAs. It must occur in all18 windows of a boot before entering that boot's comparisons. 4536 calls match and0 remain explicitly unmatched. This is recorded logical-state matching,not identity of every kernel object or comparison of virtual addresses across independent boots. [Every input key](matched-inputs.csv),[all samples](samples.csv),[individual windows](windows.csv).

| Boot | Label | Matched calls | Median ns | p95 ns | Maximum ns |
|---|---|---:|---:|---:|---:|
| sham-forward | native-brackets | 756 | 1570.0 | 1920 | 2700 |
| sham-forward | plain-original | 189 | 1560 | 1830 | 2160 |
| sham-forward | routed-original | 189 | 1570 | 1900 | 2200 |
| active-reverse | native-brackets | 756 | 1610.0 | 1980 | 10340 |
| active-reverse | plain-original | 189 | 1710 | 2110 | 5220 |
| active-reverse | routed-original | 189 | 1700 | 2100 | 10220 |
| sham-reverse | native-brackets | 756 | 1600.0 | 2120 | 30851 |
| sham-reverse | plain-original | 189 | 1610 | 2250 | 10201 |
| sham-reverse | routed-original | 189 | 1610 | 1960 | 27980 |
| active-forward | native-brackets | 756 | 1600.0 | 2040 | 34791 |
| active-forward | plain-original | 189 | 1690 | 2340 | 40990 |
| active-forward | routed-original | 189 | 1670 | 2070 | 2470 |

Native-bracket references average the adjacent native window medians. Per-copy routed-minus-plain differences and differences between those bracketed deltas remain descriptive:

| Boot | Copy | Routed minus plain median ns | Difference of bracketed deltas ns |
|---|---:|---:|---:|
| sham-forward | 0 | 30 | 20.0 |
| sham-forward | 1 | 0 | -20.0 |
| sham-forward | 2 | 0 | -5.0 |
| active-reverse | 0 | 10 | 69.5 |
| active-reverse | 1 | -60 | -55.0 |
| active-reverse | 2 | -20 | 25.0 |
| sham-reverse | 0 | 0 | -20.0 |
| sham-reverse | 1 | -20 | -5.5 |
| sham-reverse | 2 | -1 | -1.5 |
| active-forward | 0 | 0 | 45.0 |
| active-forward | 1 | -150 | -145.0 |
| active-forward | 2 | 130 | 160.0 |

Active per-copy routed-minus-plain medians range from-150 to+130ns;native-only sham labels range from-20 to+30ns. Both signs occur in the active copies. The plain-original fresh-call maximum40.990µs and native-bracket maximum34.791µs remain visible without assigning either tail to a cause. Empty clock brackets have30/30/30/30ns medians in boot order;their larger observations remain visible without a causal attribution or a correction subtracted from call observations. [Signed ranges](contrast-ranges.csv).

In sham boots both labels execute native code. Their differences expose chronology and measurement variation without any selector or compiled body on the path. Do not subtract the sham guest from an active guest as a stationary noise model. Active differences also include independent JIT placement and code shape;they are not an isolated price for the helper/selector. No best copy is selected,no confidence interval or universal near-native claim is made,and rounded equal medians do not establish zero cost. [All signed bracket contrasts](native-brackets.csv),[clock floor controls](clock-controls.csv),[actual JIT copies](exports.csv).

Publication is measured separately,with no request inside an ordinary-call bracket:

| Operation | Requests | Median ns | Maximum ns |
|---|---:|---:|---:|
| link | 12 | 1322158.5 | 1471150 |
| restore-native | 12 | 106440074.5 | 110917701 |

These synchronous intervals include request transport,journal work,kernel patch/drain and scheduling;they are not machine-wide pauses. [Every request](requests.csv). [Separate setup/teardown phases](lifecycle-phases.csv) exclude input-reading/check/report time and do not supply a complete application lifecycle. This is an unchanged-policy overhead control:the earlier [matched proposed-policy workload](../../../../../experiments/eval/agent-evolution/matched/workload-costs.csv) and [pressure-triggered keep/rollback](../../../../../experiments/eval/agent-evolution/pressure/decisions.csv) remain the separate usefulness evidence. No new application benefit or agent decision follows from this control.

All45536 checks,48 entry-byte observations,24 real body loads and13608 sentinel comparisons pass. Both compiled forms are normally verified before linking. Sham actual_version stays0;only the form windows in active boots use1. CPU affinity and both observed endpoints are guest CPU0;host placement/frequency and scheduling remain uncontrolled. [Checks](check-parts.csv),[loads](loads.csv),[entry bytes](entries.csv). No full-C rebuild,current-compiler gain,placeholder,verifier/JIT/kernel change,KOperation or budget change is introduced. Zero new whole-image names;the current census continues independently on its twelve-hour schedule.

Raw:`results/wk-call-cost-control-20261017T091006Z/`;plan,frozen source/prepared tools/objects,build receipt,actual QEMU commands,serial,exports,verifier/JIT,journal and full input/timing records. Borrowed9fee8d4a292c image,Linux7.1.8#6,four CPUs/2GiB,actual TSC before/after;unchanged million-instruction budget,inherited2048 versus upstream256 subprogram cap. No canonical IR/BTF/image copy. Reproduce extracts with`report.py --raw results/wk-call-cost-control-20261017T091006Z --out OUT`;`run.py --prepare` restores the three retained frozen foundation inputs and builds this controller. Replay the four labels with matching`--sham`/`--reverse` flags as recorded above.

[Five research questions](research-questions.csv) separates the cost control from the existing policy/agent evidence.

After result/CSV push,64 archived members were byte-compared before retiring`.build/wk-whole-kernel/wk-call-cost-control-20261017T091006Z`:84 files/72687616 allocated bytes (not exclusive reclamation). These extracts reproduce after build deletion. [Retirement](retirement.csv).

[Older raw retirement](raw-retirement.csv) records removal only after corresponding analyses and CSVs matched origin/main. The newest dense/call-cost raw runs and three frozen foundation inputs remain;older extracts stay committed.
