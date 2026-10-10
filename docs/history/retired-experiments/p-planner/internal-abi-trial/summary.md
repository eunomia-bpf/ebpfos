# Generic local-call inlining trial

Round 11 has 26 first stops classified as `bpf_call_abi`. To test whether
ordinary LLVM inlining removes the five-register BPF call limit for locally
defined C functions, this trial ran the following on each saved `bound.ll.gz`
from `results/p-kop-20261001/whole-tree-round-11/components/`:

```sh
opt -passes='cgscc(inline),globaldce,verify' -S input.ll -o inlined.ll
llc -mtriple=bpf -mcpu=v3 -filetype=obj inlined.ll -o inlined.o
```

Raw input, commands' output and attempted objects are under
`results/p-kop-20261001/internal-abi-trial/`. The committed `trial.tsv` lists
all 26 candidates.

| Trial result | Candidates | Pattern |
| --- | ---: | --- |
| ABI error remains | 22 | Indirect six-argument callbacks: 21 directory actors and one hugetlbfs trace callback |
| ABI error removed, later codegen failure | 4 | Local `show_vma_header_prefix` with seven arguments; three hit other inline asm and one unsupported `memset` |
| New BPF ELF | 0 | None |

Inlining is therefore **not activated** in the whole-tree driver: it raises
no pass coverage on this cohort. This was a host compiler diagnostic, not a
KVM or verifier run. Round-11 measured stages remain 28/139 BPF codegen,
0/139 verifier and 0/139 takeover. The indirect callback family needs a
generic typed call/handle conversion. Arena compat isolation is not
verification.
