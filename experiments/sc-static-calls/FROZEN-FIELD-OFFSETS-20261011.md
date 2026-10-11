# Frozen field offsets

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Follow a frozen finite offset only when LLVM proves its operand defined | 0 claimed; compiler correctness repair, WK pending | Baseline boundary control fails; repaired compiler suites pass; no KVM |
| Retain callback overlays and unproved array indices in core allocator effects | 0; no relaxation applied | Scoped C++ checks of three actual bodies; no execution |

Freezing a possibly poison `select` result can choose any integer, so its
literal arms do not bound the offset. The C++ walk now requires a defined
operand before following a freeze. Freezing the condition first retains the
finite arms. The baseline reproduces the false native field type; corrected
controls retain both safe cases and refuse the unsafe case.

Canonical and WK `145603` prepared `reclaim_list_global` checks retain all
31 store verdicts unchanged, including the earlier recovered store (11
unresolved spans remain). Original instructions remain identical.

A separate scoped diagnostic covers 90 stores in three core allocation
writers: 63 data spans, nine writes confined to `callback_head.func`, and
18 unresolved spans. The latter include unproved array indices and erased
pointer inputs. The saved WK report has 35 global writer rows for these
bodies; its whole-image effects differ from this partial reader. Neither
count is an admission gain. APIC/clock remain open; WK alone measures the
next whole-image barrier and closure delta. No SC-owned loss is reported in
completed WK `115921`.

[Key CSV](frozen-field-offsets-20261011.csv). Raw frozen sources, logs and
scoped queries: `results/sc-native-members-20261011/`, compressed after
publication to `results/sc-native-members-20261011.tar.gz`. LLVM/Clang 18.1.3;
canonical IR/BTF and prepared inputs read in place. No full run or new closure
fixture; native/eBPF differential execution remains pending.
