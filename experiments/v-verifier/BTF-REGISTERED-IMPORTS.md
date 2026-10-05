# Registered native import types, 2026-10-05

The C++ LLVM/libbpf pass now recovers erased native import prototypes when
upstream's function-level `bpf_kfunc` registration marker is the only native
annotation. It preserves the source declaration's scope, locations, retained
parameter variables and annotations. Source commit `7be0c44c` is pushed.
The matching-image full replay recovers 143 additional import prototypes in
21 roots, but remains **747 compiled / 20 accepted / 17 clean composed**:
**V gain 0**. Remaining type-class failures need further work.

## Generic rule and validation

The earlier `23730fa0` rule exempted registration markers in the call-parameter
consumer, but native import prototype recovery still rejected every tagged
FUNC. This step uses the same signature-annotation predicate for imports.
Parameter markers, value tags, unknown annotations, incompatible LLVM ABI,
ambiguous native names and mismatching available source layouts still block
recovery. The native registration marker remains on native BTF; it is not
copied onto BPF imports. No pointer trust or write permission is granted.

When a real source declaration already has a scope, the pass constructs a
new uniqued declaration `DISubprogram` with the recovered signature and
retains its source fields. Retained parameter nodes receive the same recovered
types and scope. Definitions retain their existing distinct scope; adapter
scopes inherited from other functions are not treated as native declarations.
This repairs the lost type at its LLVM origin without changing source
operations, ABI, field offsets, visibility, checker rules or budgets.

The [new regression](../../tools/componentizer/test_btf_registered_imports.py)
checks actual emitted BTF in four cases: registered, parameter marker,
unknown annotation and incompatible ABI. Recovered import counts are
3/2/2/2; the recorded control fails the registered case at two. Function
and parameter source annotations and locations survive, parameter variables
match their recovered prototype, native BTF is unchanged, repeated recovery
is idempotent and executable fixture bytes match. The current product plugin
and both frozen cohort plugins pass. Existing type, import, eight source-record
and seven call-marker cases pass. Host checks are diagnostics.

Two intermediate scope constructions failed LLVM's own checks: mutating a
uniqued declaration scope and attaching a distinct declaration scope. The
committed implementation constructs the required uniqued node. Initial
frozen-control setup failures for a missing include and executable modes are
retained in raw results; the corrected 71-object control matches all recorded
object hashes.

## Matching-image KVM replay

The full 1,009-root matching replay emits **747** objects, with unchanged
compiler stages: 178 codegen, 71 entry, 11 extraction and two lowering
failures. Stock KVM loads admit **20**, classes **71/46/610**, with no gains
or losses. Twelve raw loader diagnostics change only their object-local
expected BTF type ID; the actual incompatible native VAR and kernel type ID
remain the same. All other load diagnostics match. Sixty-one raw compiler
reasons differ, including LLVM node addresses, paths and selected first
codegen errors; unchanged stage counts do not imply identical diagnostics.
Both sides are retained in the [complete table](btf-registered-imports-20261005.tsv);
a dash denotes an absent result or diagnostic.

Of 996 paired pre-entry type-pass reports, recovered imports rise from
40,715 to 40,858 across 21 roots. These are occurrences across closures,
not additional accepted or executed functions. Whole objects differ in
730/747 pairs; executable sections match in 742/747 pairs. Four differences
(`complete_walk` and three serial8250 functions) also occur in old-rule
replays, preventing causal attribution of their layouts. The fifth,
`reusable_anon_vma`, reproduces the old executable layout with the old rule
and the new layout with the new rule. A read-only C++ LLVM comparison of
its actual codegen inputs finds identical operations after removing debug
and pointer type descriptions and normalizing the module name. This is a
codegen layout change accompanying type metadata, not byte identity.
Its stock rejection remains unchanged.

Real combined KVM composition loads and binds **20**, exercises **18** and
runs **17** without fallback: **4,605 compiled calls / 17 fallbacks**, all
fallbacks in `sigaction_compat_abi`. `kernfs_active` and
`tracefs_d_revalidate` are not exercised. BusyBox output equals native,
the workload succeeds and QEMU exits zero. This step adds zero composed
functions; it preserves the previous step's gain.

The emitted-form audit is clean on 747 objects / 2,213 functions, with 747
published exits. The 80 KOperation sidecars are metadata; the sole terminal
call targets the runtime's actual `KF_NORETURN` fatal-bug operation. Earlier
repairs of the original 30 invalid instruction forms remain at LLVM IR
origins. This step performs no emitted-object rewrite.

## Remaining type cluster

The matching cut's 71 class (a) failures comprise 46 typed-offset accesses,
18 scalar dereferences and seven unknown effect pointers. Actual captured
IR for `prepend` contains a 16-byte whole-record copy of a pointer, a
four-byte length and padding. The backend's eight-byte read at offset eight
crosses the length field and padding. Standard LLVM SROA leaves these memory
operations unchanged; no padding-elision rule is shipped.

`detach_if_pending` retains its typed timer-base root but needs bounds on
its variable bitmap index. `__get_file_rcu` loads pointer bits through a
generic pointer-slot memory span; a C type description alone does not supply
native stored-pointer provenance. `ktime_get` loads its clock pointer from
`timekeeper_data`, whose native VAR is a one-element `tk_data` array.
Available source fields match native BTF, but the memory-span binding does
not carry the stored pointer's verifier identity. These diagnoses do not
justify arbitrary scalar casts or resetting a container's extent. No access
rewrite from these investigations is committed.

## Original pinned source replay

A fresh rebuild of all 1,031 original source units emits **784** objects,
with unchanged stages: 205 codegen, 40 entry and two lowering failures.
Fresh ordinary-FENTRY stock KVM loads admit **9**, classes **24/17/734**.
Every verdict and raw load diagnostic matches the recorded control; there
are no gains or losses. Forty-five raw compiler reasons differ, but no root
changes compiler stage. Whole objects differ in 532/784 pairs; no full
executable-byte identity is claimed.

The original audit is clean on 784 objects / 2,893 functions, with all 784
published exits. Its native BTF has zero function registration markers, so
the marker exemption itself changes no eligible signature in that image.
The source-scope repair is nevertheless measured on fresh source outputs,
rather than assumed harmless from a reload. This ordinary-FENTRY load
installs no bindings and makes no original-cut composed execution claim.

## Producers and evidence

The matching comparison freezes R's C++ producer
`e89cec600f66895a3973398c1872b7b0ce537cba`, loop-step repair `f1c022ab`,
and the prior marker rule, adding only this import/scope step. Later shared
pointer-global and unused-argument changes are excluded from that comparison.
The original recipe includes its previously measured pointer-global rule,
adds the marker/import/scope rules and excludes later unused-argument changes.
All 998 available matching source-unit hashes and all 1,031 original source
hashes match the recorded inputs. The original source and frozen C++ recipe
come from `results/v-btf-parameter-20261005.tar.xz` and
`results/v-btf-global-imports-20261005.tar.gz`; no removed Python generator
is restored, copied or invoked. Python only orchestrates and reads reports.

Actual LLVM 18.1.3 / Linux 7.1.8, stock checker and existing budgets,
cc0b static libbpf, four-vCPU q35 KVM. Canonical matching source remains
`/workspaces/canonical/20261005-c775e673d/`; generated-authority runtime
ELF/BTF is distinct. Matching runtime image SHA-256:
`182a3e9a3359f254540456d05a26ae58e734f57cd43dcca5b6182046cf1e08d5`.
Original `/workspaces/canonical/20261004-f696333e3/image.bzImage` SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
No result is claimed for a later canonical repin.

Raw evidence: `results/v-btf-field-access-20261005.tar.gz`, including actual
objects, frozen C++ sources/plugins, load/composition transcripts and raw
failure comparisons. The cited `cited-ir/reusable-control.bc` and
`reusable-candidate.bc` preserve the actual codegen inputs for the semantic
comparison; `prepend.bc` and `ktime.bc` preserve the two field diagnoses.
Full source IR and images stay outside results. Completed results are
compressed and owned build outputs removed after archive verification.

Archive SHA-256: `cd0bf29bf59fc08920a68418d8614ecd5d6e61c6a692e216e6af8b1c68a2f92d`.
All 68,414 regular/hardlinked files match their recorded hashes,
gzip integrity passes and the archive is 376,402,319 bytes. Expanded
evidence and `.build/v-btf-field-access` have been removed; other lanes'
files are untouched.

**End counts: original 784 compiled / 9 accepted, (a)/(b)/(c) 24/17/734;
matching c775 747 compiled / 20 accepted, classes 71/46/610;
17 clean composed functions, V gain 0 this step.**
