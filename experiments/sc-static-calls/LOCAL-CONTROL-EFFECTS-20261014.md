# Local control-flow effects, October 14

| Group / generic rule | Group size | Newly admitted | Differential test |
|---|---:|---:|---|
| Opaque-call writers: prove unannotated local branches from the complete MC object | 1,736 functions / 3,249 captured write sites | 0; one false writer removed | Not run; MC suite passes, source operands/attributes unchanged |
| Incoming per-CPU storage: nominal type cannot replace actual domains | 20 functions / 178 stores | 0; no relaxation | Not run; diagnostic classifications unchanged |

The paired check covers 10,335 assembly calls with all requested bodies
available. Only `delay_loop` changes, from unknown to no addressable memory
effect; none lose summaries. M2 ranks it at 1,585 CORE / 14,889 image /
842 BusyBox paths (overlapping source reach). Other write obligations still
keep the 75-root target-set group open; WK owns full acceptance.

The rule checks decoded instructions, branch boundaries and relocations.
Calls, indirect/external jumps, writes, stack-pointer changes and unsafe
padding stay unresolved. Assembly instructions and LLVM ordering are unchanged;
no KOperation, native entry or verifier change is added. The first broad
candidate and failed diagnostic builds remain in raw evidence.

[CSV](LOCAL-CONTROL-EFFECTS-20261014.csv). Raw:
`results/sc-local-control-effects-20261014/evidence.tar.gz` contains paired
queries, controls, frozen sources, recipes and the per-CPU caller trace.
Exact WK prepared blob `deb0f0956fe90c99…` was leased in memory; canonical
artifacts were reused. No KVM, closure/admission gain or new full run is claimed.
