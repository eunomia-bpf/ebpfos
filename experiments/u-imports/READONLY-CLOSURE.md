# Read-only native call closures

The C++ cut now computes a read-only, non-sleeping effect summary through
direct calls. A body enters the worklist only when it has no stores, atomics,
volatile accesses or effectful intrinsics. A caller is proven after every
distinct callee is proven. Unknown callees, indirect calls and recursive
cycles never enter the worklist. The regression covers repeated calls, a
local helper without a native BTF entry, a deeper caller, effectful and unknown
dependencies, indirect calls, and both self and mutual recursion.

This supplies the existing import generator's read-only argument check.
It does not infer a returned reference's lifetime, a buffer's size, or an
unproven caller's pointer type. Those stock-verifier checks remain in place.

On the canonical `6531fb1b5` /1,006-function cohort, the body summary grows
from 2,027 to 2,169 matching native/BTF names. Five further imports become
eligible: `auxiliary_match`, `pnp_bus_match`, `serial_base_match`,
`serio_bus_match` and `ebpfos_effect_kfunc_filter`. Their 83 static binding
edges reach 26 roots. These are candidate edges, not dynamic native calls.
Ten other imports progress to their existing buffer-size/type barrier.

The matching image includes both this rule and the previous pure-intrinsic
rule (`e2cb8aa7`): 172 selected native imports and four context wrappers,
versus the control's 164 and four. The standard COMMON hook contains 77 other
IDs, giving 253 within the unchanged 256-entry bound. No kernel source or
verifier rule changes in this experiment. The generated imports and context
includes are byte-identical to the candidate image's build inputs.

The current image has different BTF identities and storage addresses from
the control, so the candidate rebuilds the full source cohort. It reuses
R's frozen C++ pass assets and LLVM 18.1.3, replacing the splitter and generated
authority output. Each stock-admitted object is then loaded and bound together
for the BusyBox workload in a four-vCPU, 2 GiB KVM guest under `kvm.lock`.
Kernel build/LTO hold `kernel-build.lock`; compile workers are capped at four.

The control is R's completed current-pin round:
`results/r-unified-6531-20261006.tar.gz`: 790 compiled /22 stock admitted /
21 clean running, 234 first native-permission failures, 120 container-offset
failures, 18 distinct-kfunc-call-limit failures and three KOperation permission
failures. The candidate full round completed as follows:

| Measure | Control | Candidate | Change |
| --- | ---: | ---: | ---: |
| Compiled | 790 | 790 | 0 |
| Stock admitted and bound | 22 | 22 | 0 |
| Clean exercised functions | 21 | 20 | -1 |
| First native-permission failures | 234 | 234 | 0 |
| Container-offset failures | 120 | 120 | 0 |
| Distinct-kfunc-call-limit failures | 18 | 18 | 0 |
| KOperation permission failures | 3 | 3 | 0 |

Every stock-load verdict and first diagnostic is identical. `kernfs_active`
was uncalled in the candidate workload; `tracefs_d_revalidate` was uncalled
in both. No admission gain or permission-cluster reduction is claimed.
The candidate composed all 22 admitted objects in one guest: 1,829 compiled
calls, zero fallbacks, equal BusyBox stdout and no first divergence. The
control recorded 4,805 compiled calls; this experiment does not establish
that the change caused the different invocation counts.

The 234 first denied callees classify as 142 missing mutation/context
contracts, 67 missing pointer-return lifetimes, 12 missing buffer-size/type
contracts, four void-result effect contracts, three missing non-sleeping body proofs
for the tracing program type, three foreign-pointer cases, two unsupported
arguments and one unsupported result. None of the eight added native IDs is
one of these first denied callees. Registering those remaining calls as
ordinary unrestricted functions would lose effects or lifetime checks;
BTF prototypes alone do not provide those contracts.

Raw candidate build, image-interface comparison, generated tables, regression
and control reports: `results/u-readonly-closure-20261006.tar.gz`.
`identities.json` records the actual splitter source/binary and frozen pass
identities; `comparison.json` records the identical load rows and denied
callee classes. The candidate image and compiled artifacts stay under
`.build/u-effect-active/`, with one active kernel build.
