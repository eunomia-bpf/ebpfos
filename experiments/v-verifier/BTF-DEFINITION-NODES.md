# Recovered definition parameter nodes, 2026-10-05

The C++ BTF pass now keeps a completed definition prototype and its parameter
debug variables consistent. Paired full frozen d93 builds and stock KVM loads
remain **148 compiled / 17 accepted**, classes **(a)/(b)/(c) 22/9/100**, with
no admission gain or loss. V composed gain is zero.

## Observed compiler defect and repair

The definition-record recovery in `9dac32e1` completes a forward-only outer
parameter from the matching native FUNC and retains the original source
scope. It replaced the DISubprogram signature but left DILocalVariable
parameter types unchanged, both in retained nodes and debug-value uses.
The call-contract consumer requires those parameter types to match the
signature, so it could skip the recovered pointer.

The new regression reproduces that disagreement with the committed pass.
The C++ repair replaces the affected parameter nodes through LLVM APIs and
updates their debug intrinsic uses. Names, argument indices, scopes, source
locations, flags, alignment and annotations are retained. Other locals stay
in their original source scopes. Native prototype selection, ABI/layout
checks, pointer authority and uniqueness guards are unchanged.

The final fixture includes a forward-only pointer, a complete qualified
pointer and a scalar. One completed prototype now carries both pointer
contracts; actual emitted BTF preserves both source annotations and
`arg:untrusted`. Repeat-pass idempotence and emitted native type graphs are
checked. The earlier captured one-pointer fixture reports zero contracts
for the control and one for the candidate. These are host compiler fixtures,
not stock-kernel admission or composed execution.

The import/definition regression, existing type recovery test and eight
source-record graph/layout cases pass. The control fails the new consistency
check with `parameter 1 debug variable disagrees with recovered prototype`.
No Python product generator or source/IR regular-expression generator is used.

## Paired cohort evidence

The frozen cohort is **1,028 functions**, matching
`/workspaces/canonical/20261005-d93da09c4/`. Both arms use the same 184
available captured C++ cut units and retain 844 unavailable-native-import
extraction stops. Both emit 148 objects; the other first stages are
18 codegen, 17 entry and one lower. The type pass is the only arm difference.
Both use the retained checked-context entry rule from `45b9f7ac`.

| Arm | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Committed type pass through `9dac32e1` | 148 | 17 | 22 | 9 | 100 |
| Consistent recovered parameter nodes | 148 | 17 | 22 | 9 | 100 |

All 148 raw load verdicts and diagnostics are identical between arms.
147 objects are byte-identical; `inode_init_owner` changes only debug/BTF
information, removing obsolete forward descriptions. It still stops at the
missing native VAR `invalid_mnt_idmap`. The other root with definition
recovery, `get_vfs_caps_from_disk`, still stops at the backend argument limit.
No executable section changes and no additional admitted body is claimed.

Two real four-vCPU KVM guests complete **296 loads**, all matching case
begin/end records, two guest ends and **34 positive admission FDs**. The
unchanged stock checker loads FENTRY components with the same existing flag
`1 << 10`; no attach, binding or authority table change is made. Read-only
form audits cover 470 emitted functions per arm, with zero indirect callx,
reserved R11 operands or invalid terminal forms. The previous form repairs
remain at LLVM IR origins.

The initial archive configuration retained a missing finalizer-plugin path.
Those failed setup builds are preserved; both complete arms were rerun after
correcting the path, reusing their build directories. They are not admission
results. Source inspection of the array-index cluster also shows writes that
still need writable authority; no array lowering or enclosing-allocation
cast was added from that diagnostic.

## Identity and raw evidence

LLVM 18.1.3; original d93 C++ recipe/plugins at `bf607796`, retained entry
emitter with separately committed LK metadata, current BTF pass through
`9dac32e1` for the control and this repair for the candidate. The native image
is Linux 7.1.8, SHA-256
`05bf894843c1a534de0db38b7e73d3711915f64acc16cd408a678a0a74ce860a`;
linked IR SHA-256
`cca1f30af74059d53b4522ca734a1d852a3f34bbb88158ba57406975d8db3293`.
Static libbpf is the recorded matching `cc0b1e61` build. No removed Python
generator was restored or invoked.

Raw: `results/v-btf-definition-nodes-20261005.tar.xz`, with compiler sources,
plugins, source units, final object arms, complete 1,028-row comparison,
fixture evidence, tests, setup failures, audits and both guest wire logs.
The archive is integrity/hash checked before expanded evidence and owned
build intermediates are removed.

Newer canonical cohorts are not measured here. The original f696 cohort's last
full census remains **784 compiled / 9 accepted, classes 24/17/734**; it is
not rerun with this repair. The last original focused cut was **73/9,
classes 7/20/37**, also not rerun here. Load admission is the measured outcome;
native-output controls with zero bindings provide no composed execution.

**End counts: frozen d93 148 compiled / 17 accepted, (a)/(b)/(c) 22/9/100.
Original last full 784/9, classes 24/17/734, not rerun. V composed gain 0.**
