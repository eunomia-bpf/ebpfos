# Native scalar-load projection

| Group / rule | Size | Functions newly admitted | Differential test |
|---|---:|---|---|
| Entry scalar-load projection | 5 interfaces;3 exports /4 callers | WK pending;4 newly compile (0→4),0 losses | One generic family:16,384 KVM pairs;11 host controls |

[Callers](native-projected-loads-20261014-callers.csv),
[exports/refusals](native-projected-loads-20261014-exports.csv),
[controls](native-projected-loads-20261014-controls.csv),
[counts/inputs](native-projected-loads-20261014-summary.csv).
WK200028Z ranks `free_to_partial_list` on245 overlapping BusyBox paths.
All four actual callers now compile: it, `__set_task_blocked`,
`dequeue_signal` and `exit_signals`. Latest completed WK stays93 own bodies/
78 closures of1,012; no admission or replacement-execution gain is claimed.

A separate C entry projects only constant-address integer loads from an
original pointer formal. Its complete use graph must contain no escape,
store, volatile/atomic access or explicit argument contract; all projected
loads precede side effects in the entry block. Other arguments/contracts stay.
An unrestricted projection fails an aliased-store host counterexample
(original return10 versus513); the final rule refuses it. The KVM family
includes4,096 aliased and4,096 disjoint output cases. It tests the generic
transformation, with no native-entry or BPF execution test.

All342 original functions and26,113 allocated machine-section byte payloads
remain unchanged. All5,622 prior complete BTF graphs match. One image registers
5,625 IDs (5,594+1+27+3), all return0. Both four-caller arms use the same image,
frozen140dbc3c1 plus prior split-record/ignored-result rules, selected source
units and audited support; only the three native mappings differ. Guards added
after review leave the accepted export bitcode identical. No verifier, budget,
KOperation or kernel source change; canonical inputs are borrowed.

WK image `.build/p-native-binding-bulk-20261014/scalar-loads/image`,
SHA`4ea1f49743d1fa91ad0416fbde4f357a0a3cb17691cf9fad0efe69ca2d5d062b`;
[compiler definition](native-projected-loads-20261014.def),
[capture definition](native-projected-loads-20261014-capture.def).
V retains caller types;SC retains indirect/code-value closure.
Compressed raw `results/p-native-projected-loads-20261014/` retains commands,
controls, original-body/prototype checks, compiler pairs and KVM output.
Initial nonmatching member attempts remain diagnostic failures, superseded by
the recorded retained-member replay. P keeps two real build roots; queued image
inputs remain available and raw is retained after publication. After push,
338MiB of this step’s intermediates retire; the handoff files and complete
native machine object retain their exact hashes.
