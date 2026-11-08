# Native descriptor reads, October 14

| Group / generic rule | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| WK native-initializer failures: bind scalar-only allocation reads through typed VARs; retain unused initializer dependencies as metadata | 119 BusyBox roots, including all 74 compilation losses | 1 scoped own body; 65 recovered compilations, no compilation losses | Not run; 65 original-body KVM load attempts |

`tsc_verify_tsc_adjust` admits independently at 91 loaded instructions.
The other loads stop at missing externs (38) or later verifier failures (26):
14 own bodies reject and 50 remain unchecked. No entry executes.
The complete group next stops at 27 native initializers, 13 indirect target
sets and 14 code-generation failures; 65 compile. Nine preceding compilation
losses remain. [CSV](NATIVE-DESCRIPTOR-READS-20261014.csv) records every root.

The C++ rule checks every use, source/BTF read region and persistent allocation;
callback calls, writes and escaping addresses retain their obligations.
LLVM's live-use query preserves initializer evidence without treating dangling
metadata constants as emitted storage. The first candidate recovered zero
compilations before this correction. 57 allocation/12 initializer controls and
the existing declaration/witness suites pass; the old initializer rule fails
the expanded control. No native registration or verifier change.

Paired checks reuse WK `200028Z` inputs/pipeline, compiler `140dbc3c1c87`
plus this rule, LLVM 18.1.3 and image `51a53f1c3344`, 4 CPUs/4096 MiB.
M2's existing reachability tool gives overlapping original source reach of
1577 CORE/14851 image/839 BusyBox functions; all remaining groups tie there.
These are source dependencies, not predicted admissions. WK owns full barrier
and closure acceptance. Compressed inputs, recipes, failures, sources and real
KVM triplets: `results/sc-native-descriptor-reads-20261014/` (`evidence.tar.gz`,
`kvm/`). Canonical IR/BTF/images were read in place.
