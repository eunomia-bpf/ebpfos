# Private callback helpers

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Inline private callback bodies lacking native prototypes; simplify switches over complete literal source flows | Pending WK; two existing sorting specializations lose their unresolved helper dependency | Twenty-five compiler controls and both suites pass; KVM pending |

Six-body C++ queries read WK `181917` prepared IR and canonical BTF in place.
Twelve helper calls inline. Inlining alone exposes eight indirect calls in
sorting specializations used by `allocate_trace_buffer` and `btf_parse_fields`.
Their selectors come only from literal 0/1/2; removing eight impossible switch
cases leaves direct supplied comparators and no `do_swap` dependency or indirect
calls. Shared successor PHIs are updated. Open sorting inputs remain indirect;
no prototype, pointer permission, source guard or loop bound is invented.

Completed WK `162136` has 2,910 own-body / 2,699 closure-complete, no losses.
`do_swap` blocks 9,146 compiled closures (overlapping priority, not predicted
gain). The frozen CORE list lacks these callers/helpers; APIC/clock still
lead its fields and remain open. [Ranking](PRIORITY.md). No full run, stock
load or native execution was launched. [CSV](private-callback-helpers-20261010.csv).
Raw `results/sc-private-callback-helper-20261010.tar.gz` retains source/tool
snapshots, structured graphs, intermediate checks, failed controls and builds,
the interrupted diagnostic and final suite outputs.
