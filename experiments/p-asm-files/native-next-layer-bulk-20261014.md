# Deeper BusyBox native boundary in bulk

| Group | Size | Newly registered | Newly admitted | Check |
|---|---:|---:|---|---|
| WK uncompiled dependencies | 4,142 | 3,746 | WK pending | KVM5,526 IDs, registration0; all5,526 prototype graphs unchanged |
| Unavailable entries | 396 | 0 | 0 measured | 206 missing BTF FUNC;164 non-live code;26 need aliases |

[Every entry/refusal](native-next-layer-bulk-20261014.csv),
[counts/identities](native-next-layer-bulk-20261014-summary.csv).
The leading entries block159 overlapping WK144219Z paths. Selection uses WK's
complete uncompiled-callee table, excluding executed roots, admitted support
and existing mappings. This is the open boundary's next layer; SC retains
indirect targets/stored values, V retains caller ABI/type/extent checks.

One image uses unchanged original Linux bodies and matching BTF prototypes;
no entry tests, KOperations, verifier changes or raised limits. All1,780 previous
and3,746 newly registered prototype graphs match the previous image. The scoped
metadata query finds no direct executed-root caller of the new entries; it
predicts no root compilation gain. WK measures closure effects in its next
serialized1,012-root check; no separate eBPF batch or caller execution was run.

WK image `.build/p-native-next-layer-bulk-20261014/image`, SHA51a53f1c3344;
[compiler definition](native-next-layer-bulk-20261014.def), separate
[capture definition](native-next-layer-bulk-20261014-capture.def).

Raw `results/p-native-next-layer-bulk-20261014/`: compressed selector/input,
image commands/logs, BTF comparisons and owned four-CPU/1-GiB KVM registry boot.
The guest completed and reported registration0; its extra script check for an
unenabled initcall-debug line returned1, retained without crediting that check.
The144219Z prepared IR was retired; the read-only caller query uses frozen
583f59017's163005Z IR. Canonical assets are borrowed. Raw stays until this
analysis and both CSVs are pushed. Registry availability supplies no predicted
caller admissions or replacement-execution claim.
