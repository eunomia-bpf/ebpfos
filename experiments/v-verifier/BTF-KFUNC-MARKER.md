# Native registration marker and pointer recovery, 2026-10-05

The C++ BTF call-type consumer now distinguishes the upstream function-level
`bpf_kfunc` registration marker from unsupported signature annotations.
The focused matching-image stock KVM load adds `name_to_int`; its real
composition run executes twice with no fallback and identical BusyBox output.
The original pinned cut remains 784 compiled / 9 accepted, classes 24/17/734.

## Observed loss and generic rule

The largest remaining matching-c775 class (a) cluster has 47 typed-offset
rejections. The captured `name_to_int` source has a complete `const struct
qstr *` parameter whose graph exactly matches the native FUNC parameter.
Its LLVM body and published export retain the pointer description. Native
`resolve_btfids` adds a function-level `bpf_kfunc` declaration marker, and the
compiler rejects every tagged native FUNC before considering the available
argument graph. The export therefore receives no stock struct-pointer
contract. The checker treats its argument as a generic 16-byte memory span,
which fails against qstr's anonymous eight-byte embedded record.

[23730fa0](../../tools/componentizer/btf_type_pass.cpp) separates registration
markers from signature annotations when the existing call-type consumer
checks the native FUNC. Only the non-value, component -1 `bpf_kfunc` marker
is exempt. Parameter markers, value tags and other native annotations still
block that recovery. Record/member/global import handling remains unchanged.
The unique native FUNC, actual LLVM ABI, named record identity and source
field/qualifier checks still apply.

The marker stays on the native function and is not copied onto ordinary BPF
functions. Source annotations are retained. The existing `arg:untrusted`
contract carries native pointer kind, grants no pointer trust or write
permission, and remains checked at every caller and field access. Native
registration, authority, checker semantics and budgets are unchanged.
No kernel source, operations, function visibility, source/IR text generator
or emitted ELF is rewritten.

The other 46 focused roots remain rejected at exactly their prior diagnostic.
Variable indexing and access outside embedded records remain visible; this
rule creates no enclosing-allocation or bounds proof. The earlier private
LLVM/global-debug mismatch is recorded in the raw diagnosis but is not
changed by this step.

## Validation

The [registration regression](../../tools/componentizer/test_btf_kfunc_marker.py)
checks actual emitted BTF for seven native/source cases. The registered
function case receives the checked pointer contract; a parameter marker,
unknown function annotation, marker plus unknown annotation and wrong source
layout do not. Source function and parameter annotations survive. A second
pass is idempotent, and native BTF is unchanged. The recorded control fails
the registration case. Existing recursive/qualifier/bitfield, source-record
and import/definition/unused-pointer regressions pass with the current
product plugin. Host checks are diagnostics, not execution evidence.

The focused frozen control and candidate both emit 47 objects. Only
`name_to_int` changes BTF; all 47 executable-section comparisons match.
Its final call-type pass records two recovered parameter contracts, on the
source body and its public export. The stock load admits **1/47**, classes
**46/0/0**, against **0/47**, classes **47/0/0** in the recorded control.
The separate one-function KVM composition binds and exercises it, records
**2 compiled calls / 0 fallbacks**, and matches native BusyBox output.
This is one measured new clean function, not a claim that all 47 execute.

The full frozen 1,009-root matching replay emits **747** objects, unchanged.
Stock KVM loads admit **20**, up from **19**; classes (a)/(b)/(c) move
**72/46/610 → 71/46/610**. Only `name_to_int` changes its verdict; there
are no losses or other changed diagnostics. Compiler failures remain 178
codegen, 71 entry, 11 extraction and two lowering. The
[complete table](btf-kfunc-marker-20261005.tsv) includes all 2,040 roots
across the original and matching cuts.

743 executable-section pairs match the recorded full control. The remaining
four (`complete_walk` and three serial8250 functions) also change executable
layout when replayed with the old type rule; those replay layouts differ from
the candidate too. This variability prevents attributing their byte changes
to the marker rule. All four stock rejection diagnostics remain unchanged.
The causal focused pair for `name_to_int` has identical executable bytes.

Real combined KVM composition loads and binds **20**, exercises **18**, and
runs **17** without native fallback: **4,306 compiled calls / 17 fallbacks**,
all fallbacks in `sigaction_compat_abi`. `name_to_int` executes twice without
fallback. `kernfs_active` and `tracefs_d_revalidate` are not exercised.
BusyBox output equals the native control, workload succeeds and QEMU exits
zero. The clean composed count moves **16 → 17: V gain +1**.

The current 747-object / 2,213-function emitted-form audit is clean, with
747 published exits. The 80 KOperation sidecars are metadata, and the sole
terminal call targets the runtime's actual `KF_NORETURN` fatal-bug operation.
The original 784-object / 2,893-function audit applies to hash-identical
reloaded objects and is also clean. Earlier fixes for the original 30 invalid
forms remain at LLVM IR origins; this rule adds no instruction rewrite.

## Original pinned cut

The original `/workspaces/canonical/20261004-f696333e3/` native BTF contains
zero registration markers. This rule therefore leaves the former FUNC-tag
predicate identical throughout that image. A read-only libbpf diagnosis
also checks all 784 emitted objects and the 1,031 root names. Their recorded
objects are reused byte-for-byte and freshly reloaded with ordinary FENTRY in
KVM: **784/9**, classes **24/17/734**, with every verdict and diagnostic
identical. This is a fresh load, not a fresh original-source rebuild. It
installs no bindings and makes no original-cut composed claim.

## Producers and evidence

The matching replay freezes R's C++ producer
`e89cec600f66895a3973398c1872b7b0ce537cba`, the `f1c022ab` loop-step repair,
and only the registration-marker rule in the frozen BTF source. Later
shared-checkout instruction and pointer-global changes are excluded from
this causal comparison. The current product plugin is tested separately.
The recorded source-local callback identity table and ABI dictionary are
reused; no removed generator is restored, copied or invoked.

Compiler/runtime: LLVM 18.1.3 / Linux 7.1.8, stock checker and existing limits,
matching cc0b static libbpf, four-vCPU q35 KVM. Canonical source
`/workspaces/canonical/20261005-c775e673d/` and generated-authority runtime
ELF/BTF remain distinct. The actual matching runtime image SHA-256 is
`182a3e9a3359f254540456d05a26ae58e734f57cd43dcca5b6182046cf1e08d5`;
the original image is
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
No result is claimed for the later canonical repin.

Raw: `results/v-btf-record-access-20261005.tar.gz`. The cited focused
`14716-control.bc` and `14716-candidate.bc` preserve the actual codegen inputs;
read-only LLVM/libbpf diagnoses locate the lost call contract. Full source IR
and images stay outside results. Original emitted objects are referenced by
their recorded hashes in `results/v-btf-intrinsic-params-20261005.tar.gz`.
Python only orchestrates compilers/KVM and reads results.

Archive SHA-256:
`520aba0d1c7d5f8e35c47d345de0316211f20d7dc7e5f9922b13d46d8adeeb0e`;
220,751,758 bytes. All 36,186 file hashes and gzip CRC pass. Expanded raw
results and the sole owned `.build/v-btf-record-access/` directory are removed
only after verification. `results/v-btf-record-access-20261005-archive-check.json`
records that check and cleanup. The small `native-abi.bc` records the reused
C++ producer's ABI dictionary; the archive retains actual producer snapshots,
plugins and final emitted objects, not full source-unit IR or runtime images.

**End counts: original 784/9, (a)/(b)/(c) 24/17/734; frozen matching c775
747/20, classes 71/46/610; 17 clean composed in KVM, V gain +1.**
