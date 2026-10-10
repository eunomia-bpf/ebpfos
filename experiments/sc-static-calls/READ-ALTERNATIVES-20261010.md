# SC: callback reads through pointer merges

| Rule | Functions newly admitted | Differential test |
| --- | ---: | --- |
| Retain every actual BTF field on a pointer merge; union its producers and require compatible callable contracts | Pending WK; three firmware call sites recover two fields each | Two existing C++ compiler controls pass; KVM not run |
| Keep unknown inputs, incompatible prototypes and unsupported dispatch representations unresolved | 0 claimed | Refusal controls and LLVM verification pass |

`fwnode_full_name_string` blocks **1,180 core / 13,680 image roots** in
[the completed ranking](priority-110731.csv). Its three calls now retain
both actual `fwnode_operations` records, rather than losing their fields.
The rule changes read dependencies; it grants no new nominal pointer identity
or write authority. The scoped `ktime_get_with_offset` query is unchanged.
Unknown writers keep these calls open. BPF program callbacks, APIC read and
clock read remain the leading unresolved sets; this is not their acceptance.

LLVM 18.1.3 product plugin built and verified. Existing controls retain every
producer, reject a mismatched source prototype, NULL/unknown merge input and
out-of-record address, and retain unresolved-call metadata when dispatch
representation is unavailable. Discovery preserves the existing controls' IR.
Only four canonical call sites in two functions were queried; no image batch
or KVM run. Latest completed WK remains **2,866 admitted / 2,659 complete**;
`132432` admission/closure is pending; this rule awaits a subsequent WK snapshot.

[Key data](read-alternatives-20261010.csv).
Raw: `results/sc-read-alternatives-20261010.tar.gz` (canonical query,
existing-control reports, C++ query source, commands, build/check logs).
Canonical IR/BTF were read from `/workspaces/canonical/20261006-2d3e88d9f/`.
