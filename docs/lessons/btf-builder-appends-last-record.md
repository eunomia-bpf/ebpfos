# BTF fields append to the last record

SC's [selected-container analysis/CSV](../../experiments/sc-static-calls/SELECTED-CONTAINERS-20261011.md)
first created two structs and then added their fields in a loop. The positive
compiler control failed: the first struct had no members. `btf__add_field`
takes no destination ID; [libbpf's implementation](../../kernel/tools/lib/bpf/btf.c:2640)
uses `btf_last_type`. Finish each struct or union's fields before creating
another type. The corrected control passes with the intended layouts.

Raw `results/sc-core-null-inputs-20261011/` retains the failed control,
`btf-append.cpp` and `btf-append.csv`: interleaved construction gives
first/second member counts **0/1**, while completing each record gives
**1/1**. These are host API observations, with no verifier or KVM claim.
The API requirement belongs in the construction code, not a runtime check.
