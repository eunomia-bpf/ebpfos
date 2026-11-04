# v-verifier — retained report and round record

Archived on 2026-10-10. These are historical snapshots; current work follows [the implementation plan](../../docs/implementation.md). No technical sections were removed. Paths in commands retain their original repository working-directory meaning; Markdown links are rebased.

<a id="abi-type-propagation"></a>

## Original report: `experiments/v-verifier/ABI-TYPE-PROPAGATION.md`

<a id="abi-type-propagation-abi-source-type-propagation-and-metadata-repair-2026-10-05"></a>
# ABI source-type propagation and metadata repair, 2026-10-05

The complete pinned cut census remains **1,031 functions / 892 compiled /
222 admitted**, with **(a)/(b)/(c) 101/57/512**. The fresh nine-batch,
four-vCPU KVM reload changes zero selected-object verdicts. V adds **zero
source-bearing admissions and zero composed functions**. The 222 admissions
include 115 source-bearing diagnostic entries and 107 probes; they do not
establish execution with full native arguments. Arena isolation is not
verification of kernel-object accesses.

<a id="abi-type-propagation-source-types-through-compiler-generated-frames"></a>
## Source types through compiler-generated frames

`02cf78d1` changes the C++ defined-call ABI pass. Whole-value parameter debug
locations identify surviving arguments after dead-argument elimination; an
unambiguous, unmodified source signature is the fallback. Generated argument
frames carry those source types at the actual LLVM frame offsets, including
pointer members. Aggregate-result packing places its result pointer after
the actual surviving arguments. Missing, conflicting, fragmented or
width-coerced descriptions remain unspecified. The pass supplies metadata,
not pointer authority, and leaves source operations intact.

All 101 class (a) roots were rebuilt in controlled typed-entry trials.
Each of three successive frame-metadata variants compiles **100 / admits 0**,
with **21 (a), 37 (b), 42 (c), one codegen failure** and zero terminal changes.
The largest cluster, 79 scalar-dereference roots, becomes **78 compiled /
0 admitted; 14 (a), 32 (b), 32 (c), one codegen failure**. The codegen residue
is `proc_self_get_link`'s unsupported memset/backend path.

The final variant restores the six-field, 40-byte frame of
`shmem_get_folio_gfp` after argument pruning and aggregate-result lowering.
Only `shmem_fault`'s object BTF differs from the control; all 100 executable
sections are identical. Source field types cannot alone establish the live
kernel provenance or ownership required at the remaining scalar, container,
per-CPU and output-pointer boundaries. No scalar-to-trusted-pointer cast or
runtime fallback was added.

<a id="abi-type-propagation-keep-metadata-while-repairing-emitted-abi-descriptions"></a>
## Keep metadata while repairing emitted ABI descriptions

`08be9d61` fixes recursive metadata cloning in the C++ ABI debug pass:
function scope repair maps local scopes, inline locations, variables and
labels, retaining original compile units, source types and SSA debug values.
The old pass crashes on the captured `task_work_run` module and drops debug
information in a small fixture with a function-local static, recursive types
and an inlined local. The new regression detects both discarded debug
information and lost argument SSA descriptions structurally through LLVM.

`21d8a954` additionally remaps loop attachments, including self-referential
metadata tuples. Four real cohort modules exposed old function scopes
through these loop locations. The loop regression fails before the fix and
passes afterward.

After the coordinator removed product Python generators, the scope trial
uses **opt and llc only**, with the existing C++ static-frame pass. It does
not normalize or rewrite assembly or ELF. All **182 captured modules** pass
LLVM verification without crashes or discarded debug information. Direct
BPF emission succeeds for **163**; the other **19** report LLVM 18's
`Not supported instr: <MCInst 26>`. All 163 successful outputs retain identical
executable sections. Final exact-object KVM results are **163 compiled / 0 admitted;
21 (a), 40 (b), 102 (c), 19 codegen failures**. Every compiled case has a
complete terminal result after the output-transport retries. Within the 100
captured type roots: **88 compiled / 0 admitted; 18 (a), 31 (b), 39 (c),
12 codegen failures**. Within the 82 captured form roots: **75 compiled /
0 admitted; 3 (a), 9 (b), 63 (c), seven codegen failures**. These are a
separate direct-backend trial, not a selected-cohort gain. The
[per-root scope results](../../experiments/v-verifier/abi-debug-scope-retry-20261005.tsv) retain the final
terminal errors. That backend residue is reported, rather than repaired
with the removed assembly text rewriting path.

The compiler tests no longer import removed product helpers or edit IR text.
They use C preprocessing for fixture variants and symbol names, LLVM APIs for
IR inspection, and a read-only ELF/BTF test reader. Both frame comparisons
pass 100,000 native differential inputs, and the tests inspect actual emitted
BTF offsets, pointer members, pruned signatures and conservative fallbacks.
No deleted product generator was restored.

<a id="abi-type-propagation-emitted-instruction-forms"></a>
## Emitted instruction forms

The earlier original 30-root repair remains at its LLVM origins: whole-LTO
callback discovery before cutting and defined-call/static-stack lowering.
It generated 30 well-formed objects and zero admissions, as recorded in
STATUS.md. No terminal exit is appended after codegen.

An expanded retry of the 88 form failures in the frozen selection compiles
**82**. Read-only ELF instruction/function audits cover **547 functions**:
zero callx instructions, zero executable R11 uses, and zero invalid final
exit/jump forms. Six roots still fail codegen: `perf_event_mmap`
(memcpy/memset), `new_slab` (branch range), and `anon_pipe_read`,
`splice_direct_to_actor`, `iter_file_splice_write`, `serial8250_tx_chars`
(stack limit). All 82 compiled objects have completed KVM decisions: **0 admitted;
3 (a), 9 (b), 70 (c)**. The [per-root form results](../../experiments/v-verifier/form-origin-retry-20261005.tsv)
retain their next barriers. The original selected objects remain unchanged.

<a id="abi-type-propagation-inputs-and-raw-evidence"></a>
## Inputs and raw evidence

Pinned inputs: `/workspaces/canonical/20261004-f696333e3/`;
Clang/LLVM 18.1.3; matching-image Linux 7.1.8 stock checker;
image SHA-256 `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
linked-IR SHA-256 `c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`;
frozen libbpf SHA-256 `cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
The frame/form builds retain compiler/provider snapshots from `655944a7`
with the subsequent generic ABI and stack fixes. The scope comparison starts
from their actual final LLVM modules; it is not a rebuild through the newly
ported unified compiler.

Raw source/plugin snapshots, differential results, object comparisons,
compiler failures, coverage and KVM logs are retained under
`results/v-form-origin-20261005.tar.gz`. Early verbose guests hit the 4 MiB
log buffer or the case timeout while printing libbpf tables. Those failures
remain recorded. Exact objects are retried with log level 1 and libbpf DEBUG
printing disabled; WARN/ERROR and verifier output remain. Later guests save
complete loader output on the guest filesystem, transfer it compressed, and
decode it before parsing; both wire and decoded logs remain. Six corrupted transport blocks were
flagged and replayed; the replay retains kernel printk separately through
dmesg and has no decoding failures. No undecided timeout or corrupt log is
included as a terminal rejection. This changes
output transport only. Completed guests are stopped after `F_GUEST_END`;
the full census retains its earlier post-marker exit-helper failure and init
panic. The interrupted generator-dependent scope trial is archived without
an admission claim. No checker semantics, flags or limits changed.

<a id="btf-call-types"></a>

## Original report: `experiments/v-verifier/BTF-CALL-TYPES.md`

<a id="btf-call-types-native-struct-pointer-types-across-global-bpf-calls-2026-10-05"></a>
# Native struct-pointer types across global BPF calls, 2026-10-05

The C++ BTF pass now preserves named native struct-pointer parameters across
generated global export calls with the stock `arg:untrusted` declaration tag.
In the paired KVM load, this adds **one admission**, `vruntime_eligible`:
**150 compiled / 7 accepted**, versus 150 / 6 without the call-type rule.
No composed execution was measured.

<a id="btf-call-types-observed-loss-and-compiler-rule"></a>
## Observed loss and compiler rule

The stock tracing context supplies a typed `sched_entity` pointer, but the
generated global export's plain pointer prototype becomes `PTR_TO_MEM` in
stock global-call checking. The caller then attempts a 256-byte generic
memory access and fails at its embedded `load_weight`, before verification
reaches the source body. The ordinary BTF struct prototype alone does not
preserve that native pointer kind across the global call.

The compiler now attaches `arg:untrusted` to the generated parameter's normal
LLVM debug annotation. LLVM emits a standard BTF DECL_TAG. The stock checker
resolves the native struct type and checks the caller and body against that
untrusted pointer contract. It grants no pointer trust, ownership, allocation
proof or write permission. The source body, executable sections, checker and
limits are unchanged.

Eligibility requires a generated native-ABI export with its matching stock
fentry admission root, a unique native BTF function, the actual LLVM ABI, and
a complete matching source/native parameter graph. Existing argument
contracts are preserved. Unknown/void, incompatible and anonymous pointees
are skipped. An intermediate tag on `__file_ref_put`'s anonymous record
exposed a stock native-type resolution failure; the final rule skips that
case and retains its preceding rejection. Normal source definitions are not
rewritten from a guessed type.

The rule runs automatically in `ebpfos-btf-types`, which the prepared recipe
already invokes after dispatch and before private ABI packing. A separate
`ebpfos-btf-call-types` pass applies only these call descriptions. The final
post-dispatch phase annotates **54 parameters in 41 modules**; **45 tags in
34 emitted objects** survive codegen. Those 34 objects change BTF; every
executable section remains identical to the preceding prototype-only run.
Fifteen terminal diagnostics change, including six additional readonly
rejections. There are no lost admissions.

<a id="btf-call-types-paired-captured-cut"></a>
## Paired captured cut

All 1,031 canonical roots are attempted using the same 188 captured source
units and native ABI dictionary as the preceding scalar-slot experiment.
The frozen cut was produced with RAW_TRACEPOINT import authority; this run
uses the typed-export TRACING admission carrier and lets the stock checker
reject any unavailable or denied import. It is not a fresh TRACING authority
cut or a composed BusyBox census.

| Variant | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recovery off | 150 | 6 | 86 | 4 | 54 |
| Prototype recovery | 150 | 6 | 86 | 4 | 54 |
| Call-type rule, intermediate | 150 | 7 | 77 | 10 | 56 |
| Final named-record rule | 150 | **7** | **77** | **10** | **56** |

All four builds have the same first compiler stages: 843 extract, 14 entry
and 24 codegen failures. The [full table](../../experiments/v-verifier/btf-call-types-20261005.tsv) keeps
those earlier exclusions separate from verifier rejections. Of the class (a)
rows in the originally requested `cut-decision-table.tsv`, this captured cut
builds 18; 57 stop at extraction, three at entry and one at codegen.

Prototype recovery alone changes BTF in nine of the 150 objects, with no
verdict changes. It restores 98 import prototypes before entry generation
and 40 after dispatch. This broader carrier reaches types that the earlier
13-object scalar adapter excluded, while keeping the same captured inputs
and lowering plugins.

The accepted functions are `__accumulate_pelt_segments`, `arch_cpu_idle_exit`,
`fault_in_kernel_space`, `irq_fpu_usable`, `ksoftirqd_should_run`,
`rcu_is_cpu_rrupt_from_idle` and `vruntime_eligible`. The historical diagnostic
892/222 census is not augmented by this result.

<a id="btf-call-types-verification-and-evidence"></a>
## Verification and evidence

Five host pipeline tests pass. They check actual emitted import BTF, the
export's parameter tag/component index, repeated-pass idempotence, unchanged
executable bytes, rejection of incompatible/erased graphs, and omission of
anonymous-record tags. The libbpf object-open assertion catches a real call
relocation failure that LLVM IR verification and BTF parsing missed. Existing
native BTF, import and eight source-record graph cases also pass.

The reporting parser now preserves the causal diagnostic immediately before
the stock `Caller passes invalid args` summary; six diagnostic tests pass.
The same parser is applied to all four arms. Previously that summary obscured
112 control failures as generic class (c). Raw messages and the original
parsed results are retained; verifier behavior is unchanged.

Compiler snapshots: base passes `f2e5abd4`, orchestration `f0c2ba5e`, publisher
`7e2fd63b` plus R's existing three-line `.text` placement fix (source SHA-256
`0140119ecb6d04e61f11febb3d971f6cd4ab20e521e43f0d1f963b0eeb3ce9dd`).
That shared publisher edit is used as a recorded input and is not staged by
V. A preliminary 13-object load with the committed publisher fails to open
all 13 objects; its source, objects and two guest batches are retained.

The four complete arms each load 150 objects in four real four-vCPU KVM
batches: **600 loads**, with every case and guest-end marker present. Accepted
cases contain a real program FD. The final audit covers **150 objects / 551
function symbols**, with zero callx, R11 operands or invalid terminal forms.
The original 30 form repairs remain at their LLVM IR origins.

LLVM/Clang 18.1.3; pinned stock Linux 7.1.8; guest libbpf experiments
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
Matching image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
The unchanged C loader performs ordinary libbpf loads with no L1 component
flags. Harnesses return 1 because the pinned exit helper fails `ioperm` and
QEMU returns 0; their raw statuses and console output are retained.

Raw inputs, compiler snapshots, recipes, objects, reports, tests and guest
output: `results/v-btf-export-20261005.tar.gz`. No removed generator was
restored or invoked; all 82 deleted Python paths remain absent. Disposable
work is removed after archiving.

**End counts: captured typed-export cut 150 compiled / 7 accepted;
rejection classes (a)/(b)/(c) 77/10/56. V composed gain: 0; composed
execution remains unmeasured in this run.**

<a id="btf-callable-linkage"></a>

## Original report: `experiments/v-verifier/BTF-CALLABLE-LINKAGE.md`

<a id="btf-callable-linkage-actual-callable-linkage-in-btf-2026-10-06"></a>
# Actual callable linkage in BTF, 2026-10-06

`8de8e4de` repairs emitted BTF linkage in the product C++ LLVM finalizer.
The 6531 matching-image measurement remains **790 built / 22 accepted /
21 clean composed functions**. **No new function passes load or runs composed.**
The repair clears the first container-class failure in 73 targeted roots;
each reaches another stock rejection. First-failure classes (a)/(b)/(c) change
from **201/41/526** to **135/43/590**. These are diagnostic changes, not gains
in the execution metric.

<a id="btf-callable-linkage-compiler-rule"></a>
## Compiler rule

LLVM internalization already makes source helpers internal, but their source
`DISubprogram` can still describe a global callable. LLVM then emits
`BTF_FUNC_GLOBAL`, and stock global-call checking converts an untagged struct
argument into a whole-record memory contract. For example,
`__x64_sys_arch_prctl` fails a 168-byte `pt_regs` argument check against its
first eight-byte member, before the function's body is checked.

The finalizer now makes the debug linkage agree with the existing LLVM
linkage. It preserves executable instructions, actual linkage, signatures,
source type nodes, compile units, annotations, SSA debug operands, inline
scopes, labels and cyclic loop locations. It handles both debug intrinsics
and LLVM 18 debug records, including assignment records and their locations.
Exports remain global; already internal source helpers emit static BTF and
retain the caller's actual pointer facts. The standalone ABI debug pass uses
the same implementation. No checker, limit, kernel code, pointer trust or
field permission changes.

<a id="btf-callable-linkage-measurement"></a>
## Measurement

This uses the latest completed **1,006-root 6531 cohort**, compiler baseline
`db39f5fc`, and durable runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.
It differs from the coordinator's earlier 110 container / 67 scalar snapshot:
the completed baseline has **120 container / 76 scalar first failures**.
Stock Linux 7.1.8 and LLVM 18.1.3; image SHA-256:
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.

All 120 baseline container roots are freshly rebuilt from the protected source
units. The other 886 build outcomes are reused explicitly, including 670
verbatim recorded objects. Every one of the 790 built objects is loaded
afresh in KVM. There is no fresh full-cohort compilation or paired control
guest claim. Before the change, focused replays of
`__anon_vma_interval_tree_augment_rotate`, `__x64_sys_arch_prctl` and
`__legitimize_mnt` reproduce their recorded objects byte for byte. The candidate
recipe changes only the final subprogram plugin.

All **120 candidate executable sections are identical** to their recorded
objects; 42 entire objects are identical. All 78 changed load diagnostics are
within the targeted roots. Of those, 73 clear the container category:
36 reach native kfunc permissions, 28 end on a different instruction/diagnostic,
seven reach scalar dereferences, one reaches a bounds error and one a pointer
integer operation. Five change their diagnostic within the container category.
The target admits **0/120**, with classes **54/2/64**. The remaining 47 container
first failures include 22 record extent errors, 11 negative accesses and
14 variable offsets. Class names use the existing read-only decision-table
classifier; an instruction printed at the end is retained verbatim when the
checker gives no separate terminal reason.

The composed KVM run loads and binds 22, exercises and runs **21 clean
functions**, performs **4,957 compiled calls / zero fallbacks**, and produces
successful BusyBox output equal to native. Both guests complete
`F_GUEST_END`, exit zero and have no console recovery failures. They hold the
shared KVM lock and use four vCPUs / 2 GiB. Compiler concurrency is four;
this lane performs no kernel build or LTO link. The admitted providers use
unchanged recorded objects, so this execution is a regression check, not
credit for the linkage rule.

<a id="btf-callable-linkage-checks-and-remaining-type-loss"></a>
## Checks and remaining type loss

The host regression verifies both callable visibility directions, retained
source SSA descriptions, recursive local types and a local static, inlined
scopes, loop metadata, record-format debug locations, idempotence and unchanged
emitted executable bytes:

```
python3 tools/componentizer/test_abi_debug.py \
  --plugin .build/v-container-6531/abi-debug.so \
  --abi-plugin .build/v-container-6531/compiler/abi.so \
  --subprogram-plugin .build/v-container-6531/subprograms.so
```

Read-only instruction audits cover **790 objects / 2,639 functions /
790 published exits / 50 KOperation sidecars**, with zero indirect-call
forms, reserved-register operands or invalid terminals. The private terminal
in `__get_user_pages` calls actual native FUNC ID **33152**,
`bpf_ebpfos_effect_fatal_bug`, registered with flags **131072 (`KF_NORETURN`)**.
The audit reads sorted BTF-ID/flag pairs, avoiding the stale function-label
lookup corrected in [the native-result report](#koperation-result-types).
The earlier original 30-form repairs remain at their LLVM origins; see
[the ABI/form report](#abi-type-propagation). No post-codegen exit is added.

LLVM API inspection of two residual container cases finds another actual
information loss: the source describes `anon_vma_chain` and `mount` enclosing
records, but the full-graph matcher returns no type because nested source
graphs are incomplete. Matching complete outer records while permitting
their nested forward declarations succeeds for both. The `anon_vma_chain`
conversion retains only `rb_node` with offset -32. The `mount` view shares
the original `vfsmount` SSA value, but its debug expression carries offset
-32; the earlier zero-offset description omitted that expression. This
correction leaves the measured counts unchanged. This is a diagnosis, not a
landed enclosing-pointer recovery or a new permission. The original null
tests and failing accesses remain intact. Scalar first failures now total 83.

Raw evidence: `results/v-container-6531-20261006.tar.gz`, containing the
protected compiler, original object archive, 120 candidate objects, entry
reports, recipes, comparisons, compiler logs, wire/decoded stock and composed
guests, native flags and read-only form audits. Only four cited diagnostic IR
samples are kept: `probe/11845-8.bc`, `probe/13687-8.bc`,
`probe/1320-12.bc`, and its finalized counterpart. The focused finalized object
matches the measured candidate object exactly. No deleted Python generator
is restored or called; retained Python only orchestrates or reads evidence.
The [complete table](../../experiments/v-verifier/btf-callable-linkage-6531-20261006.tsv) labels all reused
and fresh outcomes.

**End counts: 22 accepted / 790 built; classes 135/43/590;
21 clean composed; V admission/composed gain 0.**

<a id="btf-d93-context"></a>

## Original report: `experiments/v-verifier/BTF-D93-CONTEXT.md`

<a id="btf-d93-context-preserve-exact-native-argument-identity-2026-10-05"></a>
# Preserve exact native argument identity, 2026-10-05

The generic C++ entry rule adds **five stock admissions**, with no losses,
on the frozen matching d93 cohort: **148 compiled / 12 accepted → 148/17**.
Four gains have field-reading source bodies; `inode_just_drop` is empty in
this configuration. No composed execution is demonstrated.

<a id="btf-d93-context-rule-and-image-dependency"></a>
## Rule and image dependency

The stock global-call contract resolves native struct pointers by name.
The [alias trial](#btf-native-aliases) shows that duplicate complete native
record names remain ambiguous even when their graphs agree. The
[original context trial](#btf-native-context) retained exact argument
identity but gained no admissions on an image lacking its L1 result services.

The d93 image has those services. The C++ entry emitter now selects the
existing checked native-context ABI when a native struct-pointer parameter
has multiple same-name records, including CO-RE flavors. The native FUNC and
parameter index retain the exact native type ID. The actual export becomes
the context root; LLVM inlines its forwarding wrapper, and reachable source
bodies are genuinely private and checked from their caller context. Their
source operations and types are retained. The type pass's graph checks and
native-name uniqueness guards remain unchanged.

There is no falsely static public export or unverified callable wrapper.
All sixty candidate context entries have only `ebpfos_program` as
BTF_FUNC_GLOBAL; retained source bodies are static. The final C++ entry
validator accepts their actual context contracts. Scalar and pointer result
channels are preserved; results are not discarded to pass a load. No kernel,
native BTF, checker, limit or bytecode changes. Python only orchestrates,
reports and tests; no removed generator was restored or invoked.

<a id="btf-d93-context-complete-frozen-d93-build-and-paired-loads"></a>
## Complete frozen d93 build and paired loads

The cohort is **1,028** functions from `/workspaces/canonical/20261005-d93da09c4/`.
Its manifest and all 184 available source units are captured before later
shared-checkout changes. The other 844 roots retain their recorded
unavailable-native-import extraction stops. Both arms rebuild all cohort
rows and load all 148 emitted objects in real four-vCPU KVM guests.

| Arm | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Current committed entry emitter control | 148 | 12 | 38 | 8 | 90 |
| Exact native-context candidate | 148 | **17** | **22** | **9** | **100** |

The accepted gains and original source body diagnostics are:

| Function | Source loads / stores | Named source GEP records |
| --- | ---: | --- |
| `choose_idle_cpu` | 7 / 0 | `rq`, `task_struct` |
| `d_op_flags` | 7 / 0 | `dentry_operations` |
| `inode_just_drop` | 0 / 0 | none; empty configured body |
| `kernfs_active` | 2 / 0 | `kernfs_node` |
| `tracefs_d_revalidate` | 2 / 0 | `dentry`, `eventfs_inode` |

The source diagnostic reads LLVM APIs, without source/IR text matching or
mutation. These are verified field-reading bodies, not claims that their
field accesses executed in this load-only guest. Complete compiler and load
outcomes are in the [1,028-row table](../../experiments/v-verifier/btf-d93-context-20261005.tsv).
The published table uses `-` for absent entry modes and LF line endings;
the original comparison table is retained in the raw experiments.

Compared with M2's preceding 147-object build, the control additionally emits
`__zone_watermark_ok` through the already-committed wide-entry lowering; it
remains rejected. That compilation gain is not attributed to this rule.
The candidate retains exactly the control's emitted set. `current_time` and
`timestamp_truncate` stop at unsupported aggregate context results instead
of their previous backend failure. Stage counts are control **844 extract /
20 codegen / 15 entry / one lower**, candidate **844/18/17/1**.

This is an actual entry conversion: 59 objects change executable sections,
and 89 remain byte-identical. The emitted function count decreases by the
59 forwarding wrappers removed through LLVM inlining. Source bodies remain
visible to the stock checker. The native-context ABI also exposes legitimate
readonly, scalar-field and enclosing-allocation failures; their class moves
are not additional progress.

<a id="btf-d93-context-original-pinned-cut-and-validation"></a>
## Original pinned cut and validation

The original `/workspaces/canonical/20261004-f696333e3/` focused 73-root retry
is rebuilt and loaded with the final merged emitter. It remains **73 compiled /
9 accepted, (a)/(b)/(c) 7/20/37**. All 73 input hashes match their captured
sources, and every emitted object is byte-identical to the previous context
candidate. Its absent L1 services remain real failures. The last complete
original 1,031-root census is the earlier **784 compiled / 9 accepted,
classes 24/17/734**, including 711 libbpf BTF-resolution failures; that full
census is not rerun with this rule.

Eleven entry tests pass for both the isolated rule and the final emitter
merged with LK's separately committed private-storage metadata. The new
test-only C++ fixture adds equivalent and conflicting native record names
while preserving original FUNC/argument IDs. It checks context selection,
native pointer/value forwarding through `UINT64_MAX`, actual BPF emission,
entry validation and the unchanged unique-name export path. Nine d93 samples
(all gains and four pointer-return objects) replay byte-identically with the
merged emitter. Failed setup diagnostics are retained alongside the passing
complete runs.

Read-only form audits cover **529 control, 470 candidate and 192 original-cut
functions** across 369 objects: zero callx forms, reserved R11 operands or
invalid terminal forms. The previous thirty form fixes stay at LLVM origins.
All **369 stock loads**, four guest ends and **38 positive admission FDs**
are checked. No load is inferred from an interrupted guest.

<a id="btf-d93-context-identities-and-evidence"></a>
## Identities and evidence

LLVM 18.1.3; frozen M2 C++ plugins and safe orchestration at `bf607796`,
committed entry emitter through `6e39f1eb` for the control and this rule for
the candidate. The same current entry validator is used in both arms.
The merged replay includes LK's private-storage metadata in `48b96e0a`.
M2 repinned to 5ed while this experiment ran; these d93 counts are not a
measurement of that newer cohort.

The unchanged stock checker in Linux 7.1.8 loads both d93 arms as FENTRY
components with the same existing flag `1 << 10`, no attach and no authority
table changes. Original-cut loads use their original flags zero.
d93 image SHA-256:
`05bf894843c1a534de0db38b7e73d3711915f64acc16cd408a678a0a74ce860a`.
Linked IR SHA-256:
`cca1f30af74059d53b4522ca734a1d852a3f34bbb88158ba57406975d8db3293`.
Static libbpf SHA-256:
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.

Raw: `results/v-btf-d93-context-20261005.tar.xz`, containing source units,
compiler snapshots/plugins, object arms, source/hash and byte comparisons,
all four guest wire logs and complete verdicts. Original source units reuse
`results/v-btf-parameter-20261005.tar.xz`; the exact original prior objects
reuse `results/v-btf-context-20261005.tar.xz`. Expanded evidence and owned
build intermediates are deleted after experiments integrity/artifact checks.
The paired native-output control has zero bindings and demonstrates no
composed execution. V composed gain is zero.

**End counts: frozen d93 148 compiled / 17 accepted, (a)/(b)/(c) 22/9/100.
Fresh original focused cut 73/9, classes 7/20/37. Last complete original
cut 784/9, classes 24/17/734, not rerun here. V composed gain 0.**

<a id="btf-definition-nodes"></a>

## Original report: `experiments/v-verifier/BTF-DEFINITION-NODES.md`

<a id="btf-definition-nodes-recovered-definition-parameter-nodes-2026-10-05"></a>
# Recovered definition parameter nodes, 2026-10-05

The C++ BTF pass now keeps a completed definition prototype and its parameter
debug variables consistent. Paired full frozen d93 builds and stock KVM loads
remain **148 compiled / 17 accepted**, classes **(a)/(b)/(c) 22/9/100**, with
no admission gain or loss. V composed gain is zero.

<a id="btf-definition-nodes-observed-compiler-defect-and-repair"></a>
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

<a id="btf-definition-nodes-paired-cohort-evidence"></a>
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

The initial experiments configuration retained a missing finalizer-plugin path.
Those failed setup builds are preserved; both complete arms were rerun after
correcting the path, reusing their build directories. They are not admission
results. Source inspection of the array-index cluster also shows writes that
still need writable authority; no array lowering or enclosing-allocation
cast was added from that diagnostic.

<a id="btf-definition-nodes-identity-and-raw-evidence"></a>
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
The experiments is integrity/hash checked before expanded evidence and owned
build intermediates are removed.

Newer canonical cohorts are not measured here. The original f696 cohort's last
full census remains **784 compiled / 9 accepted, classes 24/17/734**; it is
not rerun with this repair. The last original focused cut was **73/9,
classes 7/20/37**, also not rerun here. Load admission is the measured outcome;
native-output controls with zero bindings provide no composed execution.

**End counts: frozen d93 148 compiled / 17 accepted, (a)/(b)/(c) 22/9/100.
Original last full 784/9, classes 24/17/734, not rerun. V composed gain 0.**

<a id="btf-definition-parameters"></a>

## Original report: `experiments/v-verifier/BTF-DEFINITION-PARAMETERS.md`

<a id="btf-definition-parameters-native-definition-parameters-across-return-packing-2026-10-06"></a>
# Native definition parameters across return packing, 2026-10-06

C++ LLVM/libbpf rule `7895b485` retains native parameter types when internal
dispatch lowering changes only the return ABI. Paired stock KVM loads remain
**790 built / 22 accepted**, classes (a)/(b)/(c) **71/45/652** in both arms.
**Zero additional functions move past load or run composed.** The rule fixes
an observed metadata loss; it does not improve this cohort's execution metric.

<a id="btf-definition-parameters-observed-origin-and-rule"></a>
## Observed origin and rule

The dispatch pass packs a result with an internal status. The arguments and
their original source descriptions remain unchanged, but the whole-function
LLVM signature no longer matches the native BTF prototype. Re-running type
analysis then discarded native parameter facts. LLVM API inspection locates
this loss after dispatch in `__get_file_rcu`, `__page_cache_release` and
`perf_event_mmap`. Candidate inspection confirms that their parameter facts
now survive the later type pass. These are diagnostics, not additional
execution claims.

The shared type pass recovers a definition's parameter contract independently
of its current return. It requires a unique native BTF FUNC with the actual
LLVM function name, an identically named original debug scope, unchanged
parameter count, matching physical argument ABI and matching source parameter
types. Missing source descriptions, declarations, variadic functions,
ambiguous symbols, native signature tags, changed layouts and integer scalar
arguments do not establish this contract. Return facts still require the full
native signature; a status aggregate is not treated as a native pointer return.

The experimental read consumer uses the same parameter analysis. It remains
opt-in and supplies only stock `bpf_rdonly_cast` read authority. Original raw
comparisons, stores and returned values remain. No trusted or writable pointer
authority is inferred. Kernel code, verifier semantics and budgets, and the
upstream classifier are unchanged. There is no source/IR text matching or ELF
rewriting, and no deleted product-path Python generator is restored or called.

<a id="btf-definition-parameters-controlled-cohort-replay"></a>
## Controlled cohort replay

The frozen completed 6531 cohort has **1,006 roots**, rather than the earlier
110-container/67-scalar snapshot. This step freshly builds both arms for its
remaining **41 container / 24 scalar** roots, largest cluster included first.
The other **941 build outcomes / 725 emitted objects** are explicitly reused.
Both arms load all 790 objects afresh; this is not a fresh whole-cohort build.
All restored objects match the preceding recorded hashes.

Both recipes preserve the protected `db39f5fc` pipeline and the same pre-entry
analysis/read passes. The control uses the recorded `84583b2e` type pass and
read consumer after native global lowering; the candidate substitutes only
the new parameter rule in those two passes.

Of 65 inputs, 28 overlap retained source cuts and 37 are newly extracted by
the protected C++ cut. Six fresh overlapping cuts differ byte-for-byte from
their retained inputs: `__task_pid_nr_ns`, `get_work_pool`, `pid_vnr`,
`select_task_rq_fair`, `wq_worker_running` and `wq_worker_sleeping`. The
differences remain uncharacterized. Both arms use the exact same retained 28
inputs and the same fresh 37, so their comparison isolates this rule.
An initial equality assertion failed before compilation; its raw log remains.
The frozen whole-module inventory avoids a redundant inventory parse. Its
65 source cuts and their hashes are explicitly retained in the cited experiments
to preserve this input choice; the large transient whole-module IR is removed.

| Measurement | Control | Candidate |
| --- | ---: | ---: |
| Built / accepted | 790 / 22 | 790 / 22 |
| First classes (a)/(b)/(c) | 71/45/652 | 71/45/652 |
| Container / scalar first failures | 41 / 24 | 41 / 24 |
| Target reads typed / roots with reads | 187 / 27 | 187 / 27 |
| Target functions accepted | 0 / 65 | 0 / 65 |

All 65 pairs have identical executable sections; three have different
non-executable object data. There are no paired verdict or terminal diagnostic
changes. One diagnostic differs from the preceding recorded run in both arms:
`pid_revalidate` reports the same inode −72 access with R7 instead of R9.
The [complete table](../../experiments/v-verifier/btf-definition-parameters-6531-20261006.tsv) retains all
1,006 outcomes and raw terminal messages. Existing residual byte offsets,
unproven scalar storage origins and pointer permissions still require work.

Real composition binds the unchanged 22 admitted objects, exercises **21 clean
providers**, executes **4,534 compiled calls / zero fallbacks**, and finishes
with successful native-equal BusyBox output. `tracefs_d_revalidate` is not
exercised. No changed target runs; the lane's composed gain is zero.

Both instruction audits cover **790 objects / 2,639 functions / 790 published
exits / 50 KOperation sidecars**, with zero indirect-call forms, reserved
register operands or invalid terminals. The legitimate native fatal-bug
no-return terminal retains its native BTF flag. The previous fixes for the
original 30 invalid forms remain at their IR origins; the checker is unchanged.

Nine LLVM API fixtures pass, including changed-return preservation and
idempotence, raw null guards and the exclusions above. Existing pointer and
per-CPU regression suites pass, including 2,000 native join comparisons.
These host checks support the analysis; the execution counts come from KVM.

LLVM **18.1.3**, Linux **7.1.8**, matching runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.
Image SHA-256:
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
All three guests hold the shared KVM lock, use four vCPUs / 2 GiB, reach
`F_GUEST_END`, exit zero and require no console recovery. Four compile workers
are used. Whole-IR preparation/extraction holds the kernel-build lock; no
kernel build or LTO link occurs.

<a id="btf-definition-parameters-evidence-and-disk"></a>
## Evidence and disk

`results/v-defined-args-6531-20261006.tar.gz` contains both effective recipes,
130 newly emitted objects, selected source cuts, pass artifacts/sources,
compiler logs, host diagnostics, all three guest transcripts, complete form
audits and the decision table. Earlier container, enclosing, join and per-CPU
archives provide the 725 reused objects and protected compiler.
Archive: 6,380 files / 107,958,444 bytes; SHA-256:
`6ad83a58919e1f3f82f6068d1627396df7846698147c9f8b0f13ca1f840694ea`. Every file is content-hash checked after packing and
`gzip -t` passes. Completed owned build variants and expanded results are
removed after verification. One active V build root and its 65 source cuts
remain. **End counts: 22 accepted; classes 71/45/652; 21 clean composed;
gain 0.**

<a id="btf-duplicate-containers"></a>

## Original report: `experiments/v-verifier/BTF-DUPLICATE-CONTAINERS.md`

<a id="btf-duplicate-containers-duplicate-native-container-records-2026-10-06"></a>
# Duplicate native container records, 2026-10-06

C++ LLVM/libbpf rule `cdd06953` recovers enclosing read views when multiple
native BTF IDs describe the same complete storage graph. Paired stock KVM
loads remain **790 built / 22 accepted**: **zero additional functions pass
load or run composed**. First-failure classes (a)/(b)/(c) change from
**69/45/654** to **65/45/658**. Four first container errors clear, revealing
later failures; these are not admission gains.

<a id="btf-duplicate-containers-generic-recovery-rule"></a>
## Generic recovery rule

LLVM API inspection found two source-matching BTF records each for
`vm_area_struct` (60614/60615), `task_struct` (56703/56704), `dentry`
(37741/37742) and `inode` (45589/45590). The enclosing-record analysis
previously rejected every second matching ID, even when their native storage
graphs agreed. The source record and member-origin facts consequently could
not produce an enclosing read view.

The analysis now retains the first source-matching ID only if every further
match has the same full native storage graph. The recursive comparison checks
record names, sizes, member names and offsets/bitfields, arrays, integer and
enum descriptions, qualifiers, type tags, callback types and declaration
tags with their component indices. Differing nested layouts or tags remain
ambiguous. Available source layout and tags must still match; source forward
declarations do not justify ignoring differences between complete native
graphs. Function prototypes and pointer facts retain their existing native
identity rules. An initial missing-tag hypothesis was rejected; no missing-tag
relaxation was added.

This is the **experimental opt-in** enclosing-read consumer. The existing
exact embedded-member and accessible-field checks still apply. Stock
`bpf_rdonly_cast` types only the read address; raw guards, stores, returned
values, atomics and volatile semantics are preserved. Storage equality does
not establish allocation provenance, trust, per-CPU authority or writable
ownership. The default recipe, kernel, verifier limits and upstream classifier
are unchanged. No source/IR text matching, ELF rewriting or deleted Python
generator is used.

<a id="btf-duplicate-containers-paired-measurement"></a>
## Paired measurement

The protected completed 6531 cut contains **1,006 roots**. Both arms freshly
compile the **39** remaining container targets from identical retained source
cuts. Their input hashes match the preceding [inlined-parameter replay](#btf-inlined-containers).
The other **967 build outcomes / 751 emitted objects** are explicitly reused;
all restored object hashes match the recorded census. Both arms freshly load
all 790 objects. This is not a fresh whole-cohort build or IR extraction.

Both recipes retain the protected `db39f5fc` pipeline and the same existing
native pointer read consumer. The pre-entry enclosing-read and late type
plugins change together from their recorded implementations to `cdd06953`.

| Measurement | Control | Candidate |
| --- | ---: | ---: |
| Built / accepted | 790 / 22 | 790 / 22 |
| First classes (a)/(b)/(c) | 69/45/654 | 65/45/658 |
| Container / scalar first failures | 39 / 24 | 35 / 24 |
| Container reads typed / target roots with reads | 14 / 5 | 30 / 8 |
| Container views | 20 | 43 |
| Target functions accepted | 0 / 39 | 0 / 39 |

Sixteen additional reads change executable sections in four objects. All
four first container errors clear:

- `dequeue_entities`: the `sched_entity` offset 640 rejection becomes
  `calling kernel function update_curr is not allowed`.
- `remove_entity_load_avg`: negative `sched_entity` offset −108 becomes
  `calling kernel function __update_load_avg_blocked_se is not allowed`.
- `vma_interval_tree_augment_rotate` and `vma_interval_tree_insert_after`:
  the `rb_node` offset 24 read rejection becomes a captured verifier log
  ending at a 64-bit store at offset 24. The unchanged classifier labels
  those terminal messages `other_verifier_or_interleaved`; the captured
  messages alone do not identify a more specific store failure.

No other terminal diagnostic changes. The [complete table](../../experiments/v-verifier/btf-duplicate-containers-6531-20261006.tsv)
retains every build, verdict, class, cluster and raw message. All targets
remain unadmitted. Scalar targets are reused and unchanged this round.

Real composition binds the unchanged 22 admitted objects, exercises **21
clean providers**, executes **4,643 compiled calls / zero fallbacks**, and
finishes with successful native-equal BusyBox output. `tracefs_d_revalidate`
is not exercised. Composed gain is zero.

Both read-only instruction audits cover **790 objects / 2,639 functions /
790 published exits / 50 KOperation sidecars**, with zero indirect calls,
reserved-register operands or invalid terminals. The legitimate native
fatal-bug no-return terminal remains identified by its native BTF flag.
The prior IR-origin fixes for the original 30 invalid forms remain in force.

Host fixtures recover all seven positive reads for exact and recursively
duplicated native records, reject differing nested layouts and declaration
tags, and retain address, guard, store, atomic, volatile, ambiguity, ABI and
idempotence checks. The initial recursive fixture lacked a complete native
record; its failure is retained and the fixture corrected. Nine parameter
regressions, eight pointer-consumer cases and 2,000 native differential
inputs pass. Host checks are diagnostics; execution counts above come from KVM.

LLVM **18.1.3**, Linux **7.1.8**, protected runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.
Image SHA-256:
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
All three guests hold the shared KVM lock, use four vCPUs / 2 GiB, reach
`F_GUEST_END`, exit zero and require no console recovery. At most four compile
workers are used; no kernel build, LTO link or whole-IR extraction occurs.

<a id="btf-duplicate-containers-raw-evidence-and-disk"></a>
## Raw evidence and disk

`results/v-duplicate-containers-6531-20261006.tar.gz` contains effective
recipes, 78 newly emitted objects, pass artifacts/sources, compiler logs,
host tests and origin diagnostics, all three guest transcripts, form audits
and the complete table. Earlier V archives supply reused objects, the
protected compiler and exact source cuts; this experiments retains their hashes
instead of duplicating IR. Archive: **3,614 files / 23,876,696 bytes**;
SHA-256:
`9d2d8fe95f1d1ce9ac2b502b4e7727a4d5cf22bf27bdc7310a6f1c9fa8e95429`.
Every file is content-hash checked after packing and `gzip -t` passes.
Completed owned variants and expanded results are removed. One active V
build root (153 MiB) and the 65 retained source cuts remain.

**End counts: 22 accepted; classes 65/45/658; 21 clean composed; gain 0.**

<a id="btf-enclosing-reads"></a>

## Original report: `experiments/v-verifier/BTF-ENCLOSING-READS.md`

<a id="btf-enclosing-reads-enclosing-record-read-recovery-2026-10-06"></a>
# Enclosing-record read recovery, 2026-10-06

The experimental C++ LLVM pass `4273e859` recovers 38 enclosing-record
read addresses in 14 residual container roots. Fresh stock KVM still accepts
**22/790 built functions**: **zero new roots move past load**. First-failure
classes (a)/(b)/(c) change **135/43/590 → 126/43/599**. Ten first container
errors clear, revealing other failures. This is diagnostic progress with
**zero admission or composed gain**; the default compiler recipe is unchanged.

<a id="btf-enclosing-reads-rule-and-scope"></a>
## Rule and scope

`ebpfos-btf-container-reads` consumes source LLVM debug types and the matching
image's BTF through libbpf. It matches complete enclosing records while
allowing nested source forward declarations, retains qualifiers and type
tags, and rejects ambiguous native parents. Duplicate child BTF IDs require
equal full native storage graphs. A local source pointer view must refer to
a real embedded, by-value struct at the recovered constant displacement.
Pointer fields, unions and arrays do not establish an enclosing relationship.

LLVM optimization sometimes represents the view only as a debug expression.
The pass uses LLVM's expression and address APIs, including full-width
pointer/integer conversions. It excludes narrowing, variable displacement,
fragments and dereferencing expressions. The actual `mount` and
`anon_vma_chain` conversions both recover a **−32** parent-base displacement.
The previous linkage report's zero-offset mount description is corrected.

For an eligible scalar or pointer load of at most eight bytes, the pass
calls the existing stock `bpf_rdonly_cast` on the enclosing base and uses
the recovered field address only for that load. The original byte address
is preserved. Existing valid child reads, raw comparisons, returned and
stored values, stores and atomics are left intact. Conflicting enclosing
views are skipped. There is no new trusted, writable or per-CPU authority,
kernel change, checker change, budget change or post-codegen rewriting.
The checker still rejects resulting untrusted pointer uses where required.

<a id="btf-enclosing-reads-matching-image-measurement"></a>
## Matching-image measurement

This round uses the completed **1,006-root 6531 cohort** and compiler recipe
`db39f5fc` plus linkage correction `8de8e4de`. Durable runtime:
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.
Linux **7.1.8**, LLVM **18.1.3**; image SHA-256
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
The coordinator's earlier 110 container / 67 scalar snapshot differs from
this completed cohort: after the previous linkage correction it has
47 container / 83 scalar first failures.

All **47 residual container roots are freshly compiled**, all succeed,
and all **790 emitted objects are freshly loaded in KVM**. The other 959
build outcomes are explicitly reused, including 743 exact recorded objects.
This is not a fresh full-cohort compilation or a fresh paired control guest.
The candidate appends only the experimental enclosing-read pass after the
protected recipe's pre-entry type recovery; the existing type plugin is
unchanged. Four compiler workers are used. Both guests hold the shared KVM
lock, use four vCPUs and 2 GiB, complete `F_GUEST_END`, exit zero, and need
no console recovery. No kernel build or LTO link is performed.

Fourteen candidate objects change executable sections. The other 33 remain
identical there. Exactly ten load diagnostics change, all in the target set;
all admitted objects remain unchanged. The 47 targets admit **0**, with
classes **38/0/9**. Ten clear the first container error: five reach native
kfunc permissions, two expose untrusted-to-per-CPU pointer arguments, two
end on store instructions and one reaches a scalar dereference. These raw
terminal diagnostics are retained; the unchanged decision-table taxonomy
classifies per-CPU trust failures and printed stores as class (c).
The remaining first failures include **37 container and 84 scalar** rows.

Composition loads and binds **22**, exercises/runs **20**, and performs
**1,977 compiled calls / zero fallbacks**. BusyBox succeeds with output equal
to native. `kernfs_active` and `tracefs_d_revalidate` receive no calls in this
run. The previous run exercised 21; these are observed workload counts, not
a compiler admission regression. Every composed provider uses an unchanged
control object. No generated enclosing-read instruction runs in this guest.

<a id="btf-enclosing-reads-validation-and-evidence"></a>
## Validation and evidence

Host tests cover five positive reads (negative offset, first member, guarded,
integer-carried and volatile), one conflicting view, invalid helper ABI and
tags, wrong/ambiguous parent layouts, scalar origin, narrowing, variable/wrong
offsets, unchanged stores/atomics/raw comparisons, exact load addresses,
idempotence and **2,000 native differential inputs**, including the original
null guard. Existing type/ABI tests pass. These are host diagnostics, not
KVM execution evidence for candidate functions.

```
python3 tools/componentizer/test_btf_container.py \
  --plugin .build/v-container-6531/container-reads.so \
  --types .build/v-container-6531/btf-types.so
python3 tools/componentizer/test_btf_types.py \
  --plugin .build/v-container-6531/btf-types.so \
  --abi-plugin .build/v-container-6531/compiler/abi.so
```

Read-only audits cover **790 objects / 2,639 functions / 790 published
exits / 50 KOperation sidecars**, with zero indirect-call forms, reserved
register operands or invalid terminals. The legitimate fatal terminal's
native FUNC ID 33152 has actual sorted registration flags 131072
(`KF_NORETURN`). The original 30 form fixes remain at their LLVM origins;
see [the ABI/form report](#abi-type-propagation).

Raw: `results/v-enclosing-6531-20261006.tar.gz`, with new objects, compiler
snapshots, recipes, host tests, comparisons, raw wire and decoded KVM logs,
entry reports, sorted native flags and form audits. Reused exact objects are
reconstructed from `results/v-container-6531-20261006.tar.gz` (original object
experiments overlaid with its 120 candidates), then these 47 candidates.
Four focused diagnostic IR files are retained: source and rewritten
`probe/11845-8.bc`, `probe/13687-8.bc`, `probe/11845-container.bc`, and
`probe/13687-container.bc`. Large linked IR and kernel images stay canonical.
No removed Python generator is restored or called; retained Python only
orchestrates, tests or reads evidence. Completed owned outputs are archived
and removed after experiments content/hash verification. The
[complete 1,006-row table](../../experiments/v-verifier/btf-enclosing-6531-20261006.tsv) distinguishes
fresh and reused outcomes.

Archive: **16,056,211 bytes / 2,864 content-checked files**, SHA-256
`c366e58feba76381392af98d79a41ec38c4190db0323b4e895efcbb3cf963179`.

**End counts: 22 accepted / 790 built; classes 126/43/599;
20 clean composed; V admission/composed gain 0.**

<a id="btf-global-imports"></a>

## Original report: `experiments/v-verifier/BTF-GLOBAL-IMPORTS.md`

<a id="btf-global-imports-native-pointer-global-btf-recovery-2026-10-05"></a>
# Native pointer-global BTF recovery, 2026-10-05

The C++ type pass recovers pointer-valued native externs from the matching
image's BTF VAR. On the frozen matching 12cafe cohort, both arms compile
**145/1,004** and the unchanged stock verifier accepts **22**, with rejection
classes **(a)/(b)/(c) 27/17/79**. A separate 29-function native-import
diagnostic gets past all original pointer-global type mismatches but accepts
**0/29**, classes **1/1/27**. V composed gain is **zero**.

<a id="btf-global-imports-observed-loss-and-compiler-rule"></a>
## Observed loss and compiler rule

The runtime-pointer lowering introduces `.ksyms` extern declarations with
pointer storage and a `void *` debug fallback. LLVM faithfully emits that
fallback into BTF. Stock libbpf rejects its mismatch with native VARs such
as `__names_cache`, slab-cache pointers and `cdev_map` before verification.
This is lost source type information, distinct from a scalar value without
native pointer authority.

The generic rule in [btf_type_pass.cpp](../../tools/componentizer/btf_type_pass.cpp)
requires an external declaration in `.ksyms`, a unique actual native VAR,
native pointer type and matching LLVM storage ABI/address space. It imports
ordinary LLVM debug types through libbpf's C API. Precise source descriptions
are retained. Scalar storage, component-owned definitions, ambiguous VARs
and unsupported VAR declaration tags are skipped.

Full native graph recovery is attempted first. Where an unsupported
annotation deep in an unrelated pointee prevents that import, the existing
declaration importer preserves the complete outer record and stops at
stored pointers with ordinary incomplete nested records. It retains field
offsets, qualifiers and supported explicit tags; it never emits a complete
nested record after dropping its unsupported member annotation. Repeated
recovery checks that imported graph against the same native VAR.

Source scopes, names, locations, alignment, declaration annotations and
expressions survive replacement. A real captured `free_fs_struct` module
also exposes a source extern whose compile unit is absent from
`llvm.dbg.cu`. Making its typed description reachable caused LLVM to discard
all debug info, including BTF. Recovery now retains that actual source CU
as a module root, preserving its original scope. The raw `cu-regression/`
contains the cited 480 KiB input, both plugin identities and a replay:
the earlier candidate produces `DICompileUnit not listed in llvm.dbg.cu`
when read back; the final candidate has no warning. The same defect in
`copy_fs_struct` and `put_files_struct` is checked by their complete final
builds and stock KVM loads. The temporary ABI-scope and file-scope trials
are abandoned; no ABI pass change is included.

The matching VAR facts also feed existing pointer-load and field analysis.
They describe layout, not ownership, allocation bounds or pointer trust.
There is no cast granting access to an unproved enclosing allocation.
No kernel code, checker, budgets, source/IR text generator or ELF rewriting
is changed. Python is used only for tests, orchestration and reporting.
No deleted Python generator is restored, copied or called.

<a id="btf-global-imports-matching-source-paired-evidence"></a>
## Matching-source paired evidence

The frozen 12cafe C++ recipe retains native-import authority checks. Its cut
provides 180 source units and stops 824 functions at unavailable imports.
Both arms have the same 17 codegen, 17 entry and one lowering failure.
The BTF pass is the only arm difference. Five objects change BTF; all
145 pairs have identical executable sections. All acceptance verdicts and
terminal diagnostics are unchanged.

The 29-function diagnostic is deliberately separate: C++ source cutting
retains native calls so that their VAR descriptions can reach the stock
checker. It omits the extraction authority filter, changes no load flags
or verifier permission, and is not an authorized composed cohort.

| Matching 12cafe variant | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Authorized full control | 145 | 22 | 27 | 17 | 79 |
| Authorized full recovery | 145 | 22 | 27 | 17 | 79 |
| Pointer-global diagnostic control | 29 | 0 | 0 | 0 | 29 |
| Pointer-global diagnostic recovery | 29 | 0 | 1 | 1 | 27 |

All 29 diagnostic pairs have identical executable sections and changed BTF.
Their next failures are 20 denied native kfunc calls, five other/interleaved
verifier diagnostics (atomic operations, writes and recursion), a missing
next VAR `alloc_empty_file.old_max`, the unsupported variadic `panic` ABI,
one readonly write and one `inode` negative offset requiring the enclosing
allocation. None retains an original incompatible pointer-global error,
and none loses BTF. These are real remaining failures, not admissions.

Both variants use actual emitted objects in four-vCPU KVM, Linux 7.1.8,
Clang/LLVM 18.1.3 and the recorded static libbpf `cc0b1e61` build. Image:
`7a14e15f2ffdb83c5cb6269e3e93846a417c34c48796103d0cf4f04b75d4007f`.
Linked IR:
`0bee9d191fa78151bbcc5f7594058f8df4d7852d2d6185bc334f951ae9d0b5c9`.
The control type-pass source SHA-256 is
`e5c26261fecb13c9f3687fc2889015914c29c366dc4415c76bfead883034a328`.
Frozen compiler sources/plugins, recipe and final hashes are in the raw
experiments. This cohort does not replace the original 1,031-function pin.

<a id="btf-global-imports-original-pinned-cohort"></a>
## Original pinned cohort

The original f696 C++ recipe is rebuilt from its 1,031 captured native-cut
source units with only the current type pass substituted. Its older entry
rule is retained because this image lacks the newer checked-context result
services. Removed Python generators are neither restored nor invoked;
the comparison is against the recorded full results. This original-pin
comparison includes intervening C++ type-pass fixes; the isolated paired
VAR-recovery comparison is the 12cafe experiment above. The captured cuts
are also retained in the earlier cited
`results/v-btf-parameter-20261005.tar.xz`; this run records all 1,031 input
hashes and does not duplicate those large inputs.

The final ordinary FENTRY KVM reload accepts **9/784**, unchanged from the
recorded last full result, with **(a)/(b)/(c) 24/17/734**. All 1,031
compiler-stage outcomes and all 784 acceptance verdicts agree with the
recorded table. The 711 pre-verifier BTF-resolution failures remain.
The original form audit covers **784 objects / 2,893 functions** and
confirms all **784 published entries end in exits**. Its image SHA-256 is
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
linked IR SHA-256 is
`c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`.

The initial reload accidentally requested the newer L1 component flag,
which f696 does not support. All 784 loads and zero admissions from that
unsupported-flag trial remain in the raw experiments. The final reload uses
the recorded ordinary FENTRY flags, with no attach. This corrects the
measurement configuration, not the verifier.

Against the archived last full nine-admission producer, 357 objects change
bytes and 339 change BTF. Five executable layouts change: `complete_walk`,
`serial8250_default_handle_irq`, `serial8250_handle_irq_locked`,
`serial8250_modem_status`, `serial8250_start_tx`. These are exactly the five
large-closure variations already reproduced with the old rule in
[BTF-SOURCE-GLOBALS.md](#btf-source-globals); each still stops before
verification at missing `bpf_ebpfos_component_fault`. This is not a full
byte-identity claim. The isolated current-cohort pairs above do have
identical executable bytes.

The original 30 invalid instruction-form repairs remain at LLVM IR origins:
whole-LTO callback discovery before cutting, defined-call/static-stack
lowering and prologue alloca placement. Current full and diagnostic form
audits find no indirect callx, reserved R11 operands or invalid terminal
exit/jump forms. All published program entries end in actual exits;
private `.text` functions may jump back to their own return blocks. No final exit or instruction is patched into an ELF object.

<a id="btf-global-imports-tests-composition-and-retained-evidence"></a>
## Tests, composition and retained evidence

The new [regression](../../tools/componentizer/test_btf_globals.py) constructs
lost extern descriptions with LLVM APIs and compares actual emitted BTF
against native VAR graphs through libbpf. The old committed pass fails
`global type differs from native VAR: native_pointer`; recovery passes.
The fixture checks qualifiers, source declaration annotations, nested type
tags, complete outer records, incomplete nested pointer targets, missing
descriptions, ambiguous VARs, incompatible scalar storage, untouched
component state, executable-byte equality and repeat-pass idempotence.
Existing type recovery, import/definition and eight source-record cases pass.
Host fixtures do not establish kernel admission or execution.

The final current candidate's 22 admitted objects are also offered to the
standard composer in real KVM. The guest ends with
`composition devices/manifest: No such file or directory` and
`COMPOSED_GUEST_EXIT 1`; the harness reports missing load verdicts.
No binding or composed function execution is measured. The pinned image
does not provide the composition prerequisites used by this harness.
Zero-bound native controls are not composed equality evidence. Arena
compatibility isolation is not verification.

Raw evidence: `results/v-btf-global-imports-20261005.tar.gz`
(297,966,459 bytes; SHA-256
`66747a37a657abf40d3d6169567951494bda7a024af29e5f412c921e24cbe39f`),
including final
objects, all compiler failures, frozen C++ producers, test results, complete
comparison, stock-load wire/decoded logs, form audits, composition failure
and explicitly cited CU regression IR. Completed trials are separately
compressed inside it, with verified content hashes. Unused owned build
directories and duplicate archives were removed before builds; one directory
per active variant was reused. Final compression is integrity/hash checked
before expanded evidence and owned intermediates are removed. The final
shared-disk reading is 77% used; no other lane's files were removed.

The [complete comparison](../../experiments/v-verifier/btf-global-imports-20261005.tsv) has 2,064 rows:
1,031 original, 1,004 frozen matching 12cafe and 29 diagnostic roots.
No newer repin is claimed.

**End counts: original 784 compiled / 9 accepted, (a)/(b)/(c) 24/17/734;
frozen matching 12cafe 145/22, classes 27/17/79; pointer-global diagnostic
29/0, classes 1/1/27. No new admission or composed gain.**

<a id="btf-graph-recovery"></a>

## Original report: `experiments/v-verifier/BTF-GRAPH-RECOVERY.md`

<a id="btf-graph-recovery-native-btf-graph-recovery-2026-10-05"></a>
# Native BTF graph recovery, 2026-10-05

The C++ `ebpfos-btf-types` pass now compares native import descriptions with
the matching BTF graph, rather than checking only whether a pointee exists.
Wrong pointees, lost qualifiers, incomplete records and missing pointer tags
can recover the native prototype after the actual symbol and LLVM ABI match.
Definitions retain their source prototypes. Tagged source pointers can also
seed the existing value/field analysis; unknown tags do not establish types.

The cohort repeat exposed two importer bugs. Initially empty debug records
could merge before their different members were populated. Each native record
now has a distinct LLVM debug node. Recursive callback prototypes also need a
temporary node before importing their parameters: without it, a callback could
become `void *` through a cycle. The importer now caches that temporary and
propagates unsupported graph members through already cached nodes. Callback
parameter names do not distinguish C function types. Graph comparisons share
visited pairs, preventing the exponential traversal observed in an abandoned
repeat attempt.

<a id="btf-graph-recovery-verification"></a>
## Verification

Both retained tests pass:

```sh
tools/componentizer/build-btf-types.sh .build/v-btf-types
python3 tools/componentizer/test_btf_types.py --plugin .build/v-btf-types/btf-types.so
python3 tools/componentizer/test_btf_imports.py --plugin .build/v-btf-types/btf-types.so
```

They inspect real emitted BTF for wrong pointees, qualifiers, tags, enums,
arrays, callbacks, a typedef/callback cycle, and two same-name recursive
records from separate native translation units. They also check repeated-pass
stability, byte-identical executable sections, actual ABI frames, and rejection
of an unsupported declaration-tag graph reached through a cached record.
Test Python orchestrates compilers and reads results; LLVM APIs perform fixture
IR changes. No removed Python generator was restored or invoked.

<a id="btf-graph-recovery-matching-image-measurement"></a>
## Matching-image measurement

The input is the same retained cut bitcode used by
[the preceding run](#btf-import-prototypes), compared against its recorded
candidate objects and guest results. There are 100 captured modules from the
101 class (a) roots; `proc_self_get_link` has no captured module. This is a
diagnostic replay of historical compiler inputs, not a fresh unified build.
The retained C++ planner `dfb3b868` removes native fentry instrumentation before
type recovery and ordinary LLVM BPF codegen.

| Result | Recorded candidate | Final candidate |
| --- | ---: | ---: |
| Compiled | 100 | 100 |
| Stock-verifier admissions | 0 | 0 |
| Class (a) | 21 | 21 |
| Class (b) | 37 | 37 |
| Class (c) | 42 | 42 |

The largest original scalar-dereference cluster has 78 captured/compiled
modules, zero admissions, and **14/32/32 (a)/(b)/(c)**; its 79th root is the
absent input. The [per-root table](../../experiments/v-verifier/btf-graph-recovery-20261005.tsv) retains
both runs' terminal messages.

The pass restores **33 import prototypes across 17 modules** and changes BTF
in **13 objects**. It records 566 pointer descriptions, 27 integer-carried
descriptions, 413 exact field accesses and two container relations. All 100
executable sections remain byte-identical to the recorded candidate. Every
module verifies on a second pass, with zero additional prototype recovery.
A final compiler replay reproduces every loaded candidate object section,
including BTF. Its binary audit covers 124 function symbols and finds zero
callx, R11 operands or invalid terminal forms. This audit does not establish
admission for programs rejected earlier by the loader or verifier.

Three real four-vCPU KVM batches load all 100 final candidates. All cases and
`F_GUEST_END` complete. Each harness returns 1 because the pinned guest exit
helper fails `ioperm` and QEMU returns 0; raw status and logs are retained.
An earlier 22-prototype variant was loaded in three additional batches with
the same 0 admissions and 21/37/42 classes. Its failed repeat check caused it
to be replaced. Those intermediate logs also retain a missing optional host
decoder error; the driver decoded their complete wire logs independently.
Only the final, repeat-stable version is the committed result.

LLVM/Clang: **18.1.3**. Stock guest: **Linux 7.1.8**, four CPUs, KVM.
Matching image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Frozen guest libbpf SHA-256:
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
The checker and its limits are unchanged.

Raw source/compiler snapshots, input bitcode, objects, compiler reports,
repeat checks, form audit and wire/decoded guest logs:
`results/v-btf-pointees-20261005.tar.gz`. One build directory was reused;
disposable guest filesystems and completed bitcode outputs were removed.

Recovered descriptions still supply no allocation bounds, ownership, pointer
trust or verifier provenance. The value/access metadata has no refinement
consumer, and this pass remains optional. Kernel-global/per-CPU addresses and
container bounds remain unresolved. The original 30 form repairs remain an
IR-origin compiler result, with zero admissions; this step changes no emitted
instruction forms.

**End counts: focused 100 compiled / 0 accepted; (a)/(b)/(c) 21/37/42.
Historical frozen cut census remains 892 compiled / 222 accepted, with
101/57/512 rejection classes; it was not reloaded here. V composed gain: 0.
Unified direct-entry admission and composed counts remain unmeasured.**

<a id="btf-import-prototypes"></a>

## Original report: `experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md`

<a id="btf-import-prototypes-native-import-prototype-recovery-and-direct-llvm-retry-2026-10-05"></a>
# Native import prototype recovery and direct LLVM retry (2026-10-05)

The C++ BTF pass now restores native import declaration prototypes when they
are absent or contain erased pointer pointees or missing pointer type tags.
It matches the actual ELF symbol and checks the entire actual LLVM ABI against
the unique matching-image BTF function. Precise imports and all existing
definition prototypes remain intact. Unsupported declaration tags still
prevent import; no scalar is asserted to be a trusted pointer, no source
instruction changes, and no verifier or loader/checker changes are made.

The new regression simulates the compiler's generic scalar/`void *` fallback
with LLVM APIs. Three erased declarations recover their recursive native
pointees, const qualifier and pointer tag in actual LLVM-emitted BTF. With
one ABI mismatch, only the other two recover. Fully stripped prototypes also
recover, and an ordinary declaration with an omitted pointer tag recovers
that tag. A repeated pass changes no prototype/BTF; executable bytes remain
identical. The definition/frame regression also passes.

The earlier pointer-tag fixture attached the attribute after `*`, where Clang
silently ignored it. The fixture now attaches it to the pointee type and
asserts a real `BTF_KIND_TYPE_TAG` exists before testing recovery. This closes
a missing assertion in the earlier report's tag coverage. The correct placement
is described in [Clang's attribute reference](https://clang.llvm.org/docs/AttributeReference.html#btf-type-tag).
An initial annotation iterator hit LLVM's typed-array assertion; raw metadata
operand traversal fixes that failure and the tagged repeated-pass regression
now exercises it. Failed diagnostics are retained with the raw run.

<a id="btf-import-prototypes-same-input-cut-measurement"></a>
## Same-input cut measurement

Inputs are the same 100 captured typed-entry IR modules for all 101 class (a)
roots of the pinned 1,031-function BusyBox cohort. The absent input remains
`proc_self_get_link`, whose preceding pipeline failed on a memory intrinsic.
This is a diagnostic retry on frozen IR, not a fresh unified product build.

The committed planner fix `dfb3b868` removes native `fentry-call` attributes
at LLVM IR retargeting. Applying that compiler to these exact modules removes
all 23 prior `FENTRY_CALL` object-writer failures: direct BPF object codegen
is now **100/100** in both control and candidate, versus 77 in the preceding
trial. No assembly or ELF rewrite is used. This compilation gain belongs to
the planner fix, not V's import recovery. Frozen source and header snapshots
of that commit were built in V's reused build directory.

| Variant after committed retargeting | Compiled | KVM admitted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Captured IR control | 100 | 0 | 21 | 37 | 42 |
| C++ BTF recovery including imports | 100 | 0 | 21 | 37 | 42 |

All 100 executable section comparisons agree, and every terminal decision
class agrees. There are no erased/missing eligible native import prototypes
in these modules, so the new import behavior changes zero cohort signatures.
The recovered value/access counts remain 572 pointer descriptions, 27 integer
descriptions, 416 field accesses and two container relations. The largest
79-root scalar-dereference cluster compiles **78**, admits **0**, and ends at
**14/32/32 (a)/(b)/(c)** plus the absent input. Layout descriptions alone do
not establish native pointer identity or authority.

One object's BTF differs (`shmem_fault`, 5894) under the descriptive pass,
as in the previous type/frame trials; its executable bytes and KVM decision
are unchanged. A final replay with the final candidate source produces
all 100 candidate object sections identically, including BTF. The binary
instruction/symbol audit finds **124 emitted functions, zero callx, zero R11
register uses, and zero invalid terminal exit/jump forms**. This is an emitted
form audit, not admission of a function rejected earlier by the loader.
The original 30 invalid-form roots' compiler-origin fixes remain recorded in
[the ABI report](#abi-type-propagation).

An additional caller-context trial changed zero functions: eligible private
bodies were already local or inlined. Its three KVM batches also give
100 compiled, zero admitted, 21/37/42 classes. That ineffective pass was
removed from product code before committing. Its diagnostics are retained.

The control/candidate complete six four-vCPU KVM batches (three each), plus
three for the discarded no-op trial. Each case completes before
`F_GUEST_END`; the pinned exit helper's `ioperm` failure and init panic remain
in the wire log. The host monitor terminates the completed guest and records
the nonzero harness status. Loader/verifier logs are gzip transported and
decoded without truncation. One initial retarget invocation omitted the
required source table; the setup failure is retained and all final compiler
attempts include the canonical table.

Clang/LLVM 18.1.3, matching-image Linux 7.1.8 and frozen libbpf `cc0b1e61...`
are unchanged. Image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Raw evidence: `results/v-btf-imports-20261005.tar.gz`; per-root decisions:
[comparison table](../../experiments/v-verifier/btf-import-prototypes-20261005.tsv).

No rejected object replaces the accumulated selection. No composed BusyBox
run or gain is claimed; arena scratch provides isolation, not verification.
The new unified product pipeline's end-to-end running/admitted result is
still unmeasured by M2. These retries are historical cut diagnostics.
**End counts: 100 compiled / 0 admitted; (a)/(b)/(c) 21/37/42, one absent
input. Frozen accumulated cut selection remains 892 compiled / 222 admitted;
(a)/(b)/(c) 101/57/512. V adds 0 composed functions.**

<a id="btf-incomplete-graphs"></a>

## Original report: `experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md`

<a id="btf-incomplete-graphs-incomplete-native-parameter-graphs-2026-10-05"></a>
# Incomplete native parameter graphs, 2026-10-05

Three C++ recovery candidates each compile **150** captured cut functions and
admit **seven** in KVM. The broadest candidate reduces first class (a) failures
from **77 to 46**, but adds no admissions. The candidates are reverted because
they do not increase admission coverage. The retained compiler remains
`46662a6d`: **150 compiled / 7 accepted**, classes **77/10/56 (a)/(b)/(c)**.
No composed execution was measured.

<a id="btf-incomplete-graphs-lost-descriptions-and-candidates"></a>
## Lost descriptions and candidates

The LLVM API diagnostic finds source forward declarations where the native
function's BTF describes complete records, missing pointer type tags, and
unsized arrays represented differently. LLVM describes C flexible arrays
with zero storage and a constant subrange count of -1; BTF uses zero elements.
The existing complete-graph comparison rejects that representation difference.

All candidates use libbpf's C BTF API and normal LLVM debug descriptions:

1. Permit consistent nested forward declarations when matching a resolved
   native function parameter. Standalone source-value matching stays strict.
   The generated parameter's outer record must remain complete and named.
2. Complete the generated entry's parameter graph from the native prototype,
   including absent pointer tags. Existing fields, qualifiers and explicit
   tags must agree; incompatible or unsupported graphs are skipped. Original
   source function scopes and casts remain intact. LLVM emits the completed
   BTF and standard `arg:untrusted` parameter contract.
3. Normalize zero-storage, count -1 arrays to BTF zero elements in graph
   comparisons. Dynamic bounds and other negative counts remain unsupported.
   No flexible-array element allocation bounds are inferred.

The first candidate annotates one additional parameter, `update_vsyscall`,
and the second completes its graph. Both retain the existing readonly
rejection. Array normalization expands the third candidate to **121 parameter
contracts in 94 post-dispatch modules**, including **57 completed prototypes**.
Codegen retains **104 contracts in 81 objects**, versus 45 in 34 baseline
objects. BTF changes in 49 emitted objects; every executable section remains
identical to its recorded baseline.

<a id="btf-incomplete-graphs-kvm-result"></a>
## KVM result

| Variant | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recorded retained compiler | 150 | 7 | 77 | 10 | 56 |
| Nested forward matching | 150 | 7 | 77 | 10 | 56 |
| Native entry prototype completion | 150 | 7 | 77 | 10 | 56 |
| Completion plus flexible-array normalization | 150 | 7 | 46 | 17 | 80 |

The broader candidate changes 32 terminal diagnostics:

- Twenty functions encounter ambiguous native record names in stock global-call BTF
  resolution, including `dentry`, `inode`, `page` and `vm_area_struct`.
  Selecting an exact native FUNC and parameter type in the compiler does
  not make the checker's name-based native record candidate set unique.
- Seven expose readonly writes or unbounded pointer arithmetic.
- Four expose remaining pointer/call contracts in the per-CPU bitmap helpers.
- `insert_vmap_area` reaches the negative enclosing-record offset from its
  `rb_node` argument. Its first failure remains class (a).

All seven baseline admissions remain accepted. No verifier or kernel changes,
budget increases, alternative checker, executable rewriting or source
rewrites are involved. A smaller type-failure class is not credited as
execution or admission progress.

The [1,031-row comparison](../../experiments/v-verifier/btf-incomplete-graphs-20261005.tsv) retains earlier
compiler exclusions: **843 extract, 14 entry, 24 codegen** in every arm.
These are the same 188 captured source units as the preceding
[global-call experiment](#btf-call-types), originally cut with RAW_TRACEPOINT
import authority and loaded with a TRACING typed-export carrier. This is
neither a fresh TRACING authority cut nor the current unified BusyBox census.
Of the originally requested class (a) rows, 18 build, 57 stop at extraction,
three at entry and one at codegen; six of those 18 change diagnostics and none
gain admission. The historical diagnostic 892/222 census is not augmented.

<a id="btf-incomplete-graphs-verification-and-evidence"></a>
## Verification and evidence

Each candidate loads all 150 objects in four real four-vCPU KVM batches:
**450 complete loads**. Every case-end and guest-end marker is present; each
accepted case has a real program FD. The same unchanged C loader and reporting
classifier are used throughout, with ordinary libbpf loads and no L1 flags.
The 150-object, **551-function** audit finds zero callx, R11 operands or invalid
terminal forms. The previous 30 IR-origin form repairs remain in place.

Seven candidate pipeline tests and eleven source-record cases pass. Tests
check ordinary emitted BTF for completed nested records and pointer tags,
conflicting graphs/tags, idempotence and absence of inferred array bounds.
Native BTF and import tests also pass. Early fixture failures are retained:
Clang emitted a forward declaration in the purported complete native fixture;
an auxiliary native function makes the tested record complete.

After reverting, all 150 rebuilt objects are byte-identical to the recorded
baseline, and the five retained pipeline tests pass. The reverted compiler
source also matches its recorded baseline exactly; no additional KVM reload
is claimed for those identical objects.

An initial harness attempt staged no objects and consequently loaded no
programs. Its four empty guest launches and erroneous parsed diagnostics are
preserved separately and excluded from the load counts. The orchestration
now checks that selected objects exist and that every expected case completes.

Compiler inputs remain the frozen base passes `f2e5abd4`, orchestrator
`f0c2ba5e`, and publisher with the `.text` fix subsequently committed as
`fbf1d53a`. The retained BTF pass is `46662a6d`. Candidate source, final plugin,
forward-only plugin, emitted objects, tests, captured inputs and guest output
are archived at `results/v-btf-incomplete-20261005.tar.gz`. The intermediate
completion-only binary was not separately retained; its objects, compiler
logs and guest output are retained. Removed generators were never restored
or invoked; all 82 deleted paths remain absent.

LLVM/Clang 18.1.3; pinned stock Linux 7.1.8; guest libbpf experiments
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
Matching image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
The pinned exit helper still fails `ioperm`; raw harness statuses are retained.

**End counts: retained captured cut 150 compiled / 7 accepted, classes
(a)/(b)/(c) 77/10/56. Reverted broad candidate: 150 / 7, classes 46/17/80.
Composed execution unmeasured; V composed gain 0.**

<a id="btf-inlined-containers"></a>

## Original report: `experiments/v-verifier/BTF-INLINED-CONTAINERS.md`

<a id="btf-inlined-containers-inlined-parameter-container-views-2026-10-06"></a>
# Inlined parameter container views, 2026-10-06

C++ LLVM/libbpf rule `e0b6ed10` recovers enclosing read views retained only
in an inlined callee's source parameters. Paired stock KVM loads remain
**790 built / 22 accepted**: **zero additional functions pass load or run
composed**. Candidate first-failure classes (a)/(b)/(c) are **69/45/654**,
versus **71/45/652** for the control. Two first container failures clear;
their next failures remain visible and are not admission gains.

<a id="btf-inlined-containers-generic-rule-and-observed-origin"></a>
## Generic rule and observed origin

The enclosing-read pass previously excluded every source parameter from
its debug-value analysis. After LLVM inlining, a callee's parameter is a
local view in the containing definition. Optimization can preserve the
container conversion only in that parameter's constant debug expression.
Excluding it loses source type information that still exists in LLVM and BTF.

LLVM API inspection of `mnt_put_write_access` shows its own parameter as
`arg=1, inlined=0`, and the enclosing `mount` view as `arg=1, inlined=1`,
with `DW_OP_constu 32, DW_OP_minus, DW_OP_stack_value`. The read at child
offset 56 is at parent offset 88 after the −32 container conversion.
An initial TBAA investigation found no alias metadata on the inspected kernel
loads; no TBAA recovery rule was added.

The pass now considers a parameter view only when LLVM records an inlined
location and its source subprogram differs from the current definition's.
The definition's own parameter descriptions remain excluded. All existing
conditions remain: a complete uniquely matched enclosing BTF record, exact
available source layout/qualifiers/tags, a known native member origin,
constant offset, an actual embedded-record relation and an exact accessible
field. Ambiguous views, unsupported expressions, scalar roots, narrowing,
variable offsets, atomics and invalid embedding remain excluded.

This is still the **experimental opt-in** read consumer. It types only the
dereference address through stock `bpf_rdonly_cast`, preserving raw guards,
stores and returned values. It supplies untrusted read authority, not
per-CPU provenance, trusted references or writable ownership. Kernel code,
verifier semantics/limits and the upstream classifier are unchanged. No
source/IR text matching, ELF rewriting or deleted Python generator is used.

<a id="btf-inlined-containers-paired-measurement"></a>
## Paired measurement

The protected completed 6531 cut contains **1,006 roots**, rather than the
earlier container/scalar snapshot. Both arms freshly compile all **41**
residual container roots from identical retained source cuts. All selected
input hashes match the preceding [parameter replay](#btf-definition-parameters).
The other **965 build outcomes / 749 emitted objects** are explicitly reused;
all restored hashes match the recorded census. Both arms freshly load all
790 objects. This is not a fresh whole-cohort build or a new extraction.

Both recipes retain the protected `db39f5fc` pipeline, `7895b485` late type
analysis and the existing native pointer read consumer. Only the pre-entry
enclosing-read plugin changes, from the recorded `4273e859` implementation
to the inlined-parameter rule. The default recipe is unchanged.

| Measurement | Control | Candidate |
| --- | ---: | ---: |
| Built / accepted | 790 / 22 | 790 / 22 |
| First classes (a)/(b)/(c) | 71/45/652 | 69/45/654 |
| Container / scalar first failures | 41 / 24 | 39 / 24 |
| Container reads typed / target roots with reads | 12 / 4 | 16 / 7 |
| Container views | 16 | 22 |
| Target functions accepted | 0 / 41 | 0 / 41 |

Four additional reads change executable sections in three objects. Their
raw stock failures are:

- `mnt_put_write_access` and `path_get`: the original `vfsmount` offset 56
  rejection is replaced by `R1 type=untrusted_ptr_ expected=percpu_ptr_,
  percpu_rcu_ptr_, percpu_trusted_ptr_`. The recovered enclosing read does
  not establish the next helper's per-CPU provenance/authority requirements.
  The unchanged classifier places this message in class c,
  `other_verifier_or_interleaved`.
- `tlb_remove_table_rcu`: two reads are typed; its `callback_head` offset 16
  rejection becomes a later offset 24 rejection in the same container class.

There are no paired admission changes or other terminal diagnostic changes.
The [complete table](../../experiments/v-verifier/btf-inline-containers-6531-20261006.tsv) retains every
build, verdict, class, cluster and raw message. Of 39 remaining container
first failures, **17** are variable offsets; the earlier rough count of 19
was incorrect. Other residual cases need further source/field recovery or
pointer permissions; this rule does not resolve them.

Real composition binds the unchanged 22 admitted objects, exercises **21
clean providers**, executes **4,234 compiled calls / zero fallbacks**, and
finishes with successful native-equal BusyBox output. `tracefs_d_revalidate`
is not exercised. None of the 41 changed targets runs; composed gain is zero.

Both read-only instruction audits cover **790 objects / 2,639 functions /
790 published exits / 50 KOperation sidecars**, with zero indirect calls,
reserved-register operands or invalid terminals. The legitimate native
fatal-bug no-return terminal remains identified by its native BTF flag.
The previous IR-origin fixes for the original 30 invalid forms remain in force.

The extended host fixture recovers both new inlined parameter reads and the
five existing positive reads. It checks exact load addresses, raw null guards,
store/atomic/volatile preservation, idempotence, mismatched entry parameter
exclusion, missing/wrong/tagged helper rejection, ambiguous/changed native
layouts, and 2,000 native differential inputs. These are diagnostics; the
execution counts above come from KVM.

LLVM **18.1.3**, Linux **7.1.8**, matching runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.
Image SHA-256:
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
All three guests hold the shared KVM lock, use four vCPUs / 2 GiB, reach
`F_GUEST_END`, exit zero and require no console recovery. At most four
compile workers are used; no kernel build, LTO link or whole-IR extraction
occurs.

<a id="btf-inlined-containers-raw-evidence-and-disk"></a>
## Raw evidence and disk

`results/v-inline-containers-6531-20261006.tar.gz` contains both effective
recipes, 82 newly emitted objects, pass artifacts/sources, compiler logs,
host tests and LLVM origin diagnostics, all three guest transcripts, form
audits and the complete table. Earlier container/enclosing/join/per-CPU/
definition archives supply the reused objects, protected compiler and exact
source cuts; this experiments retains their hashes instead of duplicating IR.

Archive: 4,102 files / 24,854,964 bytes; SHA-256:
`ac1b89edc87eaa4fc4a36cd561b0d7aa0a21f46a4457301bcfb417b9ee01d23f`. Every file is content-hash checked after packing and
`gzip -t` passes. Completed owned build variants and expanded results are
removed after verification. The single active V build root and retained
65 source cuts remain. **End counts: 22 accepted; classes 69/45/654;
21 clean composed; gain 0.**

<a id="btf-kfunc-marker"></a>

## Original report: `experiments/v-verifier/BTF-KFUNC-MARKER.md`

<a id="btf-kfunc-marker-native-registration-marker-and-pointer-recovery-2026-10-05"></a>
# Native registration marker and pointer recovery, 2026-10-05

The C++ BTF call-type consumer now distinguishes the upstream function-level
`bpf_kfunc` registration marker from unsupported signature annotations.
The focused matching-image stock KVM load adds `name_to_int`; its real
composition run executes twice with no fallback and identical BusyBox output.
The original pinned cut remains 784 compiled / 9 accepted, classes 24/17/734.

<a id="btf-kfunc-marker-observed-loss-and-generic-rule"></a>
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

<a id="btf-kfunc-marker-validation"></a>
## Validation

The [registration regression](../../tools/componentizer/tests/test_btf_kfunc_marker.py)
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
[complete table](../../experiments/v-verifier/btf-kfunc-marker-20261005.tsv) includes all 2,040 roots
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

<a id="btf-kfunc-marker-original-pinned-cut"></a>
## Original pinned cut

The original `/workspaces/canonical/20261004-f696333e3/` native BTF contains
zero registration markers. This rule therefore leaves the former FUNC-tag
predicate identical throughout that image. A read-only libbpf diagnosis
also checks all 784 emitted objects and the 1,031 root names. Their recorded
objects are reused byte-for-byte and freshly reloaded with ordinary FENTRY in
KVM: **784/9**, classes **24/17/734**, with every verdict and diagnostic
identical. This is a fresh load, not a fresh original-source rebuild. It
installs no bindings and makes no original-cut composed claim.

<a id="btf-kfunc-marker-producers-and-evidence"></a>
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
C++ producer's ABI dictionary; the experiments retains actual producer snapshots,
plugins and final emitted objects, not full source-unit IR or runtime images.

**End counts: original 784/9, (a)/(b)/(c) 24/17/734; frozen matching c775
747/20, classes 71/46/610; 17 clean composed in KVM, V gain +1.**

<a id="btf-llvm-pass"></a>

## Original report: `experiments/v-verifier/BTF-LLVM-PASS.md`

<a id="btf-llvm-pass-c-matching-image-btf-recovery-2026-10-05"></a>
# C++ matching-image BTF recovery (2026-10-05)

The optional [LLVM pass](../../tools/componentizer/btf_type_pass.cpp) reads
native BTF through libbpf's C API and retains source layout descriptions
through pointer/integer conversions, exact field loads and container offsets.
It restores missing prototypes as normal LLVM debug types when the native
BTF and actual LLVM ABI agree. LLVM emits those types into BTF; the existing
defined-call ABI pass consumes them when constructing argument frames.
No removed Python generator, IR text edit or post-codegen rewrite is used.
The stock loader/checker and verifier limits are unchanged.

The regression checks emitted BTF against native BTF structurally, including
recursive pointers, qualifiers, pointer type tags, union layouts and
bitfields. Truncated pointers, unknown integers, mixed joins and ambiguous
union accesses are skipped. Unsupported parameter/member declaration tags
prevent prototype import. A stripped six-argument native fixture passes
through recovery and the committed ABI compiler and emits two pointer-typed
frame members at the actual native offsets. The metadata-only fixture has
identical executable bytes before and after recovery; a repeated pass emits
identical BTF. All LLVM verification checks pass.

<a id="btf-llvm-pass-controlled-cut-trial"></a>
## Controlled cut trial

Inputs are the 100 captured final IR modules from the preceding
`candidate-v3` trial, selected from all 101 class (a) rows of the pinned
1,031-function BusyBox cohort. `proc_self_get_link` has no captured final
module because the preceding compiler stopped at a memory intrinsic. These
diagnostic inputs already contain typed fentry wrappers, cuts, compatibility
data and ABI lowering from the old experiment; this is not a fresh complete
build of the unified product pipeline.

The largest source cluster is 79 scalar dereferences. Recovery describes
524 pointer values, 17 integer-carried values, 376 field accesses and two
container relations there. Across all 100 modules it describes 572 pointer
values, 27 integer-carried values, 416 field accesses and two container
relations (`vma_complete`). No prototypes were missing in these captured
modules, so no prototype was replaced or added. The new prototype/frame
behavior is demonstrated by the regression, not a cohort admission gain.

| Same-input variant | BPF compiled | Admitted in KVM | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Captured IR control | 77 | 0 | 14 | 28 | 35 |
| C++ BTF recovery | 77 | 0 | 14 | 28 | 35 |

All 77 compiled pairs have identical executable section bytes and identical
terminal decision classes. Every case finishes in four real four-vCPU KVM
batches (two per variant), using the pinned image and frozen stock loader.
The harness monitor terminates QEMU after `F_GUEST_END`: the pinned exit
helper cannot exit this guest, and its `ioperm` error/init panic and nonzero
harness status are retained. Every per-case decision precedes that failure.

Both variants have 23 LLVM 18.1.3 object-writer failures at `MCInst 26`.
Reading the actual LLVM instruction table identifies this opcode as
`FENTRY_CALL`; native `fentry-call=true` remains in the captured IR. Thus the
earlier report's numeric MCInst failures do not by themselves establish a
mixed-width move problem. Disabling ALU32 does not repair this example.
The planner lane already has an uncommitted IR attribute fix for native
ftrace instrumentation; this trial does not include or commit that lane's
edit. The 77 count is for direct opt/llc on these exact captured inputs and
is not comparable to older assembly-fallback compiler counts.

The original 30 assigned invalid-form roots remain repaired at their IR
origins by whole-LTO callback discovery, generic static-stack lowering and
ABI-prologue alloca placement ([previous report](#abi-type-propagation)).
No instruction or final exit was appended by this BTF pass.

Raw inputs, compiler failures, structural test output, objects, wire logs,
decoded stock verifier logs and identities are archived in
`results/v-btf-pass-20261005.tar.gz`. Per-root counts and decisions are in
[the comparison table](../../experiments/v-verifier/btf-type-recovery-20261005.tsv).
Compiler: Clang/LLVM 18.1.3; guest: pinned Linux 7.1.8, KVM, four vCPUs.
Image SHA-256: `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
libbpf: `cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.

These C layout descriptions cannot establish native-pointer identity or
authority at a scalar/map boundary. Additional value/access metadata is not
consumed by verifier refinement. Recovery is available as an optional pass,
not a default enabled admission fix. Arena scratch provides isolation, not
verification. No candidate replaces an admitted selected object, no new
source-bearing admission is claimed, and no composed BusyBox run is claimed.

End counts: this controlled trial **77 compiled / 0 admitted;
(a)/(b)/(c) 14/28/35**, with 23 backend failures and one absent input.
The unchanged accumulated selection's last completed census remains
**892 compiled / 222 admitted; (a)/(b)/(c) 101/57/512**.
V adds **0 source-bearing admissions and 0 composed functions** in this step.

<a id="btf-native-aliases"></a>

## Original report: `experiments/v-verifier/BTF-NATIVE-ALIASES.md`

<a id="btf-native-aliases-equivalent-native-btf-record-trial-2026-10-05"></a>
# Equivalent native BTF record trial, 2026-10-05

The generic C++ native-record alias candidate admits **9/73**, unchanged from
the recorded control. It is reverted: moving the first rejection without
adding an admission is no progress. The retained full pinned cut remains
**784 compiled / 9 accepted**, recorded in `3c6aaa1a`; it was not reloaded
in this trial. Composed execution is unmeasured; V composed gain is zero.

<a id="btf-native-aliases-remaining-type-loss-cluster"></a>
## Remaining type-loss cluster

Twenty of the retained 24 class (a) failures occur at the generated global
native-ABI export, before checking its original source callee. Their native
parameter records have duplicate complete names. Examples in the pinned BTF
are `task_struct` (45843/45844), `inode` (36989/36990), `kernfs_node`
(38169/38170), `file` (34877/34878), `dentry` (33095/33096),
`dentry_operations` (33108/33109) and `mm_struct` (39443/39444).
Read-only graph inspection finds equivalent C type graphs for these pairs.
This establishes neither why the native producer retained duplicates nor
that the stock checker accepts them as one reference type.

The trial replaces the native-name uniqueness guard, for call contracts
only, with a recursive equivalence check over every same-name native record.
It compares sizes, kinds, field names and offsets, bitfields, qualifiers,
arrays, enum values, callback parameter types and declaration/type tags.
Declaration-tag component indices and multiplicities are preserved. Callback
parameter spellings are excluded from C signature equality. Cycles are
compared recursively; conflicting layouts, qualifiers or annotations still
exclude recovery. Existing source/native graph and actual LLVM ABI checks
remain, and standalone source-value matching stays strict.

Source prototypes, function linkage and executable IR are preserved. The
trial only recovers the existing stock `arg:untrusted` pointer contract.
It changes no kernel source, native BTF, upstream checker or verifier limit.
It uses LLVM C++ and libbpf's C API, with no product Python generator or ELF
post-processing. No removed generator was restored or invoked.

<a id="btf-native-aliases-measurement-and-rejection"></a>
## Measurement and rejection

All 73 captured input hashes match the previous run. The rebuilt control's
73 objects are byte-identical to its recorded `3c6aaa1a` objects. The candidate
changes 25 BTF sections and no executable section. Its 73 objects are loaded
in two real KVM guests on the same original matching image.

| Arm | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recorded control | 73 | 9 | 24 | 17 | 23 |
| Reverted candidate, fresh KVM loads | 73 | 9 | 4 | 17 | 43 |

There are no gained or lost admissions. All twenty changed failures now
report an ambiguous native record, for example
`arg#0 reference type('STRUCT inode') is ambiguous`. The unchanged stock
checker rejects these duplicate names during global-function BTF declaration
processing, even with equivalent native graphs. The candidate therefore
does not solve the boundary and is removed along with its new test helper.
The retained plugin is rebuilt from the unchanged `3c6aaa1a` source.

The four remaining class (a) rows are the interval-tree, vmap and scheduler
augmentation rotations. They receive `rb_node *` and access beyond that
record (offsets 24, 40 or 32, size eight). A container-of type description
alone supplies no enclosing-allocation proof at this entry. None is admitted
by the trial. The complete before/after messages are in the
[73-row table](../../experiments/v-verifier/btf-native-aliases-20261005.tsv).

Eight host pipeline tests pass, including emitted-BTF tests for equivalent
aliases and offset, qualifier, annotation, bitfield and flavor conflicts.
The test-only C++ helper additionally checks callback parameter name/type
distinctions. These candidate fixtures are preserved in the raw experiments.
The read-only **73-object / 218-function** audit finds zero indirect callx
forms, reserved R11 operands or invalid terminal forms. The previous 30
invalid-form repairs remain at LLVM IR origins; this trial adds none.
All 73 case begins, load results and case ends, both guest ends, and positive
program FDs for all nine admissions are checked.

<a id="btf-native-aliases-identities-and-raw-evidence"></a>
## Identities and raw evidence

Compiler: LLVM 18.1.3, frozen R C++ recipe `46662a6d`, safe Python build/load
orchestration from that checkpoint, and retained BTF pass `3c6aaa1a` versus
the archived candidate. Later changes in the shared checkout are excluded.
Inputs: `/workspaces/canonical/20261004-f696333e3/`, the original 1,031-root
cohort. Stock Linux 7.1.8 image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Linked IR SHA-256:
`c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`.
Static loader libbpf SHA-256:
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
Loads use ordinary FENTRY diagnostics, flags zero, with no attach or L1
component flag. Verifier admission demonstrates no composed execution.

Raw: `results/v-btf-linkage-20261005.tar.xz`, containing both rebuilt object
arms, candidate C++/test snapshots, frozen recipe/plugins, hash comparisons,
73 load outcomes and the two new guest wire logs. Old decoded logs under
`recorded/` are control evidence from the preceding run, not new guests.
Unchanged source units are hash-matched to the captured input manifest and
reuse `results/v-btf-parameter-20261005.tar.xz`; redundant expanded inputs
and build intermediates are deleted. Archive integrity and artifact hashes
are checked before deleting the expanded evidence directory.

**End counts: fresh reverted trial 73 compiled / 9 accepted, (a)/(b)/(c)
4/17/43. Retained full canonical cut 784 compiled / 9 accepted, classes
24/17/734 (711 libbpf BTF-resolution failures in (c)); not reloaded here.
V composed gain 0.**

<a id="btf-native-context"></a>

## Original report: `experiments/v-verifier/BTF-NATIVE-CONTEXT.md`

<a id="btf-native-context-exact-native-pointer-identity-at-the-entry-2026-10-05"></a>
# Exact native pointer identity at the entry, 2026-10-05

A C++ entry-lowering trial on the pinned cut admits **9/73**, equal to a
fresh control. It is reverted. Routing around the ambiguous native record
name does not add an admission on this image. The retained full result is
**784 compiled / 9 accepted**, recorded in `3c6aaa1a`, not reloaded here.
No composed execution or gain is demonstrated.

<a id="btf-native-context-generic-trial"></a>
## Generic trial

The preceding [native alias trial](#btf-native-aliases) shows that the stock
global-function checker rejects duplicate native struct names even when
their C graphs agree. Twenty retained class (a) functions encounter that
boundary. Their real tracing context identifies a native parameter by its
source FUNC and argument index, rather than resolving a record by spelling.

The compiler already emits a checked native-context entry for signatures
with more than five LLVM arguments or a native by-value argument. The trial
extends that C++ lowering to a native struct-pointer argument whose record
name has multiple native definitions, including CO-RE flavors. It reads the
matching BTF through libbpf's C API. The actual native signature and its
argument word order remain the binding contract.

For these signatures, the tracing root becomes the actual component entry.
LLVM inlines the forwarding wrapper and makes its source callees genuinely
private. The emitted object has no separately callable native-ABI wrapper.
The stock checker checks those private bodies from their real caller context;
there is no falsely static description of a public export. All 26 converted
objects have only `ebpfos_program` as BTF_FUNC_GLOBAL, with retained original
bodies BTF_FUNC_STATIC. The final C++ entry validator accepts their real
native-context contract. Native parameter BTF IDs, source types and body
structure are retained. No scalar address is asserted to be a trusted pointer.

The existing L1 result service is preserved for non-void scalar results,
including all 64 bits. The trial does not discard results to make a diagnostic
load pass. Pointer results retain their existing typed result channel.
No kernel, upstream checker, verifier limit, native BTF or emitted bytecode
is edited. Python only orchestrates and reports; no removed generator is
restored or invoked.

<a id="btf-native-context-same-input-experiment"></a>
## Same-input experiment

All 73 source units match their previously captured hashes. The control uses
the committed C++ entry emitter through `6e39f1eb` and the current matching
entry validator. Other compilation stages use the frozen `46662a6d` recipe
and plugins, with retained BTF recovery `3c6aaa1a`. The candidate differs only
in the ambiguous-name selection rule. Both arms compile all 73 functions.

The control matches 69 preceding recorded objects byte for byte. Four
pointer-return objects differ under the newer committed entry emitter:
`get_pid_task`, `get_task_pid`, `reusable_anon_vma` and `exact_match`.
The fresh control's accepted set and every rejection class nevertheless
match the preceding run. It is loaded again to avoid treating those four
changed objects as the recorded control.

| Fresh KVM arm | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Committed emitter control | 73 | 9 | 24 | 17 | 23 |
| Reverted context candidate | 73 | 9 | 7 | 20 | 37 |

There are no gained or lost admissions. Twenty-six objects change executable
sections because this is an actual entry ABI conversion, not a metadata-only
type-pass experiment. Four KVM guests complete 146 stock loads, with eighteen
positive admission FDs. The [73-row table](../../experiments/v-verifier/btf-native-context-20261005.tsv)
retains all before/after messages and entry modes.

Of the targeted twenty class (a) functions, thirteen now fail before the
verifier because `bpf_ebpfos_component_result` is absent from the pinned
image's BTF. `set_dumpable` instead needs the absent
`bpf_ebpfos_function_step_read`. The remaining six reach their original body:

| Function | Candidate first failure |
| --- | --- |
| `file_init_path` | only read is supported |
| `prep_compound_page` | only read is supported |
| `vm_stat_account` | only read is supported |
| `wq_worker_running` | R6 invalid memory access: scalar |
| `mnt_put_write_access` | access beyond `vfsmount`, offset 56, size eight |
| `set_tracefs_inode_owner` | access beyond `inode`, offset 528, size eight |

The scalar-field and enclosing-allocation failures remain rejected. Entry
type identity supplies neither write authority nor an enclosing allocation.
Across the entire candidate, sixteen functions need the missing scalar
result service, including three previously class (c) functions. Direct
libbpf BTF queries also confirm the original image lacks the pointer-result
and component-fault services. These are image/runtime dependencies, not a
reason to modify the stock checker or silently substitute results.

<a id="btf-native-context-validation-and-disposition"></a>
## Validation and disposition

Eleven host entry tests pass. The new test-only C++ fixture adds same-name
native records, both equal and conflicting, while preserving the original
FUNC and argument type IDs. The real compiler emits a checked context entry
in both cases, and keeps a unique-name signature as a native export.
Host execution checks the original pointer and scalar values through
`UINT64_MAX`; actual BPF emission and entry validation are also checked.
Initial fixture runs omitted unrelated-function DCE before BPF codegen and
the existing globals plugin for a map regression. Those setup failures and
the corrected complete test run remain in raw evidence.

Read-only form audits find zero indirect callx forms, reserved R11 operands
or invalid terminal forms: **218 functions** in the 73-object control and
**192 functions** in the 73-object candidate. The difference is the 26
forwarding wrappers removed by ordinary LLVM inlining. Original source
bodies remain checked. The previous 30 invalid-form repairs stay at LLVM
IR origins; this trial adds no form repair.

With no admission gain, the candidate C++ rule, new regression and fixture
helper are reverted; their snapshots remain in the experiments. The live entry
emitter and tests match their control snapshots. No full 1,031-root rebuild
or load is repeated for this unsuccessful focused trial.

<a id="btf-native-context-raw-evidence-and-identities"></a>
## Raw evidence and identities

Raw: `results/v-btf-context-20261005.tar.xz`. It contains both newly built
object arms, both emitter snapshots, the candidate test fixture, frozen
compiler plugins/orchestration, source hashes, type/linkage and form audits,
entry validation logs, the comparison table, and four new guest wire logs.
Unchanged captured source units reuse
`results/v-btf-parameter-20261005.tar.xz`; preceding recorded objects reuse
`results/v-btf-linkage-20261005.tar.xz`. Expanded intermediates and redundant
old objects are deleted. Archive integrity and artifact hashes are checked
before deleting the expanded evidence directory.

LLVM 18.1.3; stock Linux 7.1.8 from
`/workspaces/canonical/20261004-f696333e3/`; original 1,031-root cohort.
Image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Linked IR SHA-256:
`c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`.
Static loader libbpf SHA-256:
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
Loads are ordinary FENTRY diagnostics, flags zero, no attach and no L1 flag.
Host differential checks are diagnostics; no native-context composed KVM
execution is claimed on an image missing its required runtime services.

**End counts: fresh control 73 compiled / 9 accepted, classes 24/17/23.
Fresh reverted trial 73 compiled / 9 accepted, (a)/(b)/(c) 7/20/37.
Retained full cut 784 compiled / 9 accepted, classes 24/17/734, including
711 libbpf BTF-resolution failures in (c); not reloaded here.
V composed gain 0.**

<a id="btf-native-storage"></a>

## Original report: `experiments/v-verifier/BTF-NATIVE-STORAGE.md`

<a id="btf-native-storage-native-aggregate-storage-types-2026-10-06"></a>
# Native aggregate storage types, 2026-10-06

Source commit `7203249b` extends the C++ LLVM/libbpf pass to recover native
aggregate storage roots and pointer-field types through folded LLVM address
expressions. The stock checker and budgets are unchanged. Fresh original loads
remain **784 compiled / 9 accepted**; the frozen matching replay remains
**747 compiled / 20 accepted / 17 clean composed**. **V gain 0.** The remaining
type-class failures require further work.

<a id="btf-native-storage-generic-compiler-rule"></a>
## Generic compiler rule

A native `.ksyms` declaration can describe an array or record rather than a
function-register ABI value. The pass now checks its unique matching native
BTF VAR against the actual LLVM allocated storage: every physical field,
offset, size and array bound must match. Explicit LLVM byte padding may occupy
only gaps between native fields. A union representation must be one full-sized
native alternative; ambiguous pointer-member loads remain untyped.

Available source descriptions must match the same native VAR, including their
fields and qualifiers. Missing debug descriptions, nonempty debug expressions,
unsupported tags, incompatible storage and ambiguous VARs are skipped. Nested
source forward declarations do not prevent recovery when the available graph
and actual storage match. The pass adds no trust, authority or parent extent.

LLVM constant-expression GEPs, full pointer-width casts and constant add/subtract
now propagate the same type/offset facts as instruction addresses. Field loads
still need an exact matching native field within the record or array. Truncation,
unknown scalar roots, variable address expressions and ambiguous union loads
receive no pointer-field fact. No source operations, memory accesses or emitted
objects are rewritten.

The pass reports `global_storage_roots` alongside existing pointer, field and
container facts. This is analysis for later LLVM consumers; descriptive BTF
alone does not change the stock verifier's register provenance.

<a id="btf-native-storage-validation-and-actual-source-diagnosis"></a>
## Validation and actual source diagnosis

Nine emitted-BTF/LLVM regression cases pass with the product plugin and both
frozen cohort plugins: precise and forward source graphs, integer constant
expressions, missing descriptions, nonempty expressions, wrong source layout,
wrong LLVM layout, wrong array bounds and duplicate native VARs. Positive cases
recover two roots; negative and ambiguous cases recover only eligible roots.
Executable fixture sections and emitted BTF bytes match the unmodified inputs,
repeat recovery is idempotent, and native BTF is unchanged. Existing type,
global, registered-import, source-record, kfunc-marker and import checks pass.
These host checks are diagnostics, not execution evidence.

Actual captured `ktime_get` IR declares `timekeeper_data` as a one-element
640-byte `tk_data` array. Its LLVM representation includes explicit padding
and merged identified records; its available source graph matches native BTF.
The new rule recovers two storage roots, sixteen field accesses and four
pointer values. A read-only C++ comparison of the captured control and candidate
finds identical LLVM operations after removing debug/type descriptions and
normalizing the module name. The captured diagnostic input predates the last
import-scope rule; it is not a full-cohort control replay.

<a id="btf-native-storage-measurement-identities-and-interrupted-run-recovery"></a>
## Measurement identities and interrupted-run recovery

The original source remains the pinned 1,031-function
`/workspaces/canonical/20261004-f696333e3/` cohort. The matching comparison
uses the frozen 1,009-root c775 source and matching generated-authority image,
not a later canonical repin. All 1,031 original and 998 available matching
source-unit hashes were checked against recorded inputs.

The matching producer freezes R's C++ recipe
`e89cec600f66895a3973398c1872b7b0ce537cba`, loop scopes `f1c022ab` and import
scopes `7be0c44c`, adding this storage rule. The original recipe also retains
its previously measured pointer-global rule. Later shared compiler changes
are excluded from both comparisons. Python only orchestrates commands and
reads reports; no removed Python generator is restored, copied or called.

Two external container restarts interrupted compilation at 419/309, then
498/420 matching/original report rows. The archived reports were recovered,
their completed rows preserved and only the remaining source roots rebuilt with the same
plugins, inputs and images. Joined reports cover each root once. Consumed
original source copies and large completed logs are removed or compressed as
compilation progresses. Counts below come from the completed joined builds
and fresh KVM loads.

Actual LLVM 18.1.3 / Linux 7.1.8, stock checker and existing budgets,
cc0b static libbpf, four-vCPU q35 KVM with 2 GiB guest memory. Recorded
orchestration from `97dbdc09` runs under `flock /workspaces/.agent-state/locks/kvm.lock`; only one
guest runs at a time. This lane uses four compiler workers total and runs no
kernel build or LTO link. Matching image SHA-256:
`182a3e9a3359f254540456d05a26ae58e734f57cd43dcca5b6182046cf1e08d5`.
Original image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.

<a id="btf-native-storage-full-cohort-measurements"></a>
## Full cohort measurements

Both complete compiler stage counts match the recorded baseline. Matching:
747 built, 178 codegen, 71 entry, 11 extraction and two lowering failures.
Original: 784 built, 205 codegen, 40 entry and two lowering failures.
Sixty-one matching and 44 original compiler reasons differ, including node
addresses and selected first codegen errors; both sides are retained in the
[complete 2,040-root table](../../experiments/v-verifier/btf-native-storage-20261005.tsv).

Stock KVM admits **20 matching**, classes **71/46/610**, and **9 original**,
classes **24/17/734**. Every verdict and raw load diagnostic matches its
recorded baseline; there are no admission gains or losses. Original loads
use ordinary FENTRY and install no bindings. No original composed execution
is claimed.

Across paired LLVM pass reports, storage analysis changes descriptions in
379 matching root IDs and 65 original root IDs:

| Cohort | Paired reports | Added storage roots | Added field facts | Added pointer facts | Added integer-pointer facts |
|---|---:|---:|---:|---:|---:|
| Matching | 1,921 | 1,021 | 1,001 | 172 | 28 |
| Original | 2,018 | 76 | 0 | 0 | 0 |

These are occurrences across stages and closures, not additional functions
accepted or executed. Import, call-parameter and container counters do not
change. The original reports gain root descriptions while their field and
pointer totals remain unchanged.

Whole ELF objects differ in 673/747 matching pairs and 5/784 original pairs.
Executable sections match in 743/747 and 779/784 respectively. The matching
four differences are `complete_walk` and three serial8250 functions, already
observed to vary in prior old-rule replays. The original five are the same
four plus `serial8250_start_tx`. No full executable-byte identity or typing
improvement is claimed from these layout differences; actual objects and
byte-comparison reports are retained. The storage rule itself changes only
type descriptions, and the captured `ktime_get` operation comparison and
fixture byte comparisons are the narrower semantic checks performed here.

Real combined matching KVM loads and binds **20**, exercises **18** and runs
**17** without fallback, with **1,822 compiled calls / 17 fallbacks**.
All fallbacks are in `sigaction_compat_abi`; `kernfs_active` and
`tracefs_d_revalidate` are not exercised. BusyBox output equals native,
the workload succeeds and QEMU exits zero. **V composed gain 0.** Existing
optional BTF-load warnings, including `special_mapping_close`, remain in the
raw accepted-program logs; this step does not claim that every emitted BTF
graph is accepted.

Both emitted-form audits are clean: matching **747 objects / 2,213 functions**,
original **784 / 2,893**, with an exit in every published entry. Each contains
80 actual KOperation metadata sidecars. The matching private fatal-bug call
is terminal under the runtime's actual `KF_NORETURN` registration. Earlier
repairs of the 30 targeted indirect-call, reserved-register and missing-exit
forms remain at their LLVM IR origins; no emitted-object rewrite is performed.

<a id="btf-native-storage-remaining-type-cluster-and-evidence"></a>
## Remaining type cluster and evidence

The matching class (a) cluster remains 46 typed-offset accesses, 18 scalar
dereferences and seven unknown effect pointers. Recovering a native array's
layout and pointer-field type does not turn the stock verifier's generic
memory-span root into a typed kernel pointer. Variable-index bounds, stored
pointer provenance, whole-record padding accesses and parent extents remain
separate constraints. This rule supplies descriptions for LLVM consumers;
it inserts no arbitrary scalar cast, helper read, memory rewrite or extent
reset. The checker and verifier limits remain unchanged.

Raw evidence: `results/v-btf-native-storage-20261005.tar.gz`, with actual
objects, frozen C++ sources/plugins, stock/composed KVM transcripts, type and
byte comparisons, and raw compiler reasons. The cited
`cited-ir/ktime-control.bc` and `ktime-candidate.bc` retain the actual captured
IR diagnosis and its candidate. Full cohort IR and images stay outside
results. Completed logs are compressed; owned build output and expanded raw
results are removed only after all archived file hashes and gzip integrity
are checked.

Archive SHA-256:
`ffd7fe66596de4cfe99d3e8fd516ced4f8c02d4e790950eabc804bdfcc2acc9e`.
All 63,251 regular/hardlinked files match their recorded hashes; gzip integrity
passes. The experiments is 372,187,462 bytes. Expanded evidence and
`.build/v-btf-native-storage` have been removed; other lanes' files are
untouched.

**End counts: original 784 compiled / 9 accepted, (a)/(b)/(c) 24/17/734;
matching c775 747 compiled / 20 accepted, classes 71/46/610;
17 clean composed functions, V gain 0 this step.**

<a id="btf-parameter-graphs"></a>

## Original report: `experiments/v-verifier/BTF-PARAMETER-GRAPHS.md`

<a id="btf-parameter-graphs-native-parameter-identity-without-whole-graph-replacement-2026-10-05"></a>
# Native parameter identity without whole-graph replacement, 2026-10-05

The C++ BTF pass adds one stock-verifier admission on the matching-image
1,031-function BusyBox cohort: **784 compiled / 7 accepted**, versus the
recorded 784 / 6 control. The new admission is `is_mergeable_anon_vma`; there
are no losses or compiler-stage regressions. Composed execution is unmeasured.

<a id="btf-parameter-graphs-compiler-rule-and-observed-loss"></a>
## Compiler rule and observed loss

The largest resolved rejection cluster is 42 whole-record memory-span
failures. A C struct pointer arrives from the stock tracing context, but an
untagged global parameter is checked as generic memory before the source body
is reached. For `is_mergeable_anon_vma`, this attempts a 136-byte span starting
at `vma_merge_struct.mm` and fails with `cannot access ptr member mm`.

The retained call-type rule required a complete source/native graph. Kernel
source debug descriptions can contain nested forward declarations, omit BTF
pointer tags, or represent a zero-sized flexible array with an unknown count.
Completing the entire graph was tried previously without an admission gain;
that importer also encounters unsupported annotations deep in kernel graphs.

The new rule keeps the existing source prototype. Its unique native FUNC,
parameter index and actual LLVM ABI identify the parameter. It checks every
available source field, offset, qualifier and explicit tag, while allowing
those three missing-description forms. The named outer source record must be
complete, and its native name must be unique, including CO-RE flavors.
Anonymous/void pointees, wrong fields and conflicting annotations are skipped.
Existing argument contracts are preserved. Standalone value facts retain the
strict complete-graph comparison.

LLVM emits the ordinary `arg:untrusted` parameter DECL_TAG. The stock checker
resolves the actual native record and verifies reads and callers. The rule
adds no pointer trust, ownership, allocation bounds or write permission. It
imports no replacement graph and changes no checker, kernel code or limits.

<a id="btf-parameter-graphs-paired-focused-cut-and-complete-cohort"></a>
## Paired focused cut and complete cohort

The control is M2's recorded stock load at compiler checkpoint `46662a6d`,
`results/m2-unified-typed-load-20261005/`. Its 73 stock-resolved roots are first
rebuilt with frozen C++ plugins: **all 73 objects are byte-identical to the
recorded objects**. The candidate changes BTF in eleven, with identical
executable sections in all 73. Post-dispatch parameter tags rise from 30 in
23 modules to 41 in 34. Eight terminal diagnostics change. The focused KVM
reload admits seven rather than six, with classes **35/7/24**, versus
**42/5/20** in the recorded control.

All 1,031 captured C++ native-cut source units are then rebuilt with the same
frozen recipe and candidate. Every first compiler stage matches the recorded
full table. All 784 emitted objects are loaded in twenty real KVM batches.
The same seven functions are admitted; no additional admission is inferred
from a build. The 711 BTF-resolution failures remain, including 546 missing
`bpf_ebpfos_component_fault` roots. One incompatible extern diagnostic changes
only its object-local FUNC_PROTO number.

| Variant | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recorded full control | 784 | 6 | 42 | 5 | 731 |
| Focused candidate | 73 | 7 | 35 | 7 | 24 |
| Complete candidate | 784 | **7** | **35** | **7** | **735** |

Class (c) includes loader failures; the final verifier-resolved rejection
counts are **35/7/24**. Earlier stops are **205 codegen, 40 entry and two
lowering failures** in both full tables. Among the 79 class (a) rows in the
original `cut-decision-table.tsv`, 71 compile, six stop at entry and two at
codegen; none is admitted. The new gain belongs to the current cut's type-loss
cluster. The historical 892/222 diagnostic and earlier 150/7 captured cut are
separate measurements and are not added to this count.

Accepted: `arch_cpu_idle_exit`, `fault_in_kernel_space`, `irq_fpu_usable`,
`is_mergeable_anon_vma`, `ksoftirqd_should_run`, `rcu_is_cpu_rrupt_from_idle`,
and `vruntime_eligible`.

<a id="btf-parameter-graphs-validation-and-retained-evidence"></a>
## Validation and retained evidence

Six host pipeline tests pass, including an emitted parameter tag with a
nested source FWD retained, repeated-pass idempotence, conflicting fields or
tags being skipped, and an unknown outer record being skipped. The existing
native BTF, import and eight source-record graph cases also pass.

The full audit covers **784 objects / 2,893 emitted functions**: zero indirect
callx forms, zero reserved R11 operands and zero invalid terminal forms. The
previous repairs remain at LLVM IR origins; no ELF repair is used. All 857
loads in this run (73 focused plus 784 complete) have a single LOAD_RESULT,
case-end and guest-end evidence. Accepted cases contain actual program FDs.
Two focused guests initially survived shell-group termination because timeout
created another child process group; the harness now cleans up only processes
with that batch's exact initramfs argument after guest completion. No verdict
or incomplete case is inferred from shutdown status.

Compiler: LLVM 18.1.3, frozen R C++ recipe/checkpoint `46662a6d`, frozen Python
orchestration from that commit, plus this C++ BTF rule. Later shared-checkout
changes are excluded. The baseline full objects were removed by their owner
after the 73-object comparison; full executable byte identity is not claimed.
The native cut inputs and ABI dictionary were captured before cleanup.

Kernel: the original canonical `f696333e3` Linux 7.1.8 image, SHA-256
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`,
with matching canonical BTF and static libbpf `libbpf-current-cc0b.a`.
Four-vCPU q35 KVM, host CPU, 3 GiB RAM; ordinary FENTRY stock loads, no attach
or L1 component flag. The upstream checker and budgets are unchanged.

Raw archive: `results/v-btf-parameter-20261005.tar.xz`. It retains 1,031 captured
source units, the native ABI dictionary, C++ plugins and sources, both focused
object sets, all 784 full objects, compiler logs, all 22 guest wire/decoded
logs, case manifests, classifications, tests and the final audit. The 82
removed Python generators remain absent and were not restored or invoked.
One owned build directory was reused and its disposable outputs removed.
See the [full comparison](../../experiments/v-verifier/btf-parameter-graphs-20261005.tsv).

**End counts: canonical native cut 784 compiled / 7 accepted;
(a)/(b)/(c) 35/7/735. Composed execution unmeasured; V composed gain 0.**

<a id="btf-registered-imports"></a>

## Original report: `experiments/v-verifier/BTF-REGISTERED-IMPORTS.md`

<a id="btf-registered-imports-registered-native-import-types-2026-10-05"></a>
# Registered native import types, 2026-10-05

The C++ LLVM/libbpf pass now recovers erased native import prototypes when
upstream's function-level `bpf_kfunc` registration marker is the only native
annotation. It preserves the source declaration's scope, locations, retained
parameter variables and annotations. Source commit `7be0c44c` is pushed.
The matching-image full replay recovers 143 additional import prototypes in
21 roots, but remains **747 compiled / 20 accepted / 17 clean composed**:
**V gain 0**. Remaining type-class failures need further work.

<a id="btf-registered-imports-generic-rule-and-validation"></a>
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

<a id="btf-registered-imports-matching-image-kvm-replay"></a>
## Matching-image KVM replay

The full 1,009-root matching replay emits **747** objects, with unchanged
compiler stages: 178 codegen, 71 entry, 11 extraction and two lowering
failures. Stock KVM loads admit **20**, classes **71/46/610**, with no gains
or losses. Twelve raw loader diagnostics change only their object-local
expected BTF type ID; the actual incompatible native VAR and kernel type ID
remain the same. All other load diagnostics match. Sixty-one raw compiler
reasons differ, including LLVM node addresses, paths and selected first
codegen errors; unchanged stage counts do not imply identical diagnostics.
Both sides are retained in the [complete table](../../experiments/v-verifier/btf-registered-imports-20261005.tsv);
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

<a id="btf-registered-imports-remaining-type-cluster"></a>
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

<a id="btf-registered-imports-original-pinned-source-replay"></a>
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

<a id="btf-registered-imports-producers-and-evidence"></a>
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
compressed and owned build outputs removed after experiments verification.

Archive SHA-256: `cd0bf29bf59fc08920a68418d8614ecd5d6e61c6a692e216e6af8b1c68a2f92d`.
All 68,414 regular/hardlinked files match their recorded hashes,
gzip integrity passes and the experiments is 376,402,319 bytes. Expanded
evidence and `.build/v-btf-field-access` have been removed; other lanes'
files are untouched.

**End counts: original 784 compiled / 9 accepted, (a)/(b)/(c) 24/17/734;
matching c775 747 compiled / 20 accepted, classes 71/46/610;
17 clean composed functions, V gain 0 this step.**

<a id="btf-source-globals"></a>

## Original report: `experiments/v-verifier/BTF-SOURCE-GLOBALS.md`

<a id="btf-source-globals-native-pointer-identity-in-original-global-bodies-2026-10-05"></a>
# Native pointer identity in original global bodies, 2026-10-05

The complete matching-image 1,031-function stock KVM cut admits **9/784**,
versus the recorded **7/784**. `__x64_sys_rseq` and `sigaction_compat_abi` are
newly admitted, with no losses or compiler-stage regressions. Composed
execution is unmeasured.

<a id="btf-source-globals-observed-loss-and-generic-compiler-rule"></a>
## Observed loss and generic compiler rule

A generated export can already carry a native struct pointer, while its call
to the original global body loses that kind. For example, `avg_vruntime`
receives an `untrusted_ptr_cfs_rq` but the original global parameter is checked
as a generic memory span: `access beyond struct load_weight at off 0 size 256`.
The same loss affects the configured syscall bodies that now verify.

The C++ LLVM BTF pass now applies the existing stock `arg:untrusted` contract
to matching original global definitions in a module with a published stock
fentry admission root. Their actual LLVM symbol and source debug name must
match a unique native BTF FUNC, with matching actual LLVM ABI and parameter
index. Native record names must be unique, including CO-RE flavors. Compiler
adapters with inherited debug names and source-only modules are skipped.

The existing source/native graph checks still apply: available fields,
offsets, qualifiers and explicit tags must agree. The unique native parameter
can anchor the previously retained nested-FWD, omitted-pointer-tag and
flexible-array recovery. The source prototype is preserved. Existing argument
contracts are retained; anonymous, void and incompatible types are skipped.
No instruction, function linkage, kernel code, checker or limit changes.
The contract supplies native pointer kind, with no trust or write permission;
the stock verifier checks callers and field accesses.

<a id="btf-source-globals-focused-comparison"></a>
## Focused comparison

The 73-function control rebuild is byte-identical to the archived `05c80edb`
objects. The candidate changes metadata in 16 objects and no executable
section. Post-dispatch tags increase from 41 to 60 in the same 34 modules.
The real KVM reload changes the rejection classes from **35/7/24** to
**24/17/23 (a)/(b)/(c)** and adds the two admissions. Most changed rejections
reach readonly-write failures, which remain rejected; `name_to_int` reaches
the existing jump-complexity limit.

In this pinned configuration, native `__x64_sys_rseq` already returns
`-ENOSYS`, and native `sigaction_compat_abi` is empty. Upstream LLVM extraction
of the captured source confirms those bodies; their BPF bodies remain two
instructions and one exit respectively. These admissions remove parameter
checks before the unchanged bodies. Recovered field accesses and composed
execution are not demonstrated by these two gains.

<a id="btf-source-globals-complete-canonical-cut"></a>
## Complete canonical cut

All 1,031 captured C++ source units are rebuilt. Each first compiler stage
matches the control: **784 compiled, 205 codegen stops, 40 entry stops and two
lowering stops**. All 784 objects are loaded in twenty real KVM guests.

| Variant | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recorded full control | 784 | 7 | 35 | 7 | 735 |
| Focused candidate | 73 | 9 | 24 | 17 | 23 |
| Complete candidate | 784 | **9** | **24** | **17** | **734** |

The 711 libbpf BTF-resolution rejections remain. Verifier-resolved rejection
classes are **24/17/23**. The original decision table's 79 class (a) roots
still compile 71, with six entry stops, two codegen stops and zero admissions.
The two gains belong to the current native cut's whole-record type cluster.
Historical diagnostic and differently shaped cut counts are separate.

756 full objects are byte-identical to the archived control; 23 change only
metadata. Five large closures also change executable layout:
`complete_walk`, `serial8250_default_handle_irq`,
`serial8250_handle_irq_locked`, `serial8250_modem_status`, and
`serial8250_start_tx`. Replaying all five with the old BTF rule also changes
their executable layouts relative to both the experiments and candidate. This
pre-existing compiler variability prevents a full byte-identity claim. All
five retain the same pre-verifier missing `bpf_ebpfos_component_fault`
diagnostic. The 73 focused candidate objects replay byte-identically in the
complete build.

The full **784-object / 2,893-function** read-only audit finds zero callx,
reserved R11 operands or invalid terminal forms. The old-rule layout replay
also has zero invalid forms across 187 functions. The previous 30 targeted
form repairs remain at LLVM IR origins; no post-codegen repair is used.

Seven host pipeline tests pass. The new regression keeps the original LLVM
definition global and checks actual emitted BTF_FUNC_GLOBAL and parameter
DECL_TAGs on both that definition and its export, pre-publication exclusion,
and repeated-pass idempotence. Native BTF, import and eight source-record
graph cases also pass. The focused 73-object / 218-function audit has zero
callx forms, reserved R11 operands or invalid terminal forms.

Compiler: LLVM 18.1.3, frozen R C++ recipe/checkpoint `46662a6d`, archived
Python orchestration from that commit, plus retained BTF `05c80edb` for the
control and this candidate for the new rule. Later shared-checkout changes
are excluded. Canonical inputs are `/workspaces/canonical/20261004-f696333e3/`.
The Linux 7.1.8 image SHA-256 is
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
the loader links matching `libbpf-current-cc0b.a`. Guests use four-vCPU q35
KVM, host CPU and 3 GiB RAM. These are ordinary FENTRY stock loads with no
attach and no L1 component flag. Admission is not composed BusyBox execution.
The upstream checker and budgets are unchanged. No removed generator was
restored or invoked; Python only orchestrates and reports.

All **857 loads in 22 guests** (73 focused plus 784 complete) have one
LOAD_RESULT per case and case-end/guest-end markers. Every accepted case has
a real positive program FD. The harness reaps only that batch's QEMU process
after guest completion; shutdown status supplies no admission inference.

Raw archive: `results/v-btf-source-globals-20261005.tar.xz`. It retains frozen
C++ sources/plugins, native ABI, focused/control/replay/full objects, compiler
logs, all wire/decoded guest logs, tests, audits and comparisons. The unchanged
1,031 source units and full control objects are reused from
`results/v-btf-parameter-20261005.tar.xz`, with input member names and SHA-256s
in `captured-inputs.json`. Their expanded copies and the reused build output
are removed after compilation; no large image or linked IR is duplicated.
See the [complete table](../../experiments/v-verifier/btf-source-globals-20261005.tsv).

**End counts: canonical native cut 784 compiled / 9 accepted;
(a)/(b)/(c) 24/17/734. Composed execution unmeasured; V composed gain 0.**

<a id="btf-source-records"></a>

## Original report: `experiments/v-verifier/BTF-SOURCE-RECORDS.md`

<a id="btf-source-records-source-record-type-recovery-2026-10-05"></a>
# Source record type recovery, 2026-10-05

The C++ BTF analysis previously matched source records and typedefs by name
and storage size. That assigned a native type to different same-size fields
and dropped valid descriptions when several native translation units defined
the same record name. Source records and aliases now require a unique match
of their full native type graph. Typedefs cannot bypass the record comparison.
This changes descriptive analysis, not verifier provenance or authority.

The source-only regression reproduces the erroneous field description with
the recorded previous plugin. Its alias case also reproduces the bypass in
the intermediate record-only fix. All eight final cases pass: matching and
wrong layouts, direct and typedef-wrapped pointers, with one and two native
translation units. Tests inspect LLVM metadata structurally, repeat the pass,
and compare executable bytes. The existing native import, emitted-BTF,
recursive graph and argument-frame regressions also pass. Python only
orchestrates tests and reads results; no removed producer was restored or run.

<a id="btf-source-records-pinned-cut-measurement"></a>
## Pinned cut measurement

This replays the same retained historical cut inputs as
[the previous measurement](#btf-graph-recovery), using its recorded objects
and decisions for comparison. Of 101 selected class (a) roots, 100 have
captured bitcode; `proc_self_get_link` remains absent. The frozen C++ planner
`dfb3b868` retargets native instrumentation before the type pass and ordinary
LLVM 18.1.3 BPF codegen. This is not a new unified pipeline census.

| Result | Recorded | Final |
| --- | ---: | ---: |
| Compiled | 100 | 100 |
| Stock-verifier accepted | 0 | 0 |
| Class (a) | 21 | 21 |
| Class (b) | 37 | 37 |
| Class (c) | 42 | 42 |

The largest original scalar cluster has **78 compiled / 0 accepted;
(a)/(b)/(c) 14/32/32**, with one absent input. Every loaded object's sections,
including BTF, match the recorded object. The final source replay reproduces
all loaded sections. A second type pass on all 100 modules verifies, recovers
zero additional prototypes and retains identical description counts. The
124-function form audit finds zero callx, R11 or invalid terminal forms.

Descriptions change in 23 modules. `__dequeue_signal` gains four pointer
descriptions and one field description through disambiguation, but still
fails the prohibited pointer XOR. The overall counts become 346 pointer,
15 integer-carried, 272 field and zero container descriptions, versus
566/27/413/2 previously. The 33 restored import prototypes remain unchanged.
Skipping unmatched graphs accounts for the net reduction; these counts are
analysis coverage, not verified accesses.

Both the record-only intermediate and final alias-aware compiler are loaded
in three real four-vCPU KVM batches each. All 200 cases and six guest-end
markers complete, with zero admissions and identical terminal decisions.
All harnesses return 1 because the pinned exit helper fails `ioperm` and QEMU
returns 0; raw wire logs and statuses are retained. The stock Linux 7.1.8
checker and its limits are unchanged. Matching image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
frozen guest libbpf SHA-256:
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.

Raw inputs, compiler/source snapshots, regressions, comparisons, repeats,
audits and guest output: `results/v-btf-source-records-20261005.tar.gz`.
[Per-root table](../../experiments/v-verifier/btf-source-records-20261005.tsv). One build directory is
reused; disposable build and guest filesystem outputs are removed.

The pass remains optional. Descriptive metadata has no verifier refinement
consumer; the main typed binding, container allocation and kernel-global/
per-CPU provenance problems remain. The original 30 invalid-form repairs
remain at their IR origins, with zero admissions.

**End counts: focused 100 compiled / 0 accepted; classes 21/37/42.
Historical frozen cut census 892 compiled / 222 accepted; classes
101/57/512, not reloaded here. V composed gain: 0. Unified direct-entry
admission and canonical composed execution remain unmeasured.**

<a id="btf-step-scopes"></a>

## Original report: `experiments/v-verifier/BTF-STEP-SCOPES.md`

<a id="btf-step-scopes-resumable-implementation-btf-2026-10-05"></a>
# Resumable implementation BTF, 2026-10-05

The C++ LLVM loop-step lowering now describes its private continuation
implementation with its actual argument list and local linkage. It preserves
the source type graph, parameters, locations and compile unit. The stock
checker and its limits are unchanged. No removed Python generator, source/IR
text generator, kernel-source rewrite or ELF repair is used.

<a id="btf-step-scopes-observed-loss-and-repair"></a>
## Observed loss and repair

In the largest remaining type-offset cluster, `mutex_trylock` and
`down_read_trylock` retain their source parameter nodes and a compatible
native record description. Their resumable implementations acquire an extra
continuation pointer in LLVM IR, but `CloneFunctionInto` retains the original
global one-argument debug signature. LLVM emits that signature into BTF even
though the implementation already has internal LLVM linkage. Stock global
call checks then reject whole-record accesses of 24 and 32 bytes against an
anonymous eight-byte embedded record.

The correction belongs to the cloning operation in
[loop_steps.cpp](../../tools/componentizer/plan/loop_steps.cpp). It creates a
local implementation subprogram, appends the actual continuation-pointer
type, and remaps the source signature, retained nodes and instruction debug
uses through one metadata graph. Recovered native types can themselves be
scoped to the source subprogram; remapping the variables without the
signature leaves different parameter type nodes. The complete remap keeps
them identical. Actual source compile units remain module roots.

The continuation parameter has a valid BTF identifier and a whole-value
debug description. Retained source parameters are installed after DIBuilder
finalization, which otherwise overwrites them. The initial diagnostic with
unnamed arguments produced invalid BTF that libbpf discarded; its rejection
shift is not evidence of successful type propagation. That trial is retained
separately. The final real-cut retry loads BTF without error, passes both
typed native pointers into the private implementation, and stops at atomic
compare-exchange. Both remain unaccepted.

This changes metadata at its IR origin, not instructions or call structure.
Private functions remain visible and are checked with their actual callers.
The exported native ABI, source operations, loop checkpoint and re-entry
remain present. Layout alone never grants an enclosing container pointer,
allocation bounds, write authority or pointer trust.

<a id="btf-step-scopes-validation-and-census"></a>
## Validation and census

The [C++ regression](../../tools/componentizer/plan/test_loop_step_types.cpp)
reads actual LLVM bitcode and emitted BTF through LLVM and libbpf APIs. It
checks local linkage, argument count, pointer kinds, parameter names,
retained scopes, exact parameter type nodes and the continuation value.
The prior producer fails on the actual cuts' global debug linkage. The
intermediate producer fails on the recovered parameter type-node mismatch.
Both final real-cut modules pass.

The [route differential](../../tools/componentizer/plan/test_loop_route_entry.py)
adds a function-scoped recovered-pointer metadata fixture using LLVM APIs.
All 6,000 native cases pass across typed and published void, scalar-result
and signed-result entries, retaining prelude-once and final-only results.
The ordinary/effectful-caller and by-value refusal cases pass. These are host
diagnostics, not kernel execution claims.

A fresh full rebuild of the original pinned
`/workspaces/canonical/20261004-f696333e3/` cut emits **784/1,031** objects;
stock ordinary FENTRY loads accept **9**, with classes **(a)/(b)/(c)
24/17/734**. The 205 codegen, 40 entry and two lowering failures, all
admission verdicts and terminal diagnostics match the recorded control.
This frozen original recipe produces no resumable implementations, so this
replay is a regression census, not evidence that it exercised the new scope
rule. It used the first scope-repair producer before the final signature
remap; the affected path is absent in all 784 objects.

The full authorized newer
`/workspaces/canonical/20261005-c775e673d/` replay emits **747/1,009** and
accepts **19**, unchanged from R's recorded matching-image control. Classes
move **74/46/608 → 72/46/610**, exactly the two whole-record rejections
above. All other verdicts and terminal diagnostics match. There are 178
codegen, 71 entry, 11 extraction and two lowering failures in both recipes.
The focused control/candidate pairs have identical executable sections;
final BTF is accepted by libbpf and describes the private two-argument
implementations. Atomic opcode diagnostics remain class (c); the logs do
not establish a more specific cause.

The [complete comparison](../../experiments/v-verifier/btf-step-scopes-20261005.tsv) contains every root
in both cuts, including compiler failures. The compiler and stock runtime are LLVM 18.1.3 / Linux 7.1.8;
native BTF is read through libbpf's C API. The newer producer is R's frozen
`e89cec600f66895a3973398c1872b7b0ce537cba` C++ pipeline with only the final
loop-step metadata repair. Its actual authority-image SHA-256 is
`182a3e9a3359f254540456d05a26ae58e734f57cd43dcca5b6182046cf1e08d5`.
The original runtime image SHA-256 is
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
that image lacks the newer L1 component load flag, so its final run uses
ordinary FENTRY and installs no bindings.

The newer replay uses R's frozen C++ producer and recorded source-local
callback address table. The first incomplete-table build is archived apart;
48 callbacks stopped at missing native addresses and that build is not the
paired census. No generator is called to recreate a comparison. Canonical
source image/BTF and the actual generated-authority runtime image/BTF are
kept distinct, as in R's recipe.

The original 30 invalid-form fixes remain at LLVM IR origins. Form audits
read the actual emitted objects for indirect callx, reserved registers and
terminal forms. All 784 original published entries and all 747 newer
published entries end in exits. The audits inspect 2,893 and 2,213 functions respectively. A private
function may jump to its own return block or end in a call to a native kfunc
registered `KF_NORETURN`. The newer image has 80 valid KOperation sidecars;
their packed payload is metadata, not a reserved-register operand. No final
instruction is added to an object.

An attempted generic LLVM unreachable-to-return rule was rejected and fully
reverted. It rebuilt 39 of 82 affected newer roots and left the other 43 at
unchanged compiler failures. The real stock KVM census remained 747/19 but
classes became 71/45/612, with 20 new `unreachable insn` failures. The actual
runtime ELF's BTF-ID set8 entries register the terminal kfunc with
`KF_NORETURN` (131072), so the original final call is valid; adding a return
after it is incorrect. `terminal-*` transcripts, the rejected source/patch
and the read-only LLVM/ELF/libbpf diagnostics are preserved separately.
There is no shipped ABI-pass change and no original-cut terminal-trial load.

A real KVM composed run binds all **19** newer admitted functions,
exercises **17**, and runs **16** without native fallback. It records
**2,868 compiled calls** and **17 fallbacks**, all for `sigaction_compat_abi`;
`kernfs_active` and `tracefs_d_revalidate` are uncalled. BusyBox stdout equals
the native control, first divergence is -1, and the guest exits successfully.
The 19 composed objects are unchanged by the rejected trial and match the
restored final snapshot. Admission alone is not execution; the original
ordinary FENTRY census makes no composed claim. Relative to R's recorded
16 clean functions, **V composed gain is zero**.

<a id="btf-step-scopes-evidence-and-disk"></a>
## Evidence and disk

Raw evidence is `results/v-btf-intrinsic-params-20261005.tar.gz`. It contains
the frozen C++ sources/plugins, recipes, source hashes, both stock KVM
transcripts, per-function census and form audits, and the host regressions.
The cited focused bitcode captures are `4958-codegen-final.bc` and
`5010-codegen-final.bc` (control), `4958-final.bc` and `5010-final.bc`
(final), `4958-before-signature-remap.bc` and `5010-before-signature-remap.bc`
(intermediate graph mismatch), and `4958-candidate-final.bc` and
`5010-candidate-final.bc` (rejected initial BTF trial).
They locate the observed type loss at the IR origin. Full source IR and
images stay in canonical inputs; original cut inputs are referenced by their
recorded hashes in `results/v-btf-parameter-20261005.tar.xz`.

Current immutable cuts are hardlinked into one active build root rather than
copied. Consumed original source copies are removed, large completed logs
compressed, and completed intermediate results compressed before the next
build. Three initially hardlinked output snapshots were overwritten by a trial
rebuild. They were rebuilt with the frozen final recipe and all three match
their pre-trial SHA-256 exactly. The restored 747-object snapshot matches
all pre-trial hashes; the raw repair and restoration checks record this.
Final experiments verification and owned-output cleanup are recorded.

The completed experiments is **388,060,465 bytes**, SHA-256
`70e7a7a7c4e4bfcac1befb6da5cf70fc534a780baba5adfcc2d270a880a6364b`. All **66,648** archived files match
source hashes and gzip CRC verification passes. Expanded results and the
owned `.build/v-btf-intrinsic-params` root were removed after verification;
`results/v-btf-intrinsic-params-20261005-archive-check.json` records cleanup.

**End counts: original 784 compiled / 9 accepted, (a)/(b)/(c) 24/17/734;
authorized c775 747 compiled / 19 accepted, classes 72/46/610;
16 clean composed, V composed gain 0.**

<a id="btf-unified"></a>

## Original report: `experiments/v-verifier/BTF-UNIFIED.md`

<a id="btf-unified-unified-btf-recovery-and-retained-slot-license-2026-10-05"></a>
# Unified BTF recovery and retained slot license, 2026-10-05

The unified recipe now builds the C++ BTF pass with libbpf and runs it before
entry generation, then after indirect dispatch before private ABI packing.
The driver retains the original cut input, cleans temporary bitcode and
records recovery failures as lowering failures. These integration edits were
included in shared-checkout commit `f2e5abd4`. Python only orchestrates the
C++ passes; no removed producer was restored or invoked.

Two new pipeline regressions use the real entry pass and LLVM BPF emitter.
An import erased through LLVM APIs fails native BTF comparison before recovery
and matches it afterwards, with unchanged executable bytes and changed BTF.
An unavailable BTF input leaves the cut bitcode intact and removes partial
outputs. Nine existing orchestration tests also pass.

<a id="btf-unified-paired-canonical-cut"></a>
## Paired canonical cut

The same 1,031 canonical roots are attempted with compiler snapshot `f2e5abd4`
and one captured authoritative cut: 188 available source units, 843 stopped
at unavailable imports. The paired narrow scalar-slot runs differ only by
enabling type recovery. They reuse one work directory and the same frozen
native ABI dictionary, matching-image inputs and compiler binaries.

| Outcome | Control | Type recovery | Type recovery + retained license |
| --- | ---: | ---: | ---: |
| Compiled slot objects | 13 | 13 | 13 |
| Stock-verifier accepted | 5 | 5 | **6** |
| Rejected (a) | 0 | 0 | 0 |
| Rejected (b) | 1 | 1 | 4 |
| Rejected (c) | 7 | 7 | 3 |

All three builds have identical first compiler outcomes: 843 extract,
168 entry and seven codegen failures. These entry failures include 126
non-scalar argument and 26 unsupported result shapes. The comparison does
not reinterpret those earlier exclusions as verifier rejections. The
[full table](../../experiments/v-verifier/btf-unified-20261005.tsv) preserves all 1,031 outcomes.

Before entry generation, recovery restores **98 import prototypes in 31 of
188 modules** and records 1,983 pointer descriptions, 86 integer-carried
descriptions and 2,001 field accesses. The 20 post-dispatch invocations restore
no further prototypes and record 43 pointer descriptions and 28 accesses.
Five of the 13 emitted objects change DWARF metadata; all 13 retain identical
BTF, executable bytes and stock verdicts. The erased-import pipeline fixture
changes emitted BTF, but no type-recovery admission gain is claimed here.

<a id="btf-unified-observed-license-loss-at-the-ir-origin"></a>
## Observed license loss at the IR origin

The paired load exposes six non-GPL restrictions. The slot pass already emits
`GPL`, but the recipe's `internalize,globaldce` removes its unreferenced global.
The previous object test manually whitelisted the license, masking the loss.
The compiler now retains its generated license with LLVM's
`appendToCompilerUsed`. The test uses the actual entry-only public API and
asserts the emitted `license` section contains `GPL\0`; it fails on the old
plugin and all six slot tests pass after the fix. No ELF repair is used.

All 13 final objects retain the license and have executable sections identical
to the preceding type-only objects. `rcu_is_cpu_rrupt_from_idle` is the sole
new admission. The other five former license failures reach three readonly
memory failures and two denied atomic KOperation imports; the existing readonly
failure remains. The remaining (c) roots are
`calc_global_load` (missing `jiffies` BTF VAR), `recalc_sigpending` and
`set_personality_64bit` (denied atomic imports). The 27-function binary audit
finds zero callx, R11 operands or invalid terminal forms.

Three real four-vCPU KVM batches complete all 39 loads and guest-end markers:
control, type-only and final license retention. The stock Linux 7.1.8 checker,
its limits and the C loader remain unchanged. Each harness returns 1 because
the pinned exit helper fails `ioperm` and QEMU returns 0; raw wire logs and
statuses are retained. LLVM/Clang: 18.1.3. Matching image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Guest libbpf SHA-256:
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.

Raw compiler/source snapshots, cut inputs, recipes, regressions, all three
object sets, audit, comparisons and guest output:
`results/v-btf-unified-20261005.tar.gz`. Disposable work is removed after
archiving. The original 30 form repairs remain IR-origin fixes; this round's
additional repair retains load metadata at its IR origin.

**End counts: narrow unified cut 13 compiled / 6 accepted; rejection classes
(a)/(b)/(c) 0/4/3. Composed execution is unmeasured; V composed gain is 0.
The historical diagnostic census remains 892 compiled / 222 accepted,
classes 101/57/512, and was not reloaded or augmented by this result.**

<a id="cut-pointer"></a>

## Original report: `experiments/v-verifier/CUT-POINTER.md`

<a id="cut-pointer-cut-mode-pointer-rejection-audit-2026-10-04"></a>
# Cut-mode pointer rejection audit (2026-10-04)

The pinned matching-image BusyBox cut run has 1,031 selected functions, 855
BPF objects, and 140 stock-verifier admissions. Its image is Linux
`f696333e3` (`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`);
the linked Clang/LLVM 18.1.3 IR is
`c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`.
The raw four-CPU KVM baseline is
`results/u-closure-20261004/canonical-cut/`; the extracted per-root
diagnostics are `results/v-cut-pointer-audit-20261004/pointer-failures.tsv`.

| First verifier diagnostic and source pattern | Roots |
| --- | ---: |
| Native import is not an allowed kfunc; 221 distinct callees with bodies in the linked IR | 322 |
| Native read-only pointer write | 15 |
| Pointer range or arithmetic | 11 |
| Per-CPU pointer provenance | 7 |
| Unbounded loop | 6 |
| Pointer bitwise operation | 4 |
| Typed effect or memory argument | 4 |
| **Total pointer-type first failures** | **369** |

The denied-import cluster spans source files rather than one subsystem:
`fs/namei.c` has 17 roots, `mm/vma.c` 16, and `fs/file.c` and
`fs/namespace.c` 13 each. Its most frequent denied callees are `_raw_spin_lock` (29),
`_raw_spin_lock_irqsave` (13), and `kmem_cache_alloc_noprof` (8). The stock
verifier's denial is valid: FUNC BTF visibility does not grant kfunc call
permission. A source body exists in the exact linked IR for every one of the
221 named callees.

I tested a generic feedback-driven split rule: when a native import was
denied by the stock verifier, keep its linked-IR body in the caller's BPF
unit. The 221 names are extracted from guest errors, never hand selected.
This leaves the source body and stock verifier intact. The first 322-root
trial compiled 178 objects and admitted 36 in four-CPU KVM, versus 322
objects and zero admissions for those roots in the original cut. The broad
fallback made 110 roots stop at an unmapped x86 operation in a retained
callee. Its raw run is archived at
`results/v-cut-denied-fallback-20261004/pilot322.tar.gz`.

A second generic preflight filter retained only the 163 denied callees whose
source closures clear the pinned P x86 preflight. Its 322-root four-CPU KVM
trial compiled **280** and admitted **38**. It preserved all 36 broad-trial
admissions and newly admitted `anon_vma_clone` and `free_bprm`. The measured
subset movement from the original cut is **-42 compiled, +38 admitted**.
Its raw objects, coverage, and guest logs are in
`results/v-cut-denied-fallback-20261004/safe322/`. The temporary splitter
and generated deny/preflight tables are under
`results/v-cut-pointer-audit-20261004/`.

The full 1,031-root paired trial used the same image, linked IR, P table,
entry settings and 163-name filter. All eight four-vCPU KVM guest batches
exited 0 and recorded 778 matched begin/end case markers. The raw fallback
variant compiled **778** objects and admitted **173**; it gained 43 admissions
and lost ten prior admissions compared with the first cut. Retaining more
source also made 86 formerly compiled roots fail codegen, while nine newly
compiled. The raw variant therefore moves **-77 compiled / +33 admitted**.
The standard per-root verified-object selector keeps the admitted fallback
object when it passes, and otherwise retains the original cut object. After
the first full rerun, this gave **864 compiled / 183 admitted** against the
first cut's 855 / 140. Raw:
`results/v-cut-denied-fallback-20261004/full1031/`; selected coverage and
object paths: `results/v-cut-denied-fallback-20261004/selected/`.

The first selected census exposed eleven additional denied callee names;
nine cleared the same-image source preflight. The first rerun's binding
table showed twelve roots importing them. Recompiling those twelve with the
same generic rule admitted `pick_task_fair` and `internal_add_timer`; the
other ten kept their previously selected objects. The next feedback pass
exposed two more preflight-clear names in two roots. Recompiling those two
admitted `mmap_action_prepare`. The two incremental KVM rounds exited 0 and
recorded matched guest case markers. Per-root selection across all 1,031
rows now gives **864 compiled / 186 admitted**, or **+9 compiled / +46
admitted** over the original cut. Round raw and complete selected tables:
`results/v-cut-denied-fallback-20261004/{round2-nine,round3-two,selected-round3}/`.
The changed filter names occur only in the roots reevaluated according to
the full split binding table; other per-function units retain their exact
prior objects. No newly exposed denied name remains in the selected guest
failures. The remaining `verifier_pointer_type` first-failure count is 193,
including 130 denied native imports whose source bodies either failed
preflight or whose expanded units failed compilation/admission. The next
distinct group is 20 writes through pointers that the verifier exposes as
read-only.

Selecting among this lane's final objects and U's independently verified
provider-cut objects yields **868 compiled / 196 admitted** on the same
cohort (`results/v-cut-denied-fallback-20261004/combined-u-v/`). Every
selected compiled object path exists. This is a selection of already checked
variants, not a new guest execution or a composed-function result.

The rule is in the opt-in `--denied-native-imports` splitter and driver path.
The filter is generated by `select_denied_imports.py` from stock-verifier
guest failures and the matching-image source preflight. The production path
compiled and admitted `__sigqueue_free` and `update_deadline` in a two-root
four-vCPU KVM smoke run, versus zero admissions for these roots in the first
cut (`results/v-cut-pointer-audit-20261004/driver-smoke/`). The full paired
trial used the experimental splitter implementing the same rule with the
pinned driver revision; the production splitter also passed `test_cut.py`.

These are synthetic-entry verifier admissions. Neither the focused nor full
trial ran the new functions as composed BusyBox providers. The most recent
pinned-cohort route measured 23 substituted and 20 exercised functions; the
composed-function movement for this rule is **unmeasured**. Arena compat
isolation is not type verification. No verifier code, verifier budget, or
kernel source changed in these trials.

<a id="koperation-result-types"></a>

## Original report: `experiments/v-verifier/KOPERATION-RESULT-TYPES.md`

<a id="koperation-result-types-native-result-type-origins-2026-10-06"></a>
# Native result type origins, 2026-10-06

The C++ LLVM producer now retains the native FUNC ID on KOperation calls and
native VAR identity on typed helper results replacing source VAR reads.
The libbpf type pass recovers those pointer returns and propagates their
pointee through full-width conversions, constant offsets and native fields.
The stock verifier, its limits and kernel source are unchanged.

`b6c94689` adds the metadata interface, `c03714c4` adds its libbpf consumer,
`56fe285c` attaches it at the LLVM emission origins, and `db39f5fc` excludes
opaque pointees. KOperation aggregate results describe only r0/extractvalue
zero; echoed argument-register outputs have no native return description.
Native VAR descriptions seed only the actual typed pointer result, never a
numeric address helper. Scalar/void returns, narrow values, malformed or
missing IDs, non-FUNC nodes, unsupported tags and incomplete pointees remain
untyped. The descriptions confer no allocation bounds, pointer trust,
lifetime or ownership.

The measured source table selects the stock current-task helper rule rather
than the older current-task KOperation rule. At that LLVM emission origin,
the pointer return now retains the original VAR identity, without new
pointee names or field offsets in the compiler. Both origins are exercised
by the compiler fixtures; this does not establish that the cohort uses them.
The optional pointer-read experiment consumes these origins to type
exact child-pointer dereferences through standard `bpf_rdonly_cast`; it remains
outside the product pipeline and retains original null tests and raw values.

<a id="koperation-result-types-host-checks"></a>
## Host checks

LLVM/libbpf fixtures cover four eligible origins and fourteen exclusions,
with all eighteen raw null tests preserved. The checks include scalar and
packed KOperation returns, constant-offset chains, native VAR pointer results,
scalar/void variables, unsupported tags, unknown IDs and non-r0 outputs.
Repeating type recovery preserves executable bytes; the optional consumer
rewrites four reads and is idempotent. Both actual producer paths are exercised
through the real LLVM lifter: stock helper/VAR and KOperation/FUNC. Existing
source-type/ABI tests and the eight pointer-read cases pass.

Reproduce:

```
tools/componentizer/build-btf-types.sh .build/v-koperation-types
experiments/v-verifier/build-native-pointer-reads.sh .build/v-koperation-types
python3 tools/componentizer/test_koperation_types.py --plugin .build/v-koperation-types/btf-types.so --consumer .build/v-koperation-types/native-pointer-reads.so --lifter .build/v-koperation-types/candidate-lifter.so
```

The lifter is built from the C++ producer with ordinary LLVM flags, as in
`tools/componentizer/plan/test_asm_lifter.py`; no source or IR regex generator
runs in this experiment. Host checks are compiler diagnostics, not KVM claims.

<a id="koperation-result-types-paired-matching-measurement"></a>
## Paired matching measurement

The frozen comparison uses the **992-function c850dcfc0 cohort** and
its durable `unified-4b8b168e` runtime image, native BTF and recorded C++ symbol
identities. Image SHA-256:
`45921f40df156573e8299f4c3b81ba141231c668b97e2c9bfb32758405a2e13d`.
The control lifter is committed `522f2d52`; the candidate differs only in the
new origin annotations. Both run the same type pass and optional read consumer.
Other lanes' pending IRQ changes are excluded from this paired recipe.

The shared native build directory advanced during input capture. That was
caught before cohort codegen or loading; its host-only input attempt is
excluded. The durable runtime ELF/image, exact recorded address table and
KOperation IDs freshly resolved from that image supply the corrected recipes.
The exact canonical cohort names match the protected compiler selection.

Both recipes attempt all 992 roots afresh and emit **769**. The other
223 roots stop at codegen (145), entry (65), source extraction (11) or
lowering (2). No recorded non-emitted outcome is reused. Both complete
stock KVM loads accept **22/769**, with rejected classes **193/42/512**.
There are **zero stock-load verdict changes and zero changed raw load
diagnostics**. Non-emitted stages also match; 56 compiler diagnostic strings
vary and remain visible in the paired table.

The full cohort reports **zero eligible KOperation pointer results and zero
native VAR pointer results** for these new origin rules. This is a compiler
capability demonstrated in the fixtures, not an exercised cohort improvement.
The existing optional consumer rewrites **131 reads across 51 cuts in each
arm**, with no additional rewrites. All 769 objects are compared: 766 are
identical in their entirety; three serial8250 objects differ in executable
bytes (`serial8250_default_handle_irq`, `serial8250_handle_irq_locked`,
`serial8250_modem_status`), matching the previously observed variable
emissions. Their verdicts and raw diagnostics are unchanged.

Real composed KVM loads/binds 22 and exercises/runs **20 clean functions**:
**1,823 compiled calls, zero fallbacks**, successful BusyBox output equal to
native, QEMU exit zero. The already admitted rewritten `vruntime_eligible`
runs 76 calls and `is_mergeable_anon_vma` five. No new provider is admitted;
**V admission/composed gain 0**. The two unexercised bindings do not count as
running functions. All three complete guests hold the shared KVM lock and
use 2 GiB; compiler workers are capped at four. No kernel build or LTO link
is performed by this lane.

The `do_sys_openat2` focused replay emits exactly the full candidate object.
LLVM API inspection finds no new origin in that cut, and all twelve null
comparisons before/after the optional consumer are identical. Its actual
before/after lifter and consumer bitcode is retained as a diagnostic sample.
Native BTF does contain the eligible pointer signatures: VAR `current_task`
38063 and FUNC `bpf_ebpfos_kop_current_task` 33790 both describe pointer 262
to complete `task_struct` 57259. Those numbers come from the measured image;
the compiler contains no such type IDs.

<a id="koperation-result-types-emitted-forms-and-corrected-flag-lookup"></a>
## Emitted forms and corrected flag lookup

Both emitted-form audits cover **769 objects / 2,553 functions / 769
published exits / 47 KOperation sidecars**. They find zero indirect-call
forms, reserved-register operands or invalid terminals when using the actual
registered native no-return flag. Earlier repairs of the 30 targeted original
forms remain at their LLVM origins; see [the repair report](#abi-type-propagation).

An initial audit without native flags reports the private `__get_user_pages`
terminal. The actual `bpf_ebpfos_effect_fatal_bug` FUNC ID 33737 is registered
with flags **131072 (`KF_NORETURN`)**. Resolved BTF-ID sets sort ID/flag pairs;
the old function-label address instead contains another FUNC ID, 33739, with
flags zero. Reading that stale label position produced the earlier false
invalid-terminal claim. The corrected read-only audit matches actual BTF IDs
inside the set and accepts only the registered no-return terminal. No compiler,
kernel or verifier change is involved in that correction.

Rechecking the prior cited image
`90717257cc01231afc0f804d1a68d87e6d615e990d37382ec4b4399e2f226897`
finds the same issue: actual FUNC 33769 has `KF_NORETURN`, while the old label
position contains FUNC 33771 with flags zero. The previous flags-zero claims
in [storage reads](../../experiments/v-verifier/BTF-STORAGE-READS.md) and [pointer reads](../../experiments/v-verifier/BTF-POINTER-READS.md)
are corrected. Their acceptance, execution and byte-comparison results remain
unchanged. Initial audit failures and both actual-image flag diagnostics are
retained rather than discarded.

The original **1,031-function f696333e3 cohort is not rerun** here. Its last
verified exact-object reload remains **784 compiled / 9 accepted**, classes
**24/17/734**, as documented in [the prior report](../../experiments/v-verifier/BTF-STORAGE-READS.md).

<a id="koperation-result-types-evidence"></a>
## Evidence

LLVM **18.1.3**, libbpf C BTF API, stock Linux **7.1.8** checker and existing
verifier limits. [All 992 paired rows](../../experiments/v-verifier/koperation-result-types-20261006.tsv)
retain stages, verdicts, classes, origin/read counts and raw first failures.
The largest remaining load clusters include 258 native-kfunc permissions,
118 typed container offsets and 70 scalar dereferences. The new origin rules
alone do not supply allocation extent, write authority or lifetime for those
boundaries.

Raw evidence: `results/v-koperation-types-20261006.tar.gz`. It retains both
actual object sets, protected compiler assets and source snapshots, source-unit
hashes, stock/composed wire and decoded output, raw failures, corrected form
checks and flag diagnostics. This commit explicitly cites focused binary IR
`focus/before-lifter.bc`, `focus/after-lifter.bc`,
`focus/before-native-pointer-reads.bc`, `focus/after-native-pointer-reads.bc`.
Whole-cohort IR and full native ELF/images stay outside results. The exact
canonical runtime image is referenced by its durable path and hash above.
Removed product Python generators are never restored or called.

Archive SHA-256:
`abd58aa7f2b65551b570ee9f2bfac9da55bd24aeb9a336ebdb8f6d3048424c87`. All **75,371** archived files match their hashes;
gzip integrity passes. Archive size: **447,578,230 bytes**. The completed
`.build/v-koperation-types` directory and expanded results are removed.

**End counts: matching 769 / 22 accepted, (a)/(b)/(c) 193/42/512;
20 clean composed functions; V gain 0. Original last verified 784 / 9
accepted, classes 24/17/734, not rerun.**

<a id="list-predicate-pilots"></a>

## Original report: `experiments/v-verifier/LIST-PREDICATE-PILOTS.md`

<a id="list-predicate-pilots-native-list-predicates-and-one-bitfield-reader-2026-10-06"></a>
# Native-list predicates and one bitfield reader, 2026-10-06

Two real current-cohort functions now pass the native-list **predicate**
subset: `is_mergeable_anon_vma` and `reusable_anon_vma`. Their complete
original bodies are compiled by existing C++ LLVM passes, stock admitted,
bound and called in place. This is a bounded read/predicate demonstration;
list traversal, container conversion and writable links remain unproven.
One bitfield reader, `tracefs_d_revalidate`, also runs, below the required
paired pilot threshold. No broad rollout or whole-cohort gain is claimed.

<a id="list-predicate-pilots-actual-execution"></a>
## Actual execution

| Function | Idiom | Fresh stock admitted | Default BusyBox compiled calls | Focused compiled calls | Fallbacks |
| --- | --- | ---: | ---: | ---: | ---: |
| `is_mergeable_anon_vma` | Native-list singularity predicate | 1 | 5 | 425 | 0 |
| `reusable_anon_vma` | Native-list singularity predicate; READ_ONCE pointer result | 1 | 14 | 250 | 0 |
| `tracefs_d_revalidate` | `eventfs_inode::is_freed` bitfield read | 1 | 0 | 3,552 | 0 |

The default pipe-and-cat BusyBox workload runs **2/3**, **19 compiled calls**.
The focused workload runs **3/3**, **4,227 compiled calls**, zero fallbacks.
Both have native-equal stdout, workload exit zero and first divergence **−1**.
Each guest uses **four vCPUs / 3 GiB**, reaches `F_GUEST_END`, exits QEMU zero
and has empty console recovery. The separate fresh stock-load guest admits
all three objects. First load-rejection classes **(a)/(b)/(c) = 0/0/0**.

The focused workload retains pipe-and-cat, runs a userspace
[VMA split/merge/fork/fault program](../../experiments/v-verifier/list_predicate_workload.c) for 64 rounds,
and performs 32 tracefs event-directory lookup rounds through
[BusyBox](../../experiments/v-verifier/list-predicate-workload.sh). The same executable and shell script
run before and after binding. The demonstration covers those source-valid
states; it is not exhaustive testing of list shapes, concurrent destruction,
bitfield values or native memory state. Counters cover the workload interval
and its control boundaries, not a call-share denominator.

The list predicates preserve typed head-link loads, empty/singular branches,
raw address comparisons and the source READ_ONCE. They need no iterator or
negative-offset cast. Native callers retain their synchronization; L1 supplies
ordinary typed entry and epoch leases. Readonly layout is not write authority
or an acquired object reference. See the
[list design](../idioms/lists-container-of.md) and
[union/bitfield limits](../idioms/unions-bitfields.md).

<a id="list-predicate-pilots-observed-kbuild-cache-defect-and-repair"></a>
## Observed Kbuild cache defect and repair

The first image admits all three objects but rejects all three bindings with
`ENOENT`: **3 admitted / 0 bound / 0 running**. Its symbol map still contains
the previous two per-CPU binding records. These actual failed stock-load and
composition guests are retained, not counted as execution.

The LLVM native-entry passes read cohort and ABI inputs from the environment.
Kbuild's unchanged command did not depend on their contents. Recreating the
source with `git archive` preserves old source timestamps, so it did not force
recompilation. The generic native builder now includes a content key for the
cohort, source BTF, ABI, pass binaries and supplied authority/context inputs
in `KCFLAGS`. Kbuild's existing command-change rule then rebuilds the objects.
Python computes build configuration; C++ produces all code. This key fixes
observed cache invalidation and adds no runtime admission rule.

The rebuilt image contains exactly the three requested binding records. All
three freshly recompiled BPF objects are loaded again against its actual BTF,
published, bound and exercised. Original Linux bodies and the stock verifier
are unchanged. The optional guest workload/program inputs are orchestration;
the composer runs the same supplied script in both arms. The load-only control
uses separate output files so composition cannot overwrite its comparison.

<a id="list-predicate-pilots-identities-and-retention"></a>
## Identities and retention

Source and canonical cohort: **1,012 functions**, Linux **7.1.8** kernel
**2d3e88d9fb7725029ffa85e56a6374b204d77a57**, LLVM **18.1.3**;
`/workspaces/canonical/20261006-2d3e88d9f/`. Compiler C++ is frozen at
**3206638dcbc0d9df33a1fd5560e020b30b8b494e**. Native C is the committed source
snapshot. The three immutable source cuts contain no native imports; source
ABI stays canonical, while BTF IDs, symbols and KOperation data are refreshed
from the actual pilot image.

Final image SHA-256:
`1af78b152dfbf577f398771b303e75662e09fe0d590e80bef9bd7b4ee7d459d6`.
The read-only emitted-form audit passes **3 objects / 7 functions / 3 published
exits**, no sidecars or invalid forms. Prior fixes for the 30 invalid forms
remain at their IR origins. The upstream classifier is unchanged, SHA-256
`e4a20c62e2a46eae253379992da8371ee0a6ea9871f83bdf065b71d5973194ac`.
No verifier budgets, bytecode post-processing or kernel function rewrites.
Arena compatibility provides isolation, not verification; these results use
stock verified components.

Raw evidence: `results/v-list-predicates-2d3e88d-20261006.tar.gz`, containing
both images/ELFs/maps/configs, all six completed guest transcripts, all emitted
objects and source cuts, effective commands, source snapshots, the frozen C++
tools, workloads, the import/ABI reports and the cache-failure diagnosis.
Large whole-kernel IR remains canonical. The one active build variant reuses
its Kbuild output; completed cuts and source snapshots are retired after
experiments readback and gzip validation.

Archive SHA-256:
`d8dcb7de492b2f6edcecc2d479b6c9758e2511aa2c917a054be5974ea00ce21b`;
**88,506,535 bytes / 671 files / 670 payload hashes verified**, gzip test pass.
Expanded results, completed cuts and the 1.8 GiB source snapshot are removed;
the active owned build is **730 MiB**.

M2's committed `03192afa` census is frozen with this run: per-CPU **460/344**,
list/tree **260/210**, container candidates **122/94**, stored/SSA tagged
pointer candidates **99/70**, RCU **97/74**, user copies **34/12** (current
roots/projected prior-pin load rejections). Union/bitfield payoff is unranked.
These overlapping candidate counts are not new-pin admissions. RCU, user-copy,
tagged-pointer, general container and union designs remain unproven.

M2 subsequently lands `18bde08e`, adding inlined native API scopes: the direct
type counts above are unchanged, but native-import RCU effects become
**305/229** and the joint bundle grows to **404** candidate roots. The current
[design index](../idioms/README.md) uses that census; the raw run keeps
the `03192afa` snapshot actually used during pilot selection.

**End counts: 3 accepted / 3 running focused (2 running default), classes
(a)/(b)/(c) 0/0/0. Native-list predicates: 2 admitted / 2 running.**

<a id="status"></a>

## Original report: `experiments/v-verifier/STATUS.md`

<a id="status-verifier-rejection-lane-2026-10-06"></a>
# Verifier rejection lane, 2026-10-06

<a id="status-whole-image-type-rules-2026-10-07"></a>
## Whole-image type rules, 2026-10-07

[Full-barrier rollout](#whole-image): all 20,965 IR bodies processed;
374 barriers in 223 functions lowered, with one private scratch word per
function. The representative Linux differential passes 2,048 paired KVM
cases, zero differences. Admission gain awaits WK's full-run comparison;
no whole-image admission increase is claimed yet. Earlier closure reports
below record historical results.

<a id="status-current-type-lane-work-2026-10-07"></a>
## Current type-lane work, 2026-10-07

The [full-window adjusted-view bound fix](#type-closure-dynptr-access)
is complete: 2,048 paired KVM cases, zero differences, unchanged stock
rules and limits. The [full-barrier compiler lowering](#type-closure-rcu-fences)
admits the original named segmented-list constructor and ordered count update:
2,048 paired KVM cases, zero differences, exact-object canonical admission
and an unchanged source/body/execution join. Confirmed V totals are now
**25 accepted/running functions, eight traced, 44,096 paired cases**.

The [RCU callback-list prerequisite](#type-closure-rcu-callback-lists)
admits the complete four-source-body group after ordinary inlining and
runs 2,048 additional diagnostic KVM pairs with zero differences. Its
exports construct their own pointer fields. The unchanged coverage join
excludes its inlined roots, so confirmed totals stay unchanged. This is
private callback-list data, with no read-side protection or grace period.

The requested [RCU read-side](#type-closure-rcu-read-side) and
[user-memory transfer](#type-closure-user-memory) pilots remain incomplete.
Seven read-side assembly sites require current-CPU state, real scheduler
callees and trap handling; eleven user-transfer sites still require runtime
address limits, access state, fault accesses/fixups and copy alternatives.
The smaller SRCU enter/exit selection has no scheduler dependency. Its full
barriers now lower, leaving two GS-relative increments and genuine per-CPU
owner/runtime context as blockers. Its source input-construction audit also
retains the static domain's timer callback; the conservative dynamic-constructor
expansion reaches 5,065 definitions and unresolved indirect calls. This inventory
is not a completed owner closure. Ordered callback counts do not establish
read-side protection.
Neither requested pilot has stock admission or paired KVM execution.
The [assembly dependency repair](#type-closure-assembly-deps) now discovers
machine callees before LLVM extraction and retains literal callees through
native optimization. The ordered-counter regression passes 2,048 repeated
KVM pairs and exact-object canonical admission; totals remain unchanged.
The [nested assembly-call lowering](#type-closure-rcu-calls) retains calls
to source-supplied nullary void C bodies and invalidates caller-saved state.
Its compiler fixture passes 100,000 host and 2,048 separate-guest KVM pairs,
zero differences, under unchanged stock rules. The first original RCU thunk
retry reached an unbound direction-flag failure; no Linux pilot coverage was added.
The [source direction-flag analysis](#type-closure-rcu-df) now compiles
the thunk for the two selected C callers, preserving its scheduler call.
Twenty-eight compiler controls and 2,048 compiler-fixture KVM pairs pass with
zero differences. Whole-source selection gets past the thunk and stops at
unresolved `__top_init_kernel_stack` storage. Current-CPU and scheduler
context remain open; neither requested Linux pilot is complete. Totals stay
unchanged.
The [linker-storage prerequisite](#type-closure-rcu-storage) retains the
original zero-filled reservation and its stack-frame view. Whole-source
selection gets past `__top_init_kernel_stack` and stops at `init_top_pgt`.
Stronger stack alignment and current-CPU/scheduler context remain unresolved.
Nine compiler controls, 10,000 host comparisons and 2,048 compiler-fixture
KVM pairs pass, zero differences. No Linux function or pilot coverage is added.
The [continued RCU dependency scan](#type-closure-rcu-dependencies) reports
the known failures after the first missing storage definition: 5,067 defined
functions, fifty missing storage definitions and 1,052 unresolved indirect
sites. The two-body SRCU pair still lacks an owner; retaining its real owner
expands the conservative inventory to thousands of dependencies. Failed scans
emit no closure or selection; successful extraction remains byte-identical.
This adds compiler diagnostics, zero Linux admissions and zero KVM cases.
Earlier sections record totals at their respective completed steps.


<a id="status-end-state-source-created-pointer-union-descriptors-2026-10-07"></a>
## End state: source-created pointer-union descriptors (2026-10-07)

The original `bpf_dynptr_init`, `bpf_dynptr_set_rdonly`, `bpf_dynptr_adjust`
and `bpf_dynptr_data` closures admit/run in four-vCPU KVM: **2,048 paired
returns and forty-word states, zero differences** against separate native
source execution. Source exports construct the active LOCAL pointer
alternative, flags and bounds. The unchanged checker joins exact-object
canonical admission with all six loaded bodies and actual execution.
[Proof, identities, raw failure and evidence](#type-closure-dynptr).

The full-width backing pointer remains usable through its source union
field and integer-shaped wrapper ABI. The admitted fixture observes
returned views by identity and reads the unchanged backing pointer, with
131,072 paired backing-byte observations. The returned-view dereference
control still rejects: an upper-half 32-bit stack reload loses its offset
bound. This limitation is retained, not claimed fixed. Other alternatives,
resource lifetime and independent public exports remain open.

**V totals: 23 confirmed accepted/running configured-image functions, eight
traced, 40,000 paired cases.** Four exports are new to V's type ledger;
the constructor and read-only setter were already proved by U, so only two
are new across lanes before M2 deduplication. Successful program classes
(a)/(b)/(c): **0/0/0**; one composed returned-access control: **0/1/0**.
No rollout, cohort recount or all-eBPF boot is claimed.

| Type idiom | Design written | Confirmed pilot functions | Admitted/running |
| --- | --- | --- | ---: |
| Lists/container/record | Yes | Two VMA/list predicates, two container rotations, record iterator | 5/5 |
| Per-CPU, explicit-index subset | Yes | `arch_set_cpu_capacity`, `arch_scale_cpu_capacity` | 2/2 |
| RCU | Yes | No completed closure | 0/0 |
| User copies | Yes | No completed closure | 0/0 |
| Tagged pointers | Yes | `folio_mapping`, `folio_anon_vma`, `page_address_in_vma` | 3/3 |
| Unions/bitfields | Yes | Prior nine functions plus four descriptor exports | 13/13 |

The two postorder algorithms and inlined kset constructor retain their
five diagnostic selections, 3,584 paired cases and zero confirmed coverage.
Earlier sections record counts at their respective completed steps.

<a id="status-end-state-byte-updates-and-source-created-lists-2026-10-07"></a>
## End state: byte updates and source-created lists (2026-10-07)

The original `alps_decode_buttons_v3` and `kset_init` closures admit/run in
four-vCPU KVM: **5,376 paired returns and forty-word states, zero differences**.
ALPS includes 256 overlapping packet/output inputs and retains all six
source rereads and stores. Kset's export constructs its own two lists in
the allocating frame after ordinary LLVM inlining; the named-callee control
retains its stock cross-frame pointer-store rejection. Final IR retains live
byte/pointer observations. Both exact objects pass canonical stock admission.
[Proof, controls, census and evidence](#type-closure-bitfield-updates).

ALPS passes the unchanged source/body/execution join and adds one confirmed
configured-image function. The inlined constructor stays diagnostic. Neither
is in the BusyBox trace. **V totals: 19 confirmed accepted/running functions,
eight traced, 37,952 paired cases.** The earlier 4,096-case ALPS selection is
retained as a disjoint baseline and counted through the expanded selection
once. Selected final program classes (a)/(b)/(c): **0/0/0**; one composed
control program: **0/1/0**. The optional read-only C++ storage scan finds
596 bitfield-containing store sites in 297 configured functions; it adds no
admission claim or broad rollout.

| Type idiom | Design written | Confirmed pilot functions | Admitted/running |
| --- | --- | --- | ---: |
| Lists/container/record | Yes | Two VMA/list predicates, two container rotations, record iterator | 5/5 |
| Per-CPU, explicit-index subset | Yes | `arch_set_cpu_capacity`, `arch_scale_cpu_capacity` | 2/2 |
| RCU | Yes | No completed closure | 0/0 |
| User copies | Yes | No completed closure | 0/0 |
| Tagged pointers | Yes | `folio_mapping`, `folio_anon_vma`, `page_address_in_vma` | 3/3 |
| Unions/bitfields | Yes | Prior eight source functions plus `alps_decode_buttons_v3` | 9/9 |

Additional diagnostic algorithms: two postorder tree algorithms and the kset
constructor. Their five successful selections total 3,584 paired cases and
add zero confirmed coverage. Current-CPU/RCU/user-fault contracts, shared
updates, general pointer unions and public constructors remain unproven.
No cohort recount or all-eBPF boot is claimed. Earlier sections record the
counts at their respective completed steps.

<a id="status-end-state-sibling-descent-and-live-word-observations-2026-10-07"></a>
## End state: sibling descent and live word observations (2026-10-07)

The complete original `rb_first_postorder` and `rb_next_postorder` algorithms
now admit/run on four banks of private tree inputs: **2,048 paired returns
and forty-word states, zero differences**, in separate four-vCPU KVM guests.
The successor reaches the deepest sibling node through both left and right
paths. Both exact objects also pass canonical stock admission. Four volatile
full-word equality observations survive in each final IR; all **8,192
executed flags** equal one. Earlier readonly flags were optimized constants;
their archived comparisons remain logical states rather than independent
byte observations. [Proof, controls and results](#type-closure-tree-topologies).

C++ recognizes a pure Boolean LLVM condition marker and actual private-RAM
volatile observations without changing their instructions. Unknown calls,
address-carrying markers, public/atomic observations and volatile decoders
remain excluded. Three supported host forms, eighteen exclusions, source
store/read preservation and idempotence pass. A read-only LLVM regression
rejects the earlier constant-flag fixture and finds four actual observations
in each final IR.

The checker is unchanged by V; the default coverage joins reject these
inlined roots without a replay. **Confirmed V coverage stays at 18 accepted/
running configured-image functions, eight traced and 33,600 paired cases.**
The four successful recorded tree selections across two algorithms total
2,560 diagnostic pairs. Selected final classes (a)/(b)/(c): **0/0/0**;
two recorded failed controls: **0/2/0**. All six designs are written;
confirmed per-idiom counts remain the table below. No rollout, cohort
recount, shared lifetime proof or all-eBPF boot is claimed.

<a id="status-end-state-private-encoded-parent-relation-2026-10-07"></a>
## End state: private encoded-parent relation (2026-10-07)

The complete original `rb_next_postorder` algorithm now admits/runs inside its
owning compiled fixture: **256 paired returns and forty-word states, zero
differences** in separate four-vCPU KVM guests. The exact object also passes
canonical stock admission. A generic C++ rule proves all private encoded-word
producers and carries their actual bases as compiler temporaries; each original
word store, field and layout remains. Unknown calls, escapes, partial/atomic/
volatile writes and missing initialization are excluded. Host diagnostics
compare 3,072 observations, with fourteen excluded controls and idempotence.
[Proof, pilots and limits](#type-closure-private-parents).

The unchanged checker excludes this inlined root. Together with the earlier
first-node pilot, **two complete tree algorithms now admit/run on 512
diagnostic inputs**. Confirmed V coverage remains **18 accepted/running
configured-image functions, eight traced and 33,600 paired cases**. Selected
final closure classes (a)/(b)/(c): **0/0/0**; prior successor control: **0/1/0**.
All six designs are written, with confirmed per-idiom counts in the table
below. No rollout, full-cohort recount or all-eBPF boot is claimed.

<a id="status-end-state-postorder-inlining-diagnostic-2026-10-07"></a>
## End state: postorder inlining diagnostic (2026-10-07)

Ordinary LLVM inlining admits the complete original `rb_first_postorder`
algorithm inside its owning eBPF fixture. Separate four-vCPU KVM runs match
all **256 returns and forty-word states**, and the byte-identical object
passes stock admission on the canonical image. C++ conservatively carries
source builtin restrictions into fixture optimizer context; source loads,
branches and backedges remain. The inlined successor still rejects its
parent/color mask. [Report](#type-closure-tree-inlining).

The unchanged M2 checker rejects the positive pilot's coverage join because
its measured source root is inlined. **Confirmed V totals stay at 18
accepted/running configured-image functions, eight traced and 33,600 paired
cases.** This diagnostic contributes no headline count or broad rollout.
For the two inlining pilots, one closure algorithm is admitted/running and
one is rejected; classes (a)/(b)/(c): **0/1/0**. RCU and user-copy complete
closures remain unproved. All six type designs are written; the confirmed
per-idiom counts remain the table below.

<a id="status-end-state-cpu-instance-updatequery-2026-10-07"></a>
## End state: CPU-instance update/query (2026-10-07)

The complete original `arch_set_cpu_capacity` and `arch_scale_cpu_capacity`
closures are now admitted together: **one new configured-image source
function, 2,048 paired inputs and forty-word states, zero differences**.
Each input calls both exports; the source setter produces both selected
fields and the source getter reads the result. Eight whole source-BTF objects
retain their untouched fields and instances. Two separate four-vCPU KVM guests
complete; exact-object canonical admission retains all three bodies and M2's
source/body/execution join succeeds. [Report](#type-closure-percpu-update).

The generic C++ slot rule now admits bounded stores into distinct actual
owned objects and can preserve slot facts across that defined leaf call.
Unknown effects, unbounded offsets, atomic writes and slot escapes remain
excluded. The original five-/one-argument source ABIs, divisions, branches,
volatile stores/loads and order remain. Host diagnostics compare 4,608
observations with fourteen excluded controls, zero differences and idempotence.
The final bounded compiler re-emits the byte-identical executed object and
the prior read-only query object. Current-CPU state, migration, allocation,
concurrent publication and public writer contracts remain unfinished.

| Type idiom | Design written | Pilot source functions | Admitted/running |
| --- | --- | --- | ---: |
| Lists/container/record | Yes | VMA/list predicates, two container rotations, record iterator | 5/5 |
| Per-CPU, scoped explicit indices | Yes | `arch_set_cpu_capacity`, `arch_scale_cpu_capacity` | 2/2 |
| RCU | Yes | No completed closure | 0/0 |
| User copies | Yes | No completed closure | 0/0 |
| Tagged pointers | Yes | `folio_mapping`, `folio_anon_vma`, `page_address_in_vma` | 3/3 |
| Unions/bitfields; flag/callable predicates | Yes | VMA flags/writeback predicates, event fields, dentry bitfields | 8/8 |

**End counts: 18 distinct V accepted/running configured-image functions,
eight BusyBox-traced functions, 33,600 paired cases. Final selected closure
classes (a)/(b)/(c): 0/0/0; baseline composed-object classes: 1/0/0.**
The getter is counted once. This adds zero traced coverage and no full-cohort
recount or all-eBPF boot. Earlier failed and superseded pilots remain excluded.

<a id="status-end-state-explicit-cpu-instance-capacity-2026-10-07"></a>
## End state: explicit CPU-instance capacity (2026-10-07)

The complete original `arch_scale_cpu_capacity` leaf passes in a closed
explicit-index context: **one new admitted/running configured-image source
function, 2,048 paired returns and forty-word states, zero differences**.
Both execution guests have four vCPUs; the exact object passes canonical
stock admission with both bodies retained, and M2's evidence join succeeds.
[Report and source-layout correction](#type-closure-percpu-capacity).

An opt-in generic C++ rule carries an actual initialized pointer-slot
capability and a fully initialized affine offset table. Every closed caller
must establish all cell values and a valid index; unknown writers, aliases,
escapes and missing initialization remain excluded. The original volatile
key/payload loads, branch, source ABI and full return remain. Host diagnostics
compare 3,328 observations and ten excluded controls, zero differences.
Self-stored address escapes and narrow signed indices are excluded;
the final compiler re-emits the
byte-identical object admitted and exercised in KVM.

The final driver owns eight whole 16-byte source-BTF objects, both fields
and the proper stride. Earlier scalar-field-only runs are superseded
and excluded from the totals. The related source setter is not admitted;
its two-field writes require a separate closure. Current-CPU/GS contexts,
migration, `MEM_PERCPU` production, live Linux storage, shared publication
and independent public contracts remain unproved. This adds zero traced
coverage; RCU and user-copy still have no completed closure pilot.

| Type idiom | Design written | Admitted source functions | Running |
| --- | --- | ---: | ---: |
| Lists/container/record | Yes | 5 | 5 |
| Per-CPU, scoped explicit-index reads | Yes | 1 | 1 |
| RCU | Yes | 0 | 0 |
| User copies | Yes | 0 | 0 |
| Tagged pointers | Yes | 3 | 3 |
| Unions/bitfields; flag/callable predicates | Yes | 8 | 8 |

**End counts: 17 distinct V accepted/running configured-image functions,
eight BusyBox-traced functions, 31,552 paired cases. Final selected closure
classes (a)/(b)/(c): 0/0/0; corrected whole-object baseline: 1/0/0.**
Superseded scalar-view diagnostics are excluded. Earlier failed pilots
remain; no full cohort recount or all-eBPF boot is claimed.


<a id="status-end-state-head-page-decoded-mapping-2026-10-07"></a>
## End state: head-page decoded mapping (2026-10-07)

The complete original `page_address_in_vma` body now passes in a private
head-page caller context: **one new admitted/running configured-image source
function, 2,048 paired returns and forty-word states, zero differences**,
including 36 successful address results. Both execution guests use four
vCPUs; exact-object canonical stock admission retains all four bodies and
M2's source/BTF/body/execution join succeeds.
[Report and raw failures](#type-closure-page-address).

C++ rules recover nested scalar masks from one private reaching store,
preserve identical pointer arguments with a real reduced debug/BTF ABI,
and retain the actual aligned base under the source's exact tag selection.
The encoded field, source condition, NULL alternative and complete address
result remain. A higher-offset control cannot receive the base capability.
Final host regressions compare 1,524 tag/base and 3,072 ABI observations;
they are compiler diagnostics, not additional KVM pilots.

The source is outside the BusyBox trace. Its fixture covers ordinary owned
anonymous root identities and the head page; file-backed success, tail-page
arguments, independent public decoding, reference/RCU protocols and concurrent
MM lifetime remain open. The source audit also finds assembly-free explicit
CPU-index leaves, but their instance producer contract is still unproved.

| Type idiom | Design written | Admitted source functions | Running |
| --- | --- | ---: | ---: |
| Lists/container/record | Yes | 5 | 5 |
| Per-CPU | Yes | 0 | 0 |
| RCU | Yes | 0 | 0 |
| User copies | Yes | 0 | 0 |
| Tagged pointers | Yes | 3 | 3 |
| Unions/bitfields; flag/callable predicates | Yes | 8 | 8 |

**End counts: 16 distinct V configured-image accepted/running functions,
eight BusyBox-traced functions, 29,504 paired cases. Final selected closure
classes (a)/(b)/(c): 0/0/0; two executed rejection contexts: 0/2/0.**
Pre-KVM compiler failures have no load class. Previous tree failures remain;
no full cohort recount or all-eBPF boot is claimed.

<a id="status-end-state-vma-flag-unions-and-callable-identities-2026-10-07"></a>
## End state: VMA flag unions and callable identities (2026-10-07)

The complete `vma_wants_writenotify` / `vma_needs_dirty_tracking` closure,
including original `vma_fs_can_writeback`, now passes: **three new source
functions admitted/running, 4,096 paired returns and forty-word post-states,
zero differences**. Both execution guests use four vCPUs; the exact object
also passes canonical stock admission with all six BTF bodies retained.
The source/body/execution join succeeds. [Report](#type-closure-vma-notify).

A generic C++ MC repair retains the private-address fact across its own
emitted volatile load/stores. Consecutive source private bit updates now
lower without manufacturing a pointer kind or weakening capture checks for
real escapes. The host suite passes 24,192 word-array comparisons; seven
shared/escape/alignment/LOCK/original-volatile controls remain rejected.
Source storage definitions are retained by LLVM extraction instead of being
misreported as external declarations. No generator, native import or rollout
is introduced.

The fixture constructs whole VMA/ops objects, the actual flag union and a
real compiled callback identity. It separately invokes that export; Linux
source only tests its presence. The file is readonly with NULL mapping:
this does not prove inode writeback, indirect faults, concurrent MM lifetime
or independent public exports.

| Type idiom | Design written | Admitted source functions | Running |
| --- | --- | ---: | ---: |
| Lists/container/record | Yes | 5 | 5 |
| Per-CPU | Yes | 0 | 0 |
| RCU | Yes | 0 | 0 |
| User copies | Yes | 0 | 0 |
| Tagged pointers | Yes | 2 | 2 |
| Unions/bitfields; flag/callable predicates | Yes | 8 | 8 |

**End counts: 15 distinct V configured-image accepted/running functions,
eight BusyBox-traced functions, 27,456 paired cases. New selected closure
classes (a)/(b)/(c): 0/0/0.** Previous tree classes remain 0/2/0; no full
cohort recount or all-eBPF boot is claimed. Compressed source/execution,
canonical admission, host regressions and failed build controls are cited
in the report.


<a id="status-end-state-postorder-tree-contracts-2026-10-07"></a>
## End state: postorder tree contracts (2026-10-07)

Two complete original-source tree closures compile but remain **0 admitted /
0 running**; [report](#type-closure-trees). A generic opt-in C++ rule
preserves integer-stored aligned pointer/tag encodings, reaching the source
first-node traversal without pointer OR. The source returns a caller-owned
stack pointer, which stock verification rejects. A return-slot ABI also
rejects a pointer spill into the caller frame and has been removed from the
product path. Host equality is not its admission proof.

Separate native four-vCPU KVM oracles complete 256 cases per selected root.
The successor's original parent/color decoder remains intact; a failed
reporting-mask control is distinguished from the source failure. Raw final
outcomes and all controls are compressed in
`results/v-tree-contracts-2d3e88d-20261007.tar.gz`. The source algorithms,
whole closures, verifier and budgets are unchanged; no rollout occurred.

**End counts: zero new accepted/running; 12 distinct V configured-image
accepted/running, seven BusyBox-traced functions and 23,360 paired cases
remain last verified. Selected-tree classes (a)/(b)/(c): 0/2/0.** The
pointer-operation and call restrictions are not evidence that a BTF
annotation could repair either closure. All six designs remain written;
lists/container/record 5/5, tags 2/2 and unions/bitfields 5/5 admitted/running;
per-CPU, RCU and user copies 0/0. No full-cohort recount or eBPF boot is claimed.


<a id="status-end-state-open-type-producer-contracts-2026-10-07"></a>
## End state: open type producer contracts (2026-10-07)

Refined the per-CPU, RCU and user-copy designs against pinned source/BTF and
stock contracts; [audit report](#type-contract-audit). Eight candidates
were examined without rollout. A read-only C++ LLVM/libbpf audit corrects
an observed function-extraction error: the original per-CPU/global storage
definitions exist, although the function-only projection discarded them.
The regression includes that control and passes.

`irq_fpu_usable` and `rcu_is_cpu_rrupt_from_idle` retain their two defined
storage objects and pass IR dependency selection; both stop at GS-relative
MC lowering. `get_task_cred` and `_copy_from_user` contain assembly calls
absent from the IR direct-call graph. User-access alternatives, faulting loads
and fixups remain unlowered. The designs now distinguish selected per-CPU
slots from pointee capabilities, special verifier RCU scopes from ordinary
compiled calls, and Linux partial-copy results from helper whole-buffer zeroing.

**End counts: zero new accepted/running; 12 distinct V configured-image
accepted/running functions, seven BusyBox-traced functions and 23,360 paired
cases remain the last KVM result.** Per-CPU, RCU and user-copy still have
**0 admitted / 0 running**. This host audit makes no stock-load attempt or
KVM execution claim; classes (a)/(b)/(c) are **not remeasured**, with the
previous two record roots last measured **0/1/0**. All six type designs remain
written in end-state form. Compressed raw source measurements and failures:
`results/v-type-contract-audit-2d3e88d-20261007.tar.gz`.

<a id="status-end-state-bounded-record-lookupcopy-2026-10-07"></a>
## End state: bounded record lookup/copy (2026-10-07)

`rb_iter_head_event` now passes with its original `rb_event_length` callee:
**one new configured-image function admitted/running, 1,024 paired returns
and forty-word post-states, zero differences**. Exact-object four-vCPU
canonical stock admission retains all four compiled bodies; the pinned-raw-BTF
source/body/execution join succeeds. Two separate four-vCPU execution guests
supply the native source oracle and eBPF driver. [Report](#type-closure-records).

The caller owns a real initialized 96-byte source tail and persistent 64-byte
output. Original source checks and three compiler memory barriers remain.
The C++ LLVM prototype expands dynamic nonvolatile memcpy into a visible byte
loop; it adds no cap or admission check. Stock verification processes 1,334
instructions and 40 total/peak states, with unchanged limits. Smaller 64-byte
backing remains a rejected control. Live publication, reclamation, independent
public exports and general linked-list traversal are outside coverage.

`rb_validate_buffer` compiles with its whole decoder closure but rejects at
cursor alignment: **0 admitted / 0 running**, 1,024 native cases, no paired
execution. This is class (b), a source range/alignment obligation. Host original
versus lowered iterator diagnostics match 1,024 cases; the assembly regression
matches 12,096 bit-update pairs with four unsupported controls rejected.

| Type idiom | Design written | Completed configured-image pilots | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container-of; bounded record lookup/copy | Yes | Two predicates, two augmentation callbacks, one record iterator | 5 | 5 |
| Per-CPU | Yes | None completed | 0 | 0 |
| RCU | Yes | None completed | 0 | 0 |
| User copies | Yes | None completed | 0 | 0 |
| Tagged pointers | Yes | Two private mapping readers | 2 | 2 |
| Unions/bitfields | Yes | Two integer-union roots; three unsigned readers | 5 | 5 |

The new root is outside the BusyBox trace. **End counts: one new accepted;
12 distinct V configured-image accepted/running functions, seven BusyBox-traced
functions unchanged; 23,360 paired cases. For the two newly selected roots,
final classes (a)/(b)/(c): 0/1/0.** No whole-cohort recount or all-eBPF boot is
claimed. Following sections are run history.


<a id="status-end-state-typed-tagged-mapping-closures-2026-10-07"></a>
## End state: typed tagged-mapping closures (2026-10-07)

`folio_anon_vma` and `folio_mapping` now pass as a complete typed closure:
**2 admitted / 2 running, 64 paired cases, zero differences**, with all six
compiled bodies retained in BTF. Both native and eBPF executions use separate
four-vCPU KVM guests. Exact-object canonical stock admission succeeds. M2's selected-source join
also succeeds: its archived C++ extractor replay against pinned IR/raw BTF
reproduces the source bodies, graph and complete fixture declarations byte
for byte. The changed shared ELF is not re-pinned. This lane repeated the
audit and archived the commands/projections; see the
[report](#type-closure-tags). Both roots now join the other nine V roots.
This evidence audit adds no new KVM execution or BusyBox-traced coverage.

An opt-in generic C++ LLVM pass carries proven scalar tags across private
read-only calls and actual source fields. It requires a nonescaping private
object, the same reaching pointer store on every CFG path, no uncertain
alias/write, and known tag expressions for every caller. The pointer word,
field layout, source pointer operations and lifetime remain unchanged.
Public/unknown callers and shared/atomic publication are unsupported. Host
diagnostics cover 254 cases / 762 scalar results and twelve excluded readers;
the existing local-offset suite still passes 63 cases / 567 results.

The first cross-call candidate ran without retained BTF because libbpf
silently discarded an invalid helper prototype. It is **not counted** as a
typed proof. Raw BTF diagnostics identify the unnamed scalar-index parameter;
its C++ IR generation and the new tag parameter now retain real debug
names/types. The final executable sections match that control byte for byte.
The runner rejects missing BTF records and preserves separate BTF/program
logs. Stock checker and limits are unchanged; broad rollout stays stopped.

| Type idiom | Design written | Completed configured-image closure pilots | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container-of | Yes | Two predicates; two augmentation callbacks | 4 | 4 |
| Per-CPU | Yes | None completed | 0 | 0 |
| RCU | Yes | None completed | 0 | 0 |
| User copies | Yes | None completed | 0 | 0 |
| Tagged pointers | Yes | `folio_anon_vma`, `folio_mapping` | 2 | 2 |
| Unions/bitfields | Yes | Two integer-union roots; three unsigned bitfield readers | 5 | 5 |

These two readers are outside the BusyBox trace. **End counts: 2 new accepted;
11 distinct identity-joined configured-image accepted/running roots,
seven BusyBox-traced roots unchanged; 22,336
paired cases. Selected-pilot classes (a)/(b)/(c):
0/0/0.** No whole-cohort recount or all-eBPF boot is claimed. Following
sections are run history.


<a id="status-end-state-tagged-mapping-reader-boundary-2026-10-07"></a>
## End state: tagged mapping reader boundary (2026-10-07)

`folio_anon_vma` and `folio_mapping` are complete two-leaf source selections
from the configured image, outside the BusyBox trace. Both compile and the
separate native four-vCPU KVM oracle completes 64 cases; the combined eBPF
object rejects at the source's pointer mask. **0 new admitted / 0 running;
no paired reader execution or differential success is claimed.**
[Report](#type-closure-tags).

An optional C++ LLVM prototype recovers local low-bit facts from existing
alignment and offsets and preserves bounded tag additions through a fully
verified scalar-index subprogram. Host units have 63 cases / 567 scalar
results / zero differences, with six unsupported controls unchanged. In
the real closure, stock verification retains the typed fixture's map-pointer
capability through the folio field and direct call, but the compiler lacks
the tag relation after that load. No BTF cast or runtime validation is added.
A discarded pointer-returning helper exposed the separate stock prohibition
on returning stack pointers; the current helper passes scalars only.

This prototype remains opt-in for closure experiments. Tagged storage,
private-call producer facts and lifetime are unresolved; broad rollout
stays stopped. All six type designs remain written. Completed source pilots
remain lists/container-of **4 admitted / 4 running**, unions/bitfields
**5/5**, and per-CPU, RCU, user copies and tagged pointers **0/0**.

**End counts: 0 new accepted; nine configured-image accepted/running roots,
seven BusyBox-traced roots unchanged; 22,272 successful paired cases
unchanged. Latest selected-object classes (a)/(b)/(c): 1/0/0.** This is one
measured object rejection, not independent per-root verdicts or a
whole-configuration class recount. Earlier sections below are run history.

<a id="status-end-state-event-reader-bitfield-closures-2026-10-07"></a>
## End state: event-reader bitfield closures (2026-10-07)

`rb_event_length` and `ring_buffer_event_length` retain their complete
two-body source closure: **2 accepted / 2 running, 16,384 paired cases /
zero differences** in separate four-vCPU KVM guests. Full unsigned lengths
and the null-padding sentinel are compared. The exact object also loads on
the canonical image, with all four subprogram bodies; M2's evidence join
passes. [Report](#type-closure-events), [outcomes](../../experiments/v-verifier/type-closure-outcomes.json).

These are configured-image functions outside the 1,012-function BusyBox
trace. **BusyBox-traced coverage increases by zero.** The initial load
rejection is archived: a private LLVM/ELF helper incorrectly had global
BTF visibility. Invoking the existing C++ ABI/debug pass after
internalization aligns that metadata; both executable sections remain
byte-identical. Public exports still require independent pointer contracts.
No stock verifier change, source rewrite or broad rollout is made.

| Type idiom | Design written | Completed source-closure pilots | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container-of | Yes | Two predicates; two augmentation callbacks | 4 | 4 |
| Per-CPU | Yes | None completed | 0 | 0 |
| RCU | Yes | None completed | 0 | 0 |
| User copies | Yes | None completed | 0 | 0 |
| Tagged pointers | Yes | None completed | 0 | 0 |
| Unions/bitfields | Yes | Two integer-union roots; three unsigned bitfield readers | 5 | 5 |

**Run counts: 2 accepted / 2 running; selected-pilot classes (a)/(b)/(c)
0/0/0. Lane totals: nine distinct configured-image accepted/running roots,
seven BusyBox-traced roots unchanged; 22,272 distinct paired cases / zero
differences.** Whole-configuration class counts are not remeasured here.
General traversal, shared lifetime, public flexible-tail contracts, pointer
unions and signed/spanning/volatile/atomic extraction or updates remain
open, as do the other type-idiom closure proofs. Earlier sections below
are incremental history.

<a id="status-end-state-source-bitfield-read-2026-10-07"></a>
## End state: source bitfield read (2026-10-07)

`tracefs_d_revalidate` compiles with its complete singleton source closure,
passes stock admission and runs in four-vCPU KVM: **1 accepted / 1 running,
1,024 paired cases / zero differences** against its original Linux body
run separately. The exact object also loads on the canonical image, with
all three program bodies retained in BTF; M2's evidence join passes.
[Report](#type-closure-bitfields), [outcomes](../../experiments/v-verifier/type-closure-outcomes.json).

The source's 32-bit storage-unit load and one-bit mask remain. Neighboring
fields and NULL/non-NULL object links vary. This proves one unsigned
private-region read, not general eventfs lifetime or bitfield updates; the
second real bitfield pilot remains open. The diagnostic candidate scan
finds 49 functions / 116 load sites; the other leaf imports configuration
storage. The MM constructor candidate imports per-CPU current-task state.
Their honest selection failures are retained.

The C++ source-closure extractor now visits inline-assembly operands:
external storage passed only through assembly correctly rejects. Its
regression passes, and the successful tracefs closure's bitcode is unchanged.
No source code or stock checker is rewritten; broad rollout stays stopped.

| Type idiom | Design written | Completed source-closure pilots | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container-of | Yes | Two predicates; two augmentation callbacks | 4 | 4 |
| Per-CPU | Yes | None completed | 0 | 0 |
| RCU | Yes | None completed | 0 | 0 |
| User copies | Yes | None completed | 0 | 0 |
| Tagged pointers | Yes | None completed | 0 | 0 |
| Unions/bitfields | Yes | Two integer-union roots; one unsigned bitfield reader | 3 | 3 |

**End counts: seven distinct accepted / running roots; selected-pilot
classes (a)/(b)/(c) 0/0/0; 5,888 paired cases / zero differences.**
General traversal, shared lifetime, pointer unions and the other type
idiom closure proofs remain open. Earlier sections are incremental history.

<a id="status-end-state-complete-container-callback-closures-2026-10-07"></a>
## End state: complete container callback closures (2026-10-07)

`free_vmap_area_rb_augment_cb_rotate` and
`__anon_vma_interval_tree_augment_rotate` retain their original -16/-32
byte container-of conversions through complete compiled fixture callers:
**2 accepted / 2 running**, **2,048 cases and 40-word post-states / zero
differences** against original Linux source bodies in a separate four-vCPU
native guest. Every scalar word keeps all 64 bits; pointer identities remain
unchanged. The old/new aggregates differ in 244/334 respective cases.

The exact object also loads on the canonical four-vCPU image. Both source
bodies occur in the admitted program's five BTF subprogram records; M2's
evidence join passes. No native function/object is imported, no verifier
rule or limit changes, and no source branch or callee is cut. The form
retains the constructor's actual enclosing region, offset and lifetime;
it does not create trust from BTF alone. [Report](#type-closure-containers),
[outcomes for M2](../../experiments/v-verifier/type-closure-outcomes.json).

| Type idiom | Design written | Completed source-closure pilots | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container-of | Yes | Two anon-VMA predicates; vmap/anon-tree rotate callbacks | 4 | 4 |
| Per-CPU | Yes | None completed | 0 | 0 |
| RCU | Yes | None completed | 0 | 0 |
| User copies | Yes | None completed | 0 | 0 |
| Tagged pointers | Yes | None completed | 0 | 0 |
| Unions/bitfields | Yes | `can_vma_merge_left/right` (integer storage) | 2 | 2 |

General shared-object lifetime, BTF-only casts, tree traversal, pointer
unions and bitfields remain open. These fixtures prove memory-only metadata
callbacks, not an MM owner or live subsystem. Only the known-region subset
is demonstrated; broad rollout remains stopped.

**End counts: six distinct compiled / accepted / running roots; classes
(a)/(b)/(c) 0/0/0; 4,864 distinct paired cases / zero differences.**

<a id="status-canonical-admission-and-retained-source-bodies-2026-10-07"></a>
## Canonical admission and retained source bodies (2026-10-07)

The integer-union pilot now retains its shared anon-VMA callee as a direct
BPF subprogram: **three source bodies / five total subprograms**. Both
roots still run all 2,048 paired cases with zero differences. Loading that
exact object on the canonical image also passes the stock verifier; its
BTF records include every source member. M2's evidence join confirms the
source/final graphs, loaded object and paired output. The updated
[outcomes](../../experiments/v-verifier/type-closure-outcomes.json) combine that result with M2's
canonical audit of the list pair. [Report](#type-closure-unions).

The loader's new `--build` option lets this lane reuse its own build
directory while leaving M2's shared output untouched. No global lock or
resource cap is added. The source-retention flag changes inlining in both
test arms, not Linux source operations or stock verification.

**End counts: four distinct accepted / running roots, classes (a)/(b)/(c)
0/0/0; 2,816 distinct paired cases / zero differences.** The per-idiom
scope and open proofs in the table below are unchanged.

<a id="status-end-state-integer-union-closures-2026-10-07"></a>
## End state: integer-union closures (2026-10-07)

`can_vma_merge_left/right` compile with their shared original
`is_mergeable_anon_vma` callee, pass stock admission and execute in
four-vCPU KVM: **2 accepted / 2 running, 2,048 paired cases / zero
differences** against the same original source closures in a separate
native guest. Integer and flag-struct alternatives retain the same 64-bit
storage. The final object contains both roots and no external source
dependency. No new compiler rule or broad rollout is needed for this
private-object subset. The default list pair also passes again after the
test-harness generalization. [Report](#type-closure-unions),
[closure outcomes for M2](../../experiments/v-verifier/type-closure-outcomes.json).

| Type idiom | Design written | End-state pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container-of | Yes | `is_mergeable_anon_vma`, `reusable_anon_vma` (predicates) | 2 | 2 |
| Per-CPU | Yes | None completed | 0 | 0 |
| RCU | Yes | None completed | 0 | 0 |
| User copies | Yes | None completed | 0 | 0 |
| Tagged pointers | Yes | None completed | 0 | 0 |
| Unions/bitfields | Yes | `can_vma_merge_left`, `can_vma_merge_right` (integer unions) | 2 | 2 |

The two per-CPU candidates are leaves but depend on actual GS-backed global
state; scalar fixtures cannot prove CPU provenance/context. No per-CPU
closure is claimed. Container conversion, traversal, pointer unions,
bitfields, RCU and user-copy lifetime/fault contracts remain open. The
earlier sections are historical incremental records.

**End counts: four distinct compiled / accepted / running roots, classes
(a)/(b)/(c) 0/0/0; 2,816 paired cases / zero differences.** Counts exclude
the repeated list regression and all historical substitution experiments.

<a id="status-end-state-complete-list-predicate-source-closures-2026-10-07"></a>
## End state: complete list-predicate source closures (2026-10-07)

The end-state [design](../../docs/design.md) supersedes the earlier native
substitution experiments recorded below. All six type idiom notes now
describe compiled closures and a separate native oracle; the remaining four
effect notes also have their coexistence contracts retired to history.

`is_mergeable_anon_vma` and `reusable_anon_vma` retain their complete source
closures, with no external source callee. Both are admitted and running as
direct BPF subprograms in four-vCPU KVM: **768 paired cases / zero
differences** against the original source bodies in a separate native
guest. Generic LLVM MC lowering handles the private local bit-mask update;
shared, escaped, unaligned and LOCK updates reject. The stock verifier and
its limits are unchanged. [Report](#type-closure-lists).

| Type idiom | Design written | End-state pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container-of | Yes | `is_mergeable_anon_vma`, `reusable_anon_vma` (predicates only) | 2 | 2 |
| Per-CPU | Yes | None completed | 0 | 0 |
| RCU | Yes | None completed | 0 | 0 |
| User copies | Yes | None completed | 0 | 0 |
| Tagged pointers | Yes | None completed | 0 | 0 |
| Unions/bitfields | Yes | None completed | 0 | 0 |

Traversal, container conversions, concurrent lifetime and the other five
idioms remain unproven by closure tests. No broad rollout or whole-cohort
gain is claimed. Actual compiler/test-image identities, fixture restrictions
and all failed controls are reported. Obsolete owned build outputs are
removed; finished raw evidence is compressed with checked payloads.

**End counts: 2 compiled / 2 accepted / 2 running; classes (a)/(b)/(c)
0/0/0.**

<a id="status-design-phase-actual-source-return-views-2026-10-06"></a>
## Design phase: actual source return views (2026-10-06)

The pilot-only C++ frontend pass carries actual struct-pointer call results
through ordinary inlining. The existing BTF consumer recovers both enclosing
reads. `pid_delete_dentry` moves from negative-offset rejection to stock
admission and **37 compiled calls / zero fallbacks / native-equal output** in
four-vCPU KVM. `memfd_check_seals_mmap` still fails on native `shmem_mapping`;
its calls remain native. The paired container threshold is not met. All six
type designs remain written; other unproven subsets are unchanged.
[Report](../../experiments/v-verifier/SOURCE-RETURN-CONTAINER-PILOTS.md),
[outcomes](../../experiments/v-verifier/source-return-container-pilots-2d3e88d-20261006.tsv).

**End counts: control 0 accepted, classes (a)/(b)/(c) 1/0/1;
typed 1 accepted / 1 running, classes 0/0/1. No whole-cohort count or rollout.**

<a id="status-design-phase-native-list-predicate-pilots-2026-10-06"></a>
## Design phase: native-list predicate pilots (2026-10-06)

`is_mergeable_anon_vma` and `reusable_anon_vma` pass their complete read/list
predicate pilots: **2 fresh stock admissions / 2 running**, **675 compiled
calls / zero fallbacks** in the focused workload, native-equal output in
four-vCPU KVM. The default BusyBox workload also runs both (19 calls).
`tracefs_d_revalidate` is freshly admitted and receives 3,552 focused calls;
it stays uncalled in the default workload. One bitfield reader is below the
paired pilot threshold. Traversal, container conversion, writable lists,
RCU lifetime, user-copy and tagged/union designs remain unproven.

The first image admits all three but binds zero: Kbuild retained the previous
cohort because its command did not track LLVM pass inputs read from the
environment. The generic builder now keys its command on those actual inputs.
The rebuilt image has the requested records and binds all three fresh objects.
Optional workload/program inputs enable identical native/composed workloads;
all failed guests remain reported. Product code stays C++ and the stock
verifier/classifier is unchanged. [Report](#list-predicate-pilots),
[outcomes](../../experiments/v-verifier/list-predicate-pilots-2d3e88d-20261006.tsv).

**End counts: 3 accepted / 3 running focused / 2 running default;
classes (a)/(b)/(c) 0/0/0. No whole-cohort gain or broad rollout.**

<a id="status-design-phase-first-type-idiom-pilots-2026-10-06"></a>
## Design phase: first type idiom pilots (2026-10-06)

The broad retry rollout is stopped. `4d4a6c11` writes all six
[type idiom designs](../idioms/README.md), with compiler/L1 split,
soundness arguments and limits. Fourteen real new-pin functions are selected;
11 build, four are stock admitted, first classes **5/1/1**. Only the named
current-CPU read design passes its complete pilots: isolated matching-source
2d3e88d9f image, **2 freshly admitted / 2 bound / 2 running / 49 compiled calls /
zero fallbacks**, native-equal BusyBox output in four-vCPU KVM. The other five
designs remain unproven; no broad rollout or whole-cohort admission gain is
claimed. The initial measurement image's missing cohort device and all failed
pilots are retained. The unverified scalar-union draft is reverted and the
owned old build retired. [Pilot report](#type-idiom-pilots),
[complete outcomes](../../experiments/v-verifier/type-idiom-pilots-2d3e88d-20261006.tsv).
**End counts: per-CPU pilot 2 accepted / 2 running, classes 0/0/0;
diagnostic selection 4 accepted, classes 5/1/1.**


<a id="status-superseding-guest-resource-policy-2026-10-06"></a>
## Superseding guest resource policy (2026-10-06)

`dc9953d6` removes the global KVM lock from the shared unified load runner.
Guest memory is configurable through `--guest-memory` or
`UNIFIED_GUEST_MEMORY`, without a maximum; the earlier 3 GiB default is
restored. Syntax/CLI checks and a host-only replay with `--guest-memory 6144`
preserve all **790 recorded verdicts / 22 accepted**, without a new guest.
Raw replay diagnostics: `results/v-runner-policy-20261006.tar.gz`
(SHA-256 `f587576f68e33700a4d7171d1e00340e5ad77a721e135706da97dbec32977043`;
content readback and `gzip -t` pass; expanded diagnostics removed).
The completed union run below retains the locks and resources actually used
under the preceding instruction; it is historical execution evidence.
**Latest KVM counts: 22 accepted, classes 60/45/663; 21 clean composed; new admissions 0.**

<a id="status-enclosing-btf-views-through-union-members-on-6531-2026-10-06"></a>
## Enclosing BTF views through union members on 6531 (2026-10-06)

`ac23a062` follows native struct/union embedding paths while preserving exact
constant offsets and storage-graph checks. Pointer/array alternatives,
bitfields and wrong offsets remain excluded. Five union-container reads,
LLVM API address/guard/attribute checks, idempotence, 2,000 native
differential pairs and existing regressions pass. All **31 container / 24
scalar** targets build in both arms; all 55 control objects exactly match
the preceding census. Five folio reads clear `free_tail_page_prepare`'s
offset-80 page error; its next failure is native `bad_page` permission.
**No fresh target passes load or runs composed.** Stock KVM: **790 built /
22 accepted**, candidate classes **60/45/663**, control **61/45/662**;
residual container/scalar failures **30/24**. Composition: unchanged **22
bound**, observing **21 clean providers / 4,164 compiled calls / zero
fallbacks**, native-equal BusyBox output. `kernfs_active` is exercised this
run; this sample variation adds no admitted provider. Both full
instruction-form audits are clean; the upstream classifier is unchanged.
[Report](../../experiments/v-verifier/BTF-UNION-CONTAINERS.md),
[complete table](../../experiments/v-verifier/btf-union-containers-6531-20261006.tsv).
Raw: `results/v-union-containers-6531-20261006.tar.gz` (content hashes and
compression verified; completed variants removed).
**End counts: 22 accepted, classes 60/45/663; 21 clean composed; new admissions 0.**

<a id="status-enclosing-btf-views-through-identical-address-aliases-on-6531-2026-10-06"></a>
## Enclosing BTF views through identical address aliases on 6531 (2026-10-06)

`0332f676` retains an enclosing-record view across PHIs/selects only when all
incoming addresses share the same SSA root and constant offset. LLVM API
checks cover 11 alias cases, exclusions, guards, stores, atomic/volatile
semantics and idempotence; 2,000 native differential pairs and existing
regressions pass. All **32 container / 24 scalar** targets build in both arms;
all 56 control objects exactly match the preceding census. One additional
read clears `insert_vmap_area`'s offset-32 enclosing-type error; its next
verifier log ends at a store. **Zero additional functions pass load or run
composed.** Stock KVM: **790 built / 22 accepted**, candidate classes
**61/45/662**, control **62/45/661**; residual container/scalar failures
**31/24**. Composition: unchanged **22 bound / 20 clean running / 4,850
compiled calls / zero fallbacks**, native-equal BusyBox output. Both full
instruction-form audits are clean; the upstream classifier is unchanged.
[Report](../../experiments/v-verifier/BTF-CONTAINER-ALIASES.md),
[complete table](../../experiments/v-verifier/btf-container-aliases-6531-20261006.tsv).
Raw: `results/v-container-aliases-6531-20261006.tar.gz` (content hashes and
compression verified; completed variants removed).
**End counts: 22 accepted, classes 61/45/662; 20 clean composed; new admissions 0.**

<a id="status-native-pointer-types-through-finite-field-choices-on-6531-2026-10-06"></a>
## Native pointer types through finite field choices on 6531 (2026-10-06)

`71aa4d5e` recovers a loaded pointer type when every finite field-index choice
names an exact native field with the same pointee ID and offset. LLVM API
checks cover PHIs/selects, scaling, boolean extension, truncation, overflow,
tags and exclusions; 2,000 native differentials and existing regressions pass.
All **33 container / 24 scalar** targets build in both arms. Three additional
container reads change two executables: `begin_new_exec` next hits native
`down_write` permission; `insert_vmap_area` advances from offset −16 to a
later enclosing access at offset 32. **Zero additional functions pass load
or run composed.** Stock KVM: **790 built / 22 accepted**, candidate classes
**62/45/661**, control **63/45/660**; residual container/scalar failures
**32/24**. Composition: unchanged **22 bound / 20 clean running / 4,604
compiled calls / zero fallbacks**, native-equal BusyBox output. Both full
instruction-form audits are clean.
[Report](../../experiments/v-verifier/BTF-MEMBER-POINTER-FACTS.md),
[complete table](../../experiments/v-verifier/btf-member-pointer-facts-6531-20261006.tsv).
Raw: `results/v-container-member-paths-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 62/45/661; 20 clean composed; new admissions 0.**

<a id="status-anchored-loop-carried-native-pointer-facts-on-6531-2026-10-06"></a>
## Anchored loop-carried native pointer facts on 6531 (2026-10-06)

`c2ef0bbb` proves a loop PHI from a known incoming native address and checks
all backedges against that private hypothesis. Loads through selected field
addresses require equal native pointee IDs and offsets. The new fixture
checks linked/nullable/selected traversal, guards, exclusions and 2,000 native
differentials; existing regressions pass. Fresh paired replay builds all
**35 container / 24 scalar** targets. Four additional container reads change
two executables and clear two first container errors; both next logs end at
store instructions. **Zero additional functions pass load or run composed.**
Stock KVM: **790 built / 22 accepted**, candidate classes **63/45/660**,
control **65/45/658**; residual container/scalar failures **33/24**.
Composition: unchanged **22 bound / 20 clean running / 1,895 compiled calls /
zero fallbacks**, native-equal BusyBox output. Both full form audits are clean.
[Report](../../experiments/v-verifier/BTF-LOOP-POINTER-FACTS.md),
[complete table](../../experiments/v-verifier/btf-loop-pointer-facts-6531-20261006.tsv).
Raw: `results/v-loop-pointer-facts-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 63/45/660; 20 clean composed; new admissions 0.**

<a id="status-native-pointer-facts-versus-void-debug-aliases-on-6531-2026-10-06"></a>
## Native pointer facts versus void debug aliases on 6531 (2026-10-06)

`430623ad` prevents pointee-ID-zero debug aliases from blocking native field
or return facts. A two-origin host fixture reproduces the control failure,
checks both recovered types and an opaque-return exclusion, and passes 2,000
native differentials. Existing regressions pass. Kernel LLVM inspection
confirms `pid_delete_dentry` now carries the native inode fact; its enclosing
proc-inode view remains missing. Fresh paired replay builds all **35 container /
24 scalar** targets; all 59 objects are byte-identical, with no diagnostic or
admission changes. **Zero additional functions pass load or run composed.**
Stock KVM: **790 built / 22 accepted**, classes **65/45/658** in both arms.
Composition: **22 bound / 20 clean running / 1,882 compiled calls / zero
fallbacks**, native-equal BusyBox output. `kernfs_active` and
`tracefs_d_revalidate` are unexercised; the prior run exercised 21 with the
same admitted objects. Both full form audits are clean. An initial initramfs
preparation failure and the successful retry are retained.
[Report](../../experiments/v-verifier/BTF-VOID-POINTER-FACTS.md),
[complete table](../../experiments/v-verifier/btf-void-pointer-facts-6531-20261006.tsv).
Raw: `results/v-void-pointer-facts-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 65/45/658; 20 clean composed; new admissions 0.**

<a id="status-duplicate-native-container-records-on-6531-2026-10-06"></a>
## Duplicate native container records on 6531 (2026-10-06)

`cdd06953` resolves duplicate enclosing-record BTF IDs only when their full
native storage graphs, including nested layouts and tags, agree. Prototype
and pointer identity rules are unchanged. Exact/recursive duplicate fixtures,
layout/tag exclusions, existing regressions and 2,000 native differentials
pass. All 39 remaining container targets compile in both arms; 16 additional
reads change four executables. Four first container errors clear, but
**zero additional functions pass load or run composed**. Their next failures
are two native kfunc permissions and two logs ending at store instructions.
Stock KVM: **790 built / 22 accepted**, candidate classes **65/45/658**,
control **69/45/654**; residual container/scalar first failures **35/24**.
Composition: unchanged **22 bound / 21 clean running / 4,643 compiled calls /
zero fallbacks**, native-equal BusyBox output. Both full instruction-form
audits are clean. Experimental read consumer remains opt-in.
[Report](#btf-duplicate-containers),
[complete table](../../experiments/v-verifier/btf-duplicate-containers-6531-20261006.tsv).
Raw: `results/v-duplicate-containers-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 65/45/658; 21 clean composed; V gain 0.**

<a id="status-inlined-parameter-container-views-on-6531-2026-10-06"></a>
## Inlined parameter container views on 6531 (2026-10-06)

`e0b6ed10` considers an inlined callee's source parameter as a local enclosing
view, while excluding the definition's own parameters and retaining all native
layout/embedding checks. Host address/guard/exclusion checks and 2,000 native
differentials pass. All 41 container targets compile in both paired arms;
four additional reads change three executables. Two first container errors
clear, but **zero additional functions pass load or run composed**.
Stock KVM: **790 built / 22 accepted**, candidate classes **69/45/654**,
control **71/45/652**; residual container/scalar first failures **39/24**.
The two mount functions next lack per-CPU provenance/authority; the RCU-table
function reaches a later container offset. Composition: unchanged **22 bound /
21 clean running / 4,234 compiled calls / zero fallbacks**, native-equal BusyBox
output. Both full instruction-form audits are clean. Default recipe unchanged.
[Report](#btf-inlined-containers),
[complete table](../../experiments/v-verifier/btf-inline-containers-6531-20261006.tsv).
Raw: `results/v-inline-containers-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 69/45/654; 21 clean composed; V gain 0.**

<a id="status-native-definition-parameters-on-6531-2026-10-06"></a>
## Native definition parameters on 6531 (2026-10-06)

`7895b485` preserves native parameter BTF facts across internal return/status
packing after confirming the original source and physical argument ABI.
Nine LLVM API cases and existing BTF regressions pass. Paired replay freshly
builds all **41 container / 24 scalar** targets. Parameter metadata survives
in the inspected definitions, but all 65 executable pairs are identical;
**zero additional functions pass load or run composed**. Stock KVM remains
**790 built / 22 accepted**, classes **71/45/652** in both arms. Composition:
**22 bound / 21 clean running / 4,534 compiled calls / zero fallbacks**,
native-equal BusyBox output. Both full instruction audits are clean.
[Report](#btf-definition-parameters),
[complete table](../../experiments/v-verifier/btf-definition-parameters-6531-20261006.tsv).
Raw: `results/v-defined-args-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 71/45/652; 21 clean composed; V gain 0.**

<a id="status-native-per-cpu-storage-on-6531-2026-10-06"></a>
## Native per-CPU storage on 6531 (2026-10-06)

`84583b2e` carries native VAR storage facts through the LLVM per-CPU helper
and subsequent full-width pointer loads. The experimental readonly consumer
remains opt-in. All 84 scalar targets compile in both paired arms; 244
additional reads are typed and 66 paired executables change. The rule clears
57 first scalar errors, but **zero additional functions pass load**.
Stock KVM: **790 built / 22 accepted**, candidate classes **71/45/652**,
control **123/44/601**; residual scalar/container first failures **24/41**.
Composition: unchanged **22 bound / 21 clean running / 4,386 calls /
zero fallbacks**, native-equal BusyBox output. Eight provenance fixtures and
existing BTF regressions pass; both full instruction-form audits are clean.
[Report](../../experiments/v-verifier/BTF-PERCPU-STORAGE.md),
[complete table](../../experiments/v-verifier/btf-percpu-storage-6531-20261006.tsv).
Raw: `results/v-scalar-origins-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 71/45/652; 21 clean composed; V gain 0.**

<a id="status-native-pointer-joins-on-6531-2026-10-06"></a>
## Native pointer joins on 6531 (2026-10-06)

`7c3965fe` extends the experimental C++ LLVM/libbpf read consumer through
PHI/select joins whose native pointer origins all agree. Host structural
checks and 2,000 native differentials pass, including null guards and actual
null-join exclusion. Fresh paired replay compiles all 84 scalar targets;
both arms rewrite 44 reads in 12 roots, with **zero additional eligible joins**.
All 84 paired objects are byte-identical. Both full stock KVM loads remain
**790/22**, classes **126/43/599**, with no paired diagnostic changes;
**zero target functions move past load**. Default recipe unchanged.
Composition: **22 bound / 21 clean running / 4,839 calls / zero fallbacks**,
native-equal BusyBox output; admitted objects are unchanged reused objects.
Both full form audits are clean. [Report](../../experiments/v-verifier/BTF-POINTER-JOINS.md),
[complete table](../../experiments/v-verifier/btf-pointer-merges-6531-20261006.tsv).
Raw: `results/v-pointer-merges-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 126/43/599; 21 clean composed; V gain 0.**

<a id="status-enclosing-record-reads-on-6531-2026-10-06"></a>
## Enclosing-record reads on 6531 (2026-10-06)

Experimental C++ LLVM/libbpf pass `4273e859` recovers 38 reads in 14 residual
container roots, including −32 conversions retained only in debug expressions.
All 47 targets compile; fresh stock KVM loads all 790 objects and remains
**22 accepted**, classes **126/43/599** (control **135/43/590**). Ten first
container errors clear; **zero additional functions pass load**. Default
compiler recipe unchanged. Composition binds 22, exercises/runs **20**,
1,977 compiled calls, zero fallbacks, native-equal BusyBox output. All admitted
objects are unchanged control objects. The full form audit and host tests
pass, including 2,000 native differential inputs. See
[report](#btf-enclosing-reads) and
[complete table](../../experiments/v-verifier/btf-enclosing-6531-20261006.tsv).
Raw: `results/v-enclosing-6531-20261006.tar.gz`; parent experiments supplies reused
objects. **End counts: 22 accepted, classes 126/43/599; 20 clean composed;
V gain 0.**

<a id="status-callable-linkage-on-6531-2026-10-06"></a>
## Callable linkage on 6531 (2026-10-06)

`8de8e4de` makes final BTF reflect existing LLVM callable linkage, preserving
source/debug types and executable instructions. All 120 current container
roots rebuild with identical executable bytes. Stock KVM clears the initial
container category in 73 but admits **zero additional roots**. Full exact-object
load: **22/790**, classes **135/43/590** (recorded control **201/41/526**).
Composed KVM: **22 bound / 21 clean running / 4,957 calls / zero fallbacks**,
successful BusyBox output equal to native. The 790-object form audit is clean.
This latest 1,006-root 6531 round has 120 container and 76 scalar baseline rows;
it differs from the earlier 110/67 snapshot. Fresh replay covers 120 roots;
the other 886 build outcomes are explicitly reused. No verifier changes or
deleted generators. See [the report](#btf-callable-linkage) and
[complete table](../../experiments/v-verifier/btf-callable-linkage-6531-20261006.tsv).
Raw: `results/v-container-6531-20261006.tar.gz`.
**End counts: 22 accepted, classes 135/43/590; 21 clean composed; V gain 0.**

<a id="status-native-result-origins-2026-10-06"></a>
## Native result origins (2026-10-06)

C++ LLVM producers retain native FUNC/VAR result identity; libbpf recovery
carries complete pointer types through full-width conversions and fields.
Source commits `b6c94689`, `c03714c4`, `56fe285c`, `db39f5fc` are pushed.
Four positive origins, fourteen exclusions and all eighteen raw null tests
pass, including both real emitter paths; existing type/read tests pass.

Fresh paired matching **992-root c850dcfc0** builds both emit **769**; stock
KVM accepts **22** in both, classes **193/42/512**, with identical verdicts
and diagnostics. These new rules recover **zero eligible pointer origins**
in the actual cohort. The existing optional read consumer rewrites 131 reads
in 51 cuts in both arms. KVM binds 22, exercises/runs **20 clean functions**,
1,823 compiled calls, zero fallbacks, native-equal BusyBox output: **V gain 0**.
The original 1,031-root cohort is not rerun; last verified **784/9**, classes
**24/17/734**. [Report](#koperation-result-types),
[all paired rows](../../experiments/v-verifier/koperation-result-types-20261006.tsv).

Both 769-object form audits are clean with the actual registered no-return
flag. BTF-ID set entries are sorted after resolution: reading a function's
old label address incorrectly gave flags zero in earlier reports. Actual
FUNC-ID matching finds `KF_NORETURN` on the fatal call in both this and the
prior cited runtime image. Prior invalid-terminal/flags-zero claims are
corrected; admission and composition counts remain unchanged.

Raw: `results/v-koperation-types-20261006.tar.gz`; complete objects, compiler
snapshots, focused binary IR, raw KVM transcripts and corrected audits.
All guests use the shared lock and 2 GiB, at most four compiler workers;
no kernel build/LTO link. Completed build/results are removed after content
and gzip experiments verification.
**End counts: matching 769/22, (a)/(b)/(c) 193/42/512; 20 clean composed;
V gain 0. Original last verified 784/9, classes 24/17/734, not rerun.**

<a id="status-native-aggregate-storage-types-2026-10-06"></a>
## Native aggregate storage types (2026-10-06)

The C++ LLVM/libbpf pass now recovers physically matching native array/record
VAR roots and propagates field types through constant-expression addresses.
Source `7203249b` is pushed. Nine emitted-BTF/LLVM cases pass with product and
both frozen plugins; existing type/import checks pass. No removed generator,
checker change or BPF object rewrite is involved.

The complete matching replay adds 1,001 field facts, 172 pointer facts and
28 integer-pointer facts across paired reports but remains **747 compiled /
20 accepted**, classes **71/46/610**, with identical raw load diagnostics.
Real serialized four-vCPU, two-GiB KVM binds 20, exercises 18 and runs **17**
without fallback: **V gain 0**, 1,822 compiled calls and 17 sigaction fallbacks,
BusyBox output equal to native. The fresh original rebuild/load remains
**784/9**, classes **24/17/734**, with identical verdicts and raw diagnostics.
Both full emitted-form audits are clean. Source/storage descriptions alone
do not supply the stock verifier's stored-pointer provenance or bounds.
[Report](#btf-native-storage), [all 2,040 roots](../../experiments/v-verifier/btf-native-storage-20261005.tsv).

Raw: `results/v-btf-native-storage-20261005.tar.gz`. The run preserves completed
rows across two container restarts. KVM uses the shared lock and two-GiB
runner `97dbdc09`; this lane has four compiler workers total and no kernel
build/LTO link. Expanded evidence and the owned build directory are removed
after experiments verification.
**End counts: original 784/9, (a)/(b)/(c) 24/17/734; matching c775
747/20, classes 71/46/610; 17 clean composed, V gain 0 this step.**

<a id="status-registered-native-imports-retain-source-type-scopes-2026-10-05"></a>
## Registered native imports retain source type scopes (2026-10-05)

The C++ LLVM/libbpf native-prototype consumer now exempts only the upstream
function registration marker, retains source declaration/parameter scopes
and annotations, and still rejects unsupported signature tags and ABI/layout
mismatches. Source commit `7be0c44c` is pushed. Four new emitted-BTF cases and
existing type/import/record/call-marker checks pass with the product and
frozen cohort plugins; no removed generator or checker change is involved.

The fresh full matching replay recovers 143 additional import prototypes
across 21 roots but remains **747 compiled / 20 accepted**, classes
**71/46/610**, with no gains or losses. Real combined KVM binds 20,
exercises 18 and runs **17** without fallback: **V composed gain 0**,
4,605 compiled calls and 17 sigaction fallbacks, BusyBox output equal to
native. A fresh original-source rebuild/load remains **784/9**, classes
**24/17/734**, with identical verdicts and raw load diagnostics. Both form
audits are clean. [Report](#btf-registered-imports),
[all 2,040 roots](../../experiments/v-verifier/btf-registered-imports-20261005.tsv).

Raw: `results/v-btf-field-access-20261005.tar.gz`; content/hash checked,
expanded evidence and this lane's build root removed after verification.
**End counts: original 784/9, (a)/(b)/(c) 24/17/734; matching c775
747/20, classes 71/46/610; 17 clean composed, V gain 0 this step.**

<a id="status-native-registration-marker-preserves-checked-pointer-contracts-2026-10-05"></a>
## Native registration marker preserves checked pointer contracts (2026-10-05)

The C++/libbpf BTF consumer now recognizes upstream's function-level
`bpf_kfunc` registration marker while retaining all source/native signature
checks. Parameter/value/unknown annotations still block recovery. Seven
emitted-BTF regression cases and the existing type, import and source-record
checks pass. Source commit `23730fa0` is pushed; no removed generator or
checker change is involved.

The full frozen matching c775 replay remains **747 compiled**, with stock
KVM admissions **19 → 20** and classes **72/46/610 → 71/46/610**.
`name_to_int` is the only changed verdict, with no losses. Real combined KVM
binds 20, exercises 18 and runs **17** without fallback, up from 16:
**V composed gain +1**, 4,306 compiled calls and 17 sigaction fallbacks,
BusyBox output equal to native. The original hash-identical objects freshly
reload at **784/9**, classes **24/17/734**; no original-source rebuild or
original composed gain is claimed. Both emitted-form audits are clean.
[Report](#btf-kfunc-marker), [all roots](../../experiments/v-verifier/btf-kfunc-marker-20261005.tsv).

Raw: `results/v-btf-record-access-20261005.tar.gz`, hash/content
checked; expanded results and the owned build directory removed afterward.
**End counts: original 784/9, (a)/(b)/(c) 24/17/734; matching c775
747/20, classes 71/46/610; 17 clean composed, V gain +1.**

<a id="status-resumable-implementation-type-scopes-2026-10-05"></a>
## Resumable implementation type scopes (2026-10-05)

The C++ LLVM cloning rule now preserves recovered parameter type nodes in
private resumable implementations and emits their actual local signature,
including the continuation pointer. Real-cut LLVM/libbpf checks and the
6,000-case native route differential pass. Both whole-record barriers in
`mutex_trylock` and `down_read_trylock` clear, but atomic compare-exchange
still rejects them. Checker semantics and limits remain unchanged.

The fresh original cut remains **784 compiled / 9 accepted**, classes
**24/17/734**, with identical verdicts; its frozen recipe produces no steps.
The full authorized c775 replay remains **747/19**; classes move
**74/46/608 → 72/46/610** with exactly two changed rejection diagnostics.
Real KVM composition binds 19, exercises 17 and runs **16** without fallback;
BusyBox stdout equals native, with 2,868 compiled calls and 17 sigaction
fallbacks. **V composed gain 0.**

Emitted-form audits are clean on both full object sets. The actual newer
image registers its private terminal-call target `KF_NORETURN`; 80 KOperation
sidecars are metadata rather than invalid registers. An unreachable-to-return
trial produced 20 new stock-checker failures and was reverted completely.
Its 747/19, classes 71/45/612 result is a rejected trial, not the final census.
[Report](#btf-step-scopes), [all roots](../../experiments/v-verifier/btf-step-scopes-20261005.tsv).

Raw: `results/v-btf-intrinsic-params-20261005.tar.gz`, hash/content checked;
expanded results and owned build outputs removed after verification.
**End counts: original 784/9, (a)/(b)/(c) 24/17/734; authorized c775
747/19, classes 72/46/610; 16 clean composed, V gain 0.**

<a id="status-native-pointer-global-type-recovery-2026-10-05"></a>
## Native pointer-global type recovery (2026-10-05)

The C++/libbpf BTF pass now recovers erased `.ksyms` pointer globals from
unique matching native VARs, preserves source annotations/scopes, and retains
an existing source CU when recovery makes it reachable. It skips incompatible
storage and ambiguous VARs. Actual emitted native graphs, nested qualifiers
and tags, incomplete stored-pointer targets and repeat idempotence pass;
the committed control fails the new type regression. No removed generator
is restored or called; checker semantics and limits remain unchanged.

The full original pinned 1,031-function rebuild and ordinary FENTRY KVM
reload remain **784 compiled / 9 accepted**, classes **24/17/734**. All
compiler stages and admission verdicts match the recorded baseline. Paired
frozen matching 12cafe builds/loads remain **145/22**, classes **27/17/79**;
all 145 pairs have identical executable bytes. The separate 29-root native
import diagnostic clears every original pointer-global mismatch but admits
**0/29**, classes **1/1/27**, with actual next failures retained. It changes
no authority or verifier rule and is not a composed cohort.

The 784-object / 2,893-function original form audit is clean, with all 784
published entries ending in exits. The earlier 30 form fixes remain at LLVM
origins. The final 12cafe composition attempt ends in real KVM with missing
composition devices/manifest; no functions are bound or run. The initial
original reload's unsupported L1 flag and abandoned scope trials are retained
apart from the final recorded-flag result. [Report](#btf-global-imports),
[complete comparison](../../experiments/v-verifier/btf-global-imports-20261005.tsv).

Raw: `results/v-btf-global-imports-20261005.tar.gz`, hash/content checked;
completed trials compressed, expanded results and owned build outputs removed.
**End counts: original 784/9, (a)/(b)/(c) 24/17/734; frozen matching
12cafe 145/22, classes 27/17/79; diagnostic 29/0, classes 1/1/27.
No newer repin is claimed. V composed gain 0.**

<a id="status-keep-recovered-definition-parameter-nodes-consistent-2026-10-05"></a>
## Keep recovered definition parameter nodes consistent (2026-10-05)

The C++ type pass now updates retained parameter variables and debug-value
uses when completing a forward-only definition prototype. Existing annotations
and source scopes are retained; the global-call contract consumer can use the
recovered pointer types. The committed pass fails the new regression; the
repair passes actual emitted pointer/qualifier/annotation checks and repeat
idempotence. Existing type and eight source-record cases also pass.

Paired full frozen d93 builds and stock KVM loads remain **148 compiled /
17 accepted**, classes **(a)/(b)/(c) 22/9/100**. All load verdicts and diagnostics
are unchanged; one object's BTF changes, no executable section does. Two
guests complete 296 loads and 34 positive admission FDs. All form audits
are clean. [Report](#btf-definition-nodes).

Raw: `results/v-btf-definition-nodes-20261005.tar.xz`.
**End counts: frozen d93 148/17, classes 22/9/100. Original last full
784/9, classes 24/17/734, not rerun with this repair; last original focused
cut 73/9, classes 7/20/37, not rerun. No newer-cohort result is claimed.
V composed gain 0.**

<a id="status-exact-native-argument-identity-with-matching-l1-services-2026-10-05"></a>
## Exact native argument identity with matching L1 services (2026-10-05)

The generic C++ entry rule now uses checked native-context lowering for
ambiguous native struct-pointer names. On the frozen matching d93 cohort,
both arms emit 148 objects and paired stock KVM loads admit **12 → 17**, with
no losses. Gains: `choose_idle_cpu`, `d_op_flags`, `inode_just_drop`,
`kernfs_active`, `tracefs_d_revalidate`. Four have field-reading source bodies;
`inode_just_drop` is empty in this configuration. Classes move **38/8/90 →
22/9/100**. Actual exports, native identity and result channels are preserved;
the upstream checker is unchanged. Eleven entry tests pass, the merged
emitter's nine sampled objects replay identically, and all form audits are
clean. Four guests provide 369 checked loads and 38 positive admission FDs.
See [report](#btf-d93-context) and
[complete table](../../experiments/v-verifier/btf-d93-context-20261005.tsv).

Raw: `results/v-btf-d93-context-20261005.tar.xz`.
**End counts: frozen 1,028-root d93 cohort 148 compiled / 17 accepted,
(a)/(b)/(c) 22/9/100. Fresh original focused cut 73/9, classes 7/20/37;
last complete original 1,031-root census 784/9, classes 24/17/734, not rerun
with this rule. M2 repinned during the run; no newer-cohort result is claimed.
Composed execution unmeasured; V composed gain 0.**

<a id="status-exact-native-pointer-identity-at-the-entry-2026-10-05"></a>
## Exact native pointer identity at the entry (2026-10-05)

A C++ trial extends checked native-context lowering to arguments whose
native struct name is ambiguous at a global BPF call. Both fresh KVM arms
compile 73 and admit nine. Classes move **24/17/23 to 7/20/37**, with no gain
or loss. Sixteen candidate loads need the L1 scalar result service absent
from this pinned image; some others reach readonly, scalar-field or enclosing
allocation failures in their real private bodies. The result contract is
preserved. All 26 converted objects have a real context export and static
body BTF; final C++ entry validation passes. Eleven entry tests pass, and
both form audits find zero invalid forms. Four guests supply 146 complete
loads and eighteen positive admission FDs. The ineffective rule and fixture
are reverted. See [report](#btf-native-context) and
[comparison](../../experiments/v-verifier/btf-native-context-20261005.tsv).

Raw: `results/v-btf-context-20261005.tar.xz`.
**End counts: fresh control 73/9, classes 24/17/23; reverted trial 73/9,
(a)/(b)/(c) 7/20/37. Retained full cut 784 compiled / 9 accepted, classes
24/17/734, including 711 BTF-resolution failures; not reloaded here.
Composed execution unmeasured; V composed gain 0.**

<a id="status-equivalent-native-btf-record-trial-2026-10-05"></a>
## Equivalent native BTF record trial (2026-10-05)

A generic C++ call-contract guard accepts duplicate native record names only
when their complete graphs agree. The focused trial admits **9/73**, unchanged
from the recorded control; the candidate and its fixtures are reverted.
Twenty class (a) failures become stock BTF-declaration errors for ambiguous
native record names. Classes move **24/17/23 to 4/17/43**, with no admission
gain or loss. Eight candidate pipeline tests pass. All 73 control objects
match the recorded bytes; 25 candidate BTF sections change and no executable
section changes. Two real KVM guests provide all 73 load results and nine
positive admission FDs. The 218-function form audit finds zero invalid forms.
The retained C++ plugin is rebuilt, and the upstream checker is unchanged.
See [report](#btf-native-aliases) and
[comparison](../../experiments/v-verifier/btf-native-aliases-20261005.tsv).

Raw: `results/v-btf-linkage-20261005.tar.xz`.
**End counts: fresh reverted trial 73 compiled / 9 accepted, (a)/(b)/(c)
4/17/43. Retained full canonical cut 784 compiled / 9 accepted, classes
24/17/734, including 711 BTF-resolution failures in (c); not reloaded here.
Composed execution unmeasured; V composed gain 0.**

<a id="status-native-pointer-identity-in-original-global-definitions-2026-10-05"></a>
## Native pointer identity in original global definitions (2026-10-05)

The C++ BTF pass now carries the stock untrusted struct-pointer contract into
matching original global definitions in the published admission module.
Actual LLVM/source names, unique native FUNC/record names, LLVM ABI and the
existing source/native graph checks must agree. Source prototypes, argument
contracts and executable IR are preserved; adapters and source-only modules
are skipped. The stock checker and limits are unchanged.

A byte-identical 73-object control and focused KVM reload add two admissions.
The full 1,031-root build and 784 stock KVM loads confirm **784/9**, versus
recorded **784/7**, with no losses or compiler-stage changes. The gains are
configured native bodies: `__x64_sys_rseq` returns `-ENOSYS`, and
`sigaction_compat_abi` is empty. These gains demonstrate call-contract recovery;
they demonstrate no recovered field accesses or composed execution.

Seven host pipeline tests and the existing BTF/import/eight source-record
cases pass. The 784-object / 2,893-function audit has zero invalid forms.
756 objects are byte-identical, 23 change only metadata and five have variable
code layout; old-rule replays also vary in all five, and their loader failures
remain unchanged. All 857 loads in 22 guests have complete case evidence.
See [report](#btf-source-globals) and
[full table](../../experiments/v-verifier/btf-source-globals-20261005.tsv).

Raw: `results/v-btf-source-globals-20261005.tar.xz`, reusing unchanged inputs
and full control objects in `results/v-btf-parameter-20261005.tar.xz`.
**End counts: full canonical native cut 784 compiled / 9 accepted;
(a)/(b)/(c) 24/17/734, including 711 BTF-resolution failures in (c).
Verifier-resolved rejections 24/17/23. Composed execution unmeasured;
V composed gain 0.**

<a id="status-native-parameter-identity-with-partial-source-graphs-2026-10-05"></a>
## Native parameter identity with partial source graphs (2026-10-05)

The generic C++ BTF rule retains source prototypes while recovering the
native pointer kind through nested FWDs, omitted pointer tags and flexible
arrays, anchored to a unique native FUNC/parameter and matching LLVM ABI.
Explicit fields/qualifiers/tags must agree; the outer record must be complete
and its native name unique. Standalone value matching stays strict.

The 73-object control rebuild is byte-identical to recorded objects. The
candidate changes eleven BTF sections and no executable sections, adding
`is_mergeable_anon_vma` with no losses. A complete 1,031-root rebuild and 784
real stock KVM loads confirm **784/7**, versus recorded **784/6**. Compiler
stages stay 205 codegen / 40 entry / two lower. Six pipeline tests and existing
BTF/import/eight source-record cases pass. The 784-object / 2,893-function
audit finds zero invalid forms; the checker and limits are unchanged.
See [report](#btf-parameter-graphs) and
[full table](../../experiments/v-verifier/btf-parameter-graphs-20261005.tsv).

Raw: `results/v-btf-parameter-20261005.tar.xz`.
**End counts: full canonical native cut 784 compiled / 7 accepted;
(a)/(b)/(c) 35/7/735, including 711 BTF-resolution failures in (c).
Verifier-resolved rejections 35/7/24. Composed execution unmeasured;
V composed gain 0.**

<a id="status-incomplete-native-parameter-graph-trial-2026-10-05"></a>
## Incomplete native parameter graph trial (2026-10-05)

Three generic C++ candidates address nested forward declarations, missing
pointer tags and the LLVM/BTF flexible-array representation difference. Each
compiles 150 captured cut functions and admits seven in KVM. The broad
candidate completes 57 entry prototypes and changes first rejection classes
from **77/10/56 to 46/17/80**; twenty reach ambiguous native BTF record names,
seven reach readonly/range failures, and four reach remaining call contracts.
No admission is gained. The candidates are reverted; the retained compiler
is `46662a6d`. The 450-load measurement, seven candidate pipeline tests,
eleven source-record cases and 551-function form audit are retained.
See [report](#btf-incomplete-graphs) and
[full comparison](../../experiments/v-verifier/btf-incomplete-graphs-20261005.tsv).

Raw: `results/v-btf-incomplete-20261005.tar.gz`.
**End counts: retained captured cut 150 compiled / 7 accepted;
(a)/(b)/(c) 77/10/56. Reverted candidate 150/7, classes 46/17/80.
Composed execution unmeasured; V composed gain 0.**

<a id="status-native-struct-pointer-contracts-across-global-calls-2026-10-05"></a>
## Native struct-pointer contracts across global calls (2026-10-05)

The C++ BTF pass now carries matching named native struct-pointer parameters
through generated global exports with the stock `arg:untrusted` declaration
tag. A generated tracing admission root and complete source/native ABI/type
match are required; existing contracts and unknown/incompatible types are
preserved. The rule grants no trust or write permission. No executable bytes,
kernel source, checker or limits change.

Four paired captured-cut KVM arms each compile 150 of the 1,031 roots. Recovery
off and prototype-only arms admit six, with classes **86/4/54**. The final
call-type rule admits **seven**, adding `vruntime_eligible`, with **77/10/56**
and no losses. Earlier compiler failures remain 843 extract, 14 entry and
24 codegen. The reporting parser preserves the cause before the stock global
call summary and is applied identically to all arms. Five pipeline and six
diagnostic tests pass; the 551-function audit finds zero invalid forms.
See [report](#btf-call-types) and [full table](../../experiments/v-verifier/btf-call-types-20261005.tsv).

Raw: `results/v-btf-export-20261005.tar.gz`.
**End counts: captured typed-export cut 150 compiled / 7 accepted;
(a)/(b)/(c) 77/10/56. Composed execution is unmeasured; V composed gain 0.
Historical diagnostic cut 892/222, classes 101/57/512, not reloaded here.**

<a id="status-unified-c-recovery-and-slot-license-origin-repair-2026-10-05"></a>
## Unified C++ recovery and slot-license origin repair (2026-10-05)

BTF recovery now runs in the prepared unified recipe before entries and after
dispatch, before ABI packing (integration included in `f2e5abd4`). Two real
pipeline regressions and nine existing orchestration tests pass. The paired
1,031-root scalar-slot cut compiles 13 in both arms and admits five in KVM,
with classes **0/1/7 (a)/(b)/(c)**. Recovery restores 98 import prototypes in
31 available cut modules. Five emitted objects change DWARF metadata; all
13 retain identical BTF, executable bytes and verdicts. The erased-import
pipeline fixture verifies actual emitted-BTF recovery.

The stock load exposed the generated GPL license being removed by IR
internalization/DCE. The C++ slot pass now retains it with LLVM used metadata;
the object test's masking whitelist is removed and six slot tests pass.
A final KVM load admits **6/13**, adding `rcu_is_cpu_rrupt_from_idle`, with
**0/4/3 rejection classes**. All executable sections are unchanged; the
27-function audit finds zero callx, R11 or invalid final forms. Earlier
compiler failures remain 843 extract, 168 entry and seven codegen.
See [report](#btf-unified) and [full table](../../experiments/v-verifier/btf-unified-20261005.tsv).

Raw: `results/v-btf-unified-20261005.tar.gz`.
**End counts: narrow unified cut 13 compiled / 6 accepted; (a)/(b)/(c)
0/4/3. Composed execution remains unmeasured; V composed gain 0.
Historical diagnostic cut 892/222, classes 101/57/512, not reloaded here.**

<a id="status-source-record-and-typedef-graph-matching-2026-10-05"></a>
## Source record and typedef graph matching (2026-10-05)

The C++ type pass now requires a unique native graph match for source records
and typedefs, repairing wrong same-size layout descriptions and recovering
matching records among duplicate native names. Eight source-only cases pass,
including the typedef bypass observed in the intermediate fix. Existing BTF,
import and ABI-frame regressions pass. No removed producer was restored or run.

All 100 captured class (a) inputs compile; both intermediate and final KVM
reloads accept zero, with **(a)/(b)/(c) 21/37/42**. All final object sections
match recorded objects, and all second passes retain description counts with
zero new prototype recovery. Descriptions change in 23 modules, including a
gain for `__dequeue_signal`; the net count falls because unmatched graphs are
skipped. The 124-function audit finds zero callx, R11 or invalid terminal
forms. See [report](#btf-source-records) and
[table](../../experiments/v-verifier/btf-source-records-20261005.tsv).

Raw: `results/v-btf-source-records-20261005.tar.gz`.
**End counts: focused 100 compiled / 0 accepted; classes 21/37/42.
Historical frozen cut census 892 compiled / 222 accepted; classes
101/57/512, not reloaded here. V composed gain: 0. Unified direct-entry
admission and canonical composed execution remain unmeasured.**

<a id="status-recursive-native-btf-graphs-and-qualified-pointers-2026-10-05"></a>
## Recursive native BTF graphs and qualified pointers (2026-10-05)

The C++ type pass recovers wrong/erased import pointees, qualifiers,
incomplete records and pointer tags through a recursive BTF comparison. It
also repairs distinct record identities and cyclic callback prototypes in
the importer, and propagates unsupported members through cached graphs.
Native translation-unit, callback-cycle and actual emitted-BTF regressions
pass. No removed producer was restored or invoked.

On 100 retained class (a) inputs it restores **33 import prototypes in 17
modules**, changing BTF in 13 objects and executable bytes in none. All 100
repeat with zero additional prototype recovery; a final source replay matches
every loaded object section. The 124-function form audit finds zero callx,
R11 or invalid terminal forms. Three final four-vCPU KVM batches remain
**100 compiled / 0 accepted; (a)/(b)/(c) 21/37/42**, with no verdict/class
changes against recorded results. The largest scalar cluster remains
**78 compiled / 0 accepted; 14/32/32**, plus one absent input.
See [report](#btf-graph-recovery) and
[table](../../experiments/v-verifier/btf-graph-recovery-20261005.tsv).

Raw: `results/v-btf-pointees-20261005.tar.gz`.
**End counts: focused 100 compiled / 0 accepted; classes 21/37/42.
Historical frozen cut census 892 compiled / 222 accepted; classes
101/57/512, not reloaded here. V composed gain: 0. Unified direct-entry
admission and execution remain unmeasured.**

<a id="status-native-import-prototypes-and-retargeted-cut-retry-2026-10-05"></a>
## Native import prototypes and retargeted cut retry (2026-10-05)

The C++ BTF pass now recovers missing/erased native import pointees and omitted
pointer tags after checking their actual symbol and complete LLVM ABI. The
regression verifies actual emitted BTF, skipped ABI mismatches and repeated
pass idempotence. The pointer-tag fixture's attribute placement is corrected
and now asserts that a real BTF tag exists. No removed producer or IR text
rewrite is used.

On the same 100 captured class (a) modules, the committed planner retargeting
fix `dfb3b868` removes the 23 `FENTRY_CALL` backend failures. Control and
candidate both compile **100 / admit 0** in six KVM batches, with
**(a)/(b)/(c) 21/37/42**. All executable bytes and terminal classes agree;
the new import rule changes no cohort prototype. A final-source replay checks
all candidate object sections identically. The 124-function binary form audit
finds zero callx, R11 or invalid terminal forms. An ineffective caller-context
trial was removed before committing. See [report](#btf-import-prototypes)
and [comparison](../../experiments/v-verifier/btf-import-prototypes-20261005.tsv).

Raw evidence: `results/v-btf-imports-20261005.tar.gz`.
**End counts: historical frozen cut selection 892 compiled / 222 admitted;
(a)/(b)/(c) 101/57/512. V composed gain: 0. The new unified end-to-end result
remains unmeasured.**

<a id="status-matching-image-btf-as-a-c-llvm-pass-2026-10-05"></a>
## Matching-image BTF as a C++ LLVM pass (2026-10-05)

The optional `ebpfos-btf-types` pass reads libbpf BTF, restores missing LLVM
debug prototypes, and carries descriptive types through full-width integers,
field accesses and source/BTF-consistent container relations. Structural
tests check real emitted BTF and pointer-typed ABI frames, including recursive
records, qualifiers, type tags and bitfields; unsupported declaration tags,
truncated pointers and ambiguous joins are skipped. No product Python
generator, IR text edit or post-codegen rewrite is used.

On the 100 captured class (a) modules it records 572 pointer descriptions,
27 integer-carried descriptions, 416 field accesses and two container
relations. Control and candidate both compile **77 / admit 0** in four KVM
batches, with **(a)/(b)/(c) 14/28/35**; all executable bytes and decision
classes agree. Both have 23 `MCInst 26` failures, identified through LLVM's
instruction table as `FENTRY_CALL` from native instrumentation attributes.
The planner lane's uncommitted origin fix is excluded from this trial.

Additional type descriptions do not provide verifier pointer provenance or
authority, and the value/access metadata has no refinement consumer yet.
This pass is optional and is not counted as an admission fix. See the
[report](#btf-llvm-pass) and [comparison](../../experiments/v-verifier/btf-type-recovery-20261005.tsv).
Raw evidence: `results/v-btf-pass-20261005.tar.gz`.
**End counts: accumulated selection 892 compiled / 222 admitted;
(a)/(b)/(c) 101/57/512. V source-bearing and composed gains: 0.**

<a id="status-c-source-type-propagation-after-the-toolchain-split-2026-10-05"></a>
## C++ source-type propagation after the toolchain split (2026-10-05)

`02cf78d1` retains surviving source pointer/member types in generated argument
frames and corrects aggregate-result signatures. `08be9d61` and `21d8a954`
repair ABI debug scopes without cloning source types/CUs or dropping SSA
values, including locations embedded in loop metadata. Their tests no longer
depend on deleted generators or edit IR text. The frame trials on all 101
class (a) roots compile **100 / admit 0**, with **21/37/42 (a)/(b)/(c)** and
one codegen failure. The final scope pass verifies all 182 captured modules;
direct opt/llc emission compiles **163 / admits 0**, with **21/40/102** and
19 unsupported MCInst 26 backend failures. The expanded form retry compiles
**82/88 / admits 0**, with **3/9/70** and six codegen failures; its 547
function audits find zero callx, R11 or invalid final forms. Complete terminal
results were recovered after log-only transport retries. The removed
assembly/ELF Python paths were not restored.

A fresh full pinned KVM reload remains **892 compiled / 222 admitted;
(a)/(b)/(c) 101/57/512**. V adds **0 source-bearing admissions / 0 composed
functions**. Type provenance and authority remain unresolved at the remaining
kernel boundaries. See [the report](#abi-type-propagation),
[frame comparison](../../experiments/v-verifier/abi-type-propagation-20261005.tsv), and
[fresh census](../../experiments/v-verifier/cut-decision-table-abi-types-20261005.tsv).
Raw evidence: `results/v-form-origin-20261005.tar.gz`.

<a id="status-btf-field-recovery-and-current-pinned-census-2026-10-05"></a>
## BTF field recovery and current pinned census (2026-10-05)

A controlled generic LLVM field-recovery trial on all **101 class (a)** roots
compiled **100 / admitted 0**. It recovered 32 constant byte-offset fields in
nine scalar-cluster roots, but all executable sections remained byte-identical
to the typed control. Both variants finish at **21 (a), 37 (b), 42 (c), and
one codegen failure**. The ineffective pass is not integrated; type recovery
remains unresolved. A 100,000-input native fixture and real four-vCPU KVM
loads are retained. See the [trial report](#type-field-recovery) and
[per-root comparison](../../experiments/v-verifier/type-field-recovery-20261005.tsv).

The terminal parser now preserves six missing typed-entry BTF causes rather
than generic load-cleanup messages (`3faf4674`, three regressions pass).
These are pre-verifier class (c) failures. The stock checker is unchanged.

A complete fresh reload of M2's **892-object** accumulated selection admits
**222**, with zero changed verdicts: **(a)/(b)/(c) 101/57/512** across 670
rejected objects. The [current decision table](../../experiments/v-verifier/cut-decision-table-pinned892-222-20261005.tsv)
includes actual typed candidate diagnostics. Relative to the prior 891/221
selection, M2 adds a readonly `kernel_fpu_end` rejection and the map-only
`mm_free_global_asid` admission. V adds zero source-bearing admissions and
zero composed execution. The source audit splits 222 admissions into 115
source-bearing entries and 107 probes; it is not full native-argument proof.

A shared loader change caused six pre-boot link failures against frozen
libbpf. Their failures are retained; snapshotting the original harness and
loader source let all six batches complete. Every completed guest prints
`F_GUEST_END` before the existing exit-helper `ioperm` failure and init panic.
Raw evidence: `results/v-type-flow-20261005.tar.gz`. Completed build outputs
were compressed and disposable guest filesystem copies removed. The 30
previous focused form retries remain repaired; 88 first-form failures still
exist in the frozen selection. **End counts: 892 compiled / 222 admitted;
(a)/(b)/(c) 101/57/512. V type and composed gains: 0.**

<a id="status-compiler-form-integration-and-fresh-pinned-census-2026-10-05"></a>
## Compiler form integration and fresh pinned census (2026-10-05)

A fresh nine-batch, four-vCPU KVM reload of the normalized, source-audited
891-object selection admits **221 programs**, with zero verdict changes
against `/workspaces/canonical/20261004-f696333e3/selected891-audited/`.
The earlier 222 loader-success count included `alloc_vfsmnt`, an empty object
with no loadable program. The current terminal table has **670 rejected
objects: (a) 101 / (b) 56 / (c) 513**. Map-linkage normalization performed
before this V run exposes additional access and emitted-form barriers behind
old loader failures; that classification movement is not a V admission gain.
The original 93 (a) rows and 30 invalid-form rows below were selected from
`cut-decision-table-pinned891-222.tsv`, rather than the older, different-image
`cut-decision-table.tsv`.

The standard cut driver now invokes the existing whole-LTO callback discovery
pass before the splitter drops stores and initializers outside each closure.
Source callback signatures and candidate targets then reach the existing
LLVM dispatcher. Its compiler regression covers a callback installed in a
function outside the selected root's closure.

The static-stack rule now runs before **every** LLVM backend attempt,
including assembly, unoptimized and intrinsic retries, and removes unused
snapshots as well as matched restores. A no-op keeps the exact original input.
The historical V implementation delegates to the compiler implementation;
there is one rule. Dynamic allocations and escaped snapshots remain intact.
The regression checks the actual driver ELF and assembly paths, byte identity
for a no-op, and 100,000 native differential inputs.

On the 30 focused roots, stack-final lowering compiled **29 and admitted 0**.
All 29 objects have zero executable R11; 13 still contain `callx`. Adding
whole-LTO discovery on the same compiler inputs compiled **29 and admitted
0**; all 29 objects have zero `callx`, zero R11, and existing terminal
exit/jump forms in every executable section. The remaining root,
`ksys_mmap_pgoff`, stops at a dynamic stack allocation. These comparisons use
Clang/LLVM 18.1.3, F/P/U/ABI revision `655944a7`, identical provider inputs,
exact pinned image `77679238...`, and frozen libbpf `cc0b1e61...`.
The terminal-form retries differ in closure shape from the old selected
objects; no claim isolates a terminal-layout rule, and no exit was appended.

With both integrated rules, matching-image BTF-typed fentry arguments compiled
**92/93 original (a) roots and admitted 0**. Next first barriers are **20 (a),
32 (b), 40 (c), and one codegen failure**. The source-type excerpts retain
struct GEPs and pointer loads; 13 of their 14 referenced globals have no VAR
in the pinned BTF inventory. The casts, negative container offsets, and
scalar output arguments still need real provenance or authority; an LLVM
annotation alone cannot supply it. No type-recovery rule adding admissions
was demonstrated and no scalar retyping or runtime-checked fallback was
selected.

Raw compiler snapshots, tests, source/BTF inventories, disassembly summaries,
focused guests and the complete reload are in
`results/v-type-lowering-20261004/`. Completed guests print `F_GUEST_END`;
the harness subsequently fails its exit helper (`ioperm: Function not
implemented`, init panic, QEMU exit 0), so its nonzero driver status is
retained. All individual case decisions precede that failure.
**Selected cohort: 891 compiled / 221 admitted; (a)/(b)/(c) 101/56/513.
V selected admission gain: 0. No composed BusyBox rerun or gain claimed.**
Arena scratch provides isolation, not verification of kernel-object accesses;
no arena compat result is counted as a new type recovery admission.

The remaining dynamic frame is now repaired at its origin in the generic
[defined-call ABI lowering](../../tools/componentizer/arena_abi_pass.cpp).
Adding an argument-decoding prologue previously left original static allocas
in the second block. LLVM's inliner then generated a dynamic frame and stack
snapshots. The clone now moves only allocations that were static in the
original entry to the new prologue; variable-size and originally conditional
allocations retain their placement. The [regression](../../tools/componentizer/test_abi_static_alloca.py)
checks both cases, emits BPF, and compares 100,000 native inputs. It is part
of the aggregate differential suite.

A same-input control/candidate for `ksys_mmap_pgoff` isolates this eight-line
ABI change: control stops at unsupported dynamic stack allocation; candidate
compiles and has no `callx`, R11, or invalid terminal section. Its real KVM
load admits **0/1**, stopping at missing extern BTF for
`__ebpfos_packed_vm_mmap_pgoff`. Together with the preceding 29-object
census, **all 30 targeted retries emit valid forms, and 0 are admitted**.
No failed candidate replaces a selected object. This is a focused compiler
form result; the current frozen selection exposes 88 emitted-form first
barriers after map normalization, so it is not a claim that every selected
object's forms have been repaired.

The eight newly exposed (a) rows were also compiled with the same typed-entry
pipeline and cached compiler plugins: **8 compiled / 0 admitted**. Across
**all 101 current (a) rows**, typed entries compile **100 and admit 0**;
next decisions are **21 (a), 37 (b), 42 (c), and one codegen failure**.
The [fresh 670-row table](../../experiments/v-verifier/cut-decision-table-pinned891-221-20261005.tsv)
includes these actual typed guest diagnostics and every fresh full-load
terminal. The empty object's `LOAD_RESULT 0` is a class (c) loader result,
not admission. Its lack of any loadable program is recorded by M2's existing
source audit.

Compiler form integration was committed and pushed as `81e40e4b`, and the
ABI fix plus current decision table as `40e7c774`. Raw control/candidate
objects, compiler snapshots, updated typed cases, and nine-batch full-load
output are archived in `results/v-type-lowering-20261004.tar.gz`.
**After the ABI change, selected counts remain 891 compiled / 221 admitted;
(a)/(b)/(c) 101/56/513, with zero V admission or composed gain.**

<a id="status-current-pinned-image-cut-and-terminal-form-retry-2026-10-04"></a>
## Current pinned-image cut and terminal-form retry (2026-10-04)

The latest pinned 1,031-function selection has **891 compiled / 222
stock-verifier diagnostic admissions / 669 compiled but rejected**. The
[current per-function decision table](../../experiments/v-verifier/cut-decision-table-pinned891-222.tsv)
contains all 669 rejected roots: **(a) 93 type/provenance loss / (b) 50
source proof failures / (c) 526 import, ELF/map, arena, or emitted-form
failures**. M2's new `cputime_adjust` object stops at the denied
`_raw_spin_lock_irqsave` import (c/U). It contributes one compilation and
zero admissions relative to the preceding 890/222 selection. The 93 (a)
objects and their typed-entry comparisons are unchanged.

This table uses M2's completed nine-batch KVM load in
`results/m2-p-div64-merged-20261004/full-load/` and its exact-object
`io_serial_in` focused admission in `focused-io-serial-load/`: the full
console parser alone counted 221 admissions, and the focused case supplies
the 222nd. The image and frozen libbpf are the same pinned identities
documented below. The raw results have been compressed in place to `.tar.gz`.

Console NMI output split both the case end for `direct_file_splice_eof`
and the next case's begin/object markers. The table parser previously
attached `splice_direct_to_actor`'s static-map error to the preceding root.
[cut_decision_table.py](../../experiments/v-verifier/cut_decision_table.py) now uses intact libbpf
loading/license object identities to delimit the cases. A raw-log regression
confirmed that neither case includes the other's terminal diagnostic. The
preceding root's verifier output itself is interleaved, so its table row
explicitly cites its earlier clean KVM terminal (`unknown opcode 8d`);
all 668 previously rejected objects are byte-identical between the 890 and
891 selections. Its latest load verdict remains failure.

For the remaining helper-ended terminal forms, a focused generic native-cut
and standard LLVM entry-inlining/O2 retry compiled `prepare_creds` into a
well-formed program with terminal exits/jumps. Its source and generated
entry IR retain returns. The real KVM load admitted **0/1**, ending at
`calling kernel function kmem_cache_alloc_noprof is not allowed` (c/U).
The retry imports the allocator whereas the older selected closure retained
allocator source, so this comparison does not isolate a terminator-lowering
rule. No retry was selected. The object, IR excerpts, disassembly, coverage,
and completed guest log are in
`results/v-cut-forms-20261004/terminal-debug/`. No exit was appended and no
substitute result or runtime-check fallback was introduced.

**Measured movement: M2's new compilation moves 890/222 with (a)/(b)/(c)
93/50/525 to 891/222 with 93/50/526; V's focused retry adds zero admissions.
No composed rerun was made by V.**

<a id="status-earlier-pinned-image-cut-after-merging-m2-and-v-selections-2026-10-04"></a>
## Earlier pinned-image cut after merging M2 and V selections (2026-10-04)

The pinned 1,031-function per-function cut now has **890 compiled / 222
stock-verifier diagnostic admissions / 668 compiled but rejected**. This
selection combines M2's two newly compiled, rejected objects with V's
stock-verifier-admitted `do_mmap` static-stack retry. All 890 objects were
loaded in nine completed four-vCPU KVM batches using the exact image
SHA-256 `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`
and frozen libbpf SHA-256
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
The [current per-function decision table](../../experiments/v-verifier/cut-decision-table-merged890-222.tsv)
records every rejected function's terminal guest or loader message, source
pattern, owner, and typed-entry comparison. First barriers are **(a) 93
type/provenance loss / (b) 50 source proof failures / (c) 525 import,
ELF/map, arena, or emitted-form failures**.

The merged selection is in `results/v-cut-forms-20261004/merged890-222/`.
Its full load admitted **222 versus M2's 221** on the same 890 compiled
roots; `do_mmap` was the sole changed admission verdict. Relative to V's
earlier 888/222 selection, two more roots compile and neither admits. The
one-variable static-stack control for `do_mmap` is documented below; the
older selected object differs in closure shape, so the full-cohort gain
belongs to the replacement variant. No composed BusyBox rerun was made.

M2's new `alloc_pid` object first fails a denied
`kmem_cache_alloc_noprof` native import in the raw guest case (c/U).
`mnt_get_write_access` first fails a per-CPU pointer provenance check
(a/V); a matching-image BTF-typed entry stopped at P's `atomic_add32`
descriptor requirement before BPF codegen. Across the **93 current (a)**
rows, typed entries compiled **77 and admitted 0**; their next outcomes
are **19 (a), 27 (b), 31 (c), and 16 codegen failures**. The latter include
`mnt_get_write_access`. The new typed compile record is in
`results/v-cut-typed-20261004/selected890-q/`.

One unchanged row, `set_next_task_idle`, had its `F_CASE_BEGIN` text split
by a clocksource printk. [cut_decision_table.py](../../experiments/v-verifier/cut_decision_table.py)
now recovers a completed case only when its intact exact object marker and
matching case-end marker bound the raw verifier log. That row's terminal
message is `R1 invalid mem access 'scalar'`; the stock-verifier verdict
did not change. No runtime check, arena compat behavior, or loader success
is counted as admission. **Measured movement this run: 888/222 with
(a)/(b)/(c) 92/50/524 → 890/222 with 93/50/525.**

<a id="status-earlier-v-selected-cut-one-static-stack-admission-2026-10-04"></a>
## Earlier V selected cut: one static-stack admission (2026-10-04)

The pinned 1,031-function per-function cut had **888 compiled / 222
stock-verifier diagnostic admissions / 666 compiled but rejected** after
selecting one generic static-stack retry. All nine four-vCPU KVM batches
completed with the exact image SHA-256
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`
and frozen libbpf SHA-256
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
The [current 666-row decision table](../../experiments/v-verifier/cut-decision-table-pinned222.tsv)
records each terminal message, source pattern, owner, and typed-entry
effect. First barriers are **(a) 92 type/provenance loss, (b) 50 source
proof failures, (c) 524 imports, ELF/map, arena, or emitted-form failures**.
The emitted forms are 13 R11, 13 `callx`, and four invalid terminal forms.

The [generic static-stack pass](../../experiments/v-verifier/static_stack_save.cpp) removed one balanced
`stacksave`/`stackrestore` pair from `do_mmap` (id 12021) with no dynamic
stack allocation. A same-input control compiled without the pass still
emitted R11 and failed the stock verifier; the retry had no executable R11
and passed in the **same matching-image KVM guest**. Both control and retry
used the same pinned IR, compiler pass revision `cd66fbfe`, provider
coverage and targets, image, and loader. The 14-root provider-variant trial
compiled 13 retries; 12 compiled retries met later import or access
barriers, and one stopped at P-owned inline assembly. Only `do_mmap` was
selected. Raw pass logs and paired guest cases are in
`results/v-cut-forms-20261004/r11-pinned221/`.

The full reload used M2's 888 selected objects with only `do_mmap` replaced
(`results/v-cut-forms-20261004/r11-pinned221/selected222/`). It admitted
**222 versus 221**, with **no lost verdicts**; all 888 case decisions and
the frozen loader are under `r11-pinned221/full-selected-load/`.
The earlier selected `do_mmap` object has eight native calls and 36 closure
definitions, while the replacement has seven and 24. Thus the full-cohort
admission delta belongs to this replacement variant; only the same-input
control pair isolates the static-stack rule's admission effect. No composed
equivalence was measured. Two unchanged objects changed *first diagnostic*
without changing verdict:
`delayed_vfree_work` recovered a terminal scalar error missing from the
earlier guest log, while `find_vmap_area` stopped earlier at missing extern
BTF. The current table follows the new raw messages; the first-barrier
counts move **(a)/(b)/(c) 92/50/525 → 92/50/524**. This is one additional
stock-verifier admission, not a composed BusyBox execution gain.

A matching-image BTF-typed entry was also tested for the newly visible
`delayed_vfree_work` scalar row: it reached a negative `work_struct`
container offset and was rejected. Across all **92 current (a)** rows,
typed entries compiled **77 and admitted 0**; next decisions are **19
(a), 27 (b), 31 (c), and 15 codegen failures**. The prior typed trials and
new guest log are in `results/v-cut-typed-20261004/{pinned221,pinned222}/`.
No runtime-checked fallback or arena compat result is counted as
verification. V did not rerun the composed BusyBox oracle in this step.

The 13 current indirect `callx` first failures were retried with the
existing generic whole-LTO indirect-candidate dispatcher on the same pinned
image and provider inputs. **11/13 compiled** and each emitted object had
zero executable `callx`; two stopped at P-owned inline assembly. In a
paired KVM guest all 11 controls failed `unknown opcode 8d`, while **0/11
retries were admitted**. Their next barriers were three scalar
dereferences, one R11, two recursive-call errors, two denied native
imports, and three libbpf load failures. The guest completed all 22 cases
and printed `F_GUEST_END`; raw compilation and guest logs are in
`results/v-cut-forms-20261004/callx-pinned222/`. No retry was selected.
The full cohort therefore remains **888 compiled / 222 admitted**, with
**(a)/(b)/(c) 92/50/524** first barriers; composed movement was not
measured for this trial. Four invalid-terminal-form rows remain in (c):
their emitted diagnostic entries can end after a helper call. Merely
appending an `exit` would invent a return on a path the source treated as
unreachable, so no such bytecode edit or admission is selected.

<a id="status-prior-pinned-image-cut-decision-table-2026-10-04"></a>
## Prior pinned-image cut decision table (2026-10-04)

M2's prior selected cut of the pinned 1,031-function cohort has **888
compiled / 221 stock-verifier diagnostic admissions / 667 compiled but
rejected** in nine complete four-vCPU KVM batches. Its
[per-function decision table](../../experiments/v-verifier/cut-decision-table-pinned221.tsv) contains
all 667 terminal guest or loader messages, source paths, patterns, and
first-barrier classes: **(a) 92 type/provenance lost by lowering or entry,
(b) 50 source operations that full types do not prove, (c) 525 import,
loader, map, compiler-generated arena, or emitted-form barriers**.
The exact pinned image SHA-256 is
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
the frozen libbpf SHA-256 is
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
Selection and raw guest coverage are
`/workspaces/canonical/20261004-f696333e3/selected221/` and
`results/m2-u-provider-pinned-20261004/selected-full-load/`.

| First barrier / owner | Terminal message family and source pattern | Rows | BTF-typed-entry result |
| --- | --- | ---: | --- |
| a / V | `invalid mem access 'scalar'`; map-backed entry, source/global pointer transfer, or `void *` field | 71 | See aggregate below. |
| a / V | Map pointer arithmetic with unbounded diagnostic index | 9 | See aggregate below. |
| a / V | Per-CPU pointer provenance lost at entry or transfer | 7 | See aggregate below. |
| a / V | Unknown effect pointer type | 3 | See aggregate below. |
| a / V | Typed embedded container or field offset | 2 | See aggregate below. |
| b / V | Read-only permission (25), bound/loop/alignment (16), pointer-integer operation (9) | 50 | Full types do not prove the first operation. |
| c / U | Native kfunc permission | 147 | Import denied. |
| c / I | Static map linkage (120), missing extern BTF (110), native-data relocation (63), unsupported call ABI (17), loader/other diagnostic (28) | 338 | Import, loader, or incomplete diagnostic. |
| c / V | Invalid BPF form (31), compiler-generated arena scalar access (9) | 40 | 14 R11, 13 `callx`, four invalid terminal forms; arena has no trusted pointer type. |

Of the 92 (a) rows, 90 use native cut objects and two use provider
variants. A matching-image BTF-typed-entry trial originally included 92
native candidates, two of which register-flow review reclassified as
compiler-generated arena (c). The **92 actual (a) rows compiled 77 and
admitted 0**. The first terminal message changed for 71, stayed the same
for six, and 15 failed codegen. The next decisions were **18 (a), 27 (b),
32 (c), and 15 codegen failures**. Both provider rows (`free_to_pcs`,
`alloc_from_pcs`) changed from unbounded map-pointer arithmetic to
unbounded per-CPU-pointer arithmetic, a subsequent (b) proof failure, and
neither was admitted.
The 18 remaining (a) decisions comprise nine scalar
pointer transfers, six typed container/offset accesses, two per-CPU
provenance failures, and one unbounded map-pointer offset. Those 18 and
the 27 (b) rows are import/loader-clear typed trials; none was admitted.
The diagnostic entry comparison used the same pinned LTO IR, guest image,
CPU features, and static libbpf archive; the two provider variants also
used M2's exact prior coverage and per-root target files. It tests a
BTF-typed verification entry, not execution in place or composed behavior.
All **78 compiled trial cases, including one reclassified (c)**,
have complete `F_CASE_BEGIN/END` and `F_GUEST_END`
markers in `results/v-cut-typed-20261004/pinned221/load/guest-0/guest.log`
and `load-provider/guest-0/guest.log`;
the harness returned nonzero after the completed cases when its `f-exit`
path panicked. No runtime-checked fallback or arena compat access counts as
verification.

Nine first scalar failures trace to compiler-generated
`bpf_arena_alloc_pages` scratch addresses and are classified **(c), V**,
not source/BTF type-loss (a). The rejected register is a scalar allocator
return or its truncated derivative. The remaining 92 (a) rows retain
source/BTF provenance candidates, but the typed trial admitted none. No
generic type-recovery retry was selected; a C/LLVM type annotation cannot
grant verifier pointer ownership to a scalar map value or establish the
enclosing object of a negative container offset. The 31 emitted-form first
failures remain V's rule work; previous generic static-stack and indirect
dispatch tests are documented below. **This run moved the observed
frontier from the earlier priority-image 872 compiled / 205 admitted,
56/32/579 to the pinned-image 888 compiled / 221 admitted,
92/50/525.** Different images, compiler selections, and loader inputs
preclude attributing that delta to V. V did not run a composed BusyBox
oracle in this step.

The largest import/loader-clear residual (a) subcluster is nine scalar
dereferences: six kernel pointers copied into BPF data, two scalar output
arguments, and one `void *` source field. For two of the six globals,
`file_systems` and `emptied_ns`, the exact pinned kernel BTF has no `VAR`
entry (`btf__find_by_name_kind` returned `-ENOENT`; raw probe and output:
`results/v-cut-typed-20261004/pinned221/check_globals.{c,tsv}`). The source
declarations provide C types, but neither a typed fentry argument nor an
LLVM cast grants authority to a pointer loaded from a plain BPF data map.
No verifier-approved, semantics-preserving generic rule was demonstrated
for this cluster in the import-clear trials, so it remains rejected.

<a id="status-earlier-u-priority-image-cut-decision-table-2026-10-04"></a>
## Earlier U priority-image cut decision table (2026-10-04)

U's completed priority-image selection of the pinned 1,031-function per-function cut
has **872 compiled / 205 stock-verifier diagnostic admissions / 667
compiled but rejected** in nine matching-image KVM batches. The
[current decision table](../../experiments/v-verifier/cut-decision-table-u-latest.tsv) records every
rejection, its exact terminal guest or loader message, source path and
pattern, owner, and typed-entry comparison. First barriers are **(a) 56
source/BTF type or provenance lost at lowering or diagnostic entry / (b) 32
source operations the stock verifier cannot prove with full types / (c) 579
import, ELF, map, compiler-generated arena, or emitted-form barriers**.
These are first barriers; removing one can expose another. The table is
reproducible with [cut_decision_table.py](../../experiments/v-verifier/cut_decision_table.py), U's
`results/u-provider-lease-20261004/selected-safe/{coverage,bindings}.tsv`,
the full guest logs in `selected-safe-guest/`, and V's typed trial under
`results/v-cut-typed-20261004/u-latest/`. The image SHA-256 is
`c6bd1e7993ab1808310c0ecbf0e6808dc64b66d1489ab461e1a00e4508f39eb8`;
the frozen static libbpf experiments SHA-256 is
`a4b7a53989d2d236ba5f45fc6f44c77de1ae4f617d320b75712e380b5f37c092`.

| First barrier | Source or emitted pattern | Rows | Typed-entry outcome |
| --- | --- | ---: | --- |
| a / V | Scalar dereference: diagnostic map-backed pointer or pointer erased by source/global transfer | 43 | All 43 changed terminal message; none admitted. |
| a / V | Per-CPU pointer provenance lost at entry or transfer | 4 | All four changed; none admitted. |
| a / V | Unbounded map-pointer arithmetic on diagnostic argument | 4 | All four changed; none admitted. |
| a / V | Unknown effect pointer type | 3 | All three changed; none admitted. |
| a / V | Embedded container or typed field offset | 2 | Both changed; none admitted. |
| b / V | Read-only authority, bounds/loop, or pointer-integer operation | 32 | Full types do not prove these first operations. |
| c / I | Static map linkage, missing extern BTF, invalid map FD, native-data relocation, unsupported call ABI, or loader diagnostic | 429 | Import, loader, or incomplete diagnostic. |
| c / U | Native kfunc permission | 105 | Import denied before source proof. |
| c / V | Invalid BPF form or compiler-generated arena scalar | 31 | 26 opcode/R11/terminal form and five arena scratch-pointer accesses. |
| c / I | Other verifier or interleaved diagnostic | 4 | See exact terminal messages in table. |
| c / I | Other libbpf open failure | 10 | Stopped at object open. |

The table's **56 (a)** rows all compiled in a matching-image BTF-typed
fentry trial; **0/56 admitted**. Their next barriers are **seven (a), 25
(b), and 24 (c)**. The same trial also included five rows that were initially
misclassified as (a): the rejected register comes from compiler-generated
`bpf_arena_alloc_pages` scratch storage, which the stock verifier treats as
a scalar, often followed by 32-bit truncation. It compiled all **61/61**
objects and admitted **0/61**. Those five are now **(c), owned by V**;
source/BTF pointer recovery cannot prove an arena scalar address. In the
earlier integrated run, eight analogous rows move from (a) to (c).
These decisions use the verifier's register trace, not the mere presence of
an arena call; `proc_self_get_link` also calls the allocator, but its first
scalar failure instead comes from a BPF data-map value and remains (a).
Arena compat isolation is not counted as static verification.

Among the import/loader-clear typed trials, seven still reach an (a)
diagnostic: three scalar pointer transfers and four container/offset
accesses. The two `pcpu_next_*` scalar cases are `int *` output arguments
that remain scalar in fentry context, `wq_worker_sleeping` reads a `void *`
field, and the four container cases include negative embedded-node access
and `vfsmount`-to-`mount` owner access beyond BTF's `vfsmount` boundary.
The verifier did not admit any of these. A pointer annotation or
`bpf_rdonly_cast` cannot establish the required ownership or writable
provenance, so no type-recovery retry was selected. The typed comparison is
diagnostic: it uses the same pinned IR and actual guest feature capture, but
the original selected objects were compiled with U's separate native cut
driver and deleted provider-coverage input. Raw case logs are retained in
`results/v-cut-typed-20261004/u-latest/load/guest-0/guest.log` (all 61
cases complete). The guest printed `F_GUEST_END`; the harness returned
nonzero after its `f-exit` path panicked, so this is a complete focused
verifier diagnostic, not a full-cohort rerun or a composed execution claim.

The 26 current first invalid-form rows comprise 13 R11, nine `callx`,
and four entries whose last instruction is not exit/jump. This new
first-barrier census overlaps the original 30 cases V tested below; U's
newer selection and earlier
import/loader barriers change which form surfaces first. The previous
static-stack and indirect-dispatch retries admitted two original diagnostic
cases without establishing composed execution. No new generic type rule
passed stock verification in this run. **Measured movement from V's
earlier integrated result is 867/187 with corrected (a)/(b)/(c)
87/50/543 to U's newer selected result 872/205 and 56/32/579; the
different image, loader, and selection mean this is a cohort frontier, not
an effect attributable to V's table correction.** No new composed BusyBox
count was measured.

Three R11 first failures are newly exposed relative to V's earlier
integrated selection. The existing generic static-stack compiler rule was
tried against all three on the current priority image. In the focused
matching-image KVM guest, `alloc_file_pseudo` (12838) changed from `R11 is
invalid` to `fd 7 is not pointing to valid bpf_map`: its snapshot was
removed, but it was **not admitted**. `vfs_statx` (12948) changed from R11
to denied `filename_lookup`; the pass reported no snapshot removal, so that
change belongs to the separate cut compilation and is not attributed to the
rule. `map_anon_folio_pte_nopf` (11937) stopped at P-owned inline assembly
before object emission. The control and two retry cases each completed in
the same guest, which printed `F_GUEST_END`; the harness returned nonzero
after its `f-exit` panic. Raw objects, pass logs, and guest cases are in
`results/v-cut-forms-20261004/r11-new-priority/`. No retry was selected:
the completed cohort remains **872 compiled / 205 admitted**, with first
barriers **(a)/(b)/(c) 56/32/579**. No composed count was measured.

<a id="status-earlier-v-integrated-cut-decision-table-2026-10-04"></a>
## Earlier V integrated cut decision table (2026-10-04)

The pinned 1,031-function cut has **867 compiled / 187 stock-verifier
diagnostic admissions / 680 rejected** in nine completed four-vCPU KVM
batches. Its [per-function decision table](../../experiments/v-verifier/cut-decision-table-integrated.tsv)
records every rejected function, exact terminal guest message, source
pattern, first-barrier class, and BTF-typed-entry effect. The first-barrier
split is **(a) 87 lost type/provenance / (b) 50 source proof / (c) 543
import, loader, map, or emitted-form**. Of (c), 297 are denied native
kfuncs, 85 emitted forms, 68 native-data relocations, and 29 missing extern
BTF names. The forms are 64 indirect `callx`, 18 invalid R11, and three
helper-ended entries. The matching-source registration image is SHA-256
`290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`;
the frozen integrated static libbpf experiments is SHA-256
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
Raw cases and guest logs are in
`results/v-cut-forms-20261004/corrected-map-callx-integrated-load/`.

This selection combines I's corrected map-symbol relocations (`bf5f1c62`)
with V's previously verified indirect-dispatch retry for
`special_mapping_close`. The focused same-guest pair in
`results/v-cut-forms-20261004/special_mapping_close-pair-load/` rejects
the base object with `unknown opcode 8d` and admits the retry. Its optimized
diagnostic entry does not execute the source indirect call, so this is an
admission, not a composed execution result.

The original **95** candidate rows were tested with the matching-image
BTF-typed entry: **87 compiled / 0 admitted**. Eight were subsequently
identified as compiler-generated arena scalar accesses (c), leaving **87
true (a)** rows: **82 compiled / 0 admitted**, with 75 changed diagnostics,
seven unchanged, and five codegen failures. The typed entry reached a
subsequent verifier access or operation decision without an import or
loader stop for **60** corrected (a) rows: 48 scalar dereferences, seven per-CPU pointer
cases, four map-pointer arithmetic cases, and one container-offset case.
None passed. The four scalar cases newly exposed by correct map identities
compiled 3/4 and admitted none; the later integrated loader exposed four
more, compiled 2/4 and admitted none. Their retained guest logs are under
`results/v-cut-forms-20261004/type-after-corrected-map-fentry/`,
`type-after-lease-fentry/`, and `type-after-integrated-fentry/`. All typed
trials used the same effective pinned compiler inputs. No runtime-checked
fallback is counted as verification.

The table now records each typed trial's *next* class and message. Among the
87 corrected initial (a) rows, typed entry reaches **22 further (a), 38 (b),
22 (c), and five codegen failures**; 22 + 38 is the 60 import/loader-clear cases
above. The largest residual (a) cluster is ten scalar dereferences: six
kernel pointers loaded from diagnostic BPF data, three pointer-to-pointer
output arguments, and one `void *` source field. A compiler cast cannot turn
any of those scalar values into a verifier-trusted kernel pointer. Nine more
are container/offset accesses: three `vfsmount` owner accesses, three
variable-index accesses, and three negative-offset embedded nodes. The
matching LTO IR for `path_get` and `mnt_put_write_access` has a byte GEP at
`vfsmount + 56` while the debug type still names `struct mount *`; typed
entry reaches the stock verifier's `access beyond struct vfsmount` decision.
The stock [`bpf_rdonly_cast`](../../kernel/kernel/bpf/verifier.c) produces an
untrusted pointer and does not prove the enclosing allocation exists, so
using it to force an admission would not satisfy the static-proof rule. The
remaining two (a) rows lose per-CPU provenance and one has unbounded
map-pointer arithmetic. None of these typed retries was selected.

The two additional emitted-form cases exposed by correct map identities,
`lookup_open` (R11) and `evict` (`callx`), were retried with the existing
generic static-stack and indirect-dispatch passes. Both retries stopped at
P-owned inline-assembly codegen before emitting an object; neither was
selected. The original 30 emitted-form cases and their two admitted
diagnostic retries are documented below. No composed BusyBox run or new
workload `D_L` result was measured.

The integrated load also exposed `shmem_file_splice_read` (id 11332) as an
untested R11 case. The existing generic static-stack pass compiled its pinned
source unit, removed one balanced snapshot, and emitted an entry with no R11.
In the same matching-image KVM guest, the baseline object failed with `R11 is
invalid`; the retry reached `R7 invalid mem access 'scalar'` after
`bpf_arena_alloc_pages`. Both completed cases failed admission. The guest
printed `F_GUEST_END`, but the harness exited nonzero because its `f-exit`
path panicked after the cases; this is a focused verifier diagnostic, not a
completed full-cohort rerun. Raw objects, pass log, and guest output are in
`results/v-cut-forms-20261004/r11-shmem-static-stack/` and
`r11-shmem-pair-load/`. With this case and the earlier `lookup_open` codegen
failure, all 18 current R11 first failures have a static-stack trial. No
retry was selected; the completed integrated cohort stays **867/187**, with
**(a)/(b)/(c) 87/50/543** first barriers.

The 867/187 count uses one frozen integrated libbpf experiments. A full load
that used a shared experiments while it was being rebuilt also printed 187;
that run is diagnostic and excluded. A separate matched loader pair on
these same 867 objects used U's frozen control and arena-release archives:
**160 admitted, (a)/(b)/(c) 53/30/624 → 172 admitted, 58/30/607**,
with 12 gains and no losses. Those two archives skip a native-data map
section used by this selection, causing 164 and 170 invalid-map-fd first
failures respectively; they are evidence for the arena-lease delta, not
the current type-proof frontier. Raw: `results/v-cut-forms-20261004/`
`corrected-map-callx-{control,lease}-load/`.

<a id="status-earlier-invalid-map-export-diagnostic-2026-10-04"></a>
## Earlier invalid map-export diagnostic (2026-10-04)

Before the corrected map and loader steps, V's selected cut was **867 compiled / 175 diagnostic
admissions / 692 rejected**, with first barriers **(a) 79 / (b) 43 / (c)
570**; its complete decision table is below. I's later 867/174 map-export
load was invalidated: section-symbol relocations bound private maps to the
first map instead of their own identities. Its
[exploratory decision table](../../experiments/v-verifier/cut-decision-table-invalid-map-export.tsv)
retains all 693 guest diagnostics and the observed split **(a) 87 / (b) 50 /
(c) 556**, but it is **not a valid value-preserving compiler result**.
For example, repaired object `927.o` has three `.maps` definitions but its
three executable map relocations still name the `.maps` section symbol;
their distinct map identities are not encoded in the relocation symbol.
Here (a) is lost source/BTF pointer type, (b) is a source operation that
full pointer types do not prove to the stock verifier, and (c) is an import,
loader, map, or emitted-instruction barrier owned by another lane or by V's
emitted-form work. These are first observed barriers; later ones remain.

The invalid attempt made 119 static-map ELF errors disappear and exposed
eight apparent scalar type-loss cases, seven apparent (b) proof barriers,
and 53 more emitted-form errors. The diagnostic first failures included 62
indirect `callx`, 16 invalid R11, and three helper-ended entries. These
movements cannot be promoted to valid cohort gains. Raw KVM logs are in
`results/i-loader-20261004/map-exports-guest/`.

All **87** exploratory (a) rows were tried with a matching-image BTF-typed
fentry: **82 compiled / 0 admitted**; 75 changed their first diagnostic,
seven did not, and five failed codegen. The eight newly exposed rows compiled
**7/8 and admitted 0/7** in
`results/v-cut-forms-20261004/type-after-map-fentry/`. Their next barriers
were two read-only writes, two infinite-loop proofs, one negative container
offset, and two native import or ABI failures. Thus five of these eight
reached a subsequent verifier access or operation decision without an import
or loader barrier; none was admitted. The 79-row and eight-row typed trials
have identical pinned driver inputs and pass revisions on the same guest
image. This comparison remains diagnostic against the map-export controls,
which use a different cut compiler revision. Neither compiler casts scalar
data into trusted pointers nor counts runtime checks as proof.

The exploratory table's largest (a) cluster is **71 scalar dereferences**. Typed entries
compiled 66 and admitted zero: their next barriers split into 14 further
type/provenance errors, 34 source proof errors, and 18 import/loader or
other-lane errors. Twenty-six of the 66 are read-only/write-authority
failures. For example, `wq_worker_sleeping` receives a BTF-typed
`task_struct *`, then loads a `void *` field whose `struct worker *` cast
does not give the stock verifier pointer provenance; `find_filesystem`
loads a native pointer copied into BPF data as a scalar. Those accesses
need a genuine BTF-typed owner or pointer transfer through the component
contract. A type annotation on the scalar LLVM value alone would not prove
the access. The 22 residual (a) errors after typed entry include such
scalar loads, per-CPU provenance, and variable or negative container
offsets. No new compiler retry passed the verifier in this round.

V's valid full selection completed at **867/175** before map normalization.
A full load of that 175-selection after map normalization
completed its first five 100-object batches, then stopped when its frozen
bindings pointed to a now-removed `canonical-provider/objects/12370.o`.
That partial run is in
`results/v-cut-forms-20261004/map-export-selected-load/`; **175 is not a
measured post-export full-cohort result**. I's 174-admission diagnostic
also uses the invalid map identity transformation and is excluded from the
valid admission trend.

The invalid map-export attempt also exposed four more invalid R11 entries. The existing
generic static-stack pass compiled all four from the pinned IR and removed
the stack snapshot from each synthetic entry; their BPF disassembly contains
no executable R11 instruction. A four-case matching-image KVM load admitted
**0/4**. The next first barriers were two denied native imports, one scalar
dereference, and one indirect `callx`. Raw objects and guest output are in
`results/v-cut-forms-20261004/r11-after-map/` and
`results/v-cut-forms-20261004/r11-after-map-load/`. No verified retry was
selected. At that step, the valid full cohort remained **867/175**, with
**(a) 79 / (b) 43 / (c) 570**; no composed BusyBox run was performed.

<a id="status-decision-table-for-vs-earlier-selected-cut-2026-10-04"></a>
## Decision table for V's earlier selected cut (2026-10-04)

The original publish-before-trial census was **867 compiled / 173 admitted /
694 rejected** on U's provider-selected, wide-ABI-retried cut. After the
generic static-stack compiler rule and the existing indirect-dispatch retry
below, the full 1,031-function cohort is **867 compiled / 175 diagnostic
admissions / 692 compiled but rejected**. This is the matching-source
generated-registration KVM image (SHA-256 `290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`),
not the original exact image used for the older 867/167 census below.
The [per-function decision table](../../experiments/v-verifier/cut-decision-table.tsv) contains all 692
rejections, their exact terminal guest diagnostic, source path, guest log,
cluster, owner, and typed-entry comparison. It is regenerated by
[cut_decision_table.py](../../experiments/v-verifier/cut_decision_table.py) from
`results/v-cut-forms-20261004/callx-selected-load/` and its
selected compilation table. Of the terminal diagnostics, 465 are verifier
messages, 207 are libbpf open errors, 19 are libbpf load errors, and one
guest case lacks a terminal diagnostic. Loader errors are recorded as loader
errors; they did not reach a terminal verifier decision.

Here **(a)** means source/BTF has pointer type information that the lowering
or the diagnostic entry loses; **(b)** means full pointer types do not prove
the observed C operation to the stock verifier; **(c)** is another lane's
import, ELF/BTF, map, or instruction-form barrier. These are *first observed
barriers*, so a row in (a) can encounter a later (b) or (c) barrier. The
counts are **(a) 79, (b) 43, (c) 570**. One previously obscured loader
diagnostic became an actual scalar-dereference message on the repeat guest
load; that is measurement recovery, not a compiler-induced type regression.
No runtime check or compat result is
counted as admission.

| Class / owner | First terminal message family and source pattern | Rows | BTF-typed entry effect on (a) |
| --- | --- | ---: | --- |
| a / V | `invalid mem access 'scalar'`; diagnostic map-backed pointer root (55), kernel pointer stored in BPF data (6), `void *` field (1), output pointer argument (1) | 63 | First rejection changed in 55, unchanged in 4; 4 typed compile failures. **0 admitted.** |
| a / V | `type=scalar/map_value expected=percpu_ptr_`; per-CPU pointer provenance, including 2 pointers stored in BPF data | 8 | First rejection changed in 6, unchanged in 2. **0 admitted.** |
| a / V | `math between map_value pointer ...`; byte arithmetic on a diagnostic map-backed argument | 6 | First rejection changed in 5, unchanged in 1. **0 admitted.** |
| a / V | effect argument `pointer type UNKNOWN`; pointer type lost at effect binding | 1 | First rejection changed; **0 admitted.** |
| a / V | `ptr_group_info invalid variable offset`; container-of or byte-offset struct access | 1 | First rejection changed; **0 admitted.** |
| b / V | `only read is supported`, `rdonly_mem`, or `!read_ok`; source writes through a pointer without stock-verifier write authority | 20 | — |
| b / V | invalid memory/length pair, unbounded range, misalignment, or infinite loop; source range or loop proof | 15 | — |
| b / V | bitwise/shift/arithmetic operation on a pointer; source pointer tagging or integer operation | 6 | — |
| b / V | unmatched preemption enable; source effect scope | 2 | — |
| c / U | `calling kernel function ... is not allowed`; native direct import lacks kfunc authority | 276 | — |
| c / U | `map is exclusively owned ...`; map ownership/lifetime | 20 | — |
| c / U | kfunc is not registered as a KOperation; effect permission | 3 | — |
| c / I | `unsupported map linkage static`; generated map ELF linkage | 119 | — |
| c / I | `bad map relo`; native global or section relocation | 53 | — |
| c / V | invalid opcode/register/last instruction; emitted BPF form | 28 | — |
| c / I | missing extern BTF for native function or global | 29 | — |
| c / I | libbpf load diagnostic or one interleaved/missing guest terminal | 20 | — |
| c / I | unsupported native call ABI or argument type | 16 | — |
| c / I | libbpf open error without a more specific terminal | 6 | — |

The BTF-typed comparison uses a **matching-image, four-vCPU KVM trial**
of all 79 (a) rows in `results/v-cut-typed-20261004/scalar-fentry/`. It
compiled **75/79 and admitted 0/75**. The generic fentry entry uses the
target's BTF arguments instead of synthetic map-backed arguments. It changed
the first diagnostic for 68 rows, left seven unchanged, and failed to compile
four. This comparison uses the same pinned IR and guest image but a separate
cut-capable compiler pass revision (`1ab88fc3`, F pass `91f7e75`); it does
not establish a one-variable admission delta against U's selected objects.
It also does not model native write authority. Among the 75 typed BPF
objects, the next first barriers were 21 (a), 33 (b), and 21 (c); 26 of
the (b) rows say `only read is supported` or reject a write to read-only
kernel memory. The largest initial (a) family, the 63 scalar dereferences,
compiled 59 and admitted **zero**. Its typed entry is a useful provenance
diagnostic, but no verified replacement object exists. A cast of a scalar
loaded from BPF data cannot create kernel pointer provenance, and fentry's
typed read-only kernel pointer does not confer write authority. The
import/loader-clear subset of that same typed KVM run is:

| Initial (a) cluster | Typed entries reaching a subsequent verifier access or operation decision | Admitted |
| --- | ---: | ---: |
| Scalar dereference | 43 | 0 |
| Per-CPU provenance | 7 | 0 |
| Map-backed pointer arithmetic | 4 | 0 |
| Container offset | 1 | 0 |
| Unknown effect pointer | 0; its sole row reached a denied import | 0 |

These are first subsequent barriers, not proof that no still-later import
exists. No composed run or runtime-checked admission is claimed.

<a id="status-static-stack-snapshots-one-new-stock-verifier-admission"></a>
## Static stack snapshots: one new stock-verifier admission

The 30 original emitted-form rows split into 14 indirect `callx` opcodes,
13 invalid R11 registers, and three sections ending without `exit` or a
jump. The 13 R11 cases all came from LLVM's `stacksave`/`stackrestore`
intrinsics. LLVM 18.1.3 lowers a snapshot to pseudo register R11, which
the stock Linux 7.1.8 verifier rejects. The generic
[static-stack pass](../../experiments/v-verifier/static_stack_save.cpp) removes a snapshot only when the
function has no dynamic alloca and every snapshot use is its matching
restore. Dynamic-stack and unknown-use cases stay intact. The
[compiler driver](../../experiments/v-verifier/run_static_stack.py) applies the pass to both direct object
codegen and LLVM's assembly fallback; a no-op pass keeps the original IR.
The [host fixture](../../experiments/v-verifier/test_static_stack_save.py) confirms static removal and
dynamic retention.

On a paired 13-root, same-image KVM run, control compiled 13 and admitted
zero; candidate compiled 13 and admitted one. Every candidate object has
zero executable R11 instructions. `alloc_file_pseudo` (id 12838) passed;
the other 12 reached later verifier barriers. Raw control and candidate
objects, pass logs, and guest logs are under `results/v-cut-forms-20261004/`.
The generic [verifier-only selector](../../experiments/v-verifier/select_verified_retry.py) replaced only
the admitted retry. All nine full-cohort KVM batches then completed:
**867 compiled / 174 admitted**, a gain of **one admission** over U's 173,
with no lost admission. The new first-barrier census is **(a) 79 / (b) 43 /
(c) 571**. No composed BusyBox run was performed, so there is no measured
composed-count gain.

<a id="status-indirect-call-emitted-forms-on-the-selected-cut"></a>
## Indirect-call emitted forms on the selected cut

The 14 original `unknown opcode 8d` rows contain BPF `callx` instructions
from unresolved function-pointer calls. I's existing generic whole-LTO
dispatcher compiled all 14 on the same generated-registration guest image;
all 14 resulting objects have **zero `callx` instructions**. One passed the
stock verifier, `special_mapping_close` (id 12044); the other 13 encountered
later verifier or loader barriers. Raw objects, coverage and the completed
KVM guest log are in `results/v-cut-forms-20261004/callx-dispatch/`.

The admission-only selector added that one object to the prior 174-admission
selection. All nine KVM batches then completed at **867 compiled / 175
admitted**, with exactly that one gain and no lost admission. The current
first-barrier split is **(a) 79 / (b) 43 / (c) 570**. This is a diagnostic
load result: the optimized syscall entry for `special_mapping_close` follows
the synthetic root-map path and does not exercise its indirect source call.
The dispatch trial also used the original image's address table because the
generated-registration image retains no symbol table. Its admission does
not establish correct in-place dispatch or composed execution. No runtime
check was counted as admission.

<a id="status-helper-ended-entries-after-btf-typed-entry"></a>
## Helper-ended entries after BTF-typed entry

The other three original emitted-form rows end after helper call 158
(`bpf_get_current_task_btf`) without a BPF `exit`. Appending an exit to
that dead diagnostic path would create a substitute result, so I tested
the existing generic BTF-typed entry on all three. The matching-image KVM
trial in `results/v-cut-forms-20261004/no-exit-fentry/` compiled **1/3**
and admitted **0/1**. `restore_altstack` now has valid terminal exits and
retains its source subprogram, but the stock verifier rejects its
`_copy_from_user` import. `unshare_files` and `prepare_creds` expose LLVM
codegen errors with their typed bodies. No retry was selected. The full
cohort remains **867 compiled / 175 admitted**, with **(a) 79 / (b) 43 /
(c) 570** first barriers. No composed run was performed.

<a id="status-current-cut-mode-type-proof-boundary-2026-10-04"></a>
## Current cut-mode type-proof boundary (2026-10-04)

The pinned 1,031-function selected cut has **867 BPF objects / 167 stock
verifier admissions**. The 700 compiled but unadmitted rows and their first
diagnostics are published in [TYPE-PROOF.md](#type-proof) and
[type-proof-split.tsv](../../experiments/v-verifier/type-proof-split.tsv): 72 first-failure type-provenance
candidates (a), 53 observed constraints that full type information alone
cannot clear (b), and 575 import/ELF/BTF/program-form or unclear failures
outside that source-code dichotomy. An exclusive two-class split of all 700
would mislabel those 575 rows, some of which never reach verifier analysis.

The generic matching-BTF fentry trial compiled 124/125 memory/type roots and
admitted 0; adding the existing generic denied-import source fallback compiled
77/125 and admitted 0. Of the 72 (a) candidates, the latter trial compiled
45 and admitted 0. Exact-image BTF VAR import resolved the only relevant
per-CPU target in a two-root KVM pilot but admitted 0/2 because the pointer
was still loaded from mutable BPF-map data. Raw guest evidence is under
`results/v-type-proof-20261004/`.

The remaining typed-entry scalars have three source patterns:
[eight kernel pointers copied into BPF data, four non-struct output-pointer
arguments, and one `void *` field](../../experiments/v-verifier/typed-scalar-origins.tsv). The stock
verifier's syscall program type has no `btf_struct_access` hook
(`kernel/kernel/bpf/syscall.c`); ordinary `PTR_TO_BTF_ID` writes therefore
hit `only read is supported` in `kernel/kernel/bpf/verifier.c`. No compiler
cast can give a BPF-map scalar trusted kernel provenance or make that native
object writable under the stock verifier. No runtime-checked fallback or
substitute return value was added. The measured selected cohort remains
**867 compiled / 167 admitted**, with **72 (a) first-failure candidates /
53 (b) observed first barriers**; no new composed execution is claimed.

<a id="status-persistent-1031-function-matching-image-rerun-2026-10-04"></a>
## Persistent 1,031-function matching-image rerun (2026-10-04)

The current cohort is the 1,031 exact-joined BusyBox-executed functions from
Linux `f696333e3`; it is distinct from every 993/999-function result below.
The retained image and linked IR are under
`/workspaces/canonical/20261004-f696333e3/` (SHA-256 image
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`,
IR `c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`).
The paired runs use the same pinned `b691a797` compiler and driver stages,
Clang/LLVM 18.1.3, and the stock Linux 7.1.8 verifier in a real four-CPU KVM
guest. Both include the standard dead-entry retry and its admission-only
merge; the only intended compiler input difference is the exact image's
`native-addresses.tsv` passed to the already committed generic callback
initializer rule (`b320bebd`).

| Full cohort | BPF objects | Stock verifier admissions | Missing BTF | Pointer type | Invalid access |
| --- | ---: | ---: | ---: | ---: | ---: |
| M2 standard, no native-address table | 265 | 101 | 78 | 34 | 33 |
| Same compiler with native-address table | 264 | 101 | 69 | 34 | 34 |

The ordinary runs before dead-entry retry admitted 95 each. The address-table
run moved nine first missing-BTF failures to later failures, including seven
of the eight non-`__SCT__` externs. Its only remaining non-static-call extern
is `vdso_fault` loading the live, assembly-defined scalar `phys_base`, which
has no usable BTF VAR. Four moved rows hit unsupported live tracepoint
sections, two hit scalar dereferences, and `memory_open` reaches an indirect
call owned by lane I; `attach_entity_load_avg` and `d_walk` also moved to
loader section failures. None passed the verifier. The one fewer BPF object
is an intermittent LLVM failure in `down_read_trylock`; the standard object
was verifier rejected. `file_close_fd_locked` changed its first-failure label
even though its two BPF objects are byte-identical, so that class movement
is guest diagnostic variation, not an effect of the address rule.

Raw ordinary and retry objects, coverage, and guest logs are in
`results/m2-canonical-f696-20261004/standard-b691/` and
`results/v-f696-native-address-full-20261004/`; the focused eight-function
trial is `results/v-f696-extern-eight-20261004/`. The audit rows are under
each V run's `audit/` directory and
`results/v-f696-standard-merged-audit-20261004/`. One guest printk interleaved
with a verifier terminal line; `audit.py` now records that raw-log limitation
instead of inventing an error. The baseline has 29 scalar dereferences and
four finite-map range errors among its 33 invalid accesses. Its 34 pointer
rejections include native read-only writes, unbounded map arithmetic,
pointer bitwise operations, and loop rejections. Those require different
typed live-state or effect bindings; casting scalars, widening a diagnostic
map, or changing verifier semantics would not repair them.

**Measured movement of this run: zero additional stock-verifier admissions
and zero newly composed BusyBox functions.** The callback rule was already
committed; no further compiler rule was retained from this rerun. The 101
admissions are a census, not evidence of live composition. Arena compat
isolation is not type verification.

<a id="status-canonical-input-recovery-and-remaining-externs-2026-10-04"></a>
## Canonical-input recovery and remaining externs (2026-10-04)

I rebuilt Linux at the original kernel commit `515e6c58c` with Clang/LLVM
18.1.3 and the recorded full-LTO config (SHA-256
`b4443ef57542ef491f73e8f4f262887388f24f180977e8b07990074f6fb8c485`).
The build used the original `7.1.8+` release, host, and timestamp. A second
build also used the original `/tmp/p-atomicxor8-20261003/` source and output
paths. Both produced the same-size 2,851,840-byte image, but neither matched
the canonical image or IR hashes. The original-path build yielded image
`0fe3e9d410e5000314bb7d1a3dba2ad89f979cbeeba85e1a8b689c4095574dc2`
and IR `721a564306e6f6f1482da07f02a56aaf87605daab89b7f98ccd1e76213e9320e`;
the alternate-path build yielded image
`ae7ac1b1a60bce574dd61283c2f2d5197fac1528f54e2df822d9d42a91ddac13`
and IR `aefcacfb7d421b5c767a4665e9d94a7e2afbbc5be114be0161b39c8388b2c36f`.
Resolved configs match byte-for-byte. The original and original-path rebuild
ELFs have equally sized `.text`, `.rodata`, and `.data` sections but differing
contents, so the rebuilt IR is not a matching-image substitute. Raw build
logs, config and hashes are in `results/v-canonical-restore-20261004/`.
I restored the exact retained guest image (SHA-256
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`)
at the canonical path. The required linked IR is still absent.

Lane I's separate completed 999-function Step 5 classified seven rows as
`unresolved_external_btf`. Its raw guest logs show actual missing BTF only
for `vdso_fault` and `pmd_install`, both on assembly-defined `phys_base`.
Four rows first fail on the `i_native_calls` map's unsupported static linkage,
and one first fails on a live tracepoint-section relocation. This is a
diagnostic of a different compiler configuration, not a revised standard
999-function count. A generic import of `phys_base` must read its live scalar
value; substituting its address or a copied map value would change the source
operation. No safe rule was landed. **Measured change this run: 0 newly
compiled, 0 newly admitted, 0 newly composed.** The last completed standard
canonical result remains **260 compiled / 101 admitted**, and the separate
lane I result remains **276 compiled / 109 admitted**. The previously
measured four composed BusyBox functions were not rerun. Neither census is
a new rerun after this recovery attempt. Arena compat provides isolation,
not type verification.

<a id="status-native-global-identity-comparison-trial-discarded-2026-10-04"></a>
## Native global identity comparison trial (discarded, 2026-10-04)

The retained `set_task_cpu` unit compares a task's scheduler-class pointer
with the live `fair_sched_class` address. The splitter copied that constant
global into its native `__fair_sched_class` section, so libbpf could not
relocate the BPF comparison. I tested a generic splitter rule restricted to
global addresses used only by direct equality comparisons and absent from
copied initializers. It substituted the unique matching-image `System.map`
address, without giving the scalar any verifier pointer type. The generated
unit no longer contains `fair_sched_class` and compares against that image
address.

The focused Linux 7.1.8 / Clang-LLVM 18.1.3 four-vCPU KVM run is
`results/v-address-identity-one-20261004/`. It used the retained original
image (SHA-256 `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`)
and a previously extracted exact-image `set_task_cpu` unit, indexed as 0 in
this one-unit input. It compiled **1/1** and admitted **0/1**. The first
libbpf failure moved from `__fair_sched_class` to the mutable
`__tracepoints` section, whose live contents cannot be copied into a BPF
map. I discarded the candidate rule and restored the committed splitter.
This was a focused diagnostic, not a 999-function canonical rerun. Measured
gain: **0 verifier admissions and 0 composed BusyBox functions**.

The exact canonical linked IR remains unavailable. Two concurrent rebuilds
produced linked IR SHA-256 values
`9293eb77c7054a2a29ef5ba6124c707648bbfb421684adb77a8a663345559c94`
and `16f05b089f65441cf6a03ad7baeac2dede4c760eea9c57ca77eb1002878caa5c`,
neither the manifest's
`6711fdb806cada815cbcc36441cfd07128a445c75a3a8328a47993f7d574b726`.
The last completed 999-function combined result therefore remains **260
BPF / 101 stock-verifier admissions / 4 composed**. No pointer-type or
invalid-access fix was landed; their last comparable first-failure counts
remain 34 and 31. Arena compat isolation is not verification.

<a id="status-native-callback-addresses-in-copied-initializers-2026-10-04"></a>
## Native callback addresses in copied initializers (2026-10-04)

The splitter now accepts a matching-image `symbol HEX_ADDRESS` table and
uses native function addresses for function pointers in copied global
initializers. A direct call still targets the copied BPF body. This is one
generic native-identity rule, including when a callback body is also in the
direct-call closure. It removes BPF data relocations that libbpf cannot
resolve against local kernel FUNC BTF. A value loaded from the copied table
remains a scalar to the stock verifier; the rule grants no pointer authority.
The trial table was generated from unique names in the canonical image's
`System.map` (SHA-256
`ebe67123546d8c3e715e6897d8a17fab36c12a613217c6d7ae375a879022935a`).
This image booted with relocation disabled. A relocated image needs actual
runtime addresses before using this rule.

In the exact frozen Linux 7.1.8 / Clang-LLVM 18.1.3 matching image, the
eight-row four-vCPU KVM trial at
`results/v-native-initializer-env-eight-20261003/` compiled **8/8** and
admitted **0/8**. Seven missing-BTF failures cleared: `splice_folio_into_pipe`
and `inode_init_always_gfp` reached scalar dereferences; `set_task_cpu`,
`__resched_curr`, `kick_process`, and `call_timer_fn` reached unsupported
native-global sections at libbpf open; `memory_open` reached an indirect-call
opcode owned by lane I. `vdso_fault` still first fails on mutable `phys_base`,
which has no VAR BTF entry and is a scalar load, not a callback initializer.
Raw guest output and the per-function first failures are in that run's
`guests/` and `audit/` directories. **Measured verifier gain: zero; composed
BusyBox gain: zero.**

An ordinary full 999-function KVM trial at
`results/v-native-initializer-missing-machine-20261003/` compiled **260**
and admitted **95**, the same totals as its ordinary control. Missing-BTF
first failures fell **81 to 72**; all eight previously named non-static-call
rows except `vdso_fault` left that class, and two other rows also moved to
later loader failures. This full trial accidentally used the pinned older
machine-import plugin instead of the already-landed preemption-balance rule:
`set_next_task_idle` consequently returned to its preemption-exit rejection.
Its pointer/invalid first-failure counts (35/32) are not a comparable
before/after attribution. The ordinary full trial is retained as raw KVM
evidence, not promoted to a new combined canonical result.

I started a corrected full run with the committed machine pass, then the
shared `/tmp/p-atomicxor8-20261003/` IR and image disappeared before the
splitter could read the IR. The failed setup log is
`results/v-native-initializer-999-20261003/inventory.log`; it has no guest
result. An exact copy of the image survives at
`.build/m3-slice-runtime/original-bzImage` (SHA-256 `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`),
but no copy of the original linked IR was found. Two rebuilds from the pinned
kernel commit and Clang 18.1.3 produced image SHA-256 values
`d0f1e4bbee438b026e176471c7b44bd44be0082b0640dfa39377b472cc5382f2`
and `f2c049c3e761fd7d16534a3f8927998ed0191b8a34704fb0a147a8f0794246e1`,
with sizes 6,444,032 and 1,950,720 bytes versus the frozen 2,851,840 bytes.
The first used the config fragment; the second used the saved resolved
BusyBox-minimal config. Neither is the canonical matching build, so neither
was used for a census. Build and config logs are in
`results/v-rebuild-canonical-input-20261004/`; the mismatched temporary
outputs were deleted. The six standard dead-entry retry admissions were not
rerun for this rule. The last **completed combined** frozen-set metric remains **260 BPF /
101 stock-verifier admissions**, with four previously measured composed
BusyBox functions. Neither these trials nor their arena compat maps establish
type verification of arena contents; arena compat provides isolation.

The last comparable pointer-type and invalid-access first-failure counts are
**34** and **31** in `results/v-preempt-balance-999-20261003/`. The retained
guest audit shows distinct causes: `__mod_zone_page_state` loads a per-CPU
pointer from a compatibility map, where it becomes a scalar before helper
154; `get_next_ino` writes through a native read-only BTF pointer; and
`recalc_sigpending_tsk` dereferences a pointer loaded from copied map data.
The current compiler has no value-preserving typed live-object binding for
those edges. No pointer-type or invalid-access rule was added or claimed to
admit a function in this step; the removed canonical IR prevents a new exact
999-function KVM rerun of either class.

<a id="status-paired-tsc-and-finite-per-cpu-index-trials-discarded"></a>
## Paired TSC and finite per-CPU index trials (discarded)

I tested a pointer-type first failure on a new matching-image BusyBox trace
after the pinned 999-function image proved too old to contain the existing
non-sleeping `bpf_ebpfos_x86_rdtsc` KOperation. An isolated Linux 7.1.8 image
from kernel `0e7d46a0a` and its linked Clang/LLVM 18.1.3 IR have SHA-256
`476ab1d55e4df2bceebd6364ddeaa8d8af75f4160ebfdec549e0dc2e0d8ea4f8`
and `8a6aa8e33cbc4af681b24d599541ce284fd4670d20fd44ba17849405f9db2b4a`.
The real four-vCPU KVM trace in `results/v-tsc-image-20261003/trace/` has
**989 exact BusyBox-executed function joins**, 105,919 entries, and no dropped
events. This is a different cohort from the frozen 999-function canonical
image, so its counts are not a continuation of that baseline.

The compiler candidate routed only plain `rdtsc` to the existing non-sleeping
KOperation; ordered reads kept their original effect. A focused LLVM test
checked both paths. The full same-image comparison used identical IR, image,
selection, and pinned compiler stages except for that machine-import change:

| 989-function run | BPF objects | Stock-verifier admissions | First missing BTF / pointer type / invalid access |
| --- | ---: | ---: | ---: |
| Committed compiler control | 258 | 91 | 81 / 24 / 27 |
| TSC candidate | 257 | 91 | 81 / 23 / 27 |

Raw objects, coverage and KVM guest logs are in
`results/v-tsc-committed-control989-20261003/` and
`results/v-tsc-candidate989-20261003/`. `update_rq_clock` advanced from
"sleepable within non-preemptible region" to an invalid variable offset into
a typed `cyc2ns` per-CPU pointer, but still failed verification. The one
fewer BPF object was `down_read_trylock`, whose full candidate compilation
reported `llvm_error`; the same candidate compiled that function in an
isolated rerun at `results/v-tsc-downread-repro-20261003/`. I cannot
attribute that intermittent compiler result to the TSC rule. **Admissions
changed by zero.** The trial was discarded; it made no change to composed
KVM execution. The eight non-`__SCT__` missing-BTF first failures named in
the 999-function audit below remain the same eight functions and symbols in
both 989-function arms.

A second generic late-IR trial expanded three volatile loads from a two-entry
per-CPU array with a proven `index & 1` into separate constant-offset reads.
For `update_rq_clock`, the stock verifier then reached unbounded arithmetic
on the synthetic 4096-byte entry-root map and still rejected it. The selected
KVM run is `results/v-tsc-index-one-20261003/` (**1 BPF / 0 admitted**).
This trial was also discarded; the synthetic map cannot supply the live native
pointer or a bound for that later access. Neither trial changed verifier code,
limits, or kernel source. The frozen 999-function result remains **260 BPF /
101 admitted** from the prior run; it was not rerun here because no compiler
rule was retained. No additional composed BusyBox function was measured.

<a id="status-full-set-pointer-graph-guard-trial-discarded"></a>
## Full-set pointer-graph guard trial (discarded)

The stock verifier rejects two compiled functions after reading beyond a
synthetic stack mirror: `hrtimer_update_next_event` receives a 56-byte
diagnostic object although a reachable clock-base array access can reach
offset 2048; `__dequeue_entity` can follow a merged tree pointer beyond a
40-byte diagnostic child. The emitted BPF objects and paired two-function
KVM logs are in `results/v-stack-two-baseline-20261003/` and
`results/v-stack-two-guard4-20261003/`. The candidate kept the checked map
input when graph inference failed or a child pointer escaped its modeled
uses. It left the source function bodies and the stock verifier unchanged.

The required 999-function KVM rerun, with the same frozen image/IR and pinned
compiler except for this entry-root pass trial, is
`results/v-root-graph-complete999-20261003/`. **Compiled BPF fell from 260
to 258 and stock-verifier admissions fell from 101 to 93**; there were no
new admissions. Eight prior admissions were lost, including six that
subsequently reached missing-BTF externs. First failures moved from
75/34/31 to 81/23/46 for missing BTF, pointer type, and invalid access,
respectively; one became a verifier timeout. The trial was discarded and
the compiler files restored. This result shows that dropping incomplete
diagnostic mirrors alone cannot supply the missing live object pointers;
the measured change landed in the compiler is **zero**. The earlier four
composed BusyBox functions were not rerun or expanded by this trial.

<a id="status-current-m2-round-and-initializer-only-native-references"></a>
## Current M2 round and initializer-only native references

The newer `m2-canonical-u-feature-20261003` matching-image KVM round has
999 selected functions, **260 BPF objects**, and **101 stock-verifier
admissions**. Its first-failure classes include 75 missing BTF externs,
35 pointer-type failures, and 30 invalid accesses. The raw audit is
`results/v-current-u-feature-audit-20261003/`; `audit.py` now stops at the
next case marker when a guest log has a complete verifier report but loses
its end marker (observed for `__d_lookup_unhash`).

Eight of the 75 missing-BTF first failures do not name a `__SCT__` static
call: `vdso_fault` (`phys_base`), `set_task_cpu`
(`__traceiter_sched_migrate_task`), `__resched_curr`
(`__traceiter_sched_wake_idle_without_ipi`), `kick_process`
(`native_smp_send_reschedule`), `call_timer_fn`
(`__traceiter_timer_expire_entry`), `splice_folio_into_pipe`
(`page_cache_pipe_buf_confirm`), `inode_init_always_gfp` (`no_open`), and
`memory_open` (`null_lseek`). The old six-row count below belongs to a
different 993-function cohort and an earlier first-failure frontier.

A splitter trial marked function addresses in copied global initializers as
typed `.ksyms` declarations. All nine selected functions compiled in the
real KVM trial at `results/v-btf-init-nine-20261003/`; one passed the stock
verifier, the same one (`__hrtimer_setup`) already admitted in the full
baseline. `kick_process` moved from missing BTF for
`native_smp_send_reschedule` to missing BTF for a `__SCT__` static-call
symbol; **admissions moved 1/9 to 1/9, a gain of zero**. The other seven
non-static-call first failures persisted. For example, the sliced IR has a
typed `.ksyms` declaration for `no_open`, but LLVM emits its address only as
an `R_BPF_64_ABS64` relocation in `.data.rel.ro` and emits no BTF FUNC for
that declaration. This libbpf loader collects program relocations for
instructions and does not resolve a native function address embedded in a
normal data-map initializer. Producing BTF metadata alone would leave that
table field unbound. The trial splitter change was discarded: a generic fix
must preserve the table's live native-function identities through a valid
component binding. `phys_base` is mutable native data and needs a separate
value-preserving import. No verifier rule or limit was changed.

The 35 pointer-type rows are several distinct native/BPF boundary problems,
not one failed pointer analysis. For example, `mnt_put_write_access` passes a
4096-byte compatibility-map pointer loaded from `mnt->mnt_pcp` to
`bpf_this_cpu_ptr`, which correctly requires a per-CPU pointer; six per-CPU
allocator rows form unbounded offsets into finite compatibility maps; and
five rows try to write native kernel pointers that the stock verifier permits
only to be read. Casting these pointers or widening the map cannot establish
the missing identity, ownership, or bounds. The invalid-access examples
below likewise need a typed live-object binding. This follow-up made no
compiler change, so the measured full-set result remains **260 compiled /
101 admitted**, with no new composed KVM execution claim.

For four bounded-map first failures, an 8192-byte diagnostic root was tested
on the same frozen image and IR in a four-function KVM batch at
`results/v-invalid-bounds-four8192-20261003/`. All four compiled and **none
verified**. `mod_node_page_state` advanced to a scalar-versus-per-CPU-pointer
error; `pcpu_block_update_hint_alloc` and both interval-tree insertions still
had map range failures. This confirms that changing this map's size is not
a general invalid-access fix. The measured admission change is **zero**.

<a id="status-native-function-references-on-the-current-999-function-cohort"></a>
## Native function references on the current 999-function cohort

The current matching-image cohort is
`experiments/m2-busybox-set/canonical-executed.tsv` (999 functions). Its frozen
IR SHA-256 is `6711fdb806cada815cbcc36441cfd07128a445c75a3a8328a47993f7d574b726`;
the guest image SHA-256 is
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`.
The compiler and driver are pinned to `c713839afe03e70862c33df6f2a7b6d8cb1daf1e`,
with Ubuntu Clang/LLVM 18.1.3 and Linux 7.1.8's stock verifier in real
four-vCPU KVM batches. M2's frozen bound pairs, KOperation IDs, and lowering
table were reused.

The splitter previously emitted an address-referenced source function as a
declaration without its prototype debug type. For a native function with a
matching FUNC BTF entry, the BPF relocation then had no usable typed symbol.
The generic rule retains the source prototype as a `.ksyms` declaration for
functions reached by an instruction address operand but not copied into the
BPF call closure. It also emits referenced globals and closure bodies in
source order, so cloning order does not depend on `DenseSet` layout. No
verifier code or limit changed.

Paired full-set KVM runs, with the same splitter and compiler snapshots except
for an experiment-only on/off switch for the native reference rule, gave:

| Run | Ordinary BPF / admitted | With M2 dead-entry retry | Missing-BTF residue |
| --- | ---: | ---: | ---: |
| Rule off | 259 / 94 | 259 / 100 | 76 |
| Rule on | 260 / 95 | **260 / 101** | **75** |

Raw output is in `results/v-native-ref-control999-20261003/` and
`results/v-native-ref-candidate999-20261003/`, including `btf-retry/`,
`btf-merged/coverage.tsv`, and guest logs. `__hrtimer_setup` is the one new
admission: libbpf resolves `hrtimer_dummy_timeout` to matching-image FUNC BTF
ID 36401 and the stock verifier admits the BPF program. The source-order
change caused LLVM 18.1.3's BPF debug emitter to crash on `down_read_trylock`
in the rule-off control; with the rule on it compiles but fails pointer-type
verification. The published M2 baseline was 260 / 100, so the landed rule's
measured movement is **+0 compiled, +1 admitted** versus that baseline.
The 75 remaining missing-BTF failures include live static-call symbols that
need update-preserving binding; I owns indirect calls. Verifier admission is
not live composed execution, and arena compat isolation is not verification.

<a id="status-indexed-per-cpu-null-edge-and-pointer-type-rejections"></a>
## Indexed per-CPU null edge and pointer-type rejections

The machine-import pass turns an indexed per-CPU address into helper 153 and
adds a null branch before using the pointer. That compiler-generated branch
returned immediately even when a source `preempt_disable()` had executed.
For `set_next_task_idle`, the stock verifier reported `BPF_EXIT instruction in
main prog cannot be used inside bpf_preempt_disable-ed region` on that edge.
The generic rule now computes the matched preemption depth through the source
control-flow graph. If every path to the generated branch has the same known
depth, the null edge calls `bpf_preempt_enable()` that many times before
returning. Ambiguous depths retain the old output; valid helper results still
follow the source path. The one-function KVM trial is in
`results/v-preempt-null-one-20261003/`.

A full 999-function rerun with the same pinned compiler, image, IR, and M2
retry is in `results/v-preempt-balance-999-20261003/`. It compiled **260**
and admitted **101**, unchanged from the native-reference baseline. The
pointer-type first failures moved **35 to 34**; invalid-access first failures
moved **30 to 31**. `set_next_task_idle` alone changed class: after the
balanced null edge, verification reaches a scalar dereference of a pointer
loaded from per-CPU compatibility storage. No other per-function compiler or
verifier outcome changed. The measured gain in admitted functions is **0**;
the previously measured four composed BusyBox functions are unchanged.

The remaining invalid-access cases include pointers loaded from copied data
maps that become verifier scalars, and null synthetic entry arguments whose
native typed roots are unavailable. A generic fix needs a value-preserving,
typed component binding for those edges. Reading arbitrary scalar addresses
through a probe helper or casting them to a BTF type would conceal the missing
pointer proof and is not an accepted verifier fix.

<a id="status-invalid-access-follow-up"></a>
## Invalid-access follow-up

The current merged 999-function run has **31** invalid-access first failures:
27 scalar dereferences and four bounded-map offset failures, extracted from
raw guest logs by `audit.py` into
`results/v-preempt-balance-999-20261003/audit/`. For example,
`recalc_sigpending_tsk` loads `t->signal` from a 4096-byte compatibility map
at offset 1488; the verifier correctly treats the loaded bits as a scalar and
rejects the following dereference at offset 80. The source pointer graph has
an external call escape and a 1552-byte root, so its current finite stack
mirror cannot supply that native pointer identity. `lookup_constant` has an
unbounded string traversal and an unbound string argument; it also fails after
a typed fentry trial (`results/v-lookup-fentry-one-20261003/`).

`mod_node_page_state` first accesses a real field at offset 4160, beyond the
4096-byte diagnostic map. An experiment with an 8192-byte map
(`results/v-pgdat-root8192-one-20261003/`) cleared that bounds error but
then failed because a loaded per-CPU pointer was scalar; it admitted **0/1**.
`get_task_pid` with a typed fentry argument cleared its initial scalar access
but then failed on a native `struct pid` refcount write that the verifier
correctly permits only as a read
(`results/v-taskpid-fentry-one-20261003/`, **0/1**). No verifier budget or
semantic rule was changed. The measured movement from these invalid-access
trials is **0 compiled and 0 admitted**; no invalid-access compiler rule is
landed. A live typed pointer binding and a corresponding policy-free write
operation would need to be established before these source operations could
run as composed components.

<a id="status-historical-993-function-audit"></a>
## Historical 993-function audit

Input: the older 993-function selection in
`results/m2-root-layout-20261003/merged/coverage.tsv` and the raw guest logs
named by each coverage row. `audit.py` extracts the named first missing BTF
symbol or the terminal stock-verifier diagnostic for each of the three
assigned rejection classes. Raw per-function rows and grouped counts are in
`results/v-verifier-canonical-20261003/`.
The guest reports Linux 7.1.8; the matching image SHA-256 is
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The compiler reports Ubuntu Clang/LLVM 18.1.3.

The 74 `unresolved_external_btf` rows have **68 first failures at `__SCT__`
static-call trampolines**, including three packed ABI names. The other six
first fail on `phys_base` (one), `hrtimer_dummy_timeout` (two),
`page_cache_pipe_buf_confirm`, `no_open`, and `noop_llseek`. The existing
dead-entry-pruning retry is included in the merged count. The trampoline
calls are live direct-call relocations in BPF output, so dropping them or
binding them permanently to their initial target would change native static
call behavior. U's section-convention pass owns the generic static-call-key
lowering. The six other imports need value-preserving bindings; the first
failure does not reveal later imports in a closure.

The 35 rows classified `verifier_pointer_type` do not share one terminal
diagnostic: six report unbounded map-pointer arithmetic, six report an
infinite loop, nine report writes to read-only pointers, two report an
untyped atomic-effect argument, and the rest cover pointer operations,
per-CPU argument types, stack reads and a sleepable effect under disabled
preemption. The 31 `verifier_invalid_access` rows have 28 scalar
dereferences and three out-of-range map accesses. These are terminal raw
diagnostics, not assumptions from nearby register state.

No compiler rule or verifier-admission change is claimed by this audit.
The existing 254 BPF / 97 verifier admissions / four composed KVM functions
remain the measured baseline. Arena compat isolation is not verification;
synthetic-entry admission is not live component execution.

<a id="status-native-storage-read-consumer-2026-10-06"></a>
## Native storage read consumer (2026-10-06)

The C++ LLVM trial types 489 reads in 133 cuts but gains no admissions;
`89d9b53a` retains it as an experiment, with product-pass edits removed.
Seventeen LLVM/libbpf fixtures pass. Fresh stock KVM on R's frozen 1,062-root
matching image admits **21/791**, classes **205/46/519**, with no verdict change;
21 bind, 18 run clean, **6,324 compiled calls / zero fallbacks**, output equal
to native. None of the admitted objects has a rewritten read. Original
1,031-cohort exact-object reload remains **9/784**, classes **24/17/734**.
The original form audit is clean. Correction: the older matching audit
looked up the fatal-call flags through a stale function label; actual BTF-ID
matching finds `KF_NORETURN`, so its private terminal is valid. See the
[native-result report](#koperation-result-types). See [the report](../../experiments/v-verifier/BTF-STORAGE-READS.md) and
[complete comparison](../../experiments/v-verifier/btf-storage-reads-20261006.tsv).
Raw: `results/v-btf-storage-reads-20261006.tar.gz`.
**End counts: original 9 accepted (24/17/734); frozen matching 21 accepted
(205/46/519); 18 clean composed, V gain 0.**

<a id="status-native-pointer-field-read-consumer-2026-10-06"></a>
## Native pointer-field read consumer (2026-10-06)

The optional C++ LLVM/libbpf pass in `c42ba29d` types 109 reads in 40 cuts;
eight host cases pass, including preservation of original pointer null tests.
Corrected stock KVM on the frozen 1,062-root matching cohort admits **21/791**,
classes **203/46/521**, with no verdict changes. KVM binds 21, exercises and
runs 19 cleanly, with **5,140 compiled calls / zero fallbacks** and native
BusyBox equality. Both already-admitted rewritten providers run. The extra
exercised provider has unchanged executable bytes; **V gain 0**. The initial
wrong-runtime-address-table variant is excluded and retained as a diagnostic.
Correction: actual BTF-ID matching finds `KF_NORETURN` on the old recipe's
private fatal-call terminal, so it is valid. Zero new indirect-call forms or
reserved-register operands occur. The original
1,031 cohort is not rerun and remains last verified **9/784**, **24/17/734**.
See [the report](../../experiments/v-verifier/BTF-POINTER-READS.md), its native KOperation return-type
handoff, and [the complete comparison](../../experiments/v-verifier/btf-pointer-reads-20261006.tsv).
Raw: `results/v-btf-pointer-reads-20261006.tar.gz`.
**End counts: original last verified 9 accepted (24/17/734); frozen matching
21 accepted (203/46/521); 19 clean composed, V gain 0.**

<a id="type-closure-assembly-deps"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-ASSEMBLY-DEPS.md`

<a id="type-closure-assembly-deps-assembly-callees-survive-source-selection-2026-10-07"></a>
# Assembly callees survive source selection, 2026-10-07

The closure builder now discovers named assembly callees in the original
LLVM module before recursive function extraction. It retains their source
bodies, transitive dependencies and literal symbol references through native
optimization. The old selector omitted a body referenced only by assembly;
its native object had an undefined `hidden_callee`. The regression reproduces
that omission and checks the repaired argument and two-word state on
**200,000 paired host inputs, zero differences**.

The updated original Linux ordered-counter closure passes stock admission
and **2,048 paired four-vCPU KVM cases with zero return or forty-word state
differences**, against original Linux IR run in a separate native guest.
Canonical admission of that exact new object retains the entry, fixture,
`rcu_segcblist_init` and `rcu_segcblist_add_len`. These are repeated inputs
from the existing data pilot: confirmed totals stay **25 accepted/running
functions, eight traced, 44,096 pairs**. This adds no read-side or user-memory
pilot completion.

<a id="type-closure-assembly-deps-compiler-change"></a>
## Compiler change

`assembly_dependencies.h` supplies the existing LLVM MC decoder as a reusable
C++ library. Actual instruction descriptors distinguish calls and branches
from emitted data. Symbol expressions and labels are copied while their MC
context is alive. Alternative-section calls remain dependencies. Local labels
stay local; register, memory, arithmetic-address and undefined-label transfers
need resolution. This analysis supplies dependency names, not an assembly ABI
or replacement instruction.

`closure_tool.cpp` follows each discovered function body, including its C
callees and storage initializers. Missing bodies stop selection. A non-C
calling convention needs explicit assembly binding: changing C-call metadata
cannot update the registers in a literal caller. The selected literal callees
are retained with `llvm.compiler.used`, so native LLVM optimization cannot
delete an otherwise unused body. Names are ordered deterministically.

The orchestration runs this analysis on the original configured IR before
`llvm-extract`, then asks LLVM to extract those existing definitions. Python
only runs the compiler tools and reads their selection list. Source function
bodies and assembly are not generated or rewritten by this step. The normal
emission path subsequently has to lower every actual source instruction and
admit the whole object under unchanged stock rules and limits.

Incomplete MC parses and unexpanded operands cannot establish absence of
other transfers. Their original assembly remains for instruction lowering to
reject. File-assembly componentization, alternative selection, fault recovery,
typed indirect targets and call-ABI binding remain separate obligations. The
diagnostic `--llvm-only` mode retains the old LLVM projection to show every
compiler failure; the execution recipe uses dependency discovery by default.

<a id="type-closure-assembly-deps-read-side-and-transfer-retries"></a>
## Read-side and transfer retries

Original-module selection now reports the actual missing machine body:

```text
missing assembly callee body: get_task_cred -> preempt_schedule_thunk
missing assembly callee body: _copy_from_user -> rep_movs_alternative
```

The separate diagnostic projections retain all source instructions. The
ordinary RCU group still has seven unsupported assembly sites and native
thunk relocations. The smaller SRCU pair has no discovered machine callee,
but its two GS-relative increments still need genuine current-CPU storage
and source owner/context construction. Its full memory barriers remain.
The user-transfer group retains eleven unsupported sites and all fault and
access-state obligations. Native scalar zero-fill expansion removes the
generated `memset` libcall while retaining the real alternative callee.
None of these three attempts emits an admitted driver or executes in KVM.

The source-contract orchestration records the original-module dependency
attempt independently of its diagnostic LLVM projection. Successful name
selection is not reported as complete machine decoding or a completed owner
closure. The large SRCU construction inventory remains in
[the preceding report](#type-closure-rcu-fences).

<a id="type-closure-assembly-deps-verification"></a>
## Verification

Eight successful compiler selections cover a hidden body and transitive C
callee, PLT references, named jumps, alternative sections, Intel syntax,
partial parsing, local labels and data that merely contains the word `call`.
Six failures retain no new output: missing body, indirect call, indirect jump,
offset entry, undefined temporary label and incompatible calling convention.
Repeat selection is byte-identical. The native argument/state comparison
uses complete original fixture IR independently of the selector.

The refactored inventory is byte-identical to the previous executable for
its sixteen-case fixture and all three original Linux projections. These
host/compiler checks add no configured-source admission or KVM credit.

The real KVM regression uses the original source initializer and count-update
exports to construct all semantic fields, preserves both source bodies as
named subprograms and compares forty-word states. Both stock loads process
**361 instructions at the unchanged 1,000,000 limit**, with 21 total/peak
states. The final selector's source IR, BTF header and graph are byte-identical
to that run and the earlier ordered-counter pilot. The new final object is
separately identified; no final-object byte equality is claimed.

<a id="type-closure-assembly-deps-reproduction-and-identities"></a>
## Reproduction and identities

```sh
python3 experiments/v-verifier/test_assembly_closure.py \
  --tool .build/v-assembly-closure/closure-tool \
  --previous-tool .build/v-rcu-ordered-count-barriers/closure-tool \
  --out results/v-assembly-closure-20261007/final-unit
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --results results/v-rcu-ordered-count-machinedeps-20261007 \
  --build .build/v-rcu-ordered-count-machinedeps \
  --fixture rcu-ordered-count --retain-members --hardware-fences \
  --btf /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
```

LLVM 18.1.3, Linux source `2d3e88d9fb7725029ffa85e56a6374b204d77a57`.
Frozen source IR SHA256
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
raw BTF `2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
Execution image Linux `7.1.8-00303-g48cdc9785170`, SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
retained verifier source
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Canonical admission image
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
New object
`05a6baefbf58a8ac94eaa032e05aee7195d5bcb32eab85c5263c12d1fb0b47ac`.

Raw runs preserve the source selections, LLVM projections, compiler versions,
actual failures, native objects and comparisons, complete guest output and
stock logs. Archive readback is recorded under `results/` below.

| Archive under `results/` | Payloads | SHA256 |
| --- | ---: | --- |
| `v-assembly-closure-20261007.tar.gz` | 281 | `726e76c98a57b329e75e04d849f704be43b9195ffe5cc9d2fc78783767d2c16e` |
| `v-rcu-machinedeps-20261007.tar.gz` | 39 | `24372a55598199dca35fe4a2c346b1d00e8cdbdc821e75200c17052287ff3d14` |
| `v-srcu-machinedeps-20261007.tar.gz` | 46 | `3f004325069c1ee4ed9dada7b8987905ea21702eeba8bf26ae75ac0b9a24f39d` |
| `v-user-machinedeps-20261007.tar.gz` | 53 | `f6d8244e9cc921b08c45dc482141877093de8c6345ffb32d9711d2bf1bb436db` |
| `v-rcu-ordered-count-machinedeps-20261007.tar.gz` | 58 | `12e4820b883693b8a01b3319f05557fddc5c4f62775c56a975bc9dad06fbc567` |
| `v-rcu-ordered-count-machinedeps-canonical-20261007.tar.gz` | 9 | `caae305a3ab8a0a2f6400c9d6c3c390a8d369f920a981128d5323c65e13682e5` |

Every payload was read back and compared with its raw file. The record is
`results/v-assembly-deps-archives-20261007.json`.

<a id="type-closure-bitfield-updates"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-BITFIELD-UPDATES.md`

<a id="type-closure-bitfield-updates-private-bitfield-updates-and-source-construction-2026-10-07"></a>
# Private bitfield updates and source construction, 2026-10-07

Two complete original Linux algorithms now pass stock admission and run in
four-vCPU KVM: `alps_decode_buttons_v3` and `kset_init`. Separate native
source oracles match **5,376 paired returns and forty-word states, zero
differences**. ALPS adds one confirmed configured-image function. The
inlined kset constructor remains diagnostic because the unchanged coverage
join requires its source root as a loaded body. Neither function is in the
BusyBox execution trace.

<a id="type-closure-bitfield-updates-source-selection-and-verifier-native-form"></a>
## Source selection and verifier-native form

The read-only C++ LLVM/libbpf scanner now optionally includes integer stores
whose complete constant source-BTF struct view contains bitfields. Across
20,965 configured source definitions it finds **1,430 load sites / 690
functions**, **596 store sites / 297 functions**, and **744 functions** in
their union. The previous load projection matches with multiplicity.
These are candidate storage overlaps, not exhaustive selected-field counts,
union alternatives, write authority, closure admissions or predicted gains.
Nested field offsets are relative to their containing BTF record; access
byte offsets are relative to the recovered outer view.

The selected source bodies have no callees, assembly, global storage or
unresolved imports. Extraction retains every operand dependency and source
algorithm from pinned `linked-ir.bc`; there are no replacement bodies.
`kset_init` has 30 original IR instructions including debug intrinsics;
ALPS has 42. Generated fixture headers use frozen matching raw BTF.

The verifier-native form is an actual live private allocation with its
complete source layout, passed to compiled source code. Ordinary LLVM/BPF
byte loads, masks and stores suffice. BTF supplies layout, not allocation,
lifetime or permission. No new cast, helper, L1 operation, decoder, runtime
guard or verifier rule is required for this subset.

For each storage-byte update, retain `(old & ~mask) | selected_bits` at the
original width. A later source input load can alias an earlier output store:
its order cannot be discarded without a disjointness proof. Preserve source
volatile accesses at their original widths and order. The compiler may
perform ordinary legal optimization on nonvolatile private storage.

<a id="type-closure-bitfield-updates-alps-six-updates-neighbors-and-overlapping-input"></a>
## ALPS: six updates, neighbors and overlapping input

The driver allocates the full **40-byte `alps_fields`** object and a separate
six-byte packet. There is no constructor export in this singleton source
closure, so fixture construction is explicit. Every representation byte is
initialized. Source BTF puts eight one-bit fields in byte 36. The original
body updates `left`, `right`, `middle`, `ts_left`, `ts_right` and `ts_middle`,
preserving `first_mp` and `is_mp`.

The first 4,096 inputs cover all 256 packet-byte values and sixteen prior
flag profiles. Packet bits 3 and 7 are ignored by the source; neighboring
object fields and padding vary too. The added 256 inputs pass a legal
unsigned-char view starting at object byte 33, so packet byte 3 aliases the
updated flag byte. They cover all 256 initial flag-byte values.

These overlapping inputs require the original successive reads: bit 4
observes the newly updated bit 2, bit 5 observes bit 4, and so on. Their final
flag values are 0, 10, 245 and 255, determined by the two preserved low bits.
An initial flag of one becomes 245; merging all six assignments against the
initial byte would give a different result. No source branch or access is
rewritten to produce these outputs.

The named source body remains a direct BPF subprogram. A read-only LLVM
inventory confirms **seven byte loads and six byte stores** in it: the old
flag read plus all six packet rereads. The fixture retains **forty volatile
byte observations**. All **174,080 paired byte observations** match, including
unchanged neighbors and padding. The first 4,096 records also match the
earlier disjoint pilot and the composed control's native oracle.

<a id="type-closure-bitfield-updates-kset-source-export-constructs-its-own-lists"></a>
## Kset: source export constructs its own lists

The driver allocates the full **96-byte `kset`**, including its embedded
64-byte `kobject`. Pointer fields start NULL; only integer storage and
padding receive varying byte profiles. It calls the original `kset_init`
export to initialize the reference count, both empty self-linked lists,
the lock word and the four low lifecycle bits.

All 256 prior flag bytes are tested in each of four neighboring-byte banks:
**1,024 cases**. Source byte 84 becomes `(old & 0xf0) | 1`, preserving the
suppression bit and padding. The reference count becomes one, the lock
becomes zero, and neighboring padding is unchanged. Ten actual pointer
observations compare the four self links and six unchanged NULL fields.

The first composed control retained the constructor as a separate callee.
Stock admission rejected its first self-link store with
`cannot spill pointers to stack into stack frame of the caller`, after 119
instructions at the unchanged 1,000,000 limit. The native arm completed
5,120 cases; the composed BPF program admitted/executed none. This is one
program failure, not two independently established source-root failures.

Ordinary LLVM inlining keeps source construction in the allocating frame
and admits the complete algorithm. No pointer store is redirected, no
return ABI is changed, and no bytecode is rewritten. Final IR retains the
original **four volatile pointer stores and one volatile 32-bit store**,
plus **sixteen volatile byte loads and ten volatile pointer loads** for
post-state observations. The 16,384 byte and 10,240 pointer observations
match the separate native oracle. The inline census attributes twelve
non-debug instructions to `kset_init` and retains its embedded list/refcount
source scopes. A census is attribution evidence, not a lineage proof.

The exact object passes canonical stock admission with entry and fixture
bodies. The unchanged source/body join rejects
`measured source root absent from verified program`. This constructor adds
zero confirmed coverage; it proves neither a standalone public constructor
entry nor allocation, registration, reference transfer or concurrent lists.

<a id="type-closure-bitfield-updates-soundness-and-limits"></a>
## Soundness and limits

Complete private allocations establish bounds and lifetime. The driver
supplies the same initialized source-layout bytes in both separate guests.
Original source accesses use their original addresses, widths and ordering.
Output is full byte state or exact fixture identity, with live volatile
observations rather than optimized constant equality flags. The stock
verifier checks the composed programs, without changes to rules or limits.

The ALPS alias test establishes sequential storage semantics in this caller
context. Kset construction establishes private self-link creation in one
frame. Neither proves signed/spanning/packed or atomic bitfields, shared
read-modify-write, MMIO, device input processing, object publication,
reclamation, union-pointer alternatives, public type-only entry contracts,
or switching and migration. These are bounded differential pilots and a
static lowering argument, not a whole-kernel correctness proof.

<a id="type-closure-bitfield-updates-identities-admission-and-accounting"></a>
## Identities, admission and accounting

Source Linux is `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3,
canonical cohort `20261006-2d3e88d9f`. Source IR SHA256 is
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
raw BTF is `2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The changed canonical ELF is not used to generate layouts or re-pinned.

Both execution arms run separately in four-vCPU KVM with Linux
`7.1.8-00303-g48cdc9785170`, image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
The recorded release verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`;
it is not inferred from the moving checkout. ALPS processes **761
instructions**, maximum one state per instruction, seven total/peak states;
kset processes **194 instructions**, seven total/peak states. Both use the
stock 1,000,000 limit. Canonical stock admission loads the byte-identical
objects. Its image lacks syscall test-run; execution uses the separately
identified test bed, not the canonical image.

Object SHA256: ALPS
`337b562581554234f51c642feff7b60cd82740141a777cafed392fdbe68349f8`;
kset `b8029b4833b0c40e61087a739f7979efd910a22af5c01dba75cf805706078713`.
The ALPS source/final/loaded-body and paired-output join succeeds unchanged.
The earlier disjoint ALPS pilot is retained as a baseline, counted once
through the expanded selection. Kset and the failed composed object remain
separate diagnostic/control records in [outcomes](../../experiments/v-verifier/type-closure-outcomes.json).

Reproduce with `run-list-closures.py --fixture alps-alias-updates
--retain-members`, or `--fixture kset-init --allow-root-inlining`, supplying
the canonical directory, its frozen `vmlinux.btf`, a fresh results directory
and the retained test image. `load-closure.py` performs exact-object canonical
admission. Both orchestration scripts produce no source or IR.

**End counts: two selected algorithms admitted/running; one new confirmed
configured-image function. V totals: 19 confirmed accepted/running, eight
traced, 37,952 paired cases. Final selected program classes (a)/(b)/(c):
0/0/0; composed control: 0/1/0.** No cohort recount, rollout or eBPF boot is
claimed. Raw archives, hashes and payload counts follow.

| Archive under `results/` | Payloads | Bytes | SHA256 |
| --- | ---: | ---: | --- |
| `v-bitfield-candidates-20261007.tar.gz` | 11 | 1,194,381 | `10598cd9fe20f452fdb12310051c130195d742cdcfbfd93ab0eca51c647df2f7` |
| `v-bitfield-updates-2d3e88d-20261007-caller-frame-control.tar.gz` | 50 | 26,315,593 | `a9a583184e9eac3ab78199804fe294fe251ee0c4a0ca356ce6228cc4355d6a79` |
| `v-alps-updates-2d3e88d-20261007.tar.gz` | 54 | 26,283,058 | `7020a4162344f139532805026647ae3d29fd6a20a865b21fe4270e222503cb5f` |
| `v-alps-updates-canonical-20261007.tar.gz` | 9 | 2,470,056 | `7c04b1992be35edffbc4c1368e6dcf41a8e1b2d58c849cb5b03a5fc321ebaca8` |
| `v-kset-init-2d3e88d-20261007.tar.gz` | 57 | 26,022,292 | `003c7f5cd0a6f6cd1a46dc4cafd51035a59fa83594a486847150f2e7aa91ce60` |
| `v-kset-init-canonical-20261007.tar.gz` | 9 | 2,454,097 | `c2bce9c8b9ce4c87572a0e91d94fed28c72b6773779d616ae522e7e6d2ad778a` |
| `v-alps-alias-updates-2d3e88d-20261007.tar.gz` | 58 | 26,301,272 | `a7823e1d7bfb6d5527ea21c48c99e582ece60d0c7ccb5077b86e2a1744797f51` |
| `v-alps-alias-updates-canonical-20261007.tar.gz` | 9 | 2,470,160 | `d7c84de0e05949f15b5a13182f59e96e9e20247eca3a1db6e7a80f0e03208432` |

<a id="type-closure-bitfields"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-BITFIELDS.md`

<a id="type-closure-bitfields-source-bitfield-closure-2026-10-07"></a>
# Source bitfield closure, 2026-10-07

`tracefs_d_revalidate` from the canonical `2d3e88d9f` BusyBox cohort has
its complete Linux source closure compiled, admitted by the stock verifier
and running in four-vCPU KVM: **1,024 paired cases, zero differences**.
The native oracle executes the same original x86 source closure with the
same fixtures in a separate guest. This is one bitfield pilot; the required
second or third real function and general bitfield updates remained open
at this step. The later [event-reader test](#type-closure-events) adds two
configured-image readers outside the BusyBox trace, completing three
unsigned read pilots; updates and other extraction forms remain open.

<a id="type-closure-bitfields-native-verifier-form-and-soundness"></a>
## Native verifier form and soundness

The complete compiled caller constructs a 192-byte `dentry` and an 88-byte
`eventfs_inode`, using the exact source BTF layouts. There is no constructor
export in this singleton source closure. The driver stores the live event
pointer or NULL in `dentry.d_fsdata`. That field is `void *` in C; the
stock verifier retains the actual stack-region provenance through the store,
load and direct BPF call. The original Linux body reads no inode/name/flags
argument, calls no function and imports no storage.

The source reads `eventfs_inode.is_freed`. Source BTF places this unsigned
one-bit member at bit 640 (byte 80), followed by `is_events` at bit 641 and
the 30-bit `nr_entries` at bit 642. The original IR loads a 32-bit storage
unit, ANDs it with one, then XORs with one. LLVM retains those semantics in
BPF. No guessed scalar-to-pointer conversion, cast helper, bitfield service,
source rewrite or verifier modification is needed for this private-region
subset. The input object's allocation, bounds and lifetime come from its
complete caller, not its BTF name.

The fixture varies NULL/non-NULL, both one-bit fields, zero/one/two counts,
the high count bit, maximum count and alternating/pseudorandom neighboring
bits. It also varies `ino` and the unused flags argument. Of 1,024 results,
768 are one and 256 are zero in both guests. Neighboring all-one and high-bit
storage patterns therefore do not turn the selected bit into a wider test.
Counts are metadata extraction fixtures, not populated live event directories.

The proof scope is an unsigned nonvolatile field read in a known private
region, on the configured little-endian x86/BPF layouts. It does not prove
RCU lifetime, concurrent event deletion, eventfs registration, signed or
spanning extraction, packed/unaligned accesses, volatile/atomic storage,
bitfield writes, union-pointer alternatives or a live tracefs subsystem.
The fixtures never expose a native kernel object to eBPF.

<a id="type-closure-bitfields-selection-and-dependency-audit"></a>
## Selection and dependency audit

`bitfield_sites.cpp` is a read-only LLVM/libbpf diagnostic, not a generator
or lowering. It reports integer loads whose source-BTF struct view contains
bitfields, using constant GEP offsets, function signatures and pointer-field
loads. A named LLVM record annotation after a `void *` load must match the
BTF record's size; this is a candidate annotation and supplies no authority.
The report excludes arrays, unions, dynamic offsets and unmatched records.
It does not infer which contained field is selected by the subsequent mask.
Candidate source instructions and their consumers are retained for review.

This scan finds **49 candidate functions / 116 load sites**, with two leaves:
`tracefs_d_revalidate` and `fpstate_reset`. The latter's complete source
closure rejects on external configuration storage (`fpu_user_cfg`);
configuration values are not invented. The next small MM initialization
candidate, `__tlb_gather_mmu`, imports the per-CPU `current_task` through
inline assembly and also contains a locked update. It is not a completed
pilot. No function body, branch or dependency is cut to admit either one.

That second audit exposed a generic extractor defect: inline assembly was
retained, but its operands were skipped during dependency traversal. The
C++ extractor now traverses those operands like other source instructions.
The regression rejects an external global used only as an assembly argument
and preserves initialized internal storage, verified by LLVM. The real MM
candidate now correctly rejects `current_task`. Re-extracting the successful
tracefs closure after the fix produces byte-identical bitcode; its executed
and canonically admitted object is unchanged. This fixes source-closure
accounting, not an assembly semantics or per-CPU lowering.

<a id="type-closure-bitfields-actual-admission-and-execution"></a>
## Actual admission and execution

Source is Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57` and LLVM
18.1.3, from `/workspaces/canonical/20261006-2d3e88d9f/`. The C++ extraction
and MC pipeline retains the original root as a named direct BPF subprogram;
the final program has entry, fixture constructor and Linux root. The selected
source contains no assembly, direct callee or unresolved dependency.

Ordinary syscall test-run uses the retained Linux
`7.1.8-00303-g48cdc9785170` test image (GCC 13.3.0 / GNU ld 2.42); old project
options are unused. Both separate guests have four vCPUs and 3,072 MiB and
report status zero. The stock verifier processes **143 instructions** against
its unchanged 1,000,000 limit, maximum one state per instruction, ten total
and peak states. JIT output is **467 bytes / three subprograms**.

The exact same object also passes fresh stock admission on the canonical
image in four-vCPU KVM. Its BTF records name all three bodies, including the
real Linux root. M2's source/final/loaded-body and paired-output join passes.
The canonical image lacks syscall test-run support; execution evidence comes
from the separately identified test image, not the canonical image. These
are source-closure tests, not native substitution or an all-eBPF boot.

<a id="type-closure-bitfields-evidence-and-reproduction"></a>
## Evidence and reproduction

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --fixture bitfields --retain-members \
  --results results/v-bitfield-source-closures-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
python3 experiments/v-verifier/test_closure_asm_storage.py \
  --tool .build/v-type-closures/closure-tool
```

Raw evidence is `results/v-bitfield-source-closures-2d3e88d-20261007.tar.gz`:
source/final graphs, original/lowered/final bitcode, object/disassembly,
source and fixture/tool snapshots, layouts, commands, both guest logs,
stock output, candidate scan and honest dependency rejection logs, and the
assembly-storage regression and identical-bitcode audit. Test-image bytes
and release verifier source remain in the earlier list archive; this experiments
records the same image's configuration and identities.

Object SHA256:
`fc795b063c91b1f80167a8ef4dca22b89c9dd0bf11a67cfe3c243076b2c66168`.
Fresh canonical admission and body accounting are in
`results/v-bitfield-canonical-admission-2d3e88d-20261007.tar.gz`.
[Combined outcomes](../../experiments/v-verifier/type-closure-outcomes.json) record caller limits.

The source experiments has 67 checked payloads, 21,508,433 compressed bytes,
SHA256 `4065198cfb3b2f6d8e6b24f605016a56cdf9ec5a27e4639c0057da59725954fa`.
The canonical experiments has 13 checked payloads, 2,474,286 compressed bytes,
SHA256 `39d063b7cf333dcf61c0bb5b5584f9d25e824b2aa01e443925e14651da9335d2`.

**End counts: 1 compiled / 1 accepted / 1 running; classes (a)/(b)/(c)
0/0/0 in the selected pilot; 1,024 paired cases / zero differences.**
The lane now has seven distinct accepted/running roots and 5,888 paired
cases. Rejected selection candidates are not counted as admitted closures.

<a id="type-closure-containers"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-CONTAINERS.md`

<a id="type-closure-containers-container-of-through-complete-callers-2026-10-07"></a>
# Container-of through complete callers, 2026-10-07

Two real `2d3e88d9f` BusyBox-cohort callbacks compile with their whole
source closures, pass the stock verifier, and run in four-vCPU KVM.
Separate native and eBPF guests match **2,048 cases and full-width serialized
post-states, zero differences**. No source function or callee is rewritten.

| Source root | Closure bodies | Enclosing object / member offset | Cases | Admitted | Running |
| --- | ---: | --- | ---: | ---: | ---: |
| `free_vmap_area_rb_augment_cb_rotate` | 1 | `vmap_area.rb_node`, 16 bytes | 1,024 | 1 | 1 |
| `__anon_vma_interval_tree_augment_rotate` | 1 | `anon_vma_chain.rb`, 32 bytes | 1,024 | 1 | 1 |

Both callbacks come from Linux's augmented-rbtree macros. The first copies
the old subtree size into the new node and recomputes the old node's maximum
from its interval and children. The second similarly updates an interval
endpoint aggregate, reading the old chain's VMA. All original direct callees
are already inlined in the canonical IR; these are actual singleton source
closures, not cuts with stubbed callees.

<a id="type-closure-containers-verifier-native-form-and-its-soundness"></a>
## Verifier-native form and its soundness

A compiled constructor creates the entire enclosing object. Its member
pointer is a borrow of that known region; direct BPF calls retain the
region, offset and lifetime in caller context. The source still computes
`container = member - offsetof(T, member)`. The original IR's **-16 and
-32 byte GEPs remain**. The stock verifier can follow them because they
stay inside the actual enclosing allocation supplied by the complete caller.
It also follows the child-node pointers stored in the caller's stack.

BTF supplies the exact embedding and layout. It does not manufacture
allocation or lifetime. These pilots need no readonly-cast helper: they
retain region provenance from construction through the callback. An entry
receiving a scalar address, a pointer to an independent member allocation,
or a pointer without enclosing extent is outside this form. General
`PTR_TO_BTF_ID` casts and owner allocation/RCU contracts remain open.

The source writes exactly two aggregate fields. Complete source storage is
private to the test invocation, and its lifetime includes both the callback
and post-state inspection. The callbacks' reads and writes retain their
source addresses, widths, order and unsigned comparisons. There is no list
sentinel conversion, escaped view, runtime validation for admission or
external native dependency. This does not establish general tree iteration,
concurrent reclamation, arbitrary shared-field authority or MM ownership.

<a id="type-closure-containers-inputs-and-state-comparison"></a>
## Inputs and state comparison

libbpf dumps layouts from the canonical image's BTF: `vmap_area` 72 bytes,
`anon_vma_chain` 64 and `vm_area_struct` 192. The test closure has no
constructor exports, so the eBPF fixture driver constructs complete old,
new, left and right records itself. VMA profiles are full readonly fixture
objects in the BPF object's data; native profiles have matching layouts.
No guest-native MM object enters the eBPF program.

The cases cover all four combinations of nullable left/right children and
four magnitude profiles, including the high unsigned bit and all bits set.
The anon-chain cases also vary page offsets and VMA interval length. The
constructor initializes the old aggregate before the callback and supplies
distinct old/new nodes. These are synthetic metadata fixtures; boundary
integer patterns need not describe a reachable live kernel address range.
Parent/color topology, allocation, anon ownership and complete tree
rebalancing are outside the tested contract.

After each callback, the driver serializes every word of the four enclosing
records. Scalar words keep all 64 bits; pointer words compare expected
fixture identity instead of unrelated cross-guest numerical addresses.
All pointer identities remain unchanged. The anon-chain row additionally
includes its VMA start, end and page offset. Forty output words are compared
per case, with zero padding for unused slots. No digest or 32-bit return
stands in for these values.

The syscall test-run interface copies its input context back to userspace;
the driver uses that test interface to return the serialized state. This is
test output, not per-call copying of component-owned data or staged
writeback. `CASE` rows identify calls; `STATE` rows identify their complete
outputs. The report checks both sequences, every expected `(function, seed)`
exactly once, and forty complete words per state. Replaying missing or
duplicate state rows fails the comparison.

The old/new aggregates differ after the callback in **244 vmap cases and
334 anon-chain cases**. Both guests agree on those results and all other
serialized words. Thus the result is not merely repeated success from a
void callback or unchanged fixtures.

<a id="type-closure-containers-actual-compilation-and-guests"></a>
## Actual compilation and guests

The same original-IR C++/libbpf pipeline as the
[list](#type-closure-lists) and [integer-union](#type-closure-unions)
pilots extracts the complete source definitions and links the fixture driver.
`--retain-members` keeps both real roots as direct BPF subprograms in both
test arms. The final program contains five subprograms: entry, two fixture
constructors and two Linux callbacks. LLVM MC lifts no source instructions
here; the source closures contain no assembly or unresolved call.

The stock verifier processes **1,512 instructions** against its unchanged
1,000,000 limit, maximum three states per instruction, 95 total and peak
states. JIT output is **2,898 bytes over five subprograms**. Both guests have
four vCPUs and 3,072 MiB and report status zero before host termination.
The verifier and its limits are unchanged.

Source is Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3,
from `/workspaces/canonical/20261006-2d3e88d9f/`. Execution uses the identified
`7.1.8-00303-g48cdc9785170` test image, as in the earlier pilots, with GCC
13.3.0 / GNU ld 2.42. Its old project options are unused: these are ordinary
syscall programs, without project flags, imports or function substitution.
The native oracle runs the original x86 Linux closure linked with identical
fixtures as a process in the separate guest. This is a source-closure
differential test, not a live MM subsystem or all-eBPF boot.

<a id="type-closure-containers-evidence-and-reproduction"></a>
## Evidence and reproduction

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --fixture containers --retain-members \
  --results results/v-container-source-closures-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
```

Raw: `results/v-container-source-closures-2d3e88d-20261007.tar.gz`: original
and lowered IR, complete source/final graphs, fixture types, source/tool
snapshots, object/disassembly, commands, both full KVM logs, stock verifier
output, per-function outcomes and post-state checks. Object SHA256:
`2ac1d9f1eddcbe206deecd0c0f99eabd3cceb3ffec92a522a1b56cbab012a1ab`.
Test-image bytes and release verifier source are retained in the earlier
list archive; the new experiments records matching identities/configuration.
Finished archives are checked before expanded results are retired.
The source-closure experiments has 52 checked payloads, 22,013,215 compressed
bytes, SHA256
`3a19fd3254e51280de3d06dc9dc1bece09b71087d218e3243ab4e483664fbe9b`.

The exact object also passes fresh stock admission on the canonical image
in four-vCPU KVM. All five BTF bodies, including both Linux callbacks, are
recorded there. M2's source/final graph and loaded-object join succeeds.
Admission-only raw evidence is
`results/v-container-canonical-admission-2d3e88d-20261007.tar.gz`, 13 checked
payloads, 2,524,669 compressed bytes, SHA256
`70c8d37bbc4e1310f9d64a530b8c393c5bca0064d73537825a06d66fd20b5f3d`.
The canonical image does not support syscall test-run; paired execution
uses the separately identified test image. Both results and caller limits
are supplied in [`type-closure-outcomes.json`](../../experiments/v-verifier/type-closure-outcomes.json).

**End counts: 2 compiled / 2 accepted / 2 running; classes (a)/(b)/(c)
0/0/0; 2,048 cases / 2,048 post-states / zero differences.** Across the
lane's three selections there are six distinct accepted/running roots.
The demonstrated container form preserves a known enclosing allocation
through a complete caller; it is not a general BTF trust-producing cast.

<a id="type-closure-dynptr-access"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-DYNPTR-ACCESS.md`

<a id="type-closure-dynptr-access-full-window-adjusted-pointer-access-2026-10-07"></a>
# Full-window adjusted pointer access, 2026-10-07

The compiler now retains the scalar offset bound across private descriptor
reloads. The complete original `bpf_dynptr_init`, `bpf_dynptr_set_rdonly`,
`bpf_dynptr_adjust` and `bpf_dynptr_data` closure admits with unchanged stock
verifier rules and limits. **2,048 paired KVM cases, forty-word states and
448 adjusted-view byte reads match separate native source execution, with
zero differences.** The original 64-byte backing and `64 - base` logical
window remain. No kernel or verifier change is involved.

<a id="type-closure-dynptr-access-compiler-change"></a>
## Compiler change

[`private_scalar_ranges.cpp`](../../tools/componentizer/idioms/private_scalar_ranges.cpp)
analyzes a disposable copy of a private, acyclic direct-call closure. LLVM
inlining and SROA recover stored scalar values in that copy; analysis markers
observe each original simple integer load in every copied caller context.
KnownBits, LazyValueInfo and actual dominating source comparisons supply
common facts. The emitted source bodies and ordinary calls remain separate.

For the adjusted offset, independent bounds only establish `base <= 15`
and `start <= 64`, allowing the sum up to 79. The generic affine rule instead
uses `start <= end <= size` and `size = 64 - base` to recover a maximum of
64. It expands arithmetic only where unsigned LLVM ranges prove no wrapping,
retains source-refined select/PHI relations and redundant flag masks, and
leaves unsupported expressions independent. Checked analysis arithmetic
rejects overflow. Every copied load context contributes to the bound.

Known zero bits become identity masks after the original loads. Where an
exact common maximum is tighter, an identity remainder `value % (maximum+1)`
exposes that scalar range. The offset load uses `% 65`. All defined source
values already lie between zero and 64, so this preserves the exact value.
There is no new source guard, runtime admission test, pointer-producing
cast, native import, bytecode rewrite or increased allocation. Original
field storage widths, neighboring bytes, volatile observations, null checks,
error paths, layout and named bodies remain intact. This is a private
caller-context rule, not a new public export contract.

The same source test with coarse zero-bit recovery is retained as a control:
stock rejects the returned byte load with `invalid access to map value,
value_size=80 off=135 size=1` after 2,940 instructions. The exact range repair
admits the whole six-body program. Its source size checks ensure the final
one-byte view is within the 64-byte backing; empty one-past views are observed
by identity only. Stock admission checks the actual complete map allocation.

<a id="type-closure-dynptr-access-execution-and-validation"></a>
## Execution and validation

Inputs are the same sixteen initial offsets, sixteen operation profiles,
live/NULL backing, two byte patterns and writable/read-only groups as the
[descriptor transition pilot](#type-closure-dynptr). The closure's own
constructor creates every descriptor and its own read-only setter marks the
second group. No Linux body is rewritten. The adjuster returns 704 successes,
1,152 `-EINVAL` and 192 `-ERANGE`. All 448 non-NULL final one-byte views are
actually dereferenced. Their byte values also match the independent source
backing-byte formula. All 64 backing bytes and both descriptor/payload guards
remain observed on every input.

Both native original x86 IR and compiled BPF execute in separate four-vCPU
KVM guests. The identical object also admits in the canonical source image.
The unchanged M2 closure/source-body/execution join passes, recording all
four source functions and no external source dependency.

Host regression checks 8,192 original/lowered inputs and zero differences,
with coupled maximum 64 versus independent maximum 79, wrapping arithmetic,
opaque writers, address publication, public entries, volatile/atomic loads,
uninitialized evidence and repeat-pass behavior. Host checks are compiler
diagnostics; the execution claim comes from KVM.

<a id="type-closure-dynptr-access-identities-and-retained-evidence"></a>
## Identities and retained evidence

Source Linux: `2d3e88d9fb7725029ffa85e56a6374b204d77a57`; LLVM 18.1.3;
source IR SHA `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
frozen source BTF SHA
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
Execution image SHA
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
release identifies `48cdc97851709d4851015923566107d7a905c752`, stock verifier
source SHA `54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Canonical admission image SHA
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Object SHA: `728d9438d2a5d7fff5577064df86fbd926dd475bad42abdf64c4ae23cfef398a`.
Both admissions process 5,542 instructions, limit 1,000,000, maximum ten
states per instruction, 408 total and 214 peak states.

| Raw experiments | SHA-256 | Checked payloads |
| --- | --- | ---: |
| `results/v-dynptr-full-access-20261007.tar.gz` | `5d23b0b06fb3f723a4755743be2cd4e404d75c2195846a8bbeebf591f8ba4b6f` | 57 |
| `results/v-dynptr-full-access-canonical-20261007.tar.gz` | `e575be590956e26367e528f3b0f121202b721f8d367c0bbcc158de0ec0f0ba66` | 9 |
| `results/v-dynptr-full-access-20261007-control.tar.gz` | `312f0b1fb3b6be2871e1aeea579502fafdd31edc6f0276acb9fa04dd26ded722` | 53 |
| `results/v-private-scalar-coupled-tests-20261007-final.tar.gz` | `aa2d9643137a47e37839163c8875e413a120b41d211d484891fdec8dcfa936c7` | 13 |

All compressed payloads were read back and compared with their originals.
Raw commands, source/closure IR, final compiler source, object, native/BPF
logs, verifier output and states remain in these untracked archives.
`results/v-dynptr-full-access-join-20261007.json` records the unchanged join;
`results/v-dynptr-full-archives-20261007.json` records compression.
The final source recheck reproduces exactly the admitted/executed object.

This adds no new source functions: **V remains 23 admitted/running source
functions, eight traced; paired cases increase from 40,000 to 42,048.**
Successful class (a)/(b)/(c) counts remain 0/0/0; the composed coarse-range
control is 0/1/0. General public exports, non-LOCAL alternatives, lifetime,
concurrency and broad rollout remain unproved. RCU and user-memory closure
pilots remain outstanding. No all-eBPF boot is claimed.

<a id="type-closure-dynptr"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-DYNPTR.md`

<a id="type-closure-dynptr-source-created-pointer-union-descriptors-2026-10-07"></a>
# Source-created pointer-union descriptors, 2026-10-07

The complete original `bpf_dynptr_init`, `bpf_dynptr_set_rdonly`,
`bpf_dynptr_adjust` and `bpf_dynptr_data` bodies are compiled, admitted and
running in four-vCPU KVM. **2,048 paired returns and forty-word states match
the separately run native source oracle, with zero differences.** The exact
object also passes canonical stock admission and the unchanged
source/body/execution checker. This proves a private LOCAL descriptor's
active pointer alternative, transitions and returned pointer identities.
Dereferencing an adjusted returned view remains rejected and unproven.

<a id="type-closure-dynptr-verifier-native-form-and-soundness"></a>
## Verifier-native form and soundness

Use a complete owned backing allocation and the source constructor export.
The constructor stores the actual live pointer, the LOCAL discriminator,
the bounded initial offset and size in the exact source layout. Subsequent
compiled exports consume that representation. No integer is guessed to be
a pointer, no native function is imported, and no Linux body is rewritten.

The descriptor is the complete **16-byte `bpf_dynptr_kern`**: its first
eight bytes are a pointer union, followed by the encoded size at byte eight
and the offset at byte twelve. Only the `data` alternative is active here;
the driver passes actual 64-byte private backing storage or NULL. Source
exports establish and preserve the LOCAL type bits and read-only flag.
Layouts and enum values come from frozen matching BTF through libbpf's C API.
The extractor's generic enum option supports ENUM and ENUM64; Python only
orchestrates and reports.

The ordinary compiled calls preserve a stock `map_value` capability in the
descriptor's full-width pointer field. The original `bpf_dynptr_data` source
has the configured BPF_CALL wrapper ABI: five i64 arguments and an i64
return, with the descriptor argument converted to a pointer and the returned
pointer converted back to i64. Those casts preserve the live capability in
the executed BPF registers. They do not synthesize provenance or bounds.
These are direct calls to the compiled source body, not calls to a stock
dynamic-pointer helper or an L1 descriptor service.

The original type dispatch, null tests, bounds tests, offset arithmetic and
error results remain. All four source exports are leaves in the pinned IR,
without assembly, other source callees or global storage dependencies.
The program has six named bodies: driver, fixture and the four exports.
Ordinary LLVM optimization may specialize private caller context; there
are no per-function compiler rules, replacement bodies or new runtime
admission guards. No L1 operation is needed for this private subset.

<a id="type-closure-dynptr-inputs-and-observations"></a>
## Inputs and observations

The driver constructs every descriptor through `bpf_dynptr_init` and marks
the second group's descriptors through `bpf_dynptr_set_rdonly`. Each group
contains 1,024 inputs: sixteen initial offsets, sixteen operation profiles,
two backing-byte patterns and live/NULL backing. The source setter runs
1,024 times; the constructor and adjuster each run 2,048 times. The data
export runs three times per input, **6,144 calls**.

Profiles include ordinary and empty slices, reversed bounds, end beyond the
logical size, 2^32 and UINT64_MAX inputs, zero-length views at the end,
oversized view lengths and view offsets beyond the end. All adjustments
run the original source algorithm; read-only descriptors still allow
descriptor adjustment, while their mutable data query returns NULL.

The observed adjustment results are **704 successes, 1,152 -EINVAL and
192 -ERANGE**. There are 384 non-NULL data results before adjustment and
384 after it, including 96 valid empty views after adjustment. The final
one-byte query returns a non-NULL view on 448 inputs. These views are
observed by fixture identity, without exposing unrelated native addresses.
The admitted test does **not** dereference those returned views.

Instead, it loads the unchanged full-width `data` alternative and reads its
first backing byte when non-NULL. This performs 1,024 real pointer-field
dereferences. It also observes every backing byte through volatile loads:
**131,072 paired backing-byte observations**. The final IR contains sixty-five
volatile byte-load sites (sixty-four unconditional, one conditional), three
volatile pointer-load sites and the descriptor's volatile scalar
observations. Guards and other state comparisons are logical observations,
not independent volatile reads. Forty-word states include encoded flags,
offsets, errors, pointer identities, query inputs and all backing bytes.
An independent report checks all states against the API's mathematical
contract, in addition to native/BPF equality.

<a id="type-closure-dynptr-retained-returned-access-failure"></a>
## Retained returned-access failure

The first control dereferenced the source's final one-byte view. Native KVM
completed all 2,048 inputs; the composed BPF program admitted and ran none.
Stock rejected it with:

```
R0 unbounded memory access, make sure to bounds check any such access
```

The raw trace retains `map_value(map=closure.bss,ks=4,vs=80,imm=8)` in the
descriptor's pointer field. However, a 32-bit reload of the upper half of a
stack slot at descriptor offset twelve has range 0..0xffffffff. Adding it
to the backing pointer loses the usable access bound. The source's logical
size checks do not recover that initial-offset relation. The failure occurs
at the actual returned-view byte load, after 3,072 processed instructions.

The succeeding test separates transitions/identity from dereference rather
than claiming this rejection fixed. Its original pointer alternative remains
usable; its adjusted returned pointer still lacks a demonstrated access
contract. A future generic IR design must preserve the scalar slot's bounds
and the offset/extent relation, while retaining original storage bytes,
volatile widths, neighboring fields and public type layout. BTF layout alone
cannot supply those facts. No added runtime bounds check, larger allocation,
verifier change or bytecode rewrite is used here.

<a id="type-closure-dynptr-identities-evidence-and-counts"></a>
## Identities, evidence and counts

Source: canonical `20261006-2d3e88d9f`, Linux
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3. The frozen raw BTF
SHA is `2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`;
the shared ELF's later replacement is not used as layout input.
The source IR SHA is
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.

Native original x86 IR and compiled BPF run in separate four-vCPU KVM guests
on the retained execution image
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Its stock verifier release identifies
`48cdc97851709d4851015923566107d7a905c752`, verifier source SHA
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Canonical exact-object admission uses image
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Both admissions process 5,712 instructions, maximum ten states per
instruction, 405 total/194 peak states, unchanged 1,000,000 limit.
Object SHA:
`0213bf8b6ae6e41303fff06a289fdcaa93f5cf5c799abfc83e7864df89161092`.

| Raw experiments | SHA-256 | Verified payloads |
| --- | --- | ---: |
| `results/v-dynptr-views-2d3e88d-20261007.tar.gz` | `b0cede58f54ff93d956d8d4e1ba33d4cfc16256ef3879cb75a1274e926d2e4be` | 54 |
| `results/v-dynptr-views-canonical-20261007.tar.gz` | `ad6a3ac459d65c4b7bc89dc79e6e9dbe640b8dda0591b5aa40646b59106e2621` | 9 |
| `results/v-dynptr-views-2d3e88d-20261007-returned-access-control.tar.gz` | `56ef5c6b82530354fa76f6b36949f1f382ab7102fd67135acb1e385317ef6bb6` | 50 |

Every compressed payload was read back and checked before removing the
expanded directories. Sources, complete closure IR, object, identities,
native/BPF logs, raw verifier logs, full states and contract accounting are
retained. `results/v-dynptr-views-join-20261007.json` records the unchanged
checker result; `results/v-dynptr-archives-20261007.json` records compression.

This adds four V confirmed configured-image functions, zero BusyBox-traced
functions and 2,048 paired inputs: **V total 23 confirmed admitted/running,
eight traced, 40,000 paired cases**. The constructor and read-only setter
already occur in U's admitted closures, so only **two functions are new
across lanes**, before M2's deduplicated join. This is not a cohort recount.
Successful program classes (a)/(b)/(c): **0/0/0**; one composed returned-access
control program: **0/1/0**, not four separately established root failures.

General returned-view dereference, independent public exports, ring-buffer/
SKB/XDP/file alternatives, resource lifetime, concurrency, readonly memory
permissions and verifier-owned dynamic-pointer kinds remain unproven.
The descriptor flag is source API behavior, not a general write-authority
grant. RCU and user-copy closure counts remain zero. No all-eBPF boot or
broad type-idiom rollout is claimed.

<a id="type-closure-events"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-EVENTS.md`

<a id="type-closure-events-event-bitfield-reader-closures-2026-10-07"></a>
# Event bitfield reader closures, 2026-10-07

`rb_event_length` and `ring_buffer_event_length` compile with their complete
two-body Linux source closure, pass stock admission and run in separate
four-vCPU KVM tests: **2 admitted / 2 running, 16,384 paired cases, zero
differences**. The native oracle runs the original x86 source bodies in a
separate guest with identical fixtures. Both functions belong to the pinned
configured image, but neither belongs to its 1,012-function BusyBox trace.
**This step adds zero BusyBox-traced functions.**

<a id="type-closure-events-verifier-native-form-and-soundness"></a>
## Verifier-native form and soundness

The source `ring_buffer_event` header contains unsigned `type_len:5` and
`time_delta:27` fields in one 32-bit storage unit, followed by a flexible
array. The source readers keep whole-word loads, masks, the full-word
null-padding comparison, length-word reads and every branch. The outer
reader skips an extension header with the source's bounded zero-or-eight
byte offset, then directly calls the original `rb_event_length` body.
Neither reader imports storage, assembly or an external callee.

The compiled fixture constructs a private 272-byte backing allocation from
the exact source BTF header. It supplies the actual extent and lifetime;
the header's four-byte BTF size does not describe the whole allocation.
There is no constructor export in this two-reader closure, so the fixture
initializes the source fields explicitly. Entry, fixture and both Linux
readers remain four named BPF subprograms. This is a complete caller-context
test, not independent admission of either reader as a public export.

The initial object failed stock admission because LLVM and ELF marked
`ring_buffer_event_length` private while its source debug metadata still
emitted a global BTF function. The verifier consequently checked it with
only the independently described nullable four-byte argument:

```text
Validating ring_buffer_event_length() func#2...
110: R1=mem_or_null(id=13,sz=4) R10=fp0
R6 invalid mem access 'mem_or_null'
```

The harness now invokes the existing C++ `ebpfos-abi-debug` pass after LLVM
internalization. It aligns debug visibility with the function's actual
LLVM linkage, preserving source types, scopes and instructions. That
private helper's BTF linkage becomes static; the public driver remains
global. **Both executable sections are byte-identical to the rejected
control.** This represents the already-private compiled closure faithfully;
it supplies no allocation facts and changes no checker or verifier limit.
Truly public exports still require their own typed extent/lifetime contract.
The four earlier pilot objects replayed through this phase are entirely
byte-identical, including BTF; their original execution counts are retained.

<a id="type-closure-events-inputs-and-limits"></a>
## Inputs and limits

Each reader runs 8,192 cases: all 32 first-header types, all 32 following
types, and eight length/delta profiles. Length words range over 0, 4, 116,
120, 124, 128, 252 and 256; deltas include zero, one, the high bit and the
27-bit maximum. The backing allocation covers every read and the largest
declared extent including the optional eight-byte prefix.

Comparison preserves the full unsigned 32-bit results: 36 distinct results
for the inner reader and 38 for the outer, including `UINT32_MAX`. That
sentinel is the source's null-padding/undefined-format result, not a Boolean
success. Some profiles, including repeated extension headers and zero short
explicit lengths, are format diagnostics rather than records claimed to be
published by a live producer. The test proves reader behavior on the stated
backing bytes, not ring-buffer construction, concurrent publication or
reclamation. Signed, spanning, packed, volatile or atomic fields, bitfield
updates and pointer-union provenance remain unproven.

Together with `tracefs_d_revalidate`, these are three actual unsigned
bitfield-read functions. Only the tracefs reader is BusyBox-traced.

<a id="type-closure-events-admission-and-execution-identities"></a>
## Admission and execution identities

Source is Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3,
from `/workspaces/canonical/20261006-2d3e88d9f/`. The separately identified
execution test image is `7.1.8-00303-g48cdc9785170`, GCC 13.3.0 / GNU ld
2.42. Native and BPF guests have four vCPUs and 3,072 MiB; both report
status zero. The ordinary stock syscall verifier processes **274
instructions**, unchanged limit 1,000,000, maximum two states per
instruction, 18 total and peak states. JIT output is **710 bytes / four
subprograms**. The test uses no project runtime or native kernel substitute
for a source callee, and does not establish an all-eBPF boot.

The exact object also passes fresh stock admission on the canonical image,
whose syscall test-run support is absent. Its BTF records retain all four
bodies. M2's evidence join matches source/final graphs, the loaded object
and the paired output; execution evidence belongs to the identified test
image, not the canonical image.

<a id="type-closure-events-evidence-and-reproduction"></a>
## Evidence and reproduction

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --fixture events --retain-members \
  --results results/v-event-bitfield-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
```

The untracked compressed evidence is
`results/v-event-bitfield-closures-2d3e88d-20261007.tar.gz`: **61 checked
payloads, 26,433,056 bytes**, SHA256
`bcf31249c15f43fcccdc0653b79cce234c0287134b7b7e4fa4c3ec4327717bb8`.
It contains original/optimized/final IR, graphs, exact source BTF layouts,
source and fixture snapshots, C++ plugins, object/disassembly, commands,
image/config/compiler identities, both guest logs and raw stock admission.
Object SHA256 is
`f23b07e96c52c99f2f22b06fcb753db9e7ad0b2c7e6b53c925395e0576518211`.
The actual execution image and verifier source are retained in the earlier
list-pilot experiments cited in [its report](#type-closure-lists).

The failed global-BTF control is retained separately as
`results/v-event-bitfield-global-btf-control-2d3e88d-20261007.tar.gz`,
**21,629,588 bytes**, SHA256
`3bf90c30aa73259dbf93b86c9af90d7013fa34694812fdf7155bac8a931436d8`.
It has zero admitted/running objects, full native outputs and raw stock
rejection; there is no independently measured per-root rejection verdict.
The canonical admission and joined outcomes are retained in
`results/v-event-bitfield-canonical-admission-2d3e88d-20261007.tar.gz`:
**14 checked payloads, 2,495,028 bytes**, SHA256
`3a079cdb6e36d2713ce46fe2b9fe641efbf2ca89b2a1b5396d9c9b21261312e7`.

**Run counts: 2 accepted / 2 running, classes (a)/(b)/(c) 0/0/0 for the
selected successful closure, 16,384 cases / zero differences.** Lane totals
are nine distinct configured-image accepted/running roots, seven
BusyBox-traced roots unchanged, and 22,272 distinct paired cases with zero
differences. Constructors and repeated source callees are not additional
roots. This does not change the whole-configuration class counts.

<a id="type-closure-lists"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-LISTS.md`

<a id="type-closure-lists-list-predicate-source-closures-2026-10-07"></a>
# List-predicate source closures, 2026-10-07

Two real BusyBox-cohort functions are compiled with their complete source
callee closures, admitted by the stock verifier, and executed by an eBPF
driver in four-vCPU KVM. Their results match the original Linux source
closures run natively in a separate four-vCPU guest: **768 cases, zero
differences, no external source dependencies**. This is a predicate subset;
traversal, container-of conversion and concurrent MM lifetime remain unproven.

| Original function (`mm/vma.c`) | Source definitions in closure | Cases | True results | Admitted | Running |
| --- | ---: | ---: | ---: | ---: | ---: |
| `is_mergeable_anon_vma` | 1 | 256 | 176 | 1 | 1 |
| `reusable_anon_vma` | 1 | 512 | 4 | 1 | 1 |

The original LTO build already inlined each function's source callees. No
callee is cut or replaced for this experiment. Both roots remain direct
BPF subprograms, with `noinline` applied consistently to both test arms.

<a id="type-closure-lists-extraction-inputs-and-execution"></a>
## Extraction, inputs and execution

Input is the matching-image canonical cohort
`/workspaces/canonical/20261006-2d3e88d9f/`: Linux source pin
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, 1,012 roots, LLVM 18.1.3.
Original `linked-ir.bc` SHA256:
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.

Standard `llvm-extract --recursive` selects the two source closures and
removes unrelated module-level assembly. The C++ extractor walks definitions,
direct callees and referenced globals; it rejects unresolved indirect calls,
external source bodies/storage and unsupported aliases. Selected instruction
assembly is preserved for LLVM MC lowering. It removes native target and
function-entry profiling attributes at their IR origin, normalizes calling
conventions, and lets ordinary O2 optimize without source size attributes.
These changes apply to both arms; no source branch or operation is deleted.

The libbpf BTF dumper produces actual source layouts for the test fixtures:
`vm_area_struct` 192 bytes, `vma_merge_struct` 136, `anon_vma` 88, `file` 168.
These selected closures have no constructor exports. The test driver builds
private, valid fixture records itself; Linux function bodies come exclusively
from the original IR. Its entry input contains only `(function, seed)`.
Mutable VMA/merge/list records are caller-stack objects, with read-only
fixture identities in the BPF object's data. No guest-native object is used.

The fixtures cover empty, singleton and multi-node lists, nullable and equal
or unequal anon identities, both merge directions, adjacency/page-offset,
file identity and flag compatibility. `READ_ONCE` remains a volatile load.
Pointer returns are compared by fixture identity, never cross-guest numerical
addresses. The merge fixture uses one VMA; distinct forked middle and
copied-from VMAs are outside this tested subset. Positive and negative
results occur for both roots.

The final object retains five subprograms: the entry driver, two fixture
constructors and the two real Linux roots. All calls are direct; the final
closure audit finds no external source dependency. The verifier processes
7,826 instructions against its unchanged 1,000,000 limit, with seven maximum
states per instruction, 604 total states and 167 peak states. JIT output is
1,827 bytes over five subprograms. Every one of the 768 input/result rows is
present in both guests and matches, including the per-input keyed comparison.

The native oracle is the original x86 Linux source closure, including its
original instruction assembly, statically linked with the same fixtures and
run as a process inside the separate native Linux guest. This tests these
memory-only source closures; it is not a live MM subsystem test or an
all-eBPF boot. The eBPF arm executes the complete BPF closure through ordinary
`BPF_PROG_TEST_RUN`, with no substitution or external native callee.

<a id="type-closure-lists-generic-private-bit-update-lowering"></a>
## Generic private bit-update lowering

`reusable_anon_vma` contains `btsq` to build a local flag mask. The pilot
pipeline uses LLVM MC to decode register-indexed, non-LOCK memory
`BTS/BTR/BTC` in 32- or 64-bit form. Lowering requires a naturally aligned
alloca whose pointer has not escaped before the instruction. It emits signed
bit-string word addressing, a volatile word load, the bit update and a
volatile store, preserving compiler memory barriers around the sequence.
The index can select another word, including a negative word offset; it is
not incorrectly reduced to an in-word shift alone.

Splitting a shared word update could expose an interrupt race, so shared or
escaped storage, unaligned addresses, LOCK forms and unsupported constraints
are rejected. No machine instruction is hidden from the verifier. O2
unrolls the source's three-iteration flag-mask loop; six remaining empty
compiler barriers emit no machine opcodes. No verifier budget is raised.

Host differential diagnostics compare the original instructions with the
lowered code for **12,096 pairs, zero differences**, including negative and
cross-word indices and both widths. Shared, escaped, unaligned and LOCK
negative fixtures all reject. Those checks are diagnostics; the two closure
executions above are the KVM evidence. The new lowering is wired into this
pilot pipeline only; broad rollout remains stopped.

<a id="type-closure-lists-actual-guest-and-failure-controls"></a>
## Actual guest and failure controls

The test image is the retained network-enabled Linux
`7.1.8-00303-g48cdc9785170`, built with GCC 13.3.0 / GNU ld 2.42. The source
revision identified by its release is
`48cdc97851709d4851015923566107d7a905c752`. Its verifier-source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
The archived image config includes old project options; this test uses no
project program flag, import, argument helper, grant or native-function
substitution. Admission uses the stock verifier and ordinary syscall program
interface. This is the reported test-bed identity, not a claim to have
executed the canonical image or produced a new whole-cohort census.

Both guests use this same image, four vCPUs and 3,072 MiB. Both report status
zero; the host terminates each after its completion marker. The selected
canonical layouts are self-contained fixtures in both arms, not accesses to
the test image's own MM objects.

The raw experiments retains every relevant failed control:

- Original `btsq` was unsupported before the MC rule. Native fentry
  attributes caused an invalid BPF backend MC instruction until removed at
  their IR origin. An attempted single-thread fence form was unsupported by
  the backend and was reverted.
- With source size attributes still suppressing loop optimization, the
  stock verifier rejected unbounded stack arithmetic. Its raw rejection is
  retained; ordinary O2 resolves the constant loop in the final object.
- Full instruction logging exhausted the log buffer (`ENOSPC`). Lower log
  verbosity preserves the verifier summary without changing its rules or
  limits; raw failures remain archived.
- The canonical image has `CONFIG_NET=n`: it admits the two roots, but
  program test-run returns `ENOTSUPP`. It contributes no running count.
- An earlier oracle shutdown interleaved a printk with one case row. The
  harness rejected the incomplete comparison; the final guests wait for
  host termination after their marker and preserve all rows.

<a id="type-closure-lists-reproduction-and-evidence"></a>
## Reproduction and evidence

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --results results/v-type-closures-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
sh experiments/v-verifier/test-mc-bit-update.sh .build/v-type-closures
```

Raw evidence: `results/v-type-closures-2d3e88d-20261006.tar.gz`, including
source/final closure graphs, original and lowered IR, object/disassembly,
source fixtures, commands, stock verifier log, both full guest logs,
per-function outcomes and failed controls. The image, config, compiler
header and image-release verifier source are retained to identify execution.
Image SHA256:
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
BPF object SHA256:
`d245171781eb3fe8b7a0268da94f706d62098e95a689979db64405d3ee5e17cf`.
The experiments payload manifest is checked before expanded results are retired.
Archive SHA256:
`e3ac9c8e6ef0b6e90a8100d0729545f4f34ff049bd28c0ba848e53475c5fdeed`
(83 checked payload files, 39,496,616 compressed bytes).

The abandoned substitution experiment is compressed separately in
`results/v-container-closure-2d3e88d-20261006.tar.gz` (SHA256
`70fa3db7b6c7be7e1ccd771675006c6c46aec05fd7e2e94e1a2adf914c84d879`).
Its results do not count as closure evidence.

**End counts: 2 compiled / 2 accepted / 2 running; classes (a)/(b)/(c)
0/0/0; 768 paired cases / zero differences.** This is the complete tested
predicate selection, not a whole-cohort gain or a container-of proof.

<a id="type-closure-page-address"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-PAGE-ADDRESS.md`

<a id="type-closure-page-address-head-page-tagged-mapping-closure-2026-10-07"></a>
# Head-page tagged-mapping closure, 2026-10-07

**`page_address_in_vma`: one new configured-image source function admitted
and running.** Two separate four-vCPU KVM guests compare **2,048 source
returns and forty-word states, zero differences**, including 36 successful
address results and 2,012 original `-EFAULT` results. Exact-object canonical
stock admission and M2's source/BTF/body/execution join both succeed.
All four program bodies survive. The function is outside the BusyBox trace;
this adds zero traced coverage.

This is a closed private head-page caller, not general decoded-pointer,
file-backed mapping, tail-page, RCU or MM-lifetime admission. The compiler
preserves all encoded field bytes and source decisions. No source body is
hand rewritten, verifier rule/limit changed, native dependency imported,
runtime validation added or broad rollout performed.

<a id="type-closure-page-address-original-closure-and-valid-caller-relation"></a>
## Original closure and valid caller relation

Pinned source Linux: `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3.
Original IR SHA256:
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.
Raw source BTF SHA256:
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The source closure is one complete original IR body, with no callees,
imported globals, assembly or indirect calls. Its saved configured-image
symbol is present; the changed shared ELF is neither used for type generation
nor re-pinned. The separate oracle compiles the original x86 body.

The eBPF driver constructs whole source-layout 256-byte folios and 192-byte
VMAs through libbpf C BTF declarations. Its two persistent 88-byte anonymous
objects are real test-owned data-map storage, with actual self-root pointer
identities. They are not native Linux objects or a fabricated nonzero scalar.
The selected source closure exposes no construction export. This fixture
establishes ordinary bounded lifetime for its own objects; unused Linux
reference, locking and allocation protocols are not exercised.

Every call supplies `&folio` and `&folio.page`, which have the exact same
SSA address in this head-page context. All four low tags are stored in the
actual mapping field as an aligned base plus tag. The inputs vary absent,
matching and different VMA anonymous roots, sixteen folio indices, four VMA
page offsets and one-/eight-page virtual ranges. File pointers are NULL.
Original tag checks, decoded root comparisons, page-offset calculation,
range/error branches and 64-bit return remain in the source body.

CASE reports a success predicate; STATE retains the **entire original
64-bit return**, including `fffffffffffffff2`, plus folio index, VMA offset,
start/end, whole encoded-word preservation, normalized anonymous/root
identities and file absence. All remaining state words are initialized and
compared. Pointer identities compare logical objects across the separate
executions, not unrelated process/JIT addresses.

<a id="type-closure-page-address-compiler-forms-and-soundness"></a>
## Compiler forms and soundness

The [tag design](../idioms/tagged-pointers.md) now covers three local
facts, each proved from actual complete callers in C++ LLVM passes.

1. **Nested scalar projections.** The same ordinary loaded mapping word
   supplies both masks 1 and 3. Carry its largest proven projection `t`,
   then retain `t & 1` and `t` in the source callee. Since proper low masks
   are nested, `(word & M) & Mi == word & Mi`. Different loaded words,
   volatile/atomic loads, unknown aliases and differing reaching stores
   remain excluded. The encoded field itself is unchanged.
2. **Private argument equality.** Every direct caller supplies the identical
   SSA pointer for the folio and page positions. Send it once in a reduced
   private ABI and map both source arguments to it. Ordinary LLVM optimization
   simplifies the head-page pointer difference to zero. This does not
   truncate the result or replace an arbitrary tail-page subtraction.
   Public/address-taken, conflicting, self-recursive, musttail, bundled, copied/special ABI slots,
   differing parameter attributes, noalias and inconsistent-debug-prototype
   cases are excluded.
3. **Actual decoded base capability.** Every caller's reaching store is
   exactly `p+t`, where `p` is its aligned real global base and the complete
   offset lies in `[0,3]`. The source selects `word-1` precisely when
   `word & 3 == 1`. On that alternative `t == 1`, so the address is exactly
   `p`. Pass that actual capability and retain the original source condition
   and NULL alternative. Other field-word uses and root loads remain.
   An offset with extra higher bits cannot use this rule. This grants no
   authority from an unknown integer and does not establish a new pointer kind.

The resulting actual private BTF prototype has four parameters:
`folio *`, `vm_area_struct *`, unsigned 64-bit `tag_bits`, and
`unsigned char *byte_base`; it returns the original unsigned long.
The source page formal is a local debug alias after ABI reduction. Surviving
formals retain their real source types and updated positions. LLVM, callers
and BTF agree; a stale source parameter number cannot collide with `tag_bits`.
The named original source body remains static and directly called.

The base recovery runs before the existing verified scalar-index form
outlines fixture tag offsets. Its helper is an ordinary compiled direct BPF
body returning its scalar argument; no pointer crosses that helper call.
The stock verifier follows every body. No L1 decoder or opaque service is
required for this closed private subset.

<a id="type-closure-page-address-executed-failures-and-compiler-diagnostics"></a>
## Executed failures and compiler diagnostics

The first four-vCPU source control completes its native 2,048 cases but
does not recover the caller relation. Stock eBPF admission rejects:

```text
R5 bitwise operator &= on pointer prohibited
processed 149 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4
```

The first equality experiment exposes a debug ABI collision after LLVM
eliminates the redundant argument. LLVM verification stops before KVM.
That failed build and a subsequent host API compile error are retained;
neither is a verifier rejection or execution claim.

The corrected ABI/scalar-projection form gets past both source masks but
does not preserve the decoded base relation through pointer-offset state:

```text
R4 min value is negative, either use unsigned index or do a if (index >=0) check.
processed 230 insns (limit 1000000) max_states_per_insn 1 total_states 10 peak_states 10
```

Its native oracle again completes 2,048 cases, including 36 successes.
There is no paired execution for either rejected object. The successful
base form removes neither source guard nor error path; its exact source
producer relation proves the selected view without inserting a bounds check.

The final tag/base host regression compares **254 inputs / 1,524 scalar
observations, zero differences**, retains thirteen excluded reader controls,
and verifies idempotence. A higher-offset producer reads a distinct byte:
it retains its original decoder and must not receive the base parameter.
The ABI regression compares **256 inputs / 3,072 observations**, zero
differences, eight excluded controls and idempotence, including a real debug
prototype with a surviving third source parameter. Final review added two
controls: equal actual pointers supplying distinct `byval` copies, and equal
pointers whose formal read/write attributes differ. Both retain separate
formals. The source closure was rebuilt and rerun with those exclusions.
These are compiler diagnostics, distinct from the real-source KVM proof.

The combined read-only source/storage audit also records four assembly-free
explicit-CPU-index candidates. Initialized data expands conservatively to
5,287 function references and 6,121 storage dependencies; these are **not
measured complete callee closures**. Their offset table needs a real instance
producer contract. This audit supplies no per-CPU admission or execution.

<a id="type-closure-page-address-evidence-and-identities"></a>
## Evidence and identities

The execution bed is Linux
`7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, GCC 13.3.0 / ld 2.42,
image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Executing stock verifier source SHA256:
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Archived metadata identifies this retained image, not the current checkout
verifier. Native and eBPF guests each report `V_CPUS=4` and successful
completion. Exact-object canonical admission uses image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`,
config SHA256
`758a32380d2a6aa473041b4ddf06d448bfc3982d3e40f20d168f6f666c10e906`.
The canonical image has no syscall test_run support; actual paired execution
uses the separately identified stock bed above. Both admission logs report:

```text
processed 744 insns (limit 1000000) max_states_per_insn 4 total_states 48 peak_states 48
```

Compressed raw evidence:

- `results/v-page-address-base-2d3e88d-20261007.tar.gz`: original/native/BPF
  artifacts, compiler/fixture snapshots, both execution logs and full states,
  graphs, actual private prototypes and image identities.
- `results/v-page-address-canonical-admission-2d3e88d-20261007.tar.gz`:
  identical object, canonical loader/log, four verified bodies and joined result.
- `results/v-page-address-type-controls-2d3e88d-20261007.tar.gz`:
  two executed rejection contexts, pre-KVM failures, all host regressions
  and the source/storage audit.
- `results/v-private-argument-equality-copy-attrs-20261007.tar.gz`: final
  3,072-observation ABI regression, including copied and differing-attribute
  controls, plus compiler/fixture/binary snapshots.

File-backed success, a different page argument, public caller contracts,
shared tagged publication, actual Linux owner/refcount/RCU protocols and
concurrent MM reclamation remain unproved. The previous tree failures remain.

**End counts: +1 accepted/running configured-image source function, +0
BusyBox-traced. V totals 16 accepted/running, eight traced, 29,504 paired
cases. Final selected closure classes (a)/(b)/(c): 0/0/0. The two executed
rejected contexts are 0/2/0; pre-KVM failures have no load class. No broad
cohort recount or all-eBPF boot is claimed.**

<a id="type-closure-percpu-capacity"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-PERCPU-CAPACITY.md`

<a id="type-closure-percpu-capacity-explicit-cpu-instance-capacity-closure-2026-10-07"></a>
# Explicit CPU-instance capacity closure, 2026-10-07

**`arch_scale_cpu_capacity`: one new admitted/running configured-image
source function, 2,048 paired cases and forty-word states, zero differences.**
It is the first scoped explicit-index per-CPU pilot.
The complete original source closure contains one body, three defined source
globals, no assembly, no callees and no indirect sites. The pilot uses whole
source-layout objects and an ordinary owned region, not a manufactured
`MEM_PERCPU` kind or imported Linux storage. Broad rollout remains stopped.

<a id="type-closure-percpu-capacity-source-and-inputs"></a>
## Source and inputs

Source Linux is `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, Clang 18.1.3.
Original IR SHA256 is
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
saved source BTF SHA256 is
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The configured-image symbol exists, but the function is outside the canonical
1,012-function BusyBox trace: its traced admission gain is zero.

The source pointer slot `arch_cpu_scale` is ordinary `.bss` storage. Its
actual BTF chain is pointer → `percpu` TYPE_TAG → 16-byte
`arch_hybrid_cpu_scale`, with two unsigned-long fields, `capacity` and
`freq_ratio`. It is not a pointer-valued VAR in `.data..percpu`. The source's
eight-element offset table selects the pointee instance, not the pointer slot.

The eBPF and separate native drivers initialize eight whole BTF-generated
objects, both fields, all eight offset entries and the actual pointer slot.
Each offset is `i * sizeof(instance)`. The original source gets indices
0–7, the original key predicate's two alternatives, and varying full-width
capacity/frequency bit patterns; the live setter's numeric protocol is not
claimed by this query test. The key object also comes from source BTF.
The fixture uses actual closure-owned data-map storage; no Linux object is
borrowed and no unrelated integer is trusted as its address.

The selected query closure has no constructor export. The related source
`arch_set_cpu_capacity` exists, but writes two fields, has five arguments and
source division preconditions. It is outside this read-only rule and this
completed query pilot. Its original selected IR is retained as a follow-up
diagnostic, not counted as compiled/admitted/running. Shared initialization,
the real allocator/owner API and a write-producing closure remain obligations.
The later [composed update/query pilot](#type-closure-percpu-update) completes
that scoped writer closure; the counts on this page describe the earlier step.

CASE compares the default-capacity predicate; STATE keeps the full original
64-bit result, selected index, key value, pointer identity, all sixteen field
words and all eight offsets, with the remaining words initialized to zero.
It distinguishes unchanged second fields from the selected first field.

<a id="type-closure-percpu-capacity-generic-compiler-rule-and-soundness"></a>
## Generic compiler rule and soundness

The opt-in C++ LLVM pass `ebpfos-private-global-facts` recovers facts about
ordinary private slots. It contains no kernel function or variable names.

1. Enumerate every pointer/array-slot use in the closed module. Address
   escapes, unknown writers, volatile/atomic slot observations, variable
   stores, partial overlapping stores and conflicting constant writers do
   not qualify. The pointee is actual defined private global storage.
2. For every direct caller of a private read-only leaf, walk every predecessor
   path backwards to the same reaching store for every required slot. Stop at
   unknown memory writes, aliases or cycles. Every cell must be initialized
   before every call; the global's initial zero is not a substitute.
3. A pointer slot with one proved constant producer can use that actual
   capability directly. A complete integer table with values `a + b*i` can
   use the same scalar arithmetic only after all callers' SSA facts prove
   their source index nonnegative, within the positive pointer-index range,
   and valid for the table. There is no added mask, guard or `assume`.
4. Express pointer-width `inttoptr(ptrtoint(p)+offset)` as a non-inbounds byte
   GEP on the same `p`, for integral equal-width pointer/index types and
   unflagged addition. Keep the actual region, offset and access visible.

All slot writers store the same proved value for that cell; none has an
escaped address. Once the complete caller initialization has occurred,
the selected ordinary loads have those values. Replacing them does not
change an encoded byte or initialization store. The source's capacity load
and key load remain volatile, in their original control-flow alternatives;
LLVM's conservative volatile memory-clobber classification does not allow
erasing or moving them. Writes and opaque callees inside the measured leaf
are excluded. Vector inspection loads remain untouched.

The recovered base is the real pointer stored by the constructor. Its
bounded CPU index and complete offset table select the same whole instance.
The source return, branch, access width and BTF prototype remain; the measured
root is still a named direct BPF body. The source BTF `percpu` qualification
is retained, but this ordinary bounded representation does not claim a new
stock pointer kind. No L1 selection service is used by this closed subset.

The host regression compares 256 inputs / 3,328 observations, zero
differences and idempotence. Ten excluded controls cover volatile slots,
escaped addresses, a missing caller initializer, conflicting writers,
an unknown alias, a non-affine table, an unbounded caller index, partial
initialization, an address stored into its own slot, and a narrow signed GEP
index. It is a compiler diagnostic, not a kernel execution claim.

The final paired run exercises 1,024 default-capacity results and 1,024
selected-instance results, across all eight storage indices and 128 distinct
full-width field patterns. Both bodies remain named and admitted.

The final escape control first exposed an extra recovery: a slot storing
its own address lets a loaded pointer reach that slot through an unenumerated
indirect writer. Storing an address is an escape even when the destination
is the same slot. The corrected use scan rejects it. Another control exposed
an unsigned-bound error: GEP sign-extends a direct `i1 true` index to -1.
The final rule proves nonnegativity and the positive pointer-index range,
also excluding truncation of wider indices. The host control executes only
the valid zero-index path; the observed erroneous recovery is retained as
IR and a pass log, not claimed as a negative-index execution. The final compiler
was reapplied to the archived whole-object IR and emitted a **byte-identical
object** to the one admitted and executed in KVM; no new execution is claimed
for the host diagnostic.

<a id="type-closure-percpu-capacity-failures-and-scope-correction"></a>
## Failures and scope correction

The source baseline loses both slot and table relations and rejects at:

```text
R1 invalid mem access 'scalar'
```

Its native run completes; there is no paired eBPF execution for that rejected
object. This is class (a), not an invalid instruction form.

An initial fixture supplied only scalar first fields at an eight-byte
stride. Its paired values matched, but review of the source setter and BTF
showed the full pointee has two fields and a sixteen-byte stride. That
fixture, its baseline and canonical load are archived as **superseded
scalar-view diagnostics**, and contribute zero additional accepted functions
or cases. The final baseline and pilot are rebuilt with whole source objects
and observe both fields. This correction is in the driver, not a source
algorithm rewrite or relaxation of the upstream checker.

<a id="type-closure-percpu-capacity-evidence-and-limits"></a>
## Evidence and limits

The stock execution bed is Linux
`7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, GCC 13.3.0 / ld 2.42,
image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Retained executing verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`;
it identifies the saved image, not whichever kernel source is currently in
the shared checkout. The native and eBPF guests each use four vCPUs.
Canonical admission uses the exact same object and image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Source types come from the saved raw BTF; the drifted shared ELF is not
used for declarations or re-pinned.

The exact whole-object BPF object also passes canonical stock admission and
M2 source/BTF/body/execution joining. Both admission logs report:

```text
processed 169 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
```

Raw evidence is compressed under:

- `results/v-percpu-capacity-2d3e88d-20261007.tar.gz`: final original/native/BPF
  artifacts, source/compiler/driver snapshots, full paired outputs and states.
- `results/v-percpu-capacity-canonical-admission-2d3e88d-20261007.tar.gz`:
  exact object, stock load, retained bodies and M2 joined outcome.
- `results/v-percpu-capacity-baseline-2d3e88d-20261007.tar.gz`: final whole-object
  source baseline and unmodified raw rejection.
- `results/v-private-global-facts-unit-20261007.tar.gz`: host compiler regression
  and excluded controls, plus the source BTF shape and original setter audit.
- `results/v-private-global-facts-final-unit-20261007.tar.gz`: final
  3,328-observation regression and exact-object re-emission with the corrected
  escape and signed-index rules.
- `results/v-private-global-self-escape-20261007.tar.gz`: observed pre-fix
  extra recoveries and IR, original plugin/source for the escape bug, and both
  control fixtures. The intermediate plugin used for the signed-index
  diagnostic was not retained.
- `results/v-percpu-capacity-scalar-view-2d3e88d-20261007.tar.gz`,
  `results/v-percpu-capacity-scalar-view-baseline-2d3e88d-20261007.tar.gz` and
  `results/v-percpu-capacity-scalar-view-canonical-2d3e88d-20261007.tar.gz`:
  superseded partial-layout diagnostics, excluded from final counts.

This proves no current-CPU/GS access, preemption query, migration exclusion,
shared publication, writes, SMP ownership protocol, `MEM_PERCPU` producer,
independent public export or all-eBPF boot. Only one per-CPU source root has
this scoped pilot; the requested two or three complete pilots remain unfinished.


**End counts: +1 accepted/running configured-image source function, +0
BusyBox-traced. V totals 17 accepted/running, eight traced and 31,552 paired
cases. Final selected closure classes (a)/(b)/(c): 0/0/0; the corrected
whole-object baseline is 1/0/0. Superseded scalar-view runs are not counted.
Per-CPU is one scoped admitted/running source root; RCU and user-copy remain
zero. No broad cohort recount or all-eBPF boot is claimed.**

<a id="type-closure-percpu-update"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-PERCPU-UPDATE.md`

<a id="type-closure-percpu-update-explicit-cpu-instance-updatequery-closure-2026-10-07"></a>
# Explicit CPU-instance update/query closure, 2026-10-07

**The complete original `arch_set_cpu_capacity` and
`arch_scale_cpu_capacity` bodies are admitted together and run in KVM.**
Two separate four-vCPU guests compare 2,048 paired inputs and forty-word
states, with zero differences. Canonical stock admission retains both source
bodies and the test driver; M2's closure evidence join succeeds. The setter
is one new configured-image function, outside the BusyBox trace. The query
was already counted by the [read-only pilot](#type-closure-percpu-capacity).

<a id="type-closure-percpu-update-original-closure-and-owner-inputs"></a>
## Original closure and owner inputs

Source pin: `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, Clang 18.1.3.
The saved IR and raw BTF are the same inputs as the read-only pilot:
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea` and
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
Both source bodies are leaves: no assembly, source callees or indirect sites.
The selected storage definitions are the pointer slot `arch_cpu_scale`,
the eight-entry `__per_cpu_offset`, and the original static-key object.
Their actual definitions, source initialization and accesses remain.

The pointer slot is ordinary `.bss`. Its source BTF pointee carries the
`percpu` tag and is the complete 16-byte `arch_hybrid_cpu_scale`, with capacity
at offset zero and frequency ratio at offset eight. The driver owns eight
whole objects and initializes both fields, the actual base pointer and
offsets `16*i`. It then calls the original setter followed by the original
query. Thus selected payload updates are constructed through a source export;
allocation and initial storage construction are still fixture operations.
No Linux storage is borrowed, no object is copied per component call, and no
native code implements either export in the eBPF execution.

Every input executes both source functions. Two fixture groups cover the low
and high halves of the 2,048 seed space, with 1,024 inputs each. These are
input groups, not independently substituted function tests. Each root is
called on all 2,048 inputs. All eight indices and both static-key alternatives
are exercised: 1,024 enabled updates and 1,024 source no-op updates.

The setter keeps its original five-argument ABI. Inputs vary both numerator
pairs and include high bits in reference arguments: the original source
masks each divisor to 32 bits. Every masked divisor is nonzero. The original
two unsigned divisions, shifts and volatile stores remain, with no substituted
arithmetic. The query keeps its original one-argument ABI, branch, volatile
key/payload reads and full unsigned-long result.

STATE records the full query return, index, key value, real base identity,
both fields in all eight instances, all offsets and all four setter scalar
inputs. Remaining words are zero. The native oracle compiles the original
x86 source closure, runs separately, and produces the same logical input
state. Paired comparison observes both changed fields, seven untouched
instances, disabled-key preservation and the query's default result.

<a id="type-closure-percpu-update-generic-compiler-proof"></a>
## Generic compiler proof

The opt-in C++ `ebpfos-private-global-facts` rule extends its private leaf
proof to stores into distinct owned objects. It contains no function-name,
variable-name or source-text cases.

1. The existing use scan establishes that each recovered pointer/table slot
   is local and defined, its address does not escape, every writer is known
   and every writer stores the same constant value for that cell. Every
   private caller must establish the complete initialization before its call.
2. A leaf's stores must have an actual defined private object as their base,
   directly or through a pointer slot whose reaching initialization is proved
   at that call. Constant subobject producers, unknown integer producers,
   unknown pointer arguments and atomic effects are excluded from this subset.
3. Bound the complete source address offset in each actual caller. Accept
   only nonnegative, nonwrapping source arithmetic, same-width initialized table values
   with valid indices, and supported GEP offsets. Every store's offset plus
   width must fit the actual complete object. The object must be distinct from
   the slot being recovered. An unknown offset cannot establish disjointness.
4. A call to such a defined leaf can be crossed while finding a slot's
   reaching initialization, because every original store is proved to touch
   another object's bytes. Unknown effects still stop that scan. This keeps
   the getter's slot facts valid after the setter, without treating every call
   as an arbitrary clobber or asserting a false read-only function attribute.
5. Recover the actual stored capability and affine table relation. Restore
   pointer-width address arithmetic as non-inbounds byte GEPs only in functions
   where slot facts were recovered. Keep the source store instructions, widths,
   volatility, order, branches and visible offsets intact.

The disjointness argument concerns storage identities and byte extents, not
function names or a metadata permission. Since source stores cannot touch
either recovered slot and the slots have no escape, their proved values hold
through the update. The setter still writes exactly its original two fields.
Its arithmetic is unchanged. The getter observes those same source writes.
Stock admission checks every access in the composed object. This grants no
general field-write authority, public export contract or concurrent lifetime.
The closed subset requires no L1 service and creates no `MEM_PERCPU` kind.

<a id="type-closure-percpu-update-failures-controls-and-exact-object-checks"></a>
## Failures, controls and exact-object checks

The original complete source baseline compiles and its separate native guest
finishes all 2,048 inputs. The stock verifier rejects the first setter store:

```text
R1 invalid mem access 'scalar'
processed 128 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
```

This is one rejected composed object, class (a); independent failure classes
for its two roots were not measured. No paired eBPF execution is claimed for
that baseline.

The host compiler diagnostic compares 256 inputs / 4,608 observations,
zero differences and an idempotent second application. Fourteen excluded
controls include the prior ten read-only exclusions, unknown leaf writers,
atomic writes, unbounded address offsets and mixed-width table loads. An initial write scan recovered
the slot of an unbounded-offset writer; the log and transformed IR are retained.
The final rule excludes it. Only its valid zero-offset host input is exercised;
no invalid write or KVM execution of that control is claimed. A subsequent
control exposed a width mismatch: an `i64` load spanning two `i32` table
cells is not bounded by either cell's value. The final proof requires the
load type to match the table element. That host control skips the write;
its erroneous pre-fix recovery is retained as a log and IR.

The paired KVM run used the initial writer extension on this bounded fixture.
Its compiler/source snapshots are retained honestly. The final bounded rule
was then reapplied to the exact saved pre-pass IR and emits a byte-identical
BPF object, SHA256
`026f6a6e439a8a2e86f488459c70273ad4dc9bef54e442b063cc3bb8be715880`.
The earlier read-only query also re-emits its byte-identical executed object.
These are compiler replay checks, not additional KVM executions.
Input-group accounting was replayed against the recorded outputs; the original
execution orchestrator and the updated accounting script are both retained.

<a id="type-closure-percpu-update-kvm-and-raw-evidence"></a>
## KVM and raw evidence

The execution bed is the same retained stock Linux image as the read-only
pilot: Linux `7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, GCC 13.3.0,
ld 2.42, image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Its retained executing verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`,
not whichever kernel source is currently in the shared checkout.
The native and eBPF guests each use four vCPUs. Canonical stock admission
uses the same object and the pinned matching image
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Both stock admission logs report:

```text
processed 237 insns (limit 1000000) max_states_per_insn 1 total_states 4 peak_states 4 mark_read 0
```

Raw artifacts are compressed under:

- `results/v-percpu-update-initial-2d3e88d-20261007.tar.gz`: original source,
  compiler/driver snapshots, exact object, separate guest outputs, complete
  post-states and input-group accounting replay.
- `results/v-percpu-update-canonical-admission-2d3e88d-20261007.tar.gz`: exact
  object, stock load, all three retained bodies and M2's joined result.
- `results/v-percpu-update-baseline-2d3e88d-20261007.tar.gz`: source control,
  complete native output and raw stock rejection.
- `results/v-private-global-update-width-final-unit-20261007.tar.gz`: final compiler,
  all host controls, unit outcomes and both exact-object re-emission checks.
- `results/v-private-global-write-bound-control-20261007.tar.gz`: observed
  pre-bound recovery, its actual compiler/plugin and source diagnostic fixture.
- `results/v-private-global-write-width-control-20261007.tar.gz`: observed
  mixed-width recovery, its actual compiler/plugin and skipped-write fixture.

<a id="type-closure-percpu-update-limits-and-counts"></a>
## Limits and counts

This is explicit selection and updating inside an owned ordinary region.
Current-CPU/GS contexts, preemption, migration, concurrent publication, the
source allocator and independent public contracts remain unfinished.
It establishes neither RCU protection, user-copy faults nor all-eBPF boot.
The stock verifier and upstream checker are unchanged; broad rollout remains
stopped. Two per-CPU source functions now have this scoped composed pilot.

**End counts: +1 new accepted/running configured-image function; +0 traced.
V totals 18 distinct accepted/running source functions, eight BusyBox-traced,
33,600 paired cases. Final selected closure classes (a)/(b)/(c): 0/0/0;
baseline composed-object classes: 1/0/0. RCU and user-copy remain zero.**

<a id="type-closure-private-parents"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-PRIVATE-PARENTS.md`

<a id="type-closure-private-parents-private-encoded-parent-closure-2026-10-07"></a>
# Private encoded-parent closure, 2026-10-07

The complete original `rb_next_postorder` algorithm is admitted and running
inside its owning compiled fixture: **256 paired inputs and forty-word
states, zero differences**, with exact-object canonical stock admission.
The prior inlined successor rejected its original parent/color mask. A generic
C++ LLVM rule now carries the actual private base from every source producer.
The unchanged coverage checker excludes the inlined root, so headline gain
is **zero**.

The [expanded topology continuation](#type-closure-tree-topologies)
finds that LLVM folded this fixture's parent-word preservation flags under
the readonly source contracts. The archived flags are logical equalities,
not independently executed byte observations. That continuation uses
volatile fixture reads and checks their actual full-word dataflow. The
256-case return/state comparison and original admission above remain valid;
neither establishes dynamic corruption detection by the folded flags.

<a id="type-closure-private-parents-source-construction-and-completeness"></a>
## Source, construction and completeness

Source/IR is pinned at `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, cohort
`20261006-2d3e88d9f`, LLVM 18.1.3. `rb_next_postorder` has one complete IR
body, including its frontend-inlined `rb_left_deepest_node`, and no source
callees, global storage or assembly. The selected function is configured in
the image and outside the BusyBox trace. No native source dependency is bound.

The unchanged fixture generates exact 24-byte `rb_node` and eight-byte
`rb_root` declarations through the C++ extractor/libbpf C API from saved
source BTF. It builds four private whole nodes, eight acyclic child graphs,
two colors, NULL paths and selected inputs. These closures expose no
constructor export. Source queries operate on the actual objects; the fixture
normalizes pointer returns to object identities and compares complete actual
parent/color words with their saved inputs. Forty-word post-states also
include every child relation and zero-initialized unused fields. This is not
balanced insertion, shared publication or concurrent reclamation.

The separate native four-vCPU KVM guest executes the original x86 source
closure on the same logical objects and inputs. The eBPF guest executes the
complete lowered source closure and its compiled test driver. Ordinary
component-local LLVM inlining avoids the stack-pointer-return call boundary;
explicit source `noinline` and ordinary inlining legality/cost rules remain.

<a id="type-closure-private-parents-generic-compiler-form-and-soundness"></a>
## Generic compiler form and soundness

The C++ pass is `ebpfos-private-encoded-slots`, implemented in
`tools/componentizer/idioms/private_encoded_slots.h` and registered by
`pointer_low_bits.cpp`. It is opt-in for this pilot, before tag-offset outlining.
Python only builds/invokes tools and records structured reports.

For `M = 2^k - 1`, actual whole private allocation `p` aligned above `M`, and
complete tag `0 <= t <= M`, both `address(p) | t` and `address(p) + t` satisfy
`word & ~M == address(p)`. A pure low-bit word decodes to NULL. This equality
does not follow for arbitrary scalar words, unknown bases or larger offsets.

The pass checks the source IR, not an error message or function name:

1. The word read is a nonvolatile, nonatomic eight-byte integer load and
   clear mask with a proper contiguous low-bit complement. Its address resolves
   through finite acyclic PHI/select choices and constant offsets to actual
   private allocations with at least eight bytes at the cell.
2. Every potential cell has a proved source producer dominating that read.
   Every overlapping writer is an exact nonvolatile, nonatomic eight-byte
   store of the supported expression. Partial writes, overlapping memory
   fills, unknown/private-indirect writes and unsupported effects exclude it.
3. Possible private-address bytes are tracked through SSA and private
   stores/loads. External stores or returns exclude recovery, including an
   address loaded back from another private object. Unknown calls are excluded
   even with read-only annotations. Ordinary comparisons can report scalars.
4. Every original source store retains its original pointer and complete
   value. An additional compiler-local pointer slot records its actual decoded
   base on the same source path. The original selected cell selects the matching
   pointer slot. The mask result is replaced with the base's integer projection.
   The existing source NULL tests, uses and control flow retain their values.

Induction over supported stores establishes that each carrier equals the
masked source word. Dominating initialization establishes the first value;
complete writer/escape analysis preserves it. The stock verifier checks every
carrier store/load and actual base use. No runtime check, trust-producing cast,
opaque decoder, source-field replacement or public ABI change is introduced.
Compiler temporaries do not change the source BTF layout or data type version.

This is executable lowering, not a type annotation. The final AND instruction
is replaced using the proved relation; the before-pass source IR is retained.
Original complete encoded words, source field stores, NULL branches, child
loads and traversal backedges remain. The original native oracle never uses
the lowering. No bytecode rewrite, verifier change or raised limit is made.

<a id="type-closure-private-parents-actual-stock-results-and-controls"></a>
## Actual stock results and controls

The pass recovers **one decoder, four private cells and eight source
producers**, including four NULL-parent initializations. The existing generic
encoding pass still lowers the four source tagged stores to real pointer
additions and fully verified scalar-index calls. Its implementation is not
an opaque native service.

The object SHA256 is
`6769955d3f82a632cc0ceda570a78be0e1549fa01741a461ba9202cf8f915e71`.
Execution and exact-object canonical admission each report:

```text
processed 2935 insns (limit 1000000) max_states_per_insn 9 total_states 226 peak_states 125 mark_read 0
```

Both execution guests report four vCPUs and complete successfully. All 256
returns and full post-states match. Canonical verified bodies are
`tree_closure_driver`, `tree_fixture` and `__ebpfos_pointer_offset_index`.
The read-only C++ census records 21 surviving successor instructions and
nine traversal-helper instructions inside the admitted `tree_fixture`.
Debug intrinsics alone do not qualify.

The archived native and eBPF returns each contain **208 NULL results, 20
node-a results, 16 node-b results and 12 node-c results**. There are no
node-d returns in this successor fixture; this is a result distribution,
not a claim of full CFG-edge coverage. All four complete-parent-word
preservation flags equal one in every state row. All fifteen unused state
words remain zero. This accounting was read from the archived guest logs;
it is not an additional execution. The compiler and original KVM evidence
entered shared `main` in commit `1ceb5324`.

The [previous inlined successor](#type-closure-tree-inlining) completes its
native 256-case oracle but rejects stock admission at
`R4 bitwise operator &= on pointer prohibited`, classes (a)/(b)/(c) **0/1/0**.
That recorded control is reused; no retired generator or new baseline
execution is claimed. Its raw experiments is
`results/v-tree-next-library-inline-2d3e88d-20261007.tar.gz`, SHA256
`adc70d31b16961ad5284baf620ef989cdc079c8aba82dcea23457d76a421a254`.

The unchanged M2 checker rejects the positive pilot's coverage join with
`measured source root absent from verified program`, even when supplied the
real inline instruction census. Its raw rejection and command are retained.
All fourteen unchanged checker tests pass. No source coverage is added.

<a id="type-closure-private-parents-compiler-diagnostic-tests"></a>
## Compiler diagnostic tests

The synthetic host fixture compares **1,024 inputs / 3,072 scalar
observations**, including equality of complete encoded words with saved
producer values, with zero differences. The C++ controls check original
source store operands remain identical and the pass is idempotent. Fourteen
excluded cases cover volatile reads, atomic producers, unknown words, missing
initialization, noncontiguous masks, overlapping tags, insufficient alignment,
public bases, partial writes, variable private writes, encoded-word escapes,
stored/loaded pointer escapes, unknown read-only calls and address-byte escape
through a memory fill. They are excluded before unsafe execution.

The initial host build and lifetime-intrinsic dispatch errors were fixed
before KVM. The final fixture contains lifetime intrinsics and the regression
executes that handling. Host tests are compiler diagnostics, not admission.
Build/run the C++ controls with:

```sh
clang++-18 -O2 $(llvm-config-18 --cxxflags) -std=c++17 \
  tools/componentizer/idioms/test_private_encoded_slots.cpp \
  $(llvm-config-18 --ldflags --system-libs --libs core irreader analysis transformutils) \
  -o .build/v-type-closures/test-private-encoded-slots
.build/v-type-closures/test-private-encoded-slots \
  tools/componentizer/idioms/private-encoded-slots-fixture.ll
```

<a id="type-closure-private-parents-evidence-and-limits"></a>
## Evidence and limits

Execution uses retained Linux
`7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, GCC 13.3.0 / ld 2.42,
image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Its stock verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`;
saved image-source metadata is retained, rather than attributing a moving
checkout to the executed image. Canonical admission uses image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Source raw BTF SHA256 is
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.

Compressed archives below contain raw KVM logs, original/lowered IR, source
and final closure graphs, source/compiler/fixture snapshots, objects and
diagnostic controls. The canonical experiments loads the exact executed object.

| Archive under `results/` | SHA256 | Bytes |
| --- | --- | ---: |
| `v-private-encoded-slots-unit-20261007.tar.gz` | `0dcf84f8532fac88a29777e741fb2a45600245a88b86852bf50b9b4e6d17b693` | 54,010 |
| `v-tree-next-private-slots-2d3e88d-20261007.tar.gz` | `c49db9d694a4a1ad1b70a9baa87c633c598ddd5f82d742f8ebc3b48bb5ef6a4b` | 35,126,682 |
| `v-tree-next-private-slots-canonical-20261007.tar.gz` | `8bf293e504f9364fc712e28161be10b909f753975fd214e6687c609e41cc16ba` | 2,448,077 |

The form excludes escaped/shared graphs, unknown bases, cyclic address PHIs,
dynamic offsets, unknown calls, partial/volatile/atomic encoded accesses,
overlapping memory fills and missing dominating initialization. It is not an
independent public decoder or a pointer-return ABI, and supplies no RCU kind,
reference, allocator, SMP publication or reclamation implementation.

**End counts: selected successor closure algorithm 1 admitted / 1 running,
classes (a)/(b)/(c) 0/0/0; prior control 0/1/0. Two complete tree algorithms
now have 512 diagnostic pairs, including the previous first-node pilot.
Headline gain zero: confirmed V coverage remains 18 accepted/running
configured-image functions, eight traced and 33,600 paired cases. All six
designs are written; confirmed lists/container/record 5/5, explicit-index
per-CPU 2/2, RCU 0/0, user copies 0/0, tags 3/3, unions/bitfields/flag
predicates 8/8. No rollout, whole-cohort recount or all-eBPF boot.**

<a id="type-closure-rcu-callback-lists"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-RCU-CALLBACK-LISTS.md`

<a id="type-closure-rcu-callback-lists-rcu-callback-list-data-closure-2026-10-07"></a>
# RCU callback-list data closure, 2026-10-07

The complete original `rcu_cblist_init`, `rcu_cblist_enqueue`,
`rcu_cblist_flush_enqueue` and `rcu_cblist_dequeue` group passes stock
admission and runs in four-vCPU KVM. **2,048 paired returns and forty-word
states have zero differences** against original Linux IR run separately in
a native Linux guest. The identical object also passes canonical-image
admission. This establishes private callback-list construction and mutation;
**the RCU read-side pilot remains incomplete**. No callback invocation,
publication, grace period or reclamation is exercised.

<a id="type-closure-rcu-callback-lists-complete-source-and-driver"></a>
## Complete source and driver

The configured Linux LLVM graph has four source bodies, no external or
indirect calls, no source storage and no inline assembly. The transfer
export includes the source's inlined initializer. The driver uses the
frozen BTF layouts: 24-byte `rcu_cblist` and 16-byte `callback_head`.
All four lists and four callback records live in one 176-byte allocation
for the entire operation sequence. Callback functions are NULL payloads
and never invoked.

The source initializer produces list heads, self-addressed tail fields and
lengths. The transfer export first produces every callback `next` field;
enqueue then produces links, tails and lengths. The driver never seeds
those pointer fields by casting or inventing their bytes. The two input
groups transfer a list while either emptying or replacing its source.
Occupancy, insertion order, overwritten destination contents and a later
source enqueue vary. Dequeues exercise empty, last-node and repeated-empty
paths. Each group has 1,024 input seeds; the low five bits select 32
operation sequences and all ten bits vary outer guards. These are 64
structural sequences, not 2,048 distinct structures.

Every case observes pre-transfer and post-transfer head/tail/length,
six dequeue returns, the final four list states, every callback's `next`
and function field, and both allocation guards. List and callback field
observations are volatile. Address normalization only formats observed
identities; it neither validates addresses before source use nor controls
admission. The live scalar fixture return is the input seed. No callback
record is freed or escapes its allocating invocation.
The guard values are ordinary scalar outputs, not independent volatile
observations of guard bytes.

<a id="type-closure-rcu-callback-lists-compiler-behavior-and-retained-failures"></a>
## Compiler behavior and retained failures

Retaining the source exports as separate BPF callees fails the source
initializer's self-link store with the unchanged stock error:
`cannot spill pointers to stack into stack frame of the caller`.
The verifier processes 40 instructions and admits/runs no BPF cases;
the separate native arm completes 2,048 cases.

Ordinary LLVM inlining places all four algorithms and their pointer fields
in the allocating frame. No source algorithm, field layout, return ABI or
pointer store is replaced. Two intermediate drivers still fail with
`cannot return stack pointer to the caller` after 605 instructions: a void
fixture leaves a pointer in the BPF return register, and a constant scalar
return is optimized back to void. A live scalar driver return repairs that
fixture issue. Both failures and their actual driver sources are retained.

The final source-scope census finds 19 non-debug instructions attributed to
the initializer, 23 to enqueue, 37 to transfer and 64 to dequeue. Both stock
loads process **24,116 instructions**, maximum 37 states per instruction,
1,849 total states and 782 peak states, at the unchanged **1,000,000** limit.
Both loaded bodies are `rcu_callback_list_driver` and `callback_fixture`.
No new compiler pass, verifier/kernel change or bytecode rewriting is used.

The unchanged coverage join rejects
`measured source root absent from verified program`: all measured roots
are inlined. The instruction census establishes attribution, not a replay
of a named public export. Consequently **zero confirmed functions are
added**. V remains 23 confirmed accepted/running functions, eight traced
and 42,048 confirmed paired cases; this experiment adds 2,048 diagnostic
pairs. It does not resolve the current-CPU, scheduler or lifetime contracts
in [the read-side attempt](#type-closure-rcu-read-side).

<a id="type-closure-rcu-callback-lists-reproduction-and-identities"></a>
## Reproduction and identities

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --results results/v-rcu-callback-lists-scalar-20261007 \
  --build .build/v-rcu-callback-lists-scalar \
  --fixture rcu-callback-lists --allow-root-inlining \
  --btf /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
python3 experiments/m2-busybox-set/load-closure.py \
  --object results/v-rcu-callback-lists-scalar-20261007/closure.o \
  --out results/v-rcu-callback-lists-canonical-20261007 \
  --build .build/v-rcu-callback-lists-canonical
```

Native and eBPF run original configured Linux
`2d3e88d9fb7725029ffa85e56a6374b204d77a57` IR with LLVM 18.1.3. IR SHA256
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
frozen BTF SHA256
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The execution image is Linux `7.1.8-00303-g48cdc9785170`, SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Canonical admission uses image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`;
that image lacks syscall test-run, so it supplies admission only.
Both object copies have SHA256
`d9adf84667fff47a02f24a7d5fc0dfe0c92efc26b3194f27b08b6d016c779f8c`.

Raw logs, commands, selected/final IR, original native oracle, loader,
driver versions, source-scope census and failed coverage join are under
the five `results/v-rcu-callback-lists*-20261007/` directories. Matching
archives and their readback record are listed below.

| Archive under `results/` | Payloads | SHA256 |
| --- | ---: | --- |
| `v-rcu-callback-lists-20261007.tar.gz` | 48 | `ab6109ab8ae7bfc432ce568f00348cec36a8f21b9669383d06e368880ccee900` |
| `v-rcu-callback-lists-inline-20261007.tar.gz` | 49 | `2c35a903589ec58f8deebc58a8e02d1093d367555a46ebbafb501874fe870381` |
| `v-rcu-callback-lists-return-20261007.tar.gz` | 49 | `5a34708be05e67ce50153ab34dc65ab05658f0f9482dca8d5529321c3ab7358f` |
| `v-rcu-callback-lists-scalar-20261007.tar.gz` | 55 | `b9561a6e1bc7dc73607919c42bdb82711fbbde763952faba3244cd8a320d81f9` |
| `v-rcu-callback-lists-canonical-20261007.tar.gz` | 9 | `d9ae2d6483c6b23bcbfa9b52afa72032b862df368872c7dfe9327d0b34ebdfb2` |

Every experiments payload was read back and compared with its raw file. The
readback record is `results/v-rcu-callback-lists-archives-20261007.json`.

<a id="type-closure-rcu-calls"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-RCU-CALLS.md`

<a id="type-closure-rcu-calls-nested-assembly-calls-retained-2026-10-07"></a>
# Nested assembly calls retained, 2026-10-07

The file-assembly compiler now lowers a direct x86 call when the linked
source supplies a nonvariadic, nullary, void C prototype. It keeps the real
callee as an ordinary LLVM call. The original RCU scheduling thunk reaches
the direction-flag binding failure instead of the previous blanket nested-call
rejection. **The RCU read-side closure remains incomplete.**

The compiler fixture passes **100,000 native host comparisons** and
**2,048 paired four-vCPU KVM comparisons**, with zero differences. The KVM
oracle executes the original assembly and C in a separate native guest;
the eBPF guest executes their compiler output. This fixture is not Linux
RCU code and adds no configured Linux function or pilot coverage. Confirmed
lane totals remain **25 accepted/running functions, eight traced, 44,096
paired cases**. The offset-bound fix is complete; the requested RCU
read-side and user-memory transfer pilots remain unfinished.

<a id="type-closure-rcu-calls-compiler-behavior"></a>
## Compiler behavior

LLVM MC identifies `CALL64pcrel32`. ELF relocations identify the entry only
when their addend and instruction-end bias resolve to that entry, rather
than a byte offset inside it. The source module must supply the C prototype;
the compiler does not manufacture one from the symbol's spelling. Arguments,
results, custom calling conventions, indirect transfers and missing
prototypes remain unsupported by this lowering. Existing tail-transfer
selection is unchanged.

A nested call retains memory, scheduling and other effects in the original
callee. SysV caller-saved general registers, arithmetic flags and SIMD lanes
become frozen unknown values. Source instructions or stack restores must
define every subsequently observed value; live unknowns stop compilation
before LLVM optimization can choose their value. Callee-saved registers and
the abstract save stack remain. Direction-flag state must be clear at a C
call or return. There is no native call import, body replacement, verifier
change, budget increase or post-codegen bytecode rewrite.

<a id="type-closure-rcu-calls-original-rcu-retry"></a>
## Original RCU retry

The frozen canonical image contains the original 37-byte
`preempt_schedule_thunk`: register saves, a call to `preempt_schedule`, restores
and return. Its configured LLVM module supplies the actual nullary void
`preempt_schedule` body. The tool observes the thunk's fixed-register ABI
from the two original inline callers. Their only input/output is RSP; their
direction-flag state is not bound. The actual retry preserves this failure:

```text
C ABI call or return requires a clear direction flag
```

The tool emits no successful thunk body. This is a compiler diagnostic, not
an admitted RCU closure or a scheduling test. A complete binding must preserve
the source ABI and its execution-context requirements, then include the real
scheduler closure. Current-CPU storage, protection, lifetime and owner
construction remain required. The smaller SRCU pair still needs genuine
current-CPU storage and domain construction. User transfers still retain
their copy alternatives, access state and fault/fixup obligations.

The symbol-bearing canonical `vmlinux` has changed since its original
manifest. For this retry its entire executable `.text` is byte-identical to
the ELF extracted from the frozen boot image: SHA256
`c200c48da8721cb7d600cbcb6a97bdba29fd0e76c1f8328ee9c64d57cc404f71`.
The source header and thunk macro are retained from source
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`. No changed image is substituted
for the frozen source identity.

<a id="type-closure-rcu-calls-verification"></a>
## Verification

The host test lifts saved-register wrappers around a real C counter update,
compares full-width return values and counter effects with original assembly,
and exercises twelve failed controls: live caller-saved scalar, flag and SIMD
state, uncleared DF, offset and indirect calls, absent prototype, argument,
result, variadic, custom and nonreturning ABIs. The previous compiler fails
both positive wrappers with `call requires a linked register ABI`. All
eleven existing file-assembly tests pass with the new compiler.

The KVM fixture uses its own `call_reset` export to construct the counter.
Two input groups exercise different call orders, saved-register round trips,
full-width seeds and complements, and successive counter updates. The entire
five-body closure is retained: driver, reset, update and two assembly wrappers.
The unchanged stock verifier admits it with **99 processed instructions at
the 1,000,000 limit**, five total/peak states and five JIT subprograms. All
2,048 returns and forty-word states match the separate native guest.
These are compiler-fixture checks, not RCU protection or concurrency evidence.

<a id="type-closure-rcu-calls-reproduction-and-raw-output"></a>
## Reproduction and raw output

```sh
clang++-18 tools/componentizer/plan/asm_file_lift.cpp \
  -o .build/v-asm-calls/lift \
  $(llvm-config-18 --cxxflags --ldflags --libs core irreader bitwriter \
    object mc mcdisassembler x86 support transformutils analysis \
    debuginfodwarf --system-libs) -std=c++17 -O2
python3 tools/componentizer/plan/test_asm_calls.py \
  --lifter .build/v-asm-calls/lift \
  --out results/v-asm-calls-20261007/final-unit
python3 experiments/v-verifier/run-assembly-calls.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage \
  --lifter .build/v-asm-calls/lift \
  --abi-plugin .build/v-rcu-ordered-count-machinedeps/abi_debug.so \
  --closure-tool .build/v-assembly-closure/closure-tool \
  --out results/v-asm-calls-kvm-20261007 --build .build/v-asm-calls-kvm
```

LLVM 18.1.3. Execution image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`,
Linux `7.1.8-00303-g48cdc9785170`. Verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Fixture object SHA256
`75ba99ecd8fdf904648d9f292aa82743fcbb2e19a753c83f245d2c5d182f0cca`.
Raw directories retain commands, source/compiler snapshots, actual failed
attempts, native and BPF objects, complete guest logs and the stock log.
Archive hashes and payload readback are in
`results/v-asm-calls-archive-readback-20261007.json`.

| Archive under `results/` | SHA256 | Files |
| --- | --- | ---: |
| `v-asm-calls-20261007.tar.gz` | `8cf85a4dea608e0e009bd9f26e0b6515d99289b78abde9fc8e908f1f27c17da2` | 453 |
| `v-asm-calls-kvm-20261007.tar.gz` | `f779a06b3019e13782ad40c8ff1c62dcf5a6b7dc7080fbffa89d62a7b2c9a5ac` | 43 |

<a id="type-closure-rcu-dependencies"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-RCU-DEPENDENCIES.md`

<a id="type-closure-rcu-dependencies-rcu-closure-dependency-diagnostics"></a>
# RCU closure dependency diagnostics

The linker-storage retry's first missing definition, `init_top_pgt`, was not
the only outstanding dependency. The selector can now report every known
dependency failure without stopping its scan at the first declaration.
**No Linux RCU read-side closure is admitted or executed by this result.**
The adjusted-view fix remains complete; the user-memory pilot remains after
the unfinished read-side pilot. Confirmed Linux coverage is unchanged.

<a id="type-closure-rcu-dependencies-compiler-change"></a>
## Compiler change

`closure_tool.cpp --diagnostics REPORT.json` inventories known source
references and named machine transfers after a missing definition or
unresolved call. The graph includes references through storage initializers,
so a callback or boot-data dependency is visible as well as ordinary calls.
The scan follows only existing source operands and decoded named transfers;
it creates no body, initializer, execution context or replacement call.

The default keeps its existing first-failure behavior. Diagnostic mode returns
failure if it finds any unresolved dependency and writes neither bitcode nor
a source selection. A successful diagnostic uses the existing extraction
path. Partial assembly decoding and file assembly remain explicit limits:
the report does not establish machine-code completeness. It is a compiler
failure report, not an admission result or a minimum-closure computation.

<a id="type-closure-rcu-dependencies-original-source-results"></a>
## Original-source results

All cases use the same original-source module from the
[linker-storage retry](#type-closure-rcu-storage). It retains the decoded
scheduler thunk and original storage reservation; no call path is specialized
away. Storage initializer references make these inventories conservative.
Unresolved indirect targets can add further dependencies.

| Selected exports and owner | Defined functions | Function declarations | Referenced storage | Missing storage | Result |
|---|---:|---:|---:|---:|---|
| `bpf_rcu_read_lock`, `get_task_cred`, `bpf_rcu_read_unlock` | 5,067 | 221 | 6,121 | 50 | Rejected dependency scan |
| `__srcu_read_lock`, `__srcu_read_unlock` alone | 2 | 0 | 0 | 0 | Source-name selection only |
| SRCU pair and original `console_srcu` initializer | 5,067 | 221 | 6,121 | 50 | Rejected dependency scan |
| `init_srcu_struct` and SRCU pair | 5,068 | 221 | 6,121 | 50 | Rejected dependency scan |

Each rejected scan reports **1,418 failures**: fifty external storage
definitions, 221 external function definitions, 1,052 indirect-call sites and
95 named machine-call sites whose bodies are unavailable in this module.
The latter name five distinct targets: `__clear_pages_unrolled`,
`__sw_hweight64`, `preempt_schedule_notrace_thunk`, `rep_movs_alternative`
and `write_ibpb`. These are observed failures, not an exhaustive inventory
of unsupported instructions or all future callees.

The original enter/read/exit graph includes these paths:

```text
get_task_cred -> preempt_schedule_thunk -> preempt_schedule
  -> preempt_schedule_common -> __schedule -> init_mm -> init_top_pgt
get_task_cred -> preempt_schedule_thunk -> preempt_schedule
  -> preempt_schedule_common -> current_task -> init_task -> init_stack
```

`init_top_pgt` has a zero initializer in the source assembly, with original
page alignment. Reading its native bytes into a private map would not supply
its alignment, page-table role or execution context. `init_stack` also remains
unresolved. Neither object is fabricated or imported by this diagnostic.

The two-body SRCU selection has no source globals because its domain is an
argument. This does not supply that domain, its current-CPU counter instance
or its constructor. Its original counter updates and full barriers remain
instructions to compile. Adding a real source owner retains its work/timer
bindings and their dependencies; no callback is nulled to reduce the graph.
The pair-only selection therefore supplies no closure-pilot credit.

<a id="type-closure-rcu-dependencies-verification-and-reproduction"></a>
## Verification and reproduction

The regression reproduces the old scan stopping before a downstream machine
callee and storage initializer. Diagnostic mode retains those dependencies
and reports missing storage, C and assembly bodies, indirect transfers and
an unresolved alias together. All failed scans emit no closure or selection.
The six existing assembly-call failure controls still reject in both modes.
Successful extraction is byte-identical to the previous compiler in default
and diagnostic modes; successful source-name selection is unchanged.
These are host compiler diagnostics: **zero new stock admissions and zero
KVM cases**. The separately reported storage fixture's 2,048 KVM pairs are
not rerun or counted again here.

```sh
clang++-18 -O2 $(llvm-config-18 --cxxflags) -std=c++17 \
  -I kernel/tools/lib -I kernel/tools/include \
  experiments/v-verifier/closure_tool.cpp \
  $(llvm-config-18 --ldflags --system-libs --libs core irreader bitwriter \
    transformutils mc mcparser x86) \
  /workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a \
  -lelf -lz -lzstd -o .build/v-closure-diagnostics/closure-tool
python3 experiments/v-verifier/test_closure_diagnostics.py \
  --tool .build/v-closure-diagnostics/closure-tool \
  --previous-tool .build/v-assembly-closure/closure-tool \
  --out results/v-closure-diagnostics-20261007/final/unit
.build/v-closure-diagnostics/closure-tool \
  --input results/v-rcu-linker-storage-verified-20261007/owned-source.bc \
  --root bpf_rcu_read_lock --root get_task_cred --root bpf_rcu_read_unlock \
  --diagnostics results/v-closure-diagnostics-20261007/final/rcu.json \
  --graph results/v-closure-diagnostics-20261007/final/rcu.tsv \
  --selection results/v-closure-diagnostics-20261007/final/unused-selection.json \
  --out results/v-closure-diagnostics-20261007/final/unused.bc
```

The final command returns 1 and writes only diagnostics and the graph.
LLVM 18.1.3; original Linux source
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`. Source IR SHA256
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
storage-retaining diagnostic input SHA256
`ada5b1901ab7b96357716b211ad75d48acd5759812dd0b28885620c91c11b2f5`;
compiler SHA256
`06285abf935825047f4c0589a624a6d1c1adecbcae3e719428d8af4abc743a19`.
Raw commands, logs, graphs, unit outputs and final compiler/source snapshots
are under `results/v-closure-diagnostics-20261007/`.
The experiments `results/v-closure-diagnostics-20261007.tar.gz` contains 133
files, SHA256
`afe629520e24e7aa0f6c86b5c195f700c65cec7d35b0e54b5f0133e9a7893157`.
Every payload was read back and compared with its expanded raw file; the
record is `results/v-closure-diagnostics-archive-readback-20261007.json`.

<a id="type-closure-rcu-df"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-RCU-DF.md`

<a id="type-closure-rcu-df-source-direction-flag-analysis-2026-10-07"></a>
# Source direction-flag analysis, 2026-10-07

The compiler can now bind the original `preempt_schedule_thunk` from the
two selected source callers, `get_task_cred` and `bpf_rcu_read_unlock`.
Its balanced register saves and restores lower to an ordinary call to
the actual `preempt_schedule` C body and a return of the incoming stack
register. The previous direction-flag failure is removed for these callers.
**This is a compiler prerequisite; the RCU read-side pilot is incomplete.**

The compiler fixture passes stock admission and **2,048 paired four-vCPU
KVM comparisons**, with zero return or forty-word state differences.
It adds no Linux function coverage. Confirmed lane totals remain **25
accepted/running functions, eight traced, 44,096 paired cases**. The
adjusted-view offset fix is complete. Neither the requested read-side nor
user-memory transfer pilot has whole-closure admission or execution.

<a id="type-closure-rcu-df-compiler-change"></a>
## Compiler change

The [x86-64 C ABI](https://gitlab.com/x86-psABIs/x86-64-ABI/-/raw/master/x86-64-ABI/low-level-sys-info.tex)
requires a clear direction flag at C entry and return. The compiler starts
with that fact for ordinary source C functions, then follows actual inline
instructions through their control-flow graph. `std` sets the flag, `cld`
clears it, and decoded arithmetic instructions preserve it. Conflicting
paths, unsupported flag writes, partially decoded assembly, asm-local
branches and custom or naked entry conventions leave the flag unknown.
Loops reach a fixed point. Unreachable blocks do not supply facts.

LLVM's implicit `dirflag` clobber alone is not a decoded flag write;
[Clang adds it to inline assembly generally](https://reviews.llvm.org/D57641).
Operand constraints provide register or address syntax only for instruction
decoding. They supply no pointer, CPU, memory-region or lifetime contract.
A C call preserves an already-clear fact; it does not repair an incoming
set or unknown flag. Generated register-ABI assembly functions remain
distinct from source C prototypes and cannot supply that C-call contract.

Only an entire, unprefixed direct-call statement can be rebound to the
compiled assembly function. An entry fact cannot stand in for instructions
before a call within a larger statement. Every observed caller must agree;
the compiler retains unknown callers and rejects the thunk when they do not.
The verifier and its limits are unchanged.

<a id="type-closure-rcu-df-original-rcu-source"></a>
## Original RCU source

The selected two source callers establish clear DF at their single thunk
calls after the existing section interpreter runs. The actual 37-byte
assembly thunk is decoded from the canonical symbol-bearing ELF. Its
source-supplied `preempt_schedule` dependency stays live. The output passes
LLVM verification; it is not submitted as a complete RCU BPF program.

Whole-source dependency selection adds only that machine body to the original
module, preserving every original C definition and internal symbol binding.
It now discovers the thunk and stops at the actual failure:

```text
LLVM ERROR: external storage dependency: __top_init_kernel_stack
```

An earlier diagnostic linked the caller projection back, which changed
references to internal C definitions into external declarations and falsely
reported `preempt_schedule_common` missing. That attempt is retained and
excluded. Isolating the thunk before linking fixes the diagnostic.
The all-source caller control also remains rejected: 170 of 1,263 sites
establish clear state and 1,093 remain unknown. Neither result permits
dropping source paths.

Current-CPU storage, scheduler execution, stack/context construction and
source RCU lifetime protection remain open. The smaller SRCU pair still
requires its genuine per-CPU owner and execution context. User transfers
still require access state, real fault/fixup behavior and their copy
alternatives. No private fixture state discharges those obligations.

<a id="type-closure-rcu-df-verification-and-reproduction"></a>
## Verification and reproduction

Twenty-eight compiler controls cover C entry, explicit set/clear operations,
unknown flag writes, C calls, generated register ABIs, custom and naked
entry conventions, register intrinsics, metadata, partial parsing,
asm-local branches, multi-instruction calls, CFG joins, loops, unreachable
blocks and disagreeing callers. All pass. The previous compiler rejects
the positive C-entry control with the unbound direction-flag failure.
The saved-register regression passes 100,000 host comparisons with zero
differences and thirteen failed ABI/state controls. Twelve existing
file-assembly tests pass. Host checks are compiler diagnostics.

The KVM fixture retains all six bodies: driver, source C inline caller,
source reset export, counter update and two assembly wrappers. Inputs are
built with its own reset export. The separate native guest runs the original
assembly and C. Its inline caller has a real frame and correctly aligned
native call stack, retained in the disassembly. Stock admission processes
**103 instructions at the unchanged 1,000,000 limit**, with five total/peak
states and six JIT subprograms (641 bytes). All 2,048 paired returns and
full forty-word states agree.

```sh
clang++-18 tools/componentizer/plan/asm_file_lift.cpp \
  -o .build/v-rcu-df-final/lift \
  $(llvm-config-18 --cxxflags --ldflags --libs core irreader bitwriter \
    object mc mcdisassembler x86 support transformutils analysis \
    debuginfodwarf --system-libs) -std=c++17 -O2
python3 tools/componentizer/plan/test_asm_direction_flag.py \
  --lifter .build/v-rcu-df-final/lift \
  --out results/v-rcu-df-20261007/verified-cfg-controls
python3 experiments/v-verifier/run-assembly-calls.py --source-df-caller \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage \
  --lifter .build/v-rcu-df-final/lift \
  --abi-plugin .build/v-rcu-ordered-count-machinedeps/abi_debug.so \
  --closure-tool .build/v-assembly-closure/closure-tool \
  --out results/v-df-calls-kvm-verified-20261007 \
  --build .build/v-df-calls-kvm-verified
python3 experiments/v-verifier/run-rcu-thunk.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --lifter .build/v-rcu-df-final/lift \
  --sections-plugin .build/v-rcu-machinedeps/sections.so \
  --closure-tool .build/v-assembly-closure/closure-tool \
  --out results/v-rcu-df-source-verified-20261007
```

LLVM 18.1.3; source `2d3e88d9fb7725029ffa85e56a6374b204d77a57`;
source IR SHA256 `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.
Execution image SHA256 `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`,
Linux `7.1.8-00303-g48cdc9785170`; verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Final compiler SHA256 `dfe83f36d514cd0b4b31ebb94dd934e64782a6b499b0c14cde2a8b3976a10b73`;
fixture object SHA256 `b3060c082e3e3c7b816ab5124d050d85ec030805f506da1e5659c192c4a33f51`.
Raw output retains source/compiler snapshots, all failures, commands, objects,
guest logs and the full stock-verifier log under `results/`.
All seven attempt archives have every payload read back and compared in
`results/v-rcu-df-archive-readback-20261007.json`. Final verification archives:

| Archive under `results/` | SHA256 | Files |
| --- | --- | ---: |
| `v-rcu-df-20261007.tar.gz` | `3ed8848fde23f1685fd165e2f9e39c2f43d2e207296e8fcf5adcc5e9b8b9fb68` | 1,559 |
| `v-rcu-df-source-verified-20261007.tar.gz` | `eaa07be33c40ad2f9120d4422385f1b6cb1b5b9d7003e0ae63f8f4e770e61625` | 45 |
| `v-df-calls-kvm-verified-20261007.tar.gz` | `c22d53c3f2b27a221338659c4fa8316bcf7ee1f8e59bd5e96aa847cc1bf39d4d` | 40 |

<a id="type-closure-rcu-fences"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-RCU-FENCES.md`

<a id="type-closure-rcu-fences-full-rcu-barriers-and-ordered-counters-2026-10-07"></a>
# Full RCU barriers and ordered counters, 2026-10-07

The compiler now lowers the full barriers used by the smaller SRCU read-side
pair. Its complete original two-body group still stops at **two GS-relative
counter increments**; it has no scheduler or hidden assembly callees.
The requested read-side pilot is not completed.

The same lowering admits the complete original `rcu_segcblist_init` and
`rcu_segcblist_add_len` group with both source exports retained as named
subprograms. **2,048 paired returns and forty-word states have zero
differences** in separate four-vCPU native and eBPF KVM guests. The exact
object also passes canonical stock admission and the unchanged source/body/
execution join. This adds two confirmed configured-source functions and
2,048 confirmed pairs: **V totals 25 accepted/running, eight traced, 44,096
paired cases**. Neither function is in the canonical BusyBox trace.
This is an ordered scalar-field and source-constructor result, not an RCU
read-side, callback execution, grace-period or reclamation result.

<a id="type-closure-rcu-fences-compiler-lowering"></a>
## Compiler lowering

`tools/componentizer/idioms/hardware_fences.cpp` supplies two generic passes.
`ebpfos-hardware-fences` uses LLVM MC opcodes and operands, together with the
LLVM constraints, to recognize a full x86 `mfence` or Linux's
`lock addl $0,-4(%rsp)` scratch-stack barrier. The latter changes no bits
and returns no flags or address. Both become system-scope sequentially
consistent LLVM fences. Register outputs, unknown clobbers, extra
instructions, different accesses and nonzero adds remain original assembly.
In particular, `lfence` and `sfence` are not treated as full barriers;
`lfence`'s execution/speculation semantics are not supplied by an exchange.

LLVM 18.1.3's BPF backend cannot select a plain LLVM fence. After all IR
optimization, `ebpfos-bpf-fences` implements each system SC fence with one
sequentially consistent exchange of zero into an initialized, aligned,
uncaptured four-byte stack word. Empty memory-clobber assembly on both sides
preserves the compiler ordering through instruction selection. The scratch
word is private compiler storage; it grants no authority over another field.
The stock verifier checks its initialization and bounds under the normal
stack and instruction limits. No native function, verifier exception,
kernel change or post-codegen rewriting is introduced.

The emitted instruction is `BPF_STX | BPF_ATOMIC | BPF_W` with
`BPF_XCHG` (`0xc3`, immediate `0xe1`). The exchange retains the fetching
opcode even when its result is unused. A dead-result add can instead emit
a non-fetching add, whose JIT ordering differs on other architectures.
The selected x86 JIT's memory exchange is implicitly locked and provides
the full hardware barrier; the empty clobbers preserve full compiler
ordering. This is a late target-emission rule, not a claim that an arbitrary
SC fence can be replaced by a private C++ atomic before optimization.
Cross-architecture JIT ordering is not tested by this x86 pilot.

The passes remove incompatible `nosync` attributes and conservatively widen
memory effects on changed functions, their call sites and transitive callers.
Unknown indirect callers are conservative when an affected function's address
escapes. Other source accesses, widths, ordering, signatures and BTF layouts
are preserved. Weaker and single-thread fences remain explicit.

<a id="type-closure-rcu-fences-original-source-closure-and-owned-inputs"></a>
## Original source closure and owned inputs

The original group has two leaf bodies, no source storage, no external or
indirect calls and two full-barrier assembly statements. The frozen BTF
supplies the full **120-byte `rcu_segcblist`** layout. The test driver owns
one 136-byte map-backed allocation containing that list and two guards.
`rcu_segcblist_init` constructs its head, four self-addressed tails, segment
lengths, total length and flags. `rcu_segcblist_add_len` constructs the
initial count and applies two opposite deltas, followed by source reinitialization.
The driver does not directly seed those fields.

The two groups reverse the signed delta order. Seeds produce initial counts
0..255 and delta magnitudes 1..32, including defined negative intermediate
counts; no signed overflow occurs. The export permits signed length changes
and can intentionally disagree with callback population. No callbacks are
created, queued or invoked. Counts, head/tail identities, segment lengths,
flags, unchanged GP words, trailing padding and guards are observed through
actual volatile loads. Pointer reloads are used only to format identities;
they are never dereferenced or made into access capabilities.

The named source exports remain direct callees. Canonical admission records
all four bodies: the entry, fixture and both Linux exports. Both stock loads
process **361 instructions**, maximum zero accumulated states per instruction,
21 total/peak states, at the unchanged **1,000,000** limit. Paired scalar/state
tests check effects but do not prove every concurrent schedule; the barrier
argument rests on compiler clobbers and the full-order target opcode. The
source/body/execution join and byte-identical frozen-BTF extraction replay
both succeed unchanged.

<a id="type-closure-rcu-fences-smaller-read-side-selection-and-controls"></a>
## Smaller read-side selection and controls

Original `__srcu_read_lock` and `__srcu_read_unlock` have two bodies, no source
storage, four assembly sites and no machine callees. Native original-IR
emission independently has no external symbols. BTF layouts are
`srcu_struct` 32 bytes, `srcu_data` 384 bytes and `srcu_ctr` 16 bytes; the
`percpu` tags remain. Both full barriers now become LLVM fences. Only the
two GS-relative `incq` statements prevent BPF emission. This smaller SRCU
flavor avoids the ordinary RCU selection's scheduler dependency without
discarding any source call or reader update.

Those statements still need genuine current-CPU storage from compiled owner
and runtime context. A static SRCU domain's source initializers establish its
domain pointers, but do not implement that context mapping. No synthetic
private counter or native RCU wrapper is used. No SRCU driver, admission or
execution is claimed; protected-pointer lifetime and the owner/context
construction closure remain open. The ordinary read-side attempt and
user-memory transfer attempt remain incomplete.

Compiler regression compares original x86 assembly with the lowered target
IR on **200,000 host inputs with zero state or return differences**. Eleven
unsupported assembly forms and four weaker/single-thread fences stay
explicit; repeat passes are idempotent. A plain-fence BPF code-generation
control retains LLVM's raw rejection. LLVM 18's disassembler prints the
exchange as `<unknown>`; its raw output is preserved, and the test reads
the unchanged instruction bytes to confirm both `0xc3`/`0xe1` exchanges.
These host checks add no KVM cases or ordering proof.

<a id="type-closure-rcu-fences-reproduction-and-evidence"></a>
## Reproduction and evidence

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --results results/v-rcu-ordered-count-barriers-20261007 \
  --build .build/v-rcu-ordered-count-barriers \
  --fixture rcu-ordered-count --retain-members --hardware-fences \
  --btf /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
python3 experiments/v-verifier/run-type-contract-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --out results/v-srcu-read-side-fences-20261007 \
  --build .build/v-srcu-read-side-fences --fixture srcu-read-side
python3 tools/componentizer/idioms/test_hardware_fences.py \
  --plugin .build/v-rcu-ordered-count-barriers/hardware_fences.so \
  --out results/v-hardware-fences-readonly-unit-20261007
```

Linux source `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3.
Source IR SHA256 `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
raw BTF `2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
Execution image Linux `7.1.8-00303-g48cdc9785170`, SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
retained verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Canonical admission image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Exact object SHA256
`8fddba9ebd8490a369653ae9f98027ca2bdc865611ca65f72500e44e810683b2`.

Raw runs retain original source, final IR, objects, producer versions, commands,
all guest outputs, stock logs, failed SRCU compilation, host tests and the
successful unchanged join. The earlier 2,048-case exchange-only candidate
is retained separately and superseded after explicit compiler clobbers were
added; these overlapping inputs are counted once through the final run.

| Archive under `results/` | Payloads | SHA256 |
| --- | ---: | --- |
| `v-rcu-ordered-count-20261007.tar.gz` | 54 | `94657eb6963d576d66b41c3c27273b1868ab362cd4dc20fab855ff9ccef9f081` |
| `v-rcu-ordered-count-barriers-20261007.tar.gz` | 55 | `7f139f425c608a00c862b8bc8c73fe329cb738efdca92c7abd480c51bffc3e95` |
| `v-rcu-ordered-count-canonical-20261007.tar.gz` | 9 | `45434816f6ac355d59411e2f6cea709ba77c978f882e50b7e7373385f71ff110` |
| `v-srcu-read-side-fences-20261007.tar.gz` | 42 | `8c9798518920cba177f1c97d90518949b8995374ffbf300bbc794cc4938e3788` |
| `v-hardware-fences-readonly-unit-20261007.tar.gz` | 32 | `fe3cbb02bd7c542e342fd05091aaf9b13bed7979bf160008c5ddd73e42edbe90` |
| `v-rcu-ordered-count-btf-recheck-20261007.tar.gz` | 11 | `222b488a7610bfd59e4edd7ac9537d300039339d06939b03333a457f17933fd4` |

Every payload was read back and compared with its raw file. The readback
record is `results/v-rcu-fences-archives-20261007.json`; the successful join
is `results/v-rcu-ordered-count-join-20261007.json`.

<a id="type-closure-rcu-fences-srcu-input-construction-dependency-audit"></a>
## SRCU input-construction dependency audit

The reader pair alone is not the input-construction closure. The existing
C++ source-contract audit walks original configured IR with roots
`init_srcu_struct`, `__srcu_read_lock`, `__srcu_read_unlock`. Its conservative
source/storage/address-reference expansion has **5,065 defined functions,
221 declarations, 1,052 unresolved indirect sites, 6,121 referenced storage
objects and 11,744 assembly sites**. This is a dependency inventory, not a
minimal or complete machine-callee graph: indirect targets and hidden
assembly dependencies still need resolution. No compilation or admission of
that expansion is claimed.

The static `console_srcu` domain retains its original initializer and two
associated source storage definitions. Its `srcu_data` is zero-initialized
in `.data..percpu`; the domain's two counter pointers refer to that object.
Its usage object's delayed-work timer retains `delayed_work_timer_fn`.
The separate inventory rooted at that callback and both reader exports has
**5,064 defined functions**, with the same declaration, indirect-site, storage
and assembly counts. Static initialization thus does not by itself provide
a small closed owner or a current-CPU instance capability. Neither the timer
binding nor the per-CPU mapping is discarded to manufacture a driver.

Raw commands, inventories, the original static initializer projection and
pinned source headers are in `results/v-srcu-owner-audit-20261007.tar.gz`;
SHA256 `20e6e406ab52526596832b1ef4bc592034c24e9e450e075581a8741afb022793`. All **17 payloads** were read back and compared
with their raw files. These are read-only diagnostics: **zero new admissions
and zero KVM pairs**. Totals above are unchanged.

<a id="type-closure-rcu-read-side"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-RCU-READ-SIDE.md`

<a id="type-closure-rcu-read-side-rcu-read-side-compiler-attempt-2026-10-07"></a>
# RCU read-side compiler attempt, 2026-10-07

**This is not a completed closure pilot.** Original-source selection succeeds,
but compilation stops before BPF code generation, stock admission or KVM
execution. Zero functions are newly admitted and zero paired cases run.
The full-window pointer-offset fix is separately completed in
[its report](#type-closure-dynptr-access).

<a id="type-closure-rcu-read-side-selected-source-and-actual-closure"></a>
## Selected source and actual closure

The smallest selected enter/read/exit group is `bpf_rcu_read_lock`,
`get_task_cred`, `bpf_rcu_read_unlock` in canonical Linux
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`. The LLVM graph has three bodies,
one defined CPU-local storage object (`__preempt_count`) and twelve assembly
sites. Matching frozen BTF supplies the 2,368-byte task and 136-byte cred
layouts. These small IR counts do not establish a small complete callee
closure, and no fixture-created credential is claimed as an owner export.

The compiler diagnostics now print every unsupported source instruction and
its containing function before stopping. The first attempt left eight of twelve sites:
four GS-relative preemption-count updates, two assembly scheduler calls,
one LOCK compare/exchange statement with `.smp_locks` metadata and one `ud2`
trap. Four empty compiler barriers lowered. All unsupported statements retain
their original operands, constraints and source information. No unsupported
body is emitted as BPF.

Native original-IR code generation independently confirms two live
`R_X86_64_PLT32 preempt_schedule_thunk` relocations. The thunk is absent from
the selected IR's C-level direct-call graph. The pinned assembly body saves
registers and calls `preempt_schedule`; the unlock path therefore has a real
scheduler dependency. Native code generation here is a diagnostic: its
object is neither linked to a replacement service nor executed as an oracle.
Discarding this call based only on a private fixture's expected counter
would not compile the source's complete callee closure.

<a id="type-closure-rcu-read-side-outstanding-compiler-contracts"></a>
## Outstanding compiler contracts

GS-relative instructions need a real current-CPU storage contract. The
existing lifter deliberately retains them because it cannot obtain that
pointer. Replacing the counter with synthetic fixture state would not prove
the source read-side implementation. Machine-code thunk/callee extraction,
and trap handling remain required. The atomic statement now lowers in the
correct section-before-MC pipeline, as described below.

Separately, a compiled direct call named `bpf_rcu_read_lock` does not establish
the stock verifier's RCU state. Stock scope changes are keyed to special kfunc
IDs. Tag retention and ordinary private allocation bounds do not supply the
source lifetime/publication/reclamation contract. An opaque native RCU
wrapper or renamed call would leave that obligation open.

The attempted pilot consequently has no admitted driver, owner-constructor
closure, protected-pointer execution, reference escape or reclamation result.
This is a compiler failure, not a verifier rejection; class (a)/(b)/(c) counts
are not remeasured. V remains **23 admitted/running functions, eight traced,
42,048 paired cases**. RCU closure coverage remains zero.

<a id="type-closure-rcu-read-side-reproduction-and-evidence"></a>
## Reproduction and evidence

```sh
python3 experiments/v-verifier/run-type-contract-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --out results/v-rcu-read-side-closure-20261007 \
  --build .build/v-contract-closures --fixture rcu-read-side
```

LLVM 18.1.3; source IR SHA
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
frozen BTF SHA
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
Raw archive: `results/v-rcu-read-side-closure-20261007.tar.gz`; SHA `82702fb0c9bfcb7cae931833fa9d91cd41861660b26f51aeacd2a137faf4c093`;
**30 payloads read back and compared**. It retains exact commands and
return codes, original IR, every compiler failure, native diagnostics,
pinned thunk source, closure graph, type layouts and tool sources.
The diagnostic pass produces byte-identical lowered IR for the previously
executed full-window dynptr closure. No verifier/kernel change is made.

<a id="type-closure-rcu-read-side-section-before-mc-retry"></a>
## Section-before-MC retry

The pilot had skipped the existing production `u-section-conventions` pass.
Running it before MC interprets the source `.smp_locks` record while retaining
`lock cmpxchgq`. The existing instruction lifter then emits one LLVM
sequentially consistent compare-and-swap, with both the old 64-bit value and
the eight-bit success flag. This repairs the pilot's compiler ordering; no
new atomic operation, function replacement or native import is added.

The complete original three-body selection is retried with this ordering.
**Seven unsupported sites remain**: four GS updates, two scheduler calls
and the trap. Compilation still stops before BPF emission. The original
assembly dependency census now accompanies the C graph and explicitly
records `get_task_cred -> preempt_schedule_thunk` and
`bpf_rcu_read_unlock -> preempt_schedule_thunk` before section lowering.
Native code generation independently retains those dependencies.

Host regression compares original x86 assembly with the lowered IR on
**600,000 atomic inputs with zero differences**, including the exact
aggregate-result metadata shape in `get_task_cred`, both integer widths,
success/failure and old-value returns. All six forms generate BPF. Different
read/write addresses and an unknown clobber remain unsupported and prevent
output. These are compiler diagnostics, with no stock admission or KVM
execution claim. Raw commands, original/section IR, failures and test output
are retained in `results/v-rcu-section-closure-20261007/` and
`results/v-rcu-section-pipeline-tests-20261007/` (or their matching archives).
Coverage and paired KVM totals remain unchanged.

<a id="type-closure-rcu-storage"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-RCU-STORAGE.md`

<a id="type-closure-rcu-storage-linker-reserved-storage-compiler-prerequisite-2026-10-07"></a>
# Linker-reserved storage compiler prerequisite, 2026-10-07

The compiler now retains an explicit, zero-filled linker reservation as
ordinary owned LLVM storage and replaces matching source aliases with byte
views of that allocation. In the original RCU source retry,
`__top_init_kernel_stack` becomes the view at byte 16,216 of the source's
16,384-byte reservation. Whole-source dependency selection gets past that
missing symbol and stops at **`init_top_pgt`**, an assembly-defined page-table
object whose initializer is still absent from LLVM.

**The RCU read-side pilot is incomplete.** No Linux function is newly admitted
or executed. The storage compiler fixture passes **2,048 paired four-vCPU
KVM cases**, with zero return or forty-word state differences. Confirmed lane
totals remain **25 accepted/running functions, eight traced, 44,096 paired
cases**. The adjusted-view bound fix is complete; user-memory transfers still
follow the unfinished read-side pilot.

<a id="type-closure-rcu-storage-compiler-behavior-and-scope"></a>
## Compiler behavior and scope

The C++ compiler reads final ELF symbols and the actual linker map. A
location-counter increment supplies an allocation extent; an address-shaped
symbol alone supplies none. The allocation must be inside writable allocated
data, contain no existing ELF object or defined LLVM storage, and have zero
contents or zero-initialized NOBITS semantics. Pending relocations disqualify
it: zero file bytes alone do not establish the loaded initializer. The
compiler allocates source bytes, rather than importing a native runtime
object or its address.

Every selected alias must fit the reservation, including its declared type
and native symbol extent. All aliases share the same allocation. One-past
views retain their offset and supply no readable bytes beyond the allocation.
Alignment padding is not an independent owner. A zero-sized section-start
declaration is not rebound to a smaller unrelated reservation. Ambiguous
reservations or symbols stay unresolved. The rule currently handles declared
alignments through eight bytes; it does not manufacture stronger alignment
from the native address. LLVM verification checks the resulting module.

The geometry comes from the compiler's linker inputs, not a function-name
case, replacement body, native import, verifier modification, budget increase
or post-codegen rewrite. Pointer fields, CPU selection, lifetime and machine
context remain separate compiler obligations. This rule supplies no RCU scope
or current-CPU capability.

<a id="type-closure-rcu-storage-original-linux-retry"></a>
## Original Linux retry

The source linker macro reserves the initial stack after its own alignment
statement. The architecture script defines the frame pointer view as the end
minus 168 bytes. The ELF confirms that reservation is zero-filled. The tool
retains only `__top_init_kernel_stack` in this retry. It preserves the original
C definitions, initializers and scheduler-thunk body; the actual failure is:

```text
LLVM ERROR: external storage dependency: init_top_pgt
```

`init_stack` remains an external `[2048 x i64]` declaration with alignment 16,
outside this rule's alignment contract. The all-source direction-flag control
also remains rejected. These failures precede stock admission. No CPU instance,
aligned hardware stack, page-table owner, scheduler execution, RCU lifetime
domain or owner-constructor closure is claimed complete.

Earlier attempts are retained and excluded. The first full-source attempt
stopped on duplicate local ELF names; the corrected compiler keeps those
symbols ambiguous without blocking unrelated allocations. An early rule also
selected alignment padding and a section boundary; the final rule retains
them unresolved. A borrowed LLVM name corrupted the early JSON diagnostic
after its declaration was erased; the report now owns its strings. The
relocation control caught treating ELF's null target section as ordinary
nonallocated debug data; dynamic relocations now disqualify their actual
target region. No failed attempt contributes execution or Linux coverage.

<a id="type-closure-rcu-storage-verification"></a>
## Verification

The host diagnostic compares original linker-created storage with compiler
output on **10,000 constructor/update/read inputs**, zero differences. Nine
controls retain absent, ambiguous or insufficient reservations, alignment
padding, section-start views, unsupported alignment, nonzero fills, existing
objects and pending relocations. The last two edited ELFs are structural
failed controls and are never executed.

The KVM fixture constructs all sixteen bytes through its own `region_reset`
export, writes through the interior alias with `region_put`, and reads through
both views. It observes every byte before and after the update and the
allocation's extent. Native execution uses the original C and linker script
in a separate guest. The compiled closure retains the constructor, update,
two reads and driver as five loaded bodies; ordinary optimization folds the
pure extent query to the same sixteen-byte result. The whole object passes
the unchanged stock verifier: **331 processed instructions at the 1,000,000
limit**, nineteen total/peak states, five JIT subprograms and 1,555 JIT bytes.
All 2,048 returns and full forty-word states agree. This compiler fixture is
neither a Linux stack nor an RCU implementation.

<a id="type-closure-rcu-storage-reproduction-and-raw-output"></a>
## Reproduction and raw output

```sh
clang++-18 tools/componentizer/idioms/linker_storage.cpp \
  -o .build/v-linker-storage/lower-verified-fixed \
  $(llvm-config-18 --cxxflags --ldflags --libs core irreader bitwriter \
    object support --system-libs) -std=c++17 -O2
python3 tools/componentizer/idioms/test_linker_storage.py \
  --lower .build/v-linker-storage/lower-verified-fixed \
  --out results/v-linker-storage-20261007/verified-final-unit
python3 experiments/v-verifier/run-linker-storage.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage \
  --lower .build/v-linker-storage/lower-verified-fixed \
  --abi-plugin .build/v-rcu-ordered-count-machinedeps/abi_debug.so \
  --closure-tool .build/v-assembly-closure/closure-tool \
  --out results/v-linker-storage-kvm-verified-20261007 \
  --build .build/v-linker-storage-kvm-verified
python3 experiments/v-verifier/run-rcu-thunk.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --lifter .build/v-rcu-df-final/lift \
  --lifter-sources results/v-rcu-df-20261007/compiler-final \
  --sections-plugin .build/v-rcu-machinedeps/sections.so \
  --closure-tool .build/v-assembly-closure/closure-tool \
  --linker-storage .build/v-linker-storage/lower-verified-fixed \
  --out results/v-rcu-linker-storage-verified-20261007
```

LLVM 18.1.3; source `2d3e88d9fb7725029ffa85e56a6374b204d77a57`;
source IR SHA256 `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.
Execution image SHA256 `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`,
Linux `7.1.8-00303-g48cdc9785170`; verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Final compiler SHA256 `f2fe738dc0478012f7c383d784d6515bcc399f8d6cc383bb69fd7854c8d6badf`;
fixture object SHA256 `05c5d624407903e0991990b842e1ac22b3d078174ca21408e909d89d83d776b9`.
Raw directories retain final source/compiler snapshots, exploratory failures,
commands, original and lowered objects, guest output and the full stock log.
The actual prebuilt direction compiler is retained in the source retry's
`frozen-direction-compiler/`; its working-tree headers changed concurrently.
The orchestrator can now copy the supplied prebuilt source directory directly.

Each experiments was read back and every payload hash compared with its expanded
directory. `results/v-linker-storage-archive-readback-20261007.json` records
the comparisons, including the excluded exploratory runs. Final evidence:

| Archive under `results/` | Files | SHA256 |
|---|---:|---|
| `v-linker-storage-20261007.tar.gz` | 281 | `e7988bd068453494bed6c13fcfc560474ac4bbcd847740c38348d5746fcba838` |
| `v-linker-storage-kvm-verified-20261007.tar.gz` | 35 | `735a32421723730c8a1c982a8c017b4f98ff4a2dac1462941ee0c0c35150c964` |
| `v-rcu-linker-storage-verified-20261007.tar.gz` | 70 | `3733049f4350f49511a1a25ee839fb188bc8165d4c7ece833fb6820f86a7cc04` |

<a id="type-closure-records"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-RECORDS.md`

<a id="type-closure-records-record-cursorcopy-closures-2026-10-07"></a>
# Record cursor/copy closures, 2026-10-07

`rb_iter_head_event` passes with its original `rb_event_length` callee:
**one new configured-image function admitted and running, 1,024 paired
returns and forty-word post-states, zero differences**. Both source bodies
remain direct BPF subprograms. Exact-object canonical stock admission and
M2's source/body/execution evidence join succeed. The callee was already
counted; this adds one function. Neither candidate root is BusyBox-traced.

`rb_validate_buffer` compiles with the same original decoder but fails stock
admission at the record cursor's alignment. Its separate native oracle
completes 1,024 cases; there is no paired execution or accepted gain. This
is an outstanding range/alignment obligation, class (b), rather than missing
BTF or an invalid BPF instruction form.

<a id="type-closure-records-source-and-caller-contracts"></a>
## Source and caller contracts

The pinned original IR is Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57`,
LLVM 18.1.3. Recursive extraction and the C++ closure audit retain every
source callee, with no imported globals or unresolved indirect calls. The
iterator's complete final graph contains the eBPF entry, fixture constructor,
`rb_iter_head_event` and `rb_event_length`. The validator has the analogous
four-body graph. No source algorithm is reproduced in the fixture.

Fixture declarations come through libbpf's C BTF API from the pinned raw BTF,
SHA256 `2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The changed shared ELF is recorded but not used for type generation or
re-pinned. Source layouts are a 16-byte page header with a flexible tail,
64-byte page descriptor, 96-byte iterator and four-byte event header.

The driver constructs private whole source objects. These selected reader
closures have no construction export to invoke. The iterator receives a real
96-byte initialized source tail and a persistent 64-byte test-owned output
buffer. The latter is ordinary BPF data-map storage, not a native subsystem
import; the separate native oracle uses its own static buffer. Private source
objects remain stack-backed, including their actual typed pointer fields.
Pointer results compare NULL, output identity, or unexpected identity.

The 1,024 inputs cover all 32 event tags, both delta-zero/one cases, four
aligned cursor positions and four profiles: normal, cached result, insufficient
output capacity, and a stale page stamp. There are 256 cache hits, 88 successful
copies and 680 resets. Successful copy lengths are 4, 8, 12, 16, 20, 24, 28 and
32 bytes; stale-stamp resets also preserve the bytes already copied before
reset. No unexpected result identity occurs.

Every row compares all iterator fields, normalized pointer identities, source
timestamp/commit, all 96 source-tail bytes and all 64 output bytes, plus fixture
link/descriptor metadata. There is no digest or shortened scalar result.
The source's capacity, commit, timestamp and reset checks remain unchanged.
The `cpu_buffer` field is NULL and unused: this is not a per-CPU pilot.

<a id="type-closure-records-visible-compiler-form"></a>
## Visible compiler form

The optional C++ LLVM pass
[`memory_loops.cpp`](../../tools/componentizer/idioms/memory_loops.cpp)
uses LLVM's `expandMemCpyAsLoop` utility for dynamic nonvolatile memcpy.
Baseline TTI selects scalar byte transfers, avoiding the source x86 TTI's
possible vector operations. The original destination, source and length are
unchanged. Zero length copies zero bytes; nonoverlap remains the intrinsic's
precondition. No cap, runtime admission check, opaque service or source branch
is introduced. Every load, store and loop backedge is verified. Volatile,
atomic and overlapping transfers are outside this prototype.

The C++ assembly lifter recognizes an empty, void, operand-free x86 statement
with only compiler-memory and unused flag clobbers. It preserves the memory
clobber, side effects and call properties and drops only the unused x86 flag
constraints. All three source compiler barriers remain in the final graph.
Nonempty assembly and hardware fences do not use this rule. This x86 fixture
does not prove concurrent producer ordering or another architecture's mapping.

The representation carries actual allocation capabilities through the
source's page/iterator fields and direct calls. BTF describes those layouts;
it does not manufacture bounds or lifetime. Source-private visibility agrees
across LLVM, ELF and BTF; all four bodies retain function records. No trusted
cast, special verifier or ELF/bytecode rewriting is used. Both compiler forms
remain opt-in pilots; broad rollout stays stopped.

<a id="type-closure-records-failed-controls-and-remaining-limits"></a>
## Failed controls and remaining limits

The validator uses a private 64-byte initialized tail and commit profiles
0/4/8/24. Its native returns include 0, 1, 2, 3 and the full-width `-1` error.
After the decoder call, stock state represents the cursor's low bits as
unknown, so the next four-byte header read rejects:

```text
misaligned stack access off (0xffffffffffffffc0; 0x7)+0 size 4
processed 190 insns (limit 1000000) max_states_per_insn 1 total_states 9 peak_states 9
```

The iterator's initial 64-byte source allocation also rejects. The verifier
retains the actual page/output pointer identities and reaches the byte-copy
loop, but cannot relate head/commit/length strongly enough to bound every
source byte inside that allocation:

```text
invalid variable-offset read from stack R0 var_off=(0x0; 0xfffffffffffffff8) off=0 size=1
processed 934 insns (limit 1000000) max_states_per_insn 3 total_states 26 peak_states 26
```

The successful fixture supplies a genuine larger allocation, not a larger
annotation. All added bytes are initialized and compared. It leaves the
source's narrower logical checks unchanged and does **not** establish their
relational proof for the rejected 64-byte context. The stock verifier proves
this caller's actual source/destination bounds. General record validation,
Linux linked-list traversal, live producer publication, concurrent page
replacement/reclamation and independently callable public exports remain
unproven. Shared-field write authority is not established by private fixtures.

<a id="type-closure-records-execution-and-evidence"></a>
## Execution and evidence

Each native and eBPF run uses a separate four-vCPU KVM guest, 3,072 MiB, with
the same logical fixtures. Execution image: Linux
`7.1.8-00303-g48cdc9785170`, SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
stock verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
The successful program processes 1,334 instructions, maximum four states per
instruction, 40 total/peak states; JIT size 1,808 bytes. Limits are unchanged.

Fresh four-vCPU canonical-image admission of the **exact same object**
retains all four function records and reports the same 1,334/40 statistics.
The canonical image does not support this test-run operation; no execution
there is claimed. M2 joins pinned raw-BTF source inputs, complete graphs,
verified bodies and the paired KVM outputs. These are component-closure
tests, not an all-eBPF boot or live-kernel substitution.

Compiler diagnostics additionally compare original and loop-lowered source
natively on the host: 1,024 returns/post-states, zero differences. The assembly
regression reports 12,096 matching host bit-update pairs, with shared, escaped,
unaligned and locked controls rejected. Host tests are not execution evidence.

Compressed untracked evidence; every listed payload was checked:

| Archive under `results/` | Payloads | Bytes | SHA256 |
| --- | ---: | ---: | --- |
| `v-record-validation-2d3e88d-20261007.tar.gz` | 50 | 55,974,728 | `6f70a6dacabee0edcac2ae04d95315513c32991ed67b78c072e9d0f2829e1af0` |
| `v-record-iterator-2d3e88d-20261007.tar.gz` | 62 | 66,931,007 | `d64c098d3454fe833532bedfbb9e9e1b29a05ab95f7d45c87b3070afda54fd16` |
| `v-record-iterator-extent-2d3e88d-20261007.tar.gz` | 65 | 66,120,585 | `31cede61aa81cc64ddda00b405e5129e74dd1732acb1468b56e71bc42abe6862` |
| `v-record-iterator-canonical-admission-2d3e88d-20261007.tar.gz` | 13 | 6,797,690 | `58e4bf284b49b67716d8239ce2efa27a274a1198f4bde8c523626d528756d86f` |

Successful object SHA256:
`63883211867ae0538464bfabeae271b7e8777bb6e0f2047c40b17eb785238045`.
Archives retain source/final IR and graphs, exact declarations, compiler and
fixture snapshots, commands, native/eBPF raw outputs, stock failures and
image identities. Expanded results and unused build intermediates are removed;
one lane build directory is reused.

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --btf /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \
  --fixture record-iterator --retain-members --memory-loops \
  --results results/v-record-iterator-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
# The record-validation fixture retains the unresolved alignment control.
```

**End counts:** one new accepted/running function, **12 distinct V
configured-image accepted/running functions**, seven BusyBox-traced functions
unchanged, 23,360 paired cases. Across these two selected roots, final
classes **(a)/(b)/(c): 0/1/0**. The successful iterator alone is 0/0/0;
its rejected smaller-allocation control is not an additional terminal root.

<a id="type-closure-tags"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-TAGS.md`

<a id="type-closure-tags-tagged-mapping-reader-experiment-2026-10-07"></a>
# Tagged mapping reader experiment, 2026-10-07

`folio_anon_vma` and `folio_mapping` now have complete typed closure proofs:
**2 admitted / 2 running, 64 paired cases, zero differences**, in separate
four-vCPU KVM guests. Both original source bodies are retained and executed,
with no native import or unresolved callee. The exact object also passes
stock admission on the canonical image with all six BTF function records.
These are configured-image leaves **outside the BusyBox trace**; traced
coverage increases by zero. Shared tagged publication is not proved.

<a id="type-closure-tags-source-form-and-fixtures"></a>
## Source form and fixtures

`kernel/mm/util.c` preserves the actual source algorithms. The anonymous
reader checks `(mapping & 3) == 1`, subtracts one and returns the selected
pointer. The file-mapping reader tests the source slab discriminator, then
returns the mapping only when its two low bits are zero. Swap is disabled in
this source configuration; no swap callee is silently omitted.

Exact source BTF describes a 256-byte folio, 88-byte anonymous mapping and
152-byte file mapping. The eBPF driver constructs the whole folio and writes
its actual mapping field. Initially the targets were private stack objects;
the final fixture uses typed persistent objects in ordinary BPF data-map
storage. The native driver uses real static objects separately. These are
test-owned objects, not imports from a running Linux subsystem. Both source
closures are readers, so there is no owner-construction export to call.

Each reader receives all four tag values, a live target or a zero base, and
four high-byte page-type profiles, including both slab outcomes. Results
compare NULL or fixture target identity; unexpected non-NULL identity is a
separate result. No unrelated physical addresses or shortened digests are
compared. Reserved flag combinations and zero-base encodings are format
diagnostics, not claims about a live producer's published folios. The test
does not establish allocation, publication, reclamation or concurrent MM
lifetime. Source branches and field layouts remain unchanged.

<a id="type-closure-tags-generic-compiler-prototype-and-soundness"></a>
## Generic compiler prototype and soundness

The optional C++ LLVM pass is
[`pointer_low_bits.cpp`](../../tools/componentizer/idioms/pointer_low_bits.cpp),
invoked only with the closure harness's `--pointer-low-bits` pilot option.
The optional `ebpfos-private-tag-facts` module pass, implemented in
[`private_tag_facts.h`](../../tools/componentizer/idioms/private_tag_facts.h),
is selected with `--private-tag-facts`. Both remain experimental.
It uses existing LLVM facts rather than function names or source/IR text:

- For base alignment `A` and scalar tag `0 <= t < A`, base OR tag equals
  base plus the same byte offset. An integral, full-width IR encoding can
  retain its real pointer capability through a GEP.
- For a proper low-bit mask `M < A`, `(base+offset) & M` equals `offset & M`.
  The scalar expression retains GEP scaling, signed index extension,
  constant offsets and modular index-width arithmetic. Pointer bounds and
  lifetime still come from the original allocation and caller.
- BPF's backend can select bitwise OR for an aligned pointer addition. The
  prototype materializes the bounded scalar index through a compiled
  private BPF subprogram whose entire body returns its scalar argument.
  The caller then performs the actual pointer addition. The stock verifier
  follows the exact scalar range and pointer bounds through every body;
  there is no opaque trusted operation or native dependency. No pointer is
  passed to, or returned by, this extra subprogram.

The private-call pass recovers the remaining discriminator relation without
changing encoded fields or asserting new pointer authority. A source leaf
must be private and read-only, use one ordinary pointer load at a constant
argument-relative offset, and inspect the same proper low-bit mask. Every
callee use must be a supported direct call. Every caller must supply an
uncaptured alloca whose field has the same reaching pointer store on every
predecessor path. Unknown aliases, overlapping writes, volatile/atomic
accesses, divergent stores and cycles reject recovery. No function names or
source/IR text are matched.

The store's value must have known scalar low bits: aligned base plus GEP
offset; an integral encoded word; or select/acyclic-PHI alternatives that all
have such facts. The pass emits the equivalent scalar tag at the caller and
appends an unsigned 64-bit argument to the private source leaf. It replaces
only the low-bit projection. The actual pointer load, discriminator branches,
subtraction and pointer result remain source instructions. BTF retains the
original pointer prototype plus the real scalar argument. Public functions,
unknown/address-taken callers, musttail calls, operand bundles and an already
full five-register argument ABI are excluded.

Soundness follows from the unchanged reaching word and the callee's inability
to mutate it: the scalar argument equals the source mask on every supported
execution. Alignment zeros the base tag bits; GEP arithmetic preserves index
width, signed extension, scaling and modular offsets. The nonescaping private
object has no concurrent publisher. Source encoded bytes and pointer kind,
allocation bounds, NULL/immediate alternatives and lifetime are retained.
The stock verifier checks the complete direct-call graph. This is a private
compiled ABI change, not an L1 decoder or runtime admission check.

For `folio_mapping`, the reaching store precedes the slab-profile branches;
all predecessor paths lead back to that same store, and only the disjoint
page-type field can change. An initial same-block rule recovers only
`folio_anon_vma` and the combined object still rejects at the other source
mask. The CFG rule recovers both actual reader sites at offset 24, mask 3.
Unknown storage and public or shared encoded-pointer protocols remain
unsupported. Publication, reference acquisition, reclamation, arbitrary
scalar-to-pointer authority and pointer dereference exports are not proved.
Performance of the extra scalar call/argument is unmeasured; no broad rollout
or claim that the whole tagged idiom is handled is made.

Compiler units compare **63 host cases / 567 scalar results, zero
differences**, including negative GEP indices and typed element scaling.
Two local masks and one encoder are recovered; one tag addition is
materialized. Six unsupported controls remain unchanged: unknown or
insufficient base alignment, a non-tag mask, an unknown loaded pointer,
unknown encoder alignment and an unbounded encoder tag. Reapplying the pass
changes nothing. These are host compiler tests, not kernel closure proofs.
The private-call units add **254 host cases / 762 scalar results, zero
differences**: select, PHI and CFG reaching-store inputs, including negative
offsets and zero-base alternatives. Twelve unsupported reader controls stay
unrecovered (public, captured, volatile, atomic, overlapping store, unknown
producer, alias uncertainty, divergent stores, mixed known/unknown callers,
cycles, operand bundles and full BPF argument ABI). Reapplication is inert.

<a id="type-closure-tags-earlier-stock-boundaries"></a>
## Earlier stock boundaries

The stack-backed control stops at a producer's emitted pointer OR:

```text
14: (4f) r2 |= r3
R2 bitwise operator |= on pointer prohibited
processed 12 insns (limit 1000000)
```

The first local IR recovery changes no real site: the problematic OR appears
during instruction selection, and the readers' loaded-pointer masks lack
producer facts. A discarded prototype returned the computed pointer from
an extra compiled subprogram. Stock admission followed its addition but
rejected `cannot return stack pointer to the caller`. That pointer-returning
prototype is retained only in a historical result archive; the current
pass uses the scalar-only subprogram.

With persistent typed targets, the baseline reaches the actual file-mapping
reader. The verifier retains its data-map pointer through the caller's
folio stack slot, then rejects the source mask:

```text
80: (79) r0 = *(u64 *)(r1 +24)
82: (57) r1 &= 3
R1 bitwise operator &= on pointer prohibited
processed 218 insns (limit 1000000)
```

The earlier scalar-only candidate materialized both fixture tag additions;
the original source masks remained unrecovered. Its complete object
rejected at the same source mask, now instruction 87: **190 processed
instructions, maximum four states per instruction, 17 total / 16 peak
states**, unchanged 1,000,000 limit. The log preserves the mapping's
`map_value` kind and bounded zero-to-three offset through the stack field
and direct Linux call. Both native logs have the same 64 outputs (four
non-NULL anonymous identities and two non-NULL file identities). There is
no BPF reader output to compare because load failed.

<a id="type-closure-tags-typed-admission-and-the-observed-btf-failure"></a>
## Typed admission and the observed BTF failure

The first cross-call CFG candidate produced 64 matching outputs, but libbpf
had discarded rejected optional BTF before loading it. A fresh canonical
body census reported `missing function info count=0`. **That execution is
not counted as a typed closure proof.** Retained raw summaries in its early
experiments describe bytecode admission; the function-record audit supersedes
that interpretation. This was caught before the step was committed.

A separate diagnostic preserves the exact BTF rejection:

```text
[14] FUNC __ebpfos_pointer_offset_index type_id=12 Invalid arg#1
CLOSURE_MISSING_BTF btf_id=0 function_records=0
```

The scalar index helper's parameter lacked a retained debug description.
The C++ pass now creates the real named parameter at helper IR generation;
the new private tag argument is also explicitly retained. The final source
object has **byte-identical `.text` and `syscall` sections** to the rejected
BTF control; only type/debug metadata is corrected. No ELF or bytecode
rewriting is used. The runner now rejects a load lacking `btf_id` or function
records, and uses separate BTF/program log buffers so a BTF failure cannot
be overwritten by the later program log. These checks catch this observed
measurement bug; verifier rules are unchanged.

The final object loads with BTF and all six compiled bodies: entry,
`anon_fixture`, `mapping_fixture`, scalar index helper, and both original
source readers. Its stock verifier processes **317 instructions**, maximum
three states per instruction, **28 total / 28 peak states**, unchanged
1,000,000 limit. The JIT reports 891 bytes. Both separate four-vCPU guests
complete: **64 matched outputs**, four non-NULL anonymous identities and
two file identities; no unexpected identity is returned. These bounded
fixture cases are not a proof of live MM publication or concurrent lifetime.

<a id="type-closure-tags-canonical-load-and-selected-source-identity-join-succeeded"></a>
## Canonical load and selected-source identity join succeeded

The exact object also loads with all six function records in four-vCPU KVM
on the pinned canonical image: **317 processed instructions, 28 total / peak
states**, JIT 867 bytes. Execution comparisons above use the separately
identified test bed; no canonical-image test-run claim is made.

The initial join rejected the changed shared `vmlinux`: expected ELF SHA256
`c422a0f6e274487378442e809df3cb4e5798f1f3aa2ceddaa4edd4840e9b6b9b`,
observed `ebbb08d17f531b88dcb3432e55c9f4615a7faeac5b2505a75af45717b15fb29b`.
Its `.BTF` also differs from the saved raw BTF. That failure remains archived;
the changed ELF is not re-pinned and is not treated as the full source identity.

M2 added a selected-source recheck in `fb886038`. It rebuilds the archived
C++ LLVM/libbpf extractor, extracts the same roots from the pinned original
IR, and regenerates the same closure and fixture declarations from pinned
raw BTF. This lane reproduced that audit: **closure bitcode, source graph and
complete type header match byte for byte**. IR, image, config and raw BTF
retain their recorded hashes. The recheck establishes exactly the selected
source bodies and declarations; it makes no claim about unrelated changed
ELF contents. Stock verifier semantics and limits remain unchanged.

The successful audit joins both tagged readers. All **11 V configured-image
roots are now identity-joined**, including seven BusyBox-traced roots. The
tagged pair adds zero traced coverage. This audit reuses the exact object and
separate four-vCPU execution evidence above; **no new KVM run** is claimed.
Its source snapshots, commands, rebuilt projections and outcome are saved in
`results/v-tagged-source-join-20261007.tar.gz` (16 checked payloads,
20,661,915 bytes; SHA256
`7671df12b318691981bdad3fb2a15b5001ae8b0620a449ee2b8169493e1101dd`).

<a id="type-closure-tags-execution-identity-evidence-and-reproduction"></a>
## Execution identity, evidence and reproduction

Every reader experiment uses real four-vCPU KVM with separate native and
BPF guests, 3,072 MiB each. Source is Linux
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3. The execution bed
is separately identified Linux `7.1.8-00303-g48cdc9785170`, GCC 13.3.0 /
GNU ld 2.42, image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
The actual stock verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Limits and checker are unchanged. Native and final BPF guests report status
zero; earlier rejections and missing-BTF audits report status one. These are
ordinary syscall closure tests, not an all-eBPF boot.

Compressed untracked raw evidence, with every listed payload checked:

| Archive under `results/` | Checked payloads | Bytes | SHA256 |
| --- | ---: | ---: | --- |
| `v-tagged-or-control-2d3e88d-20261007.tar.gz` | 52 | 26,132,801 | `45d163c5a384750f6a2518677ec272b5e4dcfa0e46f87106604939a6d4db2b7a` |
| `v-tagged-offset-recovery-2d3e88d-20261007.tar.gz` | 65 | 30,742,966 | `ef46070576bc1f4503ad358f371a90cd2fbfdd5d2b1179a8535139d2a1d1cc5c` |
| `v-tagged-stack-addition-2d3e88d-20261007.tar.gz` | 66 | 30,755,657 | `52e886b1b2d82ef1aba89034acbb5e0647d7cd8b9d05113acda9202503b5323b` |
| `v-tagged-map-or-control-2d3e88d-20261007.tar.gz` | 49 | 26,108,259 | `0bc499edf3a645cfd88915a3f17455ad93ad83801dd269efa798b91b0aee5e1f` |
| `v-tagged-map-recovery-2d3e88d-20261007.tar.gz` | 73 | 30,810,665 | `15225fe33c2233ad48fd7490996119d60ad7ce36747bfe1f46d19ce290cb81d6` |

| `v-tagged-private-facts-2d3e88d-20261007.tar.gz` | 61 | 35,424,072 | `0666b701a70a433fccffeea1ca4ac7011d0219917a841ffda82945b442607047` |
| `v-tagged-private-cfg-2d3e88d-20261007.tar.gz` | 95 | 40,050,390 | `7af07016acc316b1dd98c5e8d10c8b12cf5492c4fb632b5de1f43ac605bca325` |
| `v-tagged-btf-control-admission-2d3e88d-20261007.tar.gz` | 9 | 2,473,744 | `49f323a4ac6304970fd4d77344212a1ce8153d4c5eb95581b0e3eace38919b51` |
| `v-tagged-typed-private-2d3e88d-20261007.tar.gz` | 61 | 35,420,519 | `627ece5bc6ba3d062dfd78e96348bbf1ab0513a83672cfbd232d696825b5b4c0` |
| `v-tagged-btf-diagnostic-2d3e88d-20261007.tar.gz` | 61 | 35,424,148 | `aa55268b123d250a4377590cc0fe5793505fad2ef61eb114ca74e4ea6e13fe09` |
| `v-tagged-complete-btf-2d3e88d-20261007.tar.gz` | 94 | 35,435,035 | `aaa46fbf82e04f997781377d3af98aeff5de8aef73acd96b2030ce0e8d374e1b` |
| `v-tagged-canonical-admission-2d3e88d-20261007.tar.gz` | 17 | 7,087,402 | `6f75382d1af2be613d8d6d73c526be393b4123c29cfbb6e10a88f3b1216e98b6` |

The final complete-BTF experiments retains the successful C++ pass/plugin,
source/final graphs and IR, exact BTF layouts/prototype report, object and
disassembly, source/fixture snapshots, both compiler unit suites, all commands,
separate guest logs, raw stock admission and image/config/compiler identities.
The exact object SHA256 is
`029503bb1549e4598ce63a22353528b940a068eeef96f674b978c1eb4f96cd40`.
Earlier archives are controls or discarded forms: specifically, the private-CFG
archive's bytecode execution lacks retained BTF and is not a typed proof;
the typed-private/diagnostic runs correctly stop before execution. The
canonical audit of that control is retained separately. Expanded directories
and unused build intermediates are removed; one lane build directory remains.

```sh
python3 tools/componentizer/idioms/test_pointer_low_bits.py \
  --results results/v-tagged-units-repeat
python3 tools/componentizer/idioms/test_private_tag_facts.py \
  --results results/v-tagged-private-units-repeat
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --fixture tagged --retain-members --pointer-low-bits --private-tag-facts \
  --results results/v-tagged-readers-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
```

Successful type source-closure totals are now **11 identity-joined configured-image roots,
seven BusyBox-traced roots, 22,336 paired cases**. Tagged-pointer pilots
are **2 admitted / 2 running**, scoped to private read-only aligned producers.
**Final selected-pilot classes (a)/(b)/(c): 0/0/0.** The earlier same-block
combined object had one measured class-(a) rejection. No full BusyBox-cohort
recount or traced gain is inferred from these configured-image pilots.

<a id="type-closure-tree-inlining"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-TREE-INLINING.md`

<a id="type-closure-tree-inlining-ordinary-postorder-closure-inlining-2026-10-07"></a>
# Ordinary postorder closure inlining, 2026-10-07

The complete original `rb_first_postorder` algorithm is admitted and running
inside its owning compiled fixture: **256 paired returns and forty-word
states, zero differences**. The exact object also passes stock admission on
the canonical image. `rb_next_postorder` still rejects at its original
parent/color decoder. The unchanged coverage checker excludes the inlined
first-node root, so **zero new headline source functions** are claimed.

The [expanded topology continuation](#type-closure-tree-topologies)
adds executable volatile parent-word observations. LLVM folded the word
equality flags in this earlier readonly fixture; these archived logical
post-states are not independent dynamic byte-preservation checks. Its return
and normalized-state comparisons and stock admissions remain recorded.

<a id="type-closure-tree-inlining-source-closure-and-verifier-native-form"></a>
## Source closure and verifier-native form

The source/IR pin is `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, canonical
cohort `20261006-2d3e88d9f`, LLVM 18.1.3. Each selected root has one complete
source body, including the frontend-inlined `rb_left_deepest_node`, and no
source globals, assembly or callees. Neither root is BusyBox-traced.

The existing C++ extractor and libbpf C API generate unchanged 24-byte
`rb_node` and eight-byte `rb_root` layouts from saved source BTF. The fixture
constructs four distinct whole nodes and a root; these closures offer no
constructor export. The 256 inputs per root cover eight acyclic child
topologies, two colors, NULL paths and node selection. Returns compare
logical object identities. Forty full-width state words include child
identities and four equality flags comparing actual complete parent/color
words with their saved inputs. Unused state words are initialized to zero.
Balanced insertion, shared lifetime, concurrent mutation and reclamation
are outside this fixture.

The earlier retained-root pilot reached the source traversal, then stock
verification rejected returning its caller-owned stack pointer. Ordinary
component-local inlining removes that call boundary. The algorithm's actual
loads, branches and traversal backedges remain in `tree_fixture`; this is
standard LLVM optimization, with no hand rewrite, opaque operation,
bytecode post-processing or verifier change.

`--allow-root-inlining` is an explicitly diagnostic extractor option. It
avoids adding the default audit-only `noinline` to measured roots; explicit
source `noinline` is preserved. No `alwaysinline` is added. The native oracle
still compiles the original x86 source closure separately from its fixture.

<a id="type-closure-tree-inlining-observed-llvm-context-obstruction-and-correction"></a>
## Observed LLVM context obstruction and correction

Two fresh controls still rejected the stack return. LLVM's inliner remarks
show the root was not inlined due to conflicting attributes, so those runs
are failed controls, not evidence against inlined traversal.

The kernel source carries `null_pointer_is_valid`, x86 `noredzone` and
`no-builtin-wcslen`; the initial fixture had different assumptions. Fixture
compilation now preserves kernel null semantics. The BPF clone removes only
the x86 red-zone codegen attribute: BPF has an explicit stack and no x86
red-zone ABI. The native source clone retains it.

LLVM's target-independent compatibility API then reports compatible, but
its actual `TargetLibraryInfo` comparison remains incompatible. A read-only
C++ attribute diagnostic on the failed IR identifies `no-builtin-wcslen`:
adding it to the caller makes library assumptions compatible. No source
restriction is removed. The generic C++ `v-closure-inline-context` pass
collects the union of `no-builtins` and `no-builtin-*` restrictions and adds
missing restrictions to every definition in the test component before
optimization. This only limits library optimizations; it changes no source
instruction, access, width, control-flow edge, ABI or pointer authority.
Ordinary LLVM legality and cost rules still control inlining.

The C++ regression exercises LLVM's real compatibility API and checks source
instruction identity, volatile-load preservation, null semantics, explicit
`noinline`, absence of forced inlining, conservative builtin exclusions and
idempotence. Build/run with:

```sh
clang++-18 -O2 $(llvm-config-18 --cxxflags) -std=c++17 \
  experiments/v-verifier/test_closure_inline_context.cpp \
  $(llvm-config-18 --ldflags --system-libs --libs core asmparser passes analysis mc mcparser x86) \
  -o .build/v-type-closures/test-closure-inline-context
.build/v-type-closures/test-closure-inline-context
```

The extractor's missing-assembly-storage regression passes. All fourteen
unchanged M2 closure-evidence tests pass, including the deliberate exclusion
of a root supported only by inline scope evidence.

<a id="type-closure-tree-inlining-kvm-results-and-remaining-boundary"></a>
## KVM results and remaining boundary

The positive object SHA256 is
`8b8050da6aef87102ffb742e9942c20dd9b743af73722b32ea945f2a56dde160`.
Both execution guests report four vCPUs and successful completion. Every
return and state word agrees with the original native x86 closure run in a
separate guest. Execution and exact-object canonical admission each report:

```text
processed 4240 insns (limit 1000000) max_states_per_insn 25 total_states 352 peak_states 143 mark_read 0
```

Canonical verified bodies are `tree_closure_driver` and `tree_fixture`.
The read-only C++ instruction census records ten original
`rb_first_postorder` instructions and nine `rb_left_deepest_node`
instructions embedded in `tree_fixture`, plus fixture identity reporting.
LLVM's remarks explicitly confirm normal cost-based root inlining.

The successor is also ordinarily inlined (23 source successor instructions
and nine helper instructions). Its separately run native oracle completes
256 cases, but eBPF admission fails at the source mask:

```text
R4 bitwise operator &= on pointer prohibited
processed 288 insns (limit 1000000) max_states_per_insn 0 total_states 14 peak_states 14 mark_read 0
```

Its four complete parent/color words and original decoder remain intact.
Inlining does not establish the aligned base behind an arbitrary encoded
parent load. No paired successor execution, canonical admission, RCU
protection or public stack-pointer-return contract is claimed.

The unchanged M2 evidence checker rejects the first-node coverage join with
`measured source root absent from verified program`, even when supplied the
actual inline instruction census. Its check and raw rejection are retained.
The positive pilot is recorded separately from confirmed source admissions.

<a id="type-closure-tree-inlining-evidence-and-limits"></a>
## Evidence and limits

Compressed raw evidence and experiments hashes are listed below. Each experiments
contains source/compiler/fixture snapshots, source/final IR, closure graphs,
objects and raw KVM logs; the positive experiments also contains regressions,
LLVM remarks, inline census and the unchanged checker's rejection. The
canonical experiments records admission of the exact executed object.

| Archive under `results/` | SHA256 | Bytes |
| --- | --- | ---: |
| `v-tree-first-inline-2d3e88d-20261007.tar.gz` | `ae4bf7b0c7799f921a440b0e855d7fee234ab37b6f2ede83c63c48cb6f072d73` | 30,544,255 |
| `v-tree-first-context-inline-2d3e88d-20261007.tar.gz` | `d4af17d2f9ff71c8e8808dac0213717732d9380ddba36b3b23b7bd48a34d56b3` | 30,544,610 |
| `v-tree-first-library-inline-2d3e88d-20261007.tar.gz` | `79f170fafc0aa4c418fbd6d47b9335a4e784f265736411d1f5170e895bdf3869` | 30,544,333 |
| `v-tree-next-library-inline-2d3e88d-20261007.tar.gz` | `adc70d31b16961ad5284baf620ef989cdc079c8aba82dcea23457d76a421a254` | 30,546,172 |
| `v-tree-first-library-inline-canonical-20261007.tar.gz` | `b4b15ddea694c270c6adca4ac47202bc4003fa60d1ebbf59d262040c1fbea6d5` | 2,446,524 |

Execution uses retained Linux
`7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, GCC 13.3.0 / ld 2.42.
The image SHA256 is
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
its stock verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Retained image-source metadata distinguishes this execution identity from a
moving checkout. Canonical admission uses image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Saved raw BTF SHA256 is
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.

This bounded private-input experiment proves neither arbitrary tree graphs
nor concurrent schedules. No L1 cast/return primitive is introduced. Product
code remains C++ LLVM passes; Python only orchestrates and reports.

**End counts: one inlined algorithm admitted/running, one rejected;
classes (a)/(b)/(c) 0/1/0. Headline gain zero: confirmed V counts remain
18 configured-image accepted/running functions, eight traced and 33,600
paired cases. The additional 256 diagnostic pairs are excluded from that
headline. All six designs are written; confirmed lists/container/record
5/5, explicit-index per-CPU 2/2, RCU 0/0, user copies 0/0, tags 3/3,
unions/bitfields/flag predicates 8/8. No whole-cohort recount or eBPF boot.**

<a id="type-closure-tree-topologies"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-TREE-TOPOLOGIES.md`

<a id="type-closure-tree-topologies-postorder-sibling-paths-and-executable-word-observations"></a>
# Postorder sibling paths and executable word observations

This continuation tests the complete original `rb_first_postorder` and
`rb_next_postorder` closures on four banks of private acyclic tree inputs.
It addresses two concrete gaps in the
[parent-word pilot](#type-closure-private-parents): no successor result
reached node d, and LLVM folded the parent-word preservation flags under the
source readers' readonly contracts. It is a scoped idiom pilot, not rollout.

<a id="type-closure-tree-topologies-input-and-observation-contract"></a>
## Input and observation contract

The eBPF fixture owns four distinct whole source-BTF `rb_node` objects and
the source root layout. Neither selected closure exports a constructor.
The fixture initializes their original child and complete parent/color
fields; it implements no traversal. The original source algorithm runs
ordinarily inlined into this admitted owning fixture. Native source IR runs
separately with identical logical inputs in another four-vCPU KVM guest.

`--tree-expanded` selects 1,024 inputs per algorithm. The low three bits
choose base child shapes, bit 3 selects color, bit 4 selects the source NULL
path, and bits 5–7 choose the input node with the existing priority. Bits
8–9 select four banks. Bank zero retains the old shape construction. The
other banks place d under either side of c, or under b's left side, where
the selected child shapes permit it. In particular, b can now have a sibling
c whose left or right child is d. Some shape/bank combinations describe the
same graph; this is not a census of all trees or source CFG edges.

Each case reports its result identity and forty-word state: root/input/result
identities, shape/color/bank, every child identity, logical parent/color
fields and four complete-parent-word equality flags. The final equality
observations use **volatile eight-byte reads of the actual original fields**.
The compiler must retain those reads and the comparisons feeding the flags.
They are fixture instrumentation, not an edit to either source algorithm.
Other reporting identities remain normalized because native and eBPF
allocations have different addresses.

The read-only C++ regression
`experiments/v-verifier/test_tree_word_observations.cpp` uses LLVM's API to
require four distinct actual 24-byte node allocations, four volatile full-word
loads, equality comparisons and dependent flag stores at the request's four
flag positions. The earlier archived expanded fixture reports zero such
observations and fails this diagnostic. A constant flag is not a byte
observation. This test is not an admission checker or compiler proof.

<a id="type-closure-tree-topologies-generic-compiler-support-and-soundness"></a>
## Generic compiler support and soundness

The existing private encoded-slot rule still proves all candidate producers,
dominating initialization, exact writes, private extents and nonescape.
This step supports two LLVM forms that previously excluded these closures:

1. A target-generated Boolean `bpf.passthrough` condition is a memory-free
   marker. The pass recognizes it only with an i1 result/value and no
   private-address bits in that value. The marker stays intact. Pointer-valued
   or address-carrying forms and unknown read-only calls remain excluded.
2. LLVM classifies volatile reads as possible memory effects. A nonatomic
   eight-byte volatile read whose finite addresses resolve to actual
   unescaped private RAM cells cannot write those cells. It therefore leaves
   the encoded-word/base invariant unchanged. Its instruction, volatility
   and order remain. The decoder itself still requires a nonvolatile read;
   public/MMIO, atomic and unresolved observations remain excluded.

These are structural C++ rules in
`tools/componentizer/idioms/private_encoded_slots.h`, not symbol-specific
exceptions. The source's complete word stores remain unchanged, while
compiler-private pointer slots carry their proven decoded bases. Induction
over the original stores establishes the relation. The added observations
read the same live bytes without updating them; the Boolean marker creates
no pointer authority. Source branches, loads, traversal backedges, layout and
prototype remain. No L1 operation is needed for this finite private-RAM
subset. Public construction, publication and lifetime need compiled owner
exports and their own contracts.

Host C++ controls cover three supported forms and eighteen exclusions,
including the new public/atomic observations and address-carrying markers.
They check original store operands, volatile read addresses/qualifiers and
idempotence. Unknown producers, missing initialization, partial writes,
escapes and unknown effects still exclude recovery. Host tests are diagnostics;
execution claims below come from KVM.

<a id="type-closure-tree-topologies-results-and-controls"></a>
## Results and controls

Both final selections pass stock admission and match their separate native
oracles on **2,048 paired inputs and forty-word states, zero differences**.
All four full-word observations survive in each final IR and all **8,192
executed word-equality flags** equal one. The fourteen unused state words
remain zero. Each algorithm's original 256 return/state records match its
earlier archived records exactly, in both native and eBPF logs.

| Complete original algorithm | Paired cases | Admitted | Running | Final source/helper instructions | Stock processed instructions |
| --- | ---: | ---: | ---: | --- | ---: |
| `rb_first_postorder` | 1,024 | 1 | 1 | 10 / 9 | 8,189 |
| `rb_next_postorder` | 1,024 | 1 | 1 | 21 / 9 | 6,429 |

The read-only inline census counts actual surviving instructions, not debug
intrinsics. Both final objects contain `tree_closure_driver`, `tree_fixture`
and `__ebpfos_pointer_offset_index`; there are no source imports. The source
helper is `rb_left_deepest_node`. For each object, execution and canonical
verifier logs report the same instruction/state metrics:

```text
first: processed 8189 insns (limit 1000000) max_states_per_insn 47 total_states 705 peak_states 241 mark_read 0
next:  processed 6429 insns (limit 1000000) max_states_per_insn 20 total_states 473 peak_states 235 mark_read 0
```

Final object SHA256:

```text
first: 06cbe66419b8c6fd3a92e3ddaad462527d6289ea0a003ad337da570834bc9781
next:  1107bb66c49b40a9f0d752c3d30200c29322de2736fcb3cb8601b97711b89a6f
```

The successor recovers one decoder, four cells and nine original word
producers. Both guests return d on seeds **391, 399, 647 and 655**, exercising
the sibling's left and right descent with both colors. This was absent from
the previous 256-case successor selection. Return distributions match:

| Result identity | First-node cases | Successor cases |
| --- | ---: | ---: |
| NULL | 512 | 832 |
| a | 128 | 80 |
| b | 160 | 48 |
| c | 64 | 60 |
| d | 160 | 4 |

Initial expanded runs matched 2,048
logical states and admitted both exact objects, but their readonly word flags
were folded. Those archived runs are superseded for dynamic byte observation.
Their raw results remain; they are not presented as four executed word checks.

The first expanded successor control used the old intrinsic exclusion:
1,024 native cases, zero paired cases, decoder recovery zero, stock rejection
`R4 bitwise operator &= on pointer prohibited` (311 processed instructions).
The subsequent volatile-observation control exposed the memory-effect
classification: the same native/paired counts and rejection, 330 processed
instructions. Both controls have classes (a)/(b)/(c) **0/1/0**. They retain
their actual source/compiler snapshots and failures; no retired generator
was restored or called.

The stock admission checker is unchanged by V. The committed report checker
is snapshotted with its identity for each final selection. Without a root
inlining replay, its default join rejects `measured source root absent from
verified program`. The actual surviving inline-source instruction census is
retained, but this pilot supplies no root replay and adds no confirmed source
coverage. Ordinary inlining does not establish a separately callable export.

<a id="type-closure-tree-topologies-evidence-and-limits"></a>
## Evidence and limits

Source is canonical `20261006-2d3e88d9f`, linked IR SHA256
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`,
raw BTF SHA256
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
Execution uses retained Linux
`7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`,
stock verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Saved image-source metadata comes from prior recorded runs. Canonical
admission uses image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
LLVM 18 and recorded libbpf compile/load identities are in each raw experiments.

Run each root with the same build directory:

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --results results/v-tree-next-expanded-words-2d3e88d-20261007 \
  --fixture tree-next --tree-expanded \
  --btf /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \
  --allow-root-inlining --pointer-low-bits --private-encoded-slots \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
```

For the first-node selection, use `--fixture tree-first`, its own results
name and omit `--private-encoded-slots`. Load each exact resulting object
with `experiments/m2-busybox-set/load-closure.py --object ... --out ...
--build .build/v-type-closures`. Native Linux is solely the separately run
oracle; no source algorithm executes through a native dependency.

The pilots do not prove insertion/balancing, arbitrary graph sizes, shared
mutation, publication, RCU protection, reclamation, public pointer returns,
all concurrent schedules or an all-eBPF boot. All six type designs remain
written; RCU and user-copy complete closure proofs remain open.

Compressed raw archives under `results/` contain source/compiler snapshots,
original and lowered IR, full KVM output and verifier logs. Each canonical
experiments contains the exact object used in its paired execution. Completed
expanded directories were removed after every experiments member was read back.

| Archive | SHA256 | Bytes |
| --- | --- | ---: |
| `v-tree-next-expanded-2d3e88d-20261007-boolean-marker-control.tar.gz` | `12bc6d95d5d01e9444b62b9fb78f7bc7b6576f0d84bcf949a0228149a58d70bc` | 35,142,919 |
| `v-tree-expanded-unit-20261007.tar.gz` | `abf8bf89921cdd5ca3e39fd6b4cb5cd51612cb1d353d0d2592433f2ea1f05977` | 7,024 |
| `v-tree-next-expanded-2d3e88d-20261007.tar.gz` | `4614108c37cac4ea9f7cc9760f52c409ade123f22018cac38ff586d9b490cad8` | 35,167,502 |
| `v-tree-next-expanded-canonical-20261007.tar.gz` | `d85e90224ae37b4dda5a6da7b70a03ab6c64dcfc3275689fb0f4cbb8415e07d0` | 2,448,543 |
| `v-tree-first-expanded-2d3e88d-20261007.tar.gz` | `39bf5841ce1af4ee8a6edd1ba290ccd02729811737fc96d871f3677c09b6e50c` | 30,594,673 |
| `v-tree-first-expanded-canonical-20261007.tar.gz` | `488ee6f97c5addda036807abb4f1b417fc0f86a72784309f08efb5e321e834b0` | 2,446,953 |
| `v-tree-next-expanded-words-2d3e88d-20261007-volatile-effect-control.tar.gz` | `6fad70334ceaf9ec393cf255ee7f491dc67f1497da8c6a89f7d766be55440bd0` | 35,148,556 |
| `v-tree-expanded-observer-unit-20261007.tar.gz` | `cce6b73382ddb112c6f57a598a05c71a1cf8aa0284e1ea8cf1948f2e94be174e` | 4,623,778 |
| `v-tree-next-expanded-words-2d3e88d-20261007.tar.gz` | `7bf2e21bdcd5e05de1a6131238637890bc5cf0dfaea6764bf0e469a8042d7d07` | 35,171,638 |
| `v-tree-next-expanded-words-canonical-20261007.tar.gz` | `b82341ca97a21139dcdfacf9c4640486099a8711e373f61c2877086ac528fe10` | 2,448,618 |
| `v-tree-first-expanded-words-2d3e88d-20261007.tar.gz` | `bfc408b41e86692673b73e86464b668b4cb20c547a0f82568e6acc848752da3b` | 30,608,405 |
| `v-tree-first-expanded-words-canonical-20261007.tar.gz` | `294a5065d7f44f07d3f091566e153a2e3bbea4aa7f4b5074046f06e73a1f7004` | 2,448,300 |

All six designs are written. Confirmed source counts below exclude the
inlined tree diagnostics and partition eighteen unique functions; the same
source body can demonstrate more than one type idiom without another count.

| Idiom | Design written | Pilot source functions / subset | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container/records | Yes | Two VMA list predicates, two augmentation rotations, `rb_iter_head_event`; postorder pair diagnostic | 5 confirmed + 2 diagnostic | 5 confirmed + 2 diagnostic |
| Per-CPU | Yes | `arch_set_cpu_capacity`, `arch_scale_cpu_capacity`; explicit-index owned instances | 2 | 2 |
| RCU-protected pointers | Yes | Audited `get_task_cred`, `__get_file_rcu`, `__legitimize_mnt`; complete protection closures open | 0 | 0 |
| User copies | Yes | Audited `check_zeroed_user`, `_copy_from_user`; `memdup_user`/`strndup_user` owner/fault closures open | 0 | 0 |
| Tagged pointers | Yes | `folio_mapping`, `folio_anon_vma`, `page_address_in_vma`; private tree decoding also diagnostic | 3 | 3 |
| Unions/bitfields/flag predicates | Yes | Two VMA merge predicates, `tracefs_d_revalidate`, two event readers, three VMA writeback predicates | 8 | 8 |

**End counts: two selected final closure algorithms admitted / two running,
2,048 new paired cases, classes (a)/(b)/(c) 0/0/0. The two failed controls are
0 admitted/running, classes 0/2/0. Confirmed V coverage remains 18 accepted/
running configured-image source functions, eight BusyBox-traced and 33,600
paired cases; headline gain zero. The ledger's four successful diagnostic
selections across two unique tree algorithms total 2,560 paired cases.
Superseded expanded readonly inspection runs are archived separately.
No whole-cohort class recount or all-eBPF boot is claimed.**

<a id="type-closure-trees"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-TREES.md`

<a id="type-closure-trees-postorder-tree-closure-contracts-2026-10-07"></a>
# Postorder tree closure contracts, 2026-10-07

Two original-source closures compile, but **0 admitted / 0 running**.
These are the retained-body experiments below. A later
[ordinary-inlining pilot](#type-closure-tree-inlining) runs the first-node
algorithm inside its owning fixture; its root is excluded by the unchanged
coverage checker, and the successor's parent decode still rejects.
The encoding prototype advances verification to the original tree algorithm;
it does not solve traversal-return or parent-decoding authority. No broad
rollout, native substitution, native dependency, verifier modification or
budget change is made. The failed output-slot compiler ABI was removed.

<a id="type-closure-trees-selected-source-and-fixture"></a>
## Selected source and fixture

Linux source/IR is pinned at
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, using LLVM 18.1.3.
`rb_first_postorder` and `rb_next_postorder` each have one complete source
IR body, including the source's inlined `rb_left_deepest_node` helper. Neither
has a source callee, imported storage or assembly. Original branches,
child-link loads, parent/color mask, traversal backedges and pointer returns
are unchanged. These configured-image functions are outside the current
BusyBox trace. There is no new traced coverage.

The C++ extractor/libbpf C API generates the exact 24-byte `rb_node` and
eight-byte `rb_root` declarations from pinned raw BTF, SHA256
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The shared ELF is recorded, not re-pinned or used for type generation.
The eBPF fixture constructs four distinct private whole nodes and a root;
these selected closures expose no construction export. Its 256 inputs per
root vary eight acyclic child topologies, two colors, NULL/non-NULL input
and node selection. Child topology is valid for these read-only postorder
operations; balanced red-black insertion, concurrent writers and reclamation
are outside the fixture. Native execution uses the original x86 closure
in a separate four-vCPU KVM guest.

Returns are normalized to NULL or one of the four fixture identities.
Forty full-width state words include all child-link identities, logical
parent/color inputs and zero-initialized unused words. In the final successor
fixture, every actual full parent/color word is compared to its saved input
word; four additional state flags must remain one. Its reporting code does
not implement a second bit-mask decoder. This is a readonly post-state
comparison; no shortened hash or source algorithm replaces the closure.

<a id="type-closure-trees-compiler-form-and-failed-controls"></a>
## Compiler form and failed controls

The opt-in C++ `ebpfos-pointer-low-bits` pass now also preserves bounded
aligned encodings whose result stays in an integer field. If the 64-bit
integral base has known alignment A and tag bits stay below A, OR equals
addition. Convert OR/ADD to integer projection of byte GEP, preserving the
source field, full bytes and stores. The existing fully verified direct-call
scalar-index body prevents LLVM's BPF combiner from emitting pointer OR.
All actual arithmetic remains visible to the stock verifier. This neither
converts an unknown load into a trusted pointer nor strips a source decoder.
The written [tag design](../idioms/tagged-pointers.md) states the
algebra, supported address spaces and exclusions.

The baseline first-node fixture rejects its parent/color encoding:

```text
R3 bitwise operator |= on pointer prohibited
processed 72 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0
```

Four real fixture encodings then use the generic rule. Verification follows
the original child traversal and rejects the pointer return:

```text
cannot return stack pointer to the caller
processed 166 insns (limit 1000000) max_states_per_insn 1 total_states 8 peak_states 8
```

The verifier conservatively rejects even a live caller-owned stack pointer.
A private LLVM ABI experiment stored the same pointer into a fresh caller
slot and reloaded it after a void return. Host differential checks pass
256 cases, with public/address-taken/five-argument/local-stack/musttail
controls excluded. Actual KVM nevertheless rejects:

```text
cannot spill pointers to stack into stack frame of the caller
processed 168 insns (limit 1000000) max_states_per_insn 0 total_states 9 peak_states 9
```

That experiment is retained only in raw results, with its compiler source,
host fixtures and logs. Its product pass, CLI switch and tests were removed.
No opaque return service is proposed. A subsequent run without
`--retain-members` is a repeat control, not an inlining proof: the extractor
always retains each measured source root. Ordinary source-preserving
component-local inlining remains an unmeasured alternative.

The first successor run rejects a reporting mask on a NULL-source-input
path, before exercising source decoding on a non-NULL path. That failure
is retained but is not attributed to the source decoder. The corrected
fixture compares complete words against saved inputs, leaving the source
mask intact. Stock verification then reaches the original source decoder:

```text
R0 bitwise operator &= on pointer prohibited
processed 270 insns (limit 1000000) max_states_per_insn 0 total_states 16 peak_states 16
```

`outcomes.json` records both selected roots. Neither observed barrier can be
cleared by adding a BTF layout annotation.

<a id="type-closure-trees-evidence-identities-and-limits"></a>
## Evidence, identities and limits

Raw logs, source/compiler/fixture snapshots, original and lowered IR, BPF
objects, graphs and host regressions are compressed in
`results/v-tree-contracts-2d3e88d-20261007.tar.gz`. The experiments also retains
the initial host-only ABI build error; that directory is not a KVM result.
Archive SHA256: `926d48f58881a7c3bd87bb62c6ed74ac616d04426cdb7542fb71bdfebbdd370d`
(183,150,320 bytes). Each executed variant's native guest completes
256 CASE/STATE rows. Rejected
eBPF loads produce no paired executions. No canonical exact-object admission
or successful evidence join is claimed for a rejected closure.

The execution test bed is Linux
`7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, GCC 13.3.0 / ld 2.42,
image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
The executing stock verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`;
retained image-source metadata is archived. This is not the current checkout
verifier identity. Guests report `V_CPUS=4`; raw completion/load-status
markers distinguish a completed oracle from failed eBPF admission.

The local encoding regression passes 63 host inputs / 882 scalar observations,
zero differences, eight unsupported controls and an idempotence check.
A follow-up also checks each entire encoded word against the native address
arithmetic, not just its low bits; its source and logs are archived in
`results/v-tree-encoding-fullwords-20261007.tar.gz` (11,347 bytes; SHA256
`369040b56b3d4253e4c51b9ced1fa68fb32135ccc5041014f7c79f547543c33e`).
It is compiler diagnostic evidence, not KVM admission. Existing accepted
closures are not rerun; no change to their recorded counts is inferred.

**End counts: zero new accepted; 12 distinct V configured-image accepted /
running and seven BusyBox-traced functions remain last verified, with
23,360 paired cases. For the two selected tree roots, classes (a)/(b)/(c)
are 0/2/0: typed pointer-operation/call restrictions, not missing BTF, and
not invalid instruction encodings. No whole-cohort recount or eBPF boot.**

<a id="type-closure-unions"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-UNIONS.md`

<a id="type-closure-unions-integer-union-source-closures-2026-10-07"></a>
# Integer-union source closures, 2026-10-07

`can_vma_merge_left` and `can_vma_merge_right`, real functions in the
1,012-root `2d3e88d9f` BusyBox cohort, both compile with their complete source
closures, pass the stock verifier and run in four-vCPU KVM. A separate
native guest executes their original Linux source bodies on the same
fixtures: **2,048 paired cases / zero differences**.

| Root (`mm/vma.c`) | Complete source closure | Cases | True results | Admitted | Running |
| --- | --- | ---: | ---: | ---: | ---: |
| `can_vma_merge_left` | root + `is_mergeable_anon_vma` | 1,024 | 12 | 1 | 1 |
| `can_vma_merge_right` | root + `is_mergeable_anon_vma` | 1,024 | 12 | 1 | 1 |

<a id="type-closure-unions-what-this-tests"></a>
## What this tests

The source reads `vm_area_struct`'s flag union and
`vma_merge_struct`'s `vm_flags`/`vma_flags` union through the typed flag-struct
view. Both occupy the same 64-bit storage in the source BTF. The fixture
writes `merge.vm_flags` through the integer alternative, then the original
Linux bodies read it through `vma_flags`. Their flag difference and mask
operations must preserve the underlying bits, including high bits.

The fixture varies zero versus high-bit base patterns and eight differences:
equal flags, the ignored 2,048 bit, write/shared bits, bits 63 and 47, all
bits, and a combination of ignored and significant bits. These storage
patterns test integer semantics; they do not assert that every pattern is a
legal live MM configuration. Other dimensions are absent/present target,
adjacency, file identity, page offset, nullable anon identity and
empty/singleton lists. Both positive and negative outcomes occur.

The right-side fixture uses `can_merge_left=false`, so the additional
cross-VMA anon compatibility branch is outside coverage. Middle and
copied-from VMAs are absent. There is no pointer-union alternative, tagged
pointer, concurrent mutation or bitfield update in this proof subset.

<a id="type-closure-unions-compiler-admission-and-execution"></a>
## Compiler, admission and execution

The C++/libbpf extraction and testing pipeline is the same as the
[list-predicate closure test](#type-closure-lists). It selects unmodified
original IR, preserves all reachable source definitions and checks the
linked driver's full closure. No source function is hand rewritten and no
source callee is replaced. `--retain-members` applies `noinline` to all
selected source members in both arms, retaining the shared anon-VMA callee
and both roots as direct BPF subprograms for body accounting. No new type
rule or broad rollout is added for this test:
the source already has exact integer-storage paths and the driver supplies
verifier-known private objects through direct calls.

These closures have no constructor exports. The eBPF fixture constructor
builds actual BTF-layout VMA/merge/list records on its own stack and uses
read-only fixture identities in the object's data. The entry receives only
`(function, seed)`. It imports no guest-native object or callee and introduces
no per-call object copying. There are five final subprograms: entry, fixture
constructor and three original source members. Source and final graphs are
archived.

The stock verifier processes **2,213 instructions** against its unchanged
1,000,000 limit, maximum nine states per instruction, 223 total states and
135 peak states. The JIT emits **1,160 bytes over five subprograms**. Each
root executes all 1,024 distinct seeds. Both complete row sequences and the
per-function input sets match; neither missing nor duplicate inputs qualify.

The native arm is the original x86 source IR linked with identical fixture
code and run as a process inside the separate Linux guest. It tests these
read-only source closures, not a live VMA owner or all-eBPF kernel boot.
Both guests use four vCPUs and 3,072 MiB, return status zero and are stopped
by the host after their completion markers.

Actual identities are unchanged from the list test: canonical Linux source
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3, pinned libbpf,
and test image `7.1.8-00303-g48cdc9785170` (GCC 13.3.0 / GNU ld 2.42).
The image contains old project options, unused by these ordinary syscall
programs. The archived release verifier source and image/config identify
execution; the verifier and its limits are unchanged. This is not a
canonical-image execution or a new whole-cohort census. A fresh load of
that exact object on the canonical four-vCPU image also passes, retaining
all three source BTF body names. M2's evidence join checks the actual loaded
object, source/final graphs and paired KVM outputs. The canonical image's
test-run operation is unavailable, so only admission uses that image.

The first fixture compile failed because the BTF header defines `bool`
without C's `false` macro. The fixture now passes zero; the failure log is
retained. The previously completed list pair is rerun after the harness
generalization, to verify the default case and loader arguments too.

<a id="type-closure-unions-evidence-and-reproduction"></a>
## Evidence and reproduction

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --fixture flags --retain-members --results results/v-union-closures-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
```

Raw: `results/v-union-retained-2d3e88d-20261007.tar.gz`, including original
and lowered IR, BTF fixture types, source/final closure graphs, source/tool
snapshots, commands, object/disassembly, both full KVM logs, the stock
verifier log, per-function results and image identities. BPF object SHA256:
`92f1e62a23ab436afc51d78a93b2f1544c7b2ed851beee5a9761a49749c9bd56`.
Expanded results are retired only after checking the archive's payload
manifest. The default list pair's regression evidence is
`results/v-list-closure-regression-2d3e88d-20261007.tar.gz`.
The retained-member experiments has 51 checked payloads, 34,182,130 compressed
bytes, SHA256
`a48ec6fc35d85629507891a66b2c019d27c593d1f7c83aaee32c9fc95e354748`.
Canonical stock admission and body records are in
`results/v-union-canonical-admission-2d3e88d-20261007.tar.gz`.
Its 13 checked payloads occupy 2,501,582 compressed bytes, SHA256
`fad1c9bda33a8552db0dd40b602ecd6393b41902f90cf60d2a2af0494cc17a09`.
The first ordinary-O2 variant in
`results/v-union-closures-2d3e88d-20261007.tar.gz` also matched all cases,
but inlined the shared source callee: 1,964 verified instructions, 1,079 JIT
bytes over four subprograms. Its 53 payloads occupy 34,183,871 compressed
bytes, SHA256
`ee50ac6075a452327d575248ea3fa6854f6a0457a05d7c5a2ec73f673ff1b893`.
It is retained as an optimization control, not counted again.
The list regression has 46 checked payloads, 21,739,720 compressed bytes,
SHA256 `20e0b92628c132883cd3fc5d5c507899b83c67c179450fb1f928285b6b8d156a`.
It repeats both roots' stock admission and all 768 matching cases; repetitions
are not added to the distinct-root count. M2's original-source closure
join accepts exactly the four roots recorded in
[`type-closure-outcomes.json`](../../experiments/v-verifier/type-closure-outcomes.json), with the caller
restrictions preserved.

**End counts: 2 compiled / 2 accepted / 2 running; classes (a)/(b)/(c)
0/0/0; 2,048 paired cases / zero differences.** Across the two pilot
selections there are four distinct accepted/running roots. This establishes
the tested integer-union subset; pointer unions and bitfields remain
unproven by paired closure tests.

<a id="type-closure-user-memory"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-USER-MEMORY.md`

<a id="type-closure-user-memory-user-memory-compiler-attempt-2026-10-07"></a>
# User-memory compiler attempt, 2026-10-07

**This is not a completed closure pilot.** `_copy_from_user` and
`check_zeroed_user` pass original LLVM dependency selection but fail compiler
lowering before stock admission or KVM execution. Zero new functions are
admitted and zero paired cases run. This follows the
[RCU read-side attempt](#type-closure-rcu-read-side); the earlier
[adjusted-view offset repair](#type-closure-dynptr-access) is completed.

<a id="type-closure-user-memory-original-bodies-and-retained-failure"></a>
## Original bodies and retained failure

The source group has two LLVM bodies, no source global storage dependency
and twelve assembly sites. The compiler now reports all twelve unsupported
sites, with the original function, operands, constraints and fault edges.
Seven occur in `check_zeroed_user`: runtime user-address-limit materialization,
STAC, LFENCE, two faulting `movq` loads with `callbr` fixup successors, and
two CLAC paths. Five occur in `_copy_from_user`: the same runtime address-limit
record, pointer clipping, STAC, the REP/alternative copy statement with its
exception table, and CLAC.

Native original-IR emission confirms actual `runtime_ptr_USER_PTR_MAX`,
`.altinstructions`, `.altinstr_replacement` and `__ex_table` sections, plus a
live alternative-section relocation to `rep_movs_alternative`. That callee
is not in the LLVM C-call graph. Its pinned assembly source retains byte,
word and string-copy paths with their distinct fault fixups. The committed
[P-ASM census](../../experiments/p-asm-files/CENSUS.md) independently identifies its 113-byte
image body; decoding is not compilation or admission.

Native emission also introduces a `memset` libcall from the original LLVM
zero-fill intrinsic. This is distinct from the assembly callee. The existing
C++ `ebpfos-memory-loops` pass, including U's dynamic memset support in
`f3043d3f`, lowers the uncopied-tail zeroing to a visible byte loop.
Native code generation after that generic intrinsic lowering has only
`rep_movs_alternative` unresolved. All twelve assembly texts and constraint
pairs remain identical. This clears the intrinsic libcall issue; it does
not clear the user-access or machine-callee obligations. No product memory
loop code is changed by this step.

<a id="type-closure-user-memory-why-no-execution-result-is-claimed"></a>
## Why no execution result is claimed

Compiler lowering still needs the actual runtime address-limit record,
alternative selection, access-state instructions, user-pointer faulting
access contracts, exception/fixup branches and the assembly callee body.
A plain pointer cast, ordinary load or whole-buffer native copy wrapper
would not preserve those properties. The faulting accesses require the
single-instruction KOperation/proof representation and compiled fault handling
described in the [user-copy design](../idioms/user-copies.md).

Linux's uncopied count, retained copied prefix and tail zeroing remain source
semantics. A stock helper that returns `-EFAULT` and zeros the entire buffer
after a partial fault is not an equivalent general replacement. Valid-only
inputs would not discharge the retained fault paths. No error path, SMAP
operation, section record, alternative or callee is dropped here.

There is no admitted eBPF driver or owner-export input construction, no
native kernel-mode oracle execution and no valid/cross-page/fault comparison.
Native objects are diagnostics only. This is a compiler failure, not a stock
verifier rejection; class (a)/(b)/(c) counts are not remeasured. V remains
**23 admitted/running source functions, eight traced and 42,048 paired cases**.
RCU and user-memory closure coverage both remain zero.

<a id="type-closure-user-memory-reproduction-and-raw-evidence"></a>
## Reproduction and raw evidence

```sh
python3 experiments/v-verifier/run-type-contract-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --out results/v-user-memory-loops-closure-20261007 \
  --build .build/v-contract-closures --fixture user-memory
```

Linux source: `2d3e88d9fb7725029ffa85e56a6374b204d77a57`; LLVM 18.1.3;
source IR SHA
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
frozen BTF SHA
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.

| Raw experiments | SHA-256 | Checked payloads |
| --- | --- | ---: |
| `results/v-user-memory-closure-20261007.tar.gz` | `5358e703d7d197e40238aed4eb5b4c47fe8857bad59b555eee9a9fb9f05ded06` | 26 |
| `results/v-user-memory-loops-closure-20261007.tar.gz` | `f14be2e98e51d06108d113299aa485b002123fb3c73d8fd2bf42408debd300c2` | 37 |

Every compressed payload was read back and compared. Commands and return
codes, source IR, all compiler failures, native disassembly/symbols/sections,
original assembly source, intrinsic-loop IR, retention accounting and tool
sources are preserved under these untracked archives. There is no new
verifier/kernel change or claim of all-eBPF boot.

<a id="type-closure-user-memory-unsigned-pointer-clamp-lowering-retry"></a>
## Unsigned pointer-clamp lowering retry

The C++ LLVM pass
[`user_pointer_clamp.cpp`](../../tools/componentizer/idioms/user_pointer_clamp.cpp)
lifts a two-instruction x86 `cmp`/`cmova` sequence by its LLVM constraints and
MC opcodes. It compares the original 64-bit address and limit as unsigned
words and retains the original pointer on equality or below the limit;
otherwise it returns the limit's bits. It supports pointer and integer
operands without selecting a Linux function by name. Result width, address
space, register ties, condition code and clobbers must match the lifted form.

This is scalar arithmetic lowering. The emitted pointer-bit conversions and
select reproduce the source assembly result; they supply no `MEM_USER`,
kernel-object authority, fault suppression or memory-access permission.
Memory-clobber/side-effect forms, other address spaces, signed comparisons,
other conditions, reversed operands and extra instructions remain untouched.

The complete original `_copy_from_user`/`check_zeroed_user` source selection
is rerun through the production section interpreter, then the clamp pass
and MC. Exactly the `_copy_from_user` clamp lowers. **Eleven unsupported
assembly sites remain**, and compilation still stops before BPF output.
Original MC dependency collection now records the alternative's
`_copy_from_user -> rep_movs_alternative` edge; native emission agrees.
Intrinsic-loop code generation still leaves that callee unresolved.

Host checks compare original assembly, lowered IR and the unsigned scalar
formula on **263,588 pointer/word cases with zero differences**, including
equality, high-bit addresses and limit boundaries. Four operand/result type
combinations generate BPF; nine unsupported controls remain assembly and the
pass is idempotent. No returned address is dereferenced in these diagnostics.
They prove neither user transfers nor fault recovery and add no admission
or KVM cases. RCU and user-memory pilots remain incomplete.

Raw evidence is in `results/v-user-memory-clamp-closure-20261007/` and
`results/v-user-pointer-clamp-tests-20261007/` (or their matching archives),
including source/section/clamped IR, commands, compiler failures, original
assembly dependencies, native diagnostics, BPF diagnostic object and host
comparison output. Reproduction uses the same closure runner with
`--fixture user-memory`; the host test is
`tools/componentizer/idioms/test_user_pointer_clamp.py`.

<a id="type-closure-vma-notify"></a>

## Original report: `experiments/v-verifier/TYPE-CLOSURE-VMA-NOTIFY.md`

<a id="type-closure-vma-notify-vma-flag-union-and-callable-pointer-closure-2026-10-07"></a>
# VMA flag-union and callable-pointer closure, 2026-10-07

**Three new configured-image source functions admitted/running:**
`vma_wants_writenotify`, `vma_needs_dirty_tracking` and their original shared
`vma_fs_can_writeback`. Two separate four-vCPU execution guests compare
**4,096 returns and forty-word post-states, zero differences**. Exact-object
canonical stock admission retains all six program bodies. M2's pinned-source,
BTF/body/execution join succeeds. One new source function is BusyBox-traced.

The execution and canonical-admission archives contain the identical object,
SHA256 `af9c771d178f8de6db33b63ee937cd2b0bc9b1fb9e4564cc45cffe1fc42804ee`.

This is a private caller-context flag/callback-presence proof. The file has
NULL mapping; actual inode writeback, callback invocation through Linux's ops
table, concurrent MM lifetime and standalone public contracts remain open.
No native import, substitution, fallback, source-body rewrite, verifier change
or rollout is introduced.

<a id="type-closure-vma-notify-original-source-closure-and-data"></a>
## Original source closure and data

Source Linux: `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3.
Original IR SHA256:
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.
Raw source BTF SHA256:
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The shared replaced ELF is recorded but not used for fixture generation or
re-pinned. The unchanged saved System.map matches its canonical hash
`72c22af30a79bde3fdbe5adcba2e140ce53da1773ca22e341faeba104db98670`
and contains all three image function names. Only `vma_wants_writenotify`
is in the 1,012-function BusyBox trace, with 38 recorded events.

The source graph is exactly the two roots calling `vma_fs_can_writeback`;
there are no source declarations or unresolved indirect calls. The four
inline-assembly sites are private non-LOCK `btsq` updates constructing local
flag masks. They have no hidden assembly callees. The original algorithm
branches, union storage loads, pointer loads, callback predicates,
protection calculation and source call edges remain intact.

The original storage definitions are also retained: `protection_map` (16
64-bit entries with their actual initializer), `__supported_pte_mask`
(initially all ones), and zero-initialized `noop_backing_dev_info`. The
orchestrator's `--source-global` selectors tell LLVM extraction to retain
these definitions; the C++ dependency audit still rejects an external storage
declaration. This fixes the earlier function-only extraction artifact, not
an unbound native import. No global pointer or runtime Linux object is imported.
The fixture reads the actual source protection table, not a copied table.
These are the original module's initial data values; CPU-dependent later
updates and general component-owned global initialization are not proved.

Fixture declarations come through libbpf's C BTF API. Sizes are 192 bytes for
`vm_area_struct`, 112 for `vm_operations_struct`, 168 for the readonly file
and 152 for `address_space` (not constructed in the final pilot). The active
VMA flag-array union alternative supplies the same eight bytes read through
the legacy `vm_flags` view during protection calculation. All source field
layouts remain unchanged.

<a id="type-closure-vma-notify-inputs-and-exercised-paths"></a>
## Inputs and exercised paths

The eBPF fixture owns whole private stack VMA/ops objects and an actual
readonly file. Neither selected source closure exposes a construction export.
The 2,048 inputs per root vary the low four permission/shared bits, neighboring
PFNMAP/SOFTDIRTY/HUGETLB/UFFD_WP storage bits, four ops profiles (NULL, empty,
page callback, PFN callback) and absent/present file. The source pin compiles
out some tracking features; varying their bits is not proof of those features.
The file's mapping is always NULL. A protection argument comes from the
original table with a write-bit perturbation for half the inputs; no fixture
implements the source protection algorithm.

`fixture_fault` is a real compiled export with the declared fault callback
prototype. Both callback fields contain its actual address when selected,
not a fabricated nonzero integer. Each request separately directly invokes
that export with a NULL argument its fixture implementation ignores. The
Linux source predicates only inspect the fields. This proves neither an
indirect callback call nor publication/rebinding of a persistent ops table.

Each root has **256 true and 1,792 false results** in both executions.
Positive returns come from the callback-presence branch. The shared source
helper executes its negative PFN/file/mapping paths; its actual writeback
success path is outside the fixture. Protection-check outcomes and subsequent
negative helper returns are not independently distinguishable by these
negative results, so no general protection/writeback functional proof is
claimed.

Every row compares the full flag word, protection argument, normalized file
and ops identities, both callback identities, returned Boolean, fixture-export
result, NULL mapping state and zero-initialized remaining state words.
There is no digest or shortened return. The original source functions do
not write the caller's VMA/ops/file; their mask stores are private locals.
All source bodies and the fixture/export remain direct BPF subprograms.

<a id="type-closure-vma-notify-generic-compiler-repair-and-soundness"></a>
## Generic compiler repair and soundness

The first build stops at the second source private bit update. LLVM's
capture analysis treats the newly generated volatile load/store address as
capture, although the first update already proved that local address private.
A read-only diagnostic records the actual capture uses; this is a compiler
analysis artifact, not a stock verifier rejection.

The C++ MC helper now retains only the exact load/store instructions it emits
for already-proved private updates. The next capture query excludes their
address operands, which consume the pointer without publishing it. Source
volatile accesses, stored pointer values, unknown calls and genuine publication
remain conservative. Instruction identity is held only within this compiler
pass; no metadata label, runtime check or external annotation grants authority.

The existing lowering still requires aligned, unescaped stack storage and
one decoded non-LOCK BTS/BTR/BTC opcode with unused flags. It preserves signed
bit-string word offsets, bit positions and full storage bytes. Explicit
volatile BPF loads/stores and compiler-memory barriers remain visible to
verification. The split does not establish shared-memory atomicity; source
LOCK prefixes, unaligned storage and shared objects are excluded. Later
escape cannot retroactively invalidate a proved earlier private access, but
an escape that can reach the current update rejects it. No source flag field
is narrowed and no verifier limit is raised.

The host regression compares **24,192 complete 32-/64-bit word-array pairs,
zero differences**, including consecutive set/clear/toggle updates and negative
word indices. Seven controls remain rejected: shared pointer, prior publication,
unaligned storage, LOCK prefix, publication between updates, an unknown call
between updates and an original volatile address access. Host comparison is
compiler diagnostic evidence; the real-source KVM run supplies admission
and execution evidence for the four source updates.

The unsupported-MC first attempt and a subsequent missing `bool` fixture typedef
error are retained as failed build controls. Neither produced a KVM run.
The first larger fixture draft was not executed or admitted. It is preserved
as such; no larger inode/mapping coverage is inferred from it.

<a id="type-closure-vma-notify-verifier-identities-and-raw-evidence"></a>
## Verifier identities and raw evidence

The execution image is Linux
`7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, GCC 13.3.0 / ld 2.42,
SHA256 `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Executing stock verifier source SHA256:
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
The retained image metadata comes from the previously cited record-iterator
experiments and identifies this image, not the current checkout's verifier.
Native original x86 bodies run as a statically linked process in a separate
four-vCPU guest with the same logical inputs and original initialized data.

The exact object also passes four-vCPU canonical admission on image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Canonical config SHA256:
`758a32380d2a6aa473041b4ddf06d448bfc3982d3e40f20d168f6f666c10e906`.
The same libbpf C API/static library is used (SHA256
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`).
The canonical image lacks syscall test_run support; actual paired execution
uses the separately identified image above. Both stock logs report:

```text
processed 1563 insns (limit 1000000) max_states_per_insn 6 total_states 116 peak_states 115
```

BTF retains the entry, constructor, fixture export and all three original
source functions with actual private prototypes; the exact-object loader
records every verified body. This is a context-specific complete closure,
not independent admission of public pointer signatures or an eBPF boot.

Compressed raw evidence:

- `results/v-vma-notify-typed-2d3e88d-20261007.tar.gz`: original/native/BPF
  artifacts, source/compiler/fixture snapshots, source/final graphs, both
  execution logs, forty-word states, BTF prototypes and identities.
- `results/v-vma-notify-canonical-admission-2d3e88d-20261007.tar.gz`: exact
  object, canonical loader, stock log, verified bodies and joined outcome.
- `results/v-vma-type-controls-2d3e88d-20261007.tar.gz`: original-source/MC
  capture audit, host chain regression and both failed build controls.

Archive SHA256 values, in the same order:
`21f0f2d30d82cd147d50632118ab1b9971f4ef41d0c163f0f2c74ff47ce379e2`,
`6185f9ef61f0ebe01bd250225a4a7e9e4db5c9eb0a8bfce35211bfe5e57bfb0e`,
`8fc515257acd6d9b623c75bf368c1773eb3ab019c0010d7f5983b08f7955d0eb`.

**End counts: +3 accepted/running configured-image source functions, +1
BusyBox-traced function; V totals 15 accepted/running, eight traced and
27,456 paired cases. New selected closure classes (a)/(b)/(c): 0/0/0.
Previous tree classes remain 0/2/0; no broad cohort rerun or all-eBPF boot.**

<a id="type-contract-audit"></a>

## Original report: `experiments/v-verifier/TYPE-CONTRACT-AUDIT.md`

<a id="type-contract-audit-type-producer-contracts-2026-10-07"></a>
# Type producer contracts, 2026-10-07

This step refines the three open designs against the pinned source and stock
contracts: [per-CPU](../idioms/per-cpu-pointers.md),
[RCU](../idioms/rcu-protected-pointers.md) and
[user copies](../idioms/user-copies.md). **No new function is admitted
or running.** The audit selects smaller candidates and records the missing
CPU-context, lifetime and fault representations. There is no rollout,
native-object import, opaque service, source rewrite or verifier change.

<a id="type-contract-audit-original-source-dependency-audit"></a>
## Original-source dependency audit

Source: Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, original linked IR
SHA256 `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`,
saved raw BTF SHA256
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The replaced shared ELF and current kernel checkout do not supply these facts.

The initial `llvm-extract --recursive --func=...` projection discarded
global definitions. Its six storage errors were extraction artifacts:
`kernel_fpu_allowed`, `this_cpu_off`, `__preempt_count` and `vm_zone_stat`
are defined in the original module. That audit is superseded and retained
under `function-only-projection-summary.json`; it is not a source-closure
failure count.

The new read-only C++/LLVM/libbpf
[audit](../../experiments/v-verifier/type_contract_audit.cpp) traverses original instruction operands,
global initializers and aliases. It records used storage, exact BTF VAR/type
chains and DATASEC membership, source calls, indirect sites and original
inline/module assembly. It never changes IR or produces authority. Global
initializer references are included conservatively; address-referenced
functions are not necessarily dynamically reachable callees. Inline assembly
is recorded, not treated as decoded or closed.

| Candidate | IR/data dependency functions | Defined storage | Assembly sites | Current obligation |
| --- | ---: | ---: | ---: | --- |
| `irq_fpu_usable` | 1 | 2 | 3 | Actual CPU-local boolean/counter reads |
| `rcu_is_cpu_rrupt_from_idle` | 1 | 2 | 2 | CPU-local context-tracking state and offset |
| `get_task_cred` | 1 | 1 | 7 | RCU/preemption state, reference CAS, assembly call |
| `check_zeroed_user` | 1 | 0 | 7 | Address limit, SMAP, fence, faulting loads/fixups |
| `_copy_from_user` | 1 | 0 | 5 | Address limit, SMAP, alternative copy and fixups |
| `__legitimize_mnt` | 5,283 | 6,070 | 11,740 | Broad lock/data dependency expansion |
| `memdup_user` | 5,283 | 6,070 | 11,740 | Allocation/copy/free dependency expansion |
| `strndup_user` | 5,283 | 6,070 | 11,740 | String/copy/allocation dependency expansion |

The last three conservative expansions each contain 221 function declarations,
51 storage declarations and 1,052 indirect call sites. These are dependency
inventory sizes, **not measured callee-closure sizes or admission counts**.
Their globals pull in initialized tables and address-referenced bodies;
resolving actual targets is still required. A small direct-call census alone
does not justify cutting those dependencies.

The two per-CPU candidates have no source-level call or storage declarations
in their original dependency graphs. Re-extraction explicitly retaining both
actual storage definitions lets the existing C++ closure selection succeed.
Both still fail MC lowering with `unsupported closure instruction; original
asm retained`. No GS access was replaced by synthetic CPU state.

`get_task_cred`'s assembly contains `call preempt_schedule_thunk`.
`_copy_from_user`'s alternative section contains `call rep_movs_alternative`.
Neither call appears in the LLVM direct-call graph. The user candidates'
IR dependency selection succeeds but MC lowering rejects; a one-body IR
graph is not a complete decoded-machine closure. No exception path or
alternative was discarded to obtain a loadable object.

<a id="type-contract-audit-stock-contracts-and-end-state-obligations"></a>
## Stock contracts and end-state obligations

The saved pinned `kernel/bpf/helpers.c` and `kernel/bpf/verifier.c` establish
these facts. They are source analysis, not new execution evidence.

* Per-CPU selectors consume `ARG_PTR_TO_PERCPU_BTF_ID`. Non-struct selection
  yields sized `PTR_TO_MEM`; ordinary struct selection yields `PTR_TO_BTF_ID`,
  with `MEM_RDONLY` folded away without granting writes. Allocated CPU-local
  structs have separate `MEM_ALLOC | MEM_RCU` handling. `current_task` is a
  pointer-valued VAR in `.data..percpu`; selecting its eight-byte slot cannot
  create authority for the `task_struct` pointer stored inside it.
* Stock kernel-symbol resolution obtains actual kernel storage and its
  per-CPU DATASEC relation. This is not an end-state storage producer.
  `bpf_percpu_obj_new` supplies allocated per-CPU structs but restricts them
  to scalars without special fields; it is not a general pointer-slot
  solution or permission to omit the allocator's compiled closure.
* RCU protection is verifier state keyed to special kfunc IDs. At outermost
  unlock, `MEM_RCU` register/spill/iterator states become untrusted. Compiling
  an ordinary function with the same name does not establish that state.
  Actual publication, protection, reference escape and reclamation must
  remain compiled code with sound stock-compatible contracts.
* The user-copy helper's user address is `ARG_ANYTHING`. Scalar addresses
  are legal operation inputs without gaining direct-memory authority;
  conversely, direct BTF access through `MEM_USER` is rejected. Linux's
  uncopied count and retained prefix differ from the helper's whole-buffer
  zeroing and `-EFAULT` after a partial fault. Fault instructions, SMAP,
  exception tables and alternative callees remain closure obligations.

The raw BTF has **449 TYPE_TAG records**: `percpu` 190, `rcu` 107, `user` 151
and `address_space(1)` one, plus 376 DECL_TAG records. These are type records,
not tagged field/function counts. Type recovery alone does not create CPU
identity, bounds, protection or fault semantics.

<a id="type-contract-audit-validation-and-evidence"></a>
## Validation and evidence

LLVM/Clang 18.1.3 and the pinned libbpf C API built the audit. The host
[regression](../../experiments/v-verifier/test_type_contract_audit.py) passes tag-order and pointer-level
preservation, scalar versus pointer-valued per-CPU slots, a tag-only control
outside the per-CPU DATASEC, unknown/unreachable controls, assembly retention,
the observed extraction-storage error, deterministic output and invalid BTF.
These checks validate the measurement; they prove no kernel execution.

```sh
.build/v-type-closures/type-contract-audit \
  /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc \
  /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \
  results/v-contract-repeat.json irq_fpu_usable rcu_is_cpu_rrupt_from_idle
python3 experiments/v-verifier/test_type_contract_audit.py \
  --audit .build/v-type-closures/type-contract-audit \
  --libbpf /workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a
```

Compressed raw evidence: `results/v-type-contract-audit-2d3e88d-20261007.tar.gz`.
Its 68 payloads total 137,587,176 uncompressed bytes; each was checked against
the experiments. Archive SHA256:
`732a15625dcdd70d8da6a038801fd3cf02c8915a5075a3bc254cddeaccffa5e9`.
It retains commands, exact original-source measurements, superseded extraction
failures, corrected selected per-CPU IR/graphs, original user-access IR,
compiler failures, pinned helper/verifier sources, tool sources and tests.
No image is copied. The one lane build directory is reused and unused
intermediates are removed.

**End counts:** zero new accepted/running; the last KVM result remains
**12 distinct V configured-image accepted/running functions**, seven
BusyBox-traced functions and 23,360 paired cases. All six designs are written;
per-CPU, RCU and user-copy remain **0 admitted / 0 running**. This audit
attempts no stock loads, so class (a)/(b)/(c) counts are **not remeasured**;
the previous two selected record roots remain **0/1/0**. No whole-cohort
recount or all-eBPF boot is claimed.

<a id="type-field-recovery"></a>

## Original report: `experiments/v-verifier/TYPE-FIELD-RECOVERY.md`

<a id="type-field-recovery-btf-field-recovery-trial-2026-10-05"></a>
# BTF field recovery trial, 2026-10-05

The generic constant-field recovery candidate adds **zero admissions** and is
not integrated into the compiler. Type propagation remains unresolved. A
fresh full KVM reload of M2's current frozen selection reproduces **892
compiled / 222 admitted**, with **(a)/(b)/(c) = 101/57/512** and zero changed
per-root verdicts. The [670-row decision table](../../experiments/v-verifier/cut-decision-table-pinned892-222-20261005.tsv)
records the current first failures. The source audit separates those 222
admissions into **115 source-bearing entries and 107 probes**; source presence
after diagnostic argument specialization does not prove the complete native
argument contract. No V source-bearing or composed gain was measured.

<a id="type-field-recovery-controlled-type-experiment"></a>
## Controlled type experiment

The largest initial cluster is 79 scalar dereferences. The trial also covers
all other current (a) roots, for 101 selected functions. It uses the exact
pinned `20261004-f696333e3` linked IR, image and BTF; frozen libbpf `cc0b1e61`;
cached F/P/U, section, import and inlining plugins from `655944a7`; and the
ABI/static-stack fixes from `40e7c774`. The driver and compiler sources are
captured with the raw results. Both variants use the same native cuts,
provider inputs, callback discovery, typed fentry entry and compiler passes.

The experimental LLVM pass follows source debug pointer types and BTF
member types through pointer loads and width-preserving casts. It recovers
constant byte GEPs at BTF field boundaries as struct GEPs, retaining their
addresses, inbounds property and source locations. Names and sizes resolve
against the matching BTF; ambiguous names and field starts are skipped.
When opaque-pointer optimization has removed the original LLVM struct, the
candidate can reconstruct its byte layout from BTF. This is source field
recovery, not a declaration of pointer trust, lifetime or writable ownership.

The candidate recovers **32 accesses in nine roots**, all in the scalar
cluster. Every executable section in all 100 compiled objects is
**byte-identical** to its control. Both variants were loaded in completed
four-vCPU KVM guests, and neither admitted a program:

| Trial | Compiled | Admitted | Next (a) | Next (b) | Next (c) | Codegen failures |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Typed control, all 101 (a) roots | 100 | 0 | 21 | 37 | 42 | 1 |
| BTF field recovery candidate | 100 | 0 | 21 | 37 | 42 | 1 |
| Candidate, scalar cluster only | 78 | 0 | 14 | 32 | 32 | 1 |

The [per-root comparison](../../experiments/v-verifier/type-field-recovery-20261005.tsv) includes recovery
counts and both actual terminal messages. A host native differential fixture
checks two recovered fields over 100,000 inputs; this is compiler diagnostics,
not a composed KVM execution claim. Neither spelling of the field address
changes the verifier's register provenance. No recovered-field candidate
replaces a selected object, and the unsuccessful pass is retained only in the
untracked experiment experiments.

The 21 remaining typed (a) decisions comprise ten scalar accesses, eight
container/variable-offset accesses, two per-CPU provenance failures and one
map-pointer arithmetic failure. Of the later barriers, 27 reject readonly
accesses, 27 deny native imports, eight deny KOperations, six lack the typed
entry's BTF FUNC, six reject pointer/integer operations, four reject bounds
or loops, and one lacks extern BTF. Compiler field spelling cannot supply the
missing live object, enclosing allocation or write authority.

<a id="type-field-recovery-census-and-diagnostics"></a>
## Census and diagnostics

The original 891/221 selected census has 101/56/513 first failures. M2's newer
892/222 accumulation adds compiled `kernel_fpu_end`, which reaches a readonly
write rejection (b), and admits the map-only `mm_free_global_asid` probe,
removing its denied-import row (c). That is **M2 movement**, not a V type gain.
All other selected decisions retain their class in this full reload.

The terminal parser now retains `failed to find kernel BTF type ID` before
the later generic object-load cleanup message. Six typed trials stopped
before verification because their exact attachment names are absent from the
image's BTF. They remain class (c), explicitly `missing_entry_btf`. Three
regressions pass. This diagnostic change was committed as `3faf4674`; the
upstream checker is unchanged.

The first three full-load batches completed with the original harness. While
the run was active, another lane changed the shared loader to call an API
absent from the frozen libbpf. Six subsequent attempts therefore failed to
link before boot. Their raw failures are retained under
`full-load/preboot-failures/`; they are not verifier rejections. Re-running
those six batches with the original `3faf4674` harness/loader source snapshot
completed all 892 cases, preserving the same image and frozen library.
Every completed guest prints `F_GUEST_END`; the existing exit helper then
fails `ioperm` and panics, so the nonzero harness status is retained.

The preceding origin fixes still produce valid instruction forms in all 30
focused retries. The frozen selection continues to expose 88 emitted-form
first failures; this run does not claim those selected objects were rebuilt
or repaired. No limits, checker semantics or kernel source were changed by V.
Arena scratch provides isolation, not verification of kernel-object access.

Raw sources, controlled objects, field recovery logs, native test output,
three focused guest loads and nine completed census batches are archived in
`results/v-type-flow-20261005.tar.gz`. Disposable guest filesystem copies are
removed; the census reuses the frozen objects in
`/workspaces/canonical/20261004-f696333e3/selected892-boot-audited/`.
The preceding V experiments was also compacted by removing duplicate guest
filesystems/initramfs and frozen census object copies, retaining compiler
trial objects, source snapshots, guest logs and verdicts.

**End of run: 892 compiled / 222 diagnostic admissions; (a)/(b)/(c)
101/57/512. V type-admission gain 0; V composed gain 0.**

<a id="type-idiom-pilots"></a>

## Original report: `experiments/v-verifier/TYPE-IDIOM-PILOTS.md`

<a id="type-idiom-pilots-type-idiom-designs-and-first-pilots-2026-10-06"></a>
# Type idiom designs and first pilots, 2026-10-06

The [second pilot step](#list-predicate-pilots) subsequently proves two
native-list predicates in place and exercises the bitfield reader. Counts
below are the retained first-step results.

Design step `4d4a6c11` writes the six [type idiom designs](../idioms/README.md).
Broad error-message retries are stopped. An unverified scalar-union draft was
reverted, its two untracked fixtures removed, and the old owned 6531 build
retired. No product compiler, kernel source or verifier change is landed in
this step. Existing C++/LLVM lowering supplies the first proven subset.

<a id="type-idiom-pilots-per-idiom-result"></a>
## Per-idiom result

| Idiom | Design written | Real current-cohort pilots | Built | Stock admitted | Running | Result |
| --- | --- | --- | ---: | ---: | ---: | --- |
| Per-CPU | Yes | `irq_fpu_usable`, `rcu_is_cpu_rrupt_from_idle` | 2 | 2 | 2 | Named current-CPU reads pass |
| Lists/container-of | Yes | `pid_delete_dentry`, `insert_vmap_area`, `reusable_anon_vma` | 3 | 1 | 0 | Unproven; list predicate admitted only |
| RCU pointers | Yes | `__get_file_rcu`, `__legitimize_mnt` | 2 | 0 | 0 | Unproven; pointer/reference and scope contracts remain |
| User copies | Yes | `memdup_user`, `strndup_user` | 0 | 0 | 0 | Unproven; nonstruct pointer-result entry contract missing |
| Tagged pointers | Yes | `next_uptodate_folio`, `shmem_get_folio_gfp` | 1 | 0 | 0 | Unproven; pointer bitwise operation / missing native BTF FUNC |
| Unions/bitfields | Yes | `free_vmap_area_rb_augment_cb_rotate`, `free_tail_page_prepare`, `tracefs_d_revalidate` | 3 | 1 | 0 | Unproven; bitfield reader admitted but unbound |

All **14 names** occur in the matching **1,012-function / 2d3e88d9f**
canonical cohort. The diagnostic build emits **11** complete functions and
loads every emitted object in real four-vCPU KVM, with **4 admissions**.
First rejection classes (a)/(b)/(c) are **5/1/1**; three functions stop before
codegen. The [complete pilot table](../../experiments/v-verifier/type-idiom-pilots-2d3e88d-20261006.tsv)
retains every stage and raw first diagnostic. These are small pilots, not a
whole-cohort rerun or an admission gain over a matching control.

The two worker callbacks initially inspected use a scalarized `void *`, not
the claimed tagged-work encoding. Source inspection and M2's idiom sets
exclude them from the final tagged pilots; their extra diagnostic objects
and outcomes remain in the raw evidence. The replacement XArray functions
have actual pointer/value/internal-entry predicates. No function body is
handwritten or rewritten to simplify a pilot.

<a id="type-idiom-pilots-per-cpu-execution-evidence"></a>
## Per-CPU execution evidence

The C++ MC lifter imports native per-CPU globals as `.ksyms` and emits
`bpf_this_cpu_ptr` (helper 154). The verifier requires genuine per-CPU VAR
provenance for its input. The helper selects the current CPU instance and
returns readonly storage; no readonly cast creates a per-CPU flag. The final
objects contain **3 helper-154 calls** for `irq_fpu_usable` and **2** for
`rcu_is_cpu_rrupt_from_idle`. Layout recovery is not write authority or a
lifetime/reference contract.

The canonical measurement image admits both objects, but composition fails
before loading or binding a provider because `/dev/ebpfos-cohort` is absent.
That actual failed guest and pending-result report are retained. Native
control equality from this failed attempt is not counted as execution.

An isolated runtime image is then built from committed kernel **2d3e88d9f**,
using frozen C++ **3206638dcbc0d9df33a1fd5560e020b30b8b494e** to instrument
native entries and the existing generic cohort owner for **just these two
functions**. The kernel C sources remain the committed snapshot. Existing
Python orchestration invokes C++ passes and Kbuild; it emits no source/IR/ELF
repairs. This does not modify M2's source, build output or active image.

The two functions are freshly cut and compiled against this image's actual
BTF, symbols and KOperation IDs. Separate stock-load and composition guests
both reach `F_GUEST_END`, QEMU exit zero and empty console recovery. Both
objects pass, publish and bind; real native calls execute their compiled
bodies in the same BusyBox workload:

| Function | Stock admitted | Compiled calls | Fallbacks |
| --- | ---: | ---: | ---: |
| `irq_fpu_usable` | 1 | 1 | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 1 | 48 | 0 |

**2 admitted / 2 running / 49 compiled calls / zero fallbacks**, native-equal
stdout, workload exit zero and first divergence **−1**. This is a bounded
current-CPU read demonstration, not a proof of all per-CPU operations or all
input states. Explicit-CPU selection, writes, atomics, migration between
steps and reference/RCU transfer are outside the proven subset.
`rcu_is_cpu_rrupt_from_idle` reads CPU counters; it is not an RCU-pointer
lifetime pilot despite its name. The other admitted diagnostic examples
are not bound by the isolated two-function image and count as zero running.

LLVM **18.1.3**, stock Linux **7.1.8**, source IR/cohort from
`/workspaces/canonical/20261006-2d3e88d9f/`. Pilot runtime image SHA-256:
`6ce62772ff33e950b77091bef7cd7d938a64dc87ef1288722312564d16aa96a7`.
Every guest uses **four vCPUs / 3 GiB**, with no global lock, queue or resource
cap. Only the owned Kbuild output lock protects its files during construction.

Read-only form audits pass for the **11 diagnostic objects / 27 functions /
11 published exits / one KOperation sidecar**, and separately for the
**2 runtime objects / 6 functions / 2 published exits**. No indirect call,
reserved-register operand or invalid terminal is emitted. The previous
30 invalid-form fixes remain at their IR origins; this step does not change
them. The upstream classifier is unchanged (SHA-256
`e4a20c62e2a46eae253379992da8371ee0a6ea9871f83bdf065b71d5973194ac`).

<a id="type-idiom-pilots-census-priority-and-remaining-obligations"></a>
## Census priority and remaining obligations

The completed M2 current-source census (`de8da77e`) is retained as a small summary,
greedy coverage table and the fourteen pilot idiom sets. Its outcome labels
project prior e8e/5bc names onto the new pin: **1,008 joined / four unmeasured**,
not new-pin admissions. Its detectors can miss erased types and identify
candidates rather than prove protection, ownership or loop bounds.

Type investigation order follows measured prevalence: per-CPU **460 current
roots / 344 projected load rejections**; list/tree **260/210**, container
candidates **122/94**; RCU **97/74** and protected-load candidates **51/36**;
tagged-pointer candidates **59/40**; user-copy APIs **34/12**. These sets overlap.
Unions/bitfields are not separately counted, so their payoff is unranked.

The greedy model first covers **108** rejected roots only after per-CPU,
writable fields and mutating native effects are all handled. Its next
list/loop/lock/indirect bundle covers another **260**, and container views add
**43** after those bundles. This measures observed candidate-set coverage,
not predicted admissions. The readonly per-CPU pilot does not implement the
mutating effects in that first bundle.

The other five designs have not passed complete-function pilots. Container
recovery still lacks some early source enclosing evidence; trees also need
write authority and iteration/scope handling. RCU needs genuine lifetime and
reference transfer. User copies need bounded owned destinations, compatible
fault semantics and an appropriate entry/result contract. Tagged values need
a source encoding/discriminator proof rather than pointer arithmetic erased
into scalar bits. Union/bitfield storage needs an alternative-specific
pointer contract, preserved storage width and field/effect authority. Their
raw failures remain reported; no broad rollout or new whole-cohort running
gain is claimed. Arena compat provides isolation, not verification; none of
these successes is an arena-compat claim.

<a id="type-idiom-pilots-raw-evidence-and-retention"></a>
## Raw evidence and retention

`results/v-type-idiom-pilots-2d3e88d-20261006.tar.gz` retains source cut inputs,
all diagnostic and runtime objects, effective recipes, frozen C++ artifacts
and sources, native image/ELF/config/map, Kbuild commands/logs, native metadata,
helper/form audits, all five guest transcripts (including the failed
composition), and complete per-idiom outcomes. The retained image/ELF and
small source cuts are explicitly cited here; the large whole-kernel IR stays
on the canonical PVC. The old completed 6531 results remain compressed.

The abandoned pre-phase draft diagnostics are separately archived in
`results/v-aborted-union-scalar-design-switch-20261006.tar.gz`; no cohort
rebuild or guest from that draft is claimed. No removed Python generator is
restored or called. Completed owned transient cuts/guest files are reclaimed
and one owned kernel build variant is kept for reuse.

Archive: **1,053 files / 58,748,765 bytes**, SHA-256
`30724f55d15e83d00b208ee37494f7572699b1cd52e7ed7e816a93bee8891afc`.
All **1,052 payload hashes** verify after readback; `gzip -t` passes.
Expanded results and completed diagnostic/guest cuts are removed. The one
owned active kernel variant is retained for reuse.

**End counts: per-CPU pilot 2 accepted / 2 running, classes 0/0/0;
14-function diagnostic selection 4 accepted, classes 5/1/1.**

<a id="type-proof"></a>

## Original report: `experiments/v-verifier/TYPE-PROOF.md`

<a id="type-proof-type-provenance-on-the-pinned-per-function-cut-2026-10-04"></a>
# Type provenance on the pinned per-function cut (2026-10-04)

The selected matching-image cohort has **1,031 functions, 867 compiled BPF
objects, and 167 stock-verifier admissions** in
`results/u-closure-20261004/selected-round5/coverage.tsv`. The pinned Linux
image SHA-256 is
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
the linked Clang/LLVM 18.1.3 IR SHA-256 is
`c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`.
The running kernel is Linux 7.1.8. These are admissions, not composed
BusyBox executions.

<a id="type-proof-per-function-split"></a>
## Per-function split

The [TSV](../../experiments/v-verifier/type-proof-split.tsv) records every one of the **700 compiled but
unadmitted** rows, its first recorded failure, the raw first diagnostic, and
the typed-entry diagnostic where tested. The
[script](../../experiments/v-verifier/type_proof_split.py) regenerates it from
`results/v-type-proof-20261004/rejected-raw.tsv` and
`results/v-type-proof-20261004/fentry-ten/type-audit.tsv`.

| First-failure triage | Functions | Meaning |
| --- | ---: | --- |
| (a) Type provenance candidate | 72 | A scalar or unknown pointer reaches a memory access or a per-CPU pointer argument; source-level type may have been lost. |
| (b) Full type alone cannot clear the observed rejection | 53 | The diagnostic is a read-only write, range/loop/offset or pointer-operation restriction, or another typed verifier constraint. This is an observed first barrier, not a proof that no generic lowering could ever work. |
| Outside the proposed two-way type split | 575 | Import authority, BTF/ELF load, unsupported BPF form, or an interleaved diagnostic. These cannot honestly be called either lost type or intrinsically unprovable C. |

The 575 outside rows comprise 280 denied native imports or unregistered
KOperations, 178 libbpf open failures, 51 other program/ABI failures, 38
unresolved extern BTF names, 14 unknown opcodes, 13 libbpf load failures,
and one interleaved diagnostic. In particular, BTF FUNC visibility does
not authorize a native kfunc call. Seven compiled rows have an empty
`syscall` section; a load status without a loaded program is not verifier
admission. The stock-verifier split of *source C* into exactly (a) and (b)
cannot be certified from these artifacts: many functions never reach a
typed memory proof, and a function can have both a type loss and a later
independent verifier barrier.

<a id="type-proof-generic-typed-entry-experiment"></a>
## Generic typed-entry experiment

I exercised the existing generic `--entry-mode fentry` lowering on all
**125** rows whose baseline first failure was either `verifier_invalid_access`
(69) or a `verifier_pointer_type` rejection other than a denied native import
(56). It takes function parameters from the matching kernel BTF rather than
presenting an arbitrary synthetic byte-map pointer. This retains verifier
semantics and supplies real kernel pointer provenance; it does not assert a
type for a scalar loaded from a BPF map.

The four-vCPU KVM run compiled **124/125**, and the stock verifier admitted
**0/124**. Its raw coverage, objects and guest logs are under
`results/v-type-proof-20261004/fentry-ten/`. Guest logs explicitly identify
BTF argument types in 86 of the 124 loaded objects. Of the 72 (a)
candidates, 71 compiled in this run; their next visible barriers include
23 read-only accesses, 22 import/KOperation authority failures and ten
still-scalar pointers. The run therefore changes the selected cohort by
**0 compiled / 0 admitted**: it supplies no verified replacement object.
The selected totals remain **867 compiled / 167 admitted**. Composed
execution was not rerun, so no composed-count gain is claimed.

The failures identify why a type-only cast would be unsound. For example,
`find_filesystem()` loads the typed source global `file_systems` from a BPF
data map; the verifier then sees the loaded value as `scalar` and rejects
the dereference. The pinned BTF does not expose the static variable as a
usable VAR import. Retyping that scalar would claim kernel pointer
provenance that the stock verifier cannot establish. Conversely,
`arch_uprobe_clear_state()` has a `mm_struct` BTF argument in the typed
run, yet the verifier correctly rejects a write through
`rdonly_untrusted_mem`. `insert_vmap_area()` reaches a `ptr_rb_node`
container offset of `-16`, which the stock verifier rejects despite the
typed pointer. These require a real verifier-provable source or a different
component boundary, not an integer-to-pointer cast or a hidden runtime
substitute value.

No compiler rule was committed from this trial because none increased
stock-verifier admission. No runtime-checked fallback was used. Arena
compat isolation is not type verification. The raw guest result for
`anon_vma_clone` also demonstrates one console-interleaving false negative
in the selected table: its isolated KVM log at
`results/v-type-proof-20261004/anon-vma-isolated/guest.log` records
`PROGRAM f_probe_entry PASS` and `LOAD_RESULT 0`; the published cohort
count above is left at its recorded 167 pending a clean whole-cohort
selection.

<a id="type-proof-btf-var-provenance-check"></a>
## BTF VAR provenance check

I compared all 100 data-symbol references in the 124 typed-entry BPF
objects with VAR records in the exact guest `vmlinux` BTF. They have 79
distinct names, but only two have matching VAR entries:
`__percpu_rwsem_rc_dup_mmap_sem` and `rcu_tasks__percpu`. The 77 others,
including `file_systems`, `dup_mmap_sem`, `rcu_state`, and `emptied_ns`,
have no VAR entry that a typed extern import can bind. The raw inventory
is `results/v-type-proof-20261004/btf-var-pilot/{data-uses,data-btf}.tsv`.

For the two `uprobe_*_dup_mmap` roots, I tested an experimental native-data
import of the BTF-visible per-CPU VAR, using the pinned cut splitter and
the same fentry ABI. Libbpf resolved the VAR to guest BTF id 24985, and
both objects compiled and ran through the four-vCPU KVM load test. Both
were rejected at the original `type=scalar expected=percpu_ptr_` access:
the actual pointer came from `dup_mmap_sem.read_count`, whose containing
global is still copied into BPF map data. The source initializer points
that field at the imported VAR, but the containing global is mutable and
has no BTF VAR record. Replacing every later field load with its initial
value would require proof that the field never changes; the initializer
alone is insufficient. Raw plugin, objects, coverage and guest log are in
`results/v-type-proof-20261004/btf-var-pilot/`. This diagnostic import
is not a committed compiler rule. The selected cohort remains **867
compiled / 167 admitted**, with **72 (a) candidates / 53 (b) observed
first barriers** and 575 outside the two type classes. Composed execution
was not rerun.

<a id="type-proof-remaining-scalar-origins-after-typed-entry"></a>
## Remaining scalar origins after typed entry

The [13-row source-pattern table](../../experiments/v-verifier/typed-scalar-origins.tsv) identifies every
typed-entry first failure that still reported a scalar pointer or a scalar
where a per-CPU pointer was required. Eight load a kernel pointer through
a BPF data-map copy of a global, four receive a pointer-to-pointer or
`int *` output argument that the fentry verifier supplies as a scalar, and
one reads `task_struct.worker_private`, a `void *` field whose following
`struct worker *` cast carries no verifier trust. These are provenance
origins, not missing C spelling. `pcpu_next_md_free_region()` is a direct
example: BTF identifies its `pcpu_chunk *` first argument, but the second
`int *bit_off` argument is scalar at the stock verifier entry and its first
load is rejected.

The stock verifier's kernel-BTF access rule in
`kernel/kernel/bpf/verifier.c` also reports `only read is supported` for
ordinary writes through `PTR_TO_BTF_ID` unless the program type supplies
a dedicated `btf_struct_access` operation or the object was allocated by
the BPF program. This explains why recovering the fentry `mm_struct` type
in `arch_uprobe_clear_state()` exposes a read-only write rejection. A
compiler cast cannot make the native object writable under that rule.
Among the 72 first-failure (a) candidates, the typed-entry trial found
**zero confirmed type-only admissions**: 71 compiled and all 71 hit a
further stock-verifier or loader barrier. This does not prove no future
generic compilation rule can admit one, but it rules out treating BTF
metadata alone as the missing rule for this measured cluster. The cohort
remains **867 compiled / 167 admitted**, with **72 (a) first-failure
candidates / 53 (b) observed first barriers**, plus 575 other failures.

<a id="type-proof-typed-entry-with-the-existing-native-import-source-fallback"></a>
## Typed entry with the existing native-import source fallback

The first typed-entry test left denied native imports as a later barrier.
I reran the same 125 memory/type roots in four-vCPU KVM with the existing
generic `--denied-native-imports` source fallback and its matching-image
preflight-safe filter (`denied-third-union.txt`). All roots used the same
pinned image, cut splitter, BTF entry, and compiler revisions as the prior
typed-entry trial. Raw coverage, emitted objects and guest logs are in
`results/v-type-proof-20261004/fentry-denied/run/`.

This variant compiled **77/125** and the stock verifier admitted **0/77**.
Within the 72 first-failure (a) candidates, **45** compiled and **0** were
admitted. Expanding imported source exposed 34 unmapped inline-assembly
first failures and eight LLVM errors; among the compiled objects the first
failures were 35 general verifier rejects, 25 pointer-type rejects, 12
invalid accesses, four unresolved extern BTF names, and one libbpf load
failure. The per-root selector therefore has no verified object to add.
The measured 1,031-function result remains **867 compiled / 167 admitted**,
with **72 (a) first-failure candidates / 53 (b) observed first barriers**
and 575 other failures. No composed execution was claimed. This paired
trial confirms that the prior zero admission was not solely caused by the
denied-import barrier; it does not justify retyping map-loaded scalars.

<a id="whole-image"></a>

## Original report: `experiments/v-verifier/WHOLE-IMAGE.md`

<a id="whole-image-whole-image-type-rules"></a>
# Whole-image type rules

Regression recovery below comes from WK's completed stock-KVM batches, read with
its per-function verdict parser. All four original V losses are independently
accepted again; seven repaired bodies are confirmed including later losses.
WK `181325` now reports +75 admitted bodies (82 gained, seven lost), with no
per-rule attribution. Four new V losses stop in drivers before body verification.
No separate image round ran.

| Rule | Functions newly admitted in WK | Representative differential test |
|---|---|---|
| Checkpoint: packed-reader recheck candidate deferred while U tests the typed memory model; no compiler change shipped | 0 claimed; WK unchanged | Not run. Focused LLVM check only; raw candidate and core input in `results/v-packed-read-checkpoint-20261010.tar.gz` |
| Follow pointer and full-width address-word freezes through closed read graphs; preserve freezes, comparisons, branches and read exclusions | Pending WK. Core `perf_event_groups_first` emits four checked source reads through WK stages, completing the preceding prototype repair. Four repaired V regression drivers still compile | Existing volatile/barrier read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; NULL/live links covered. Both source functions and two readers independently accepted, 132 processed instructions under unchanged limits. Baseline rejects nullable memory. Five eligible graphs and six exclusions pass |
| Recover a promoted pointer's source identity through every real private caller, including another promoted formal; retain logical prototypes and executable values | Pending WK. Core `perf_event_groups_first`, from the 111 unknown-reference-size failures, emits a three-input BTF prototype with its actual `rb_node *` register and no removed cgroup input. Frozen-pointer reads are addressed by the rule above. Four repaired V regression drivers still compile | Existing read control after LLVM argument promotion: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words. Promoted leaf and three other globals independently accepted; 150 processed instructions under unchanged limits. Baseline rejects the removed opaque input. Eight exclusions cover missing/conflicting identities, public or escaping callers, cycles, unions, partial cells and annotations |
| Check dynamically indexed complete scalar cells in mapped source arrays through ordinary readers; retain indices, guards, widths and volatility, and leave bounded reads unchanged | Pending WK. Core `inactive_is_low`, from the 76 unbounded-memory failures, emits two checked counter reads through WK's stages without an added index restriction. Four repaired V regression drivers still compile | Existing global-array control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words and 4,096 distinct returned-value pairs. Root and two readers independently accepted; 1,054 processed instructions under unchanged limits. Baseline independently rejects the root's unbounded read; twelve exclusions cover source annotations, ambiguous/partial cells, atomics and unsupported indices |
| Describe complete integer-only records passed or returned in one LLVM register as scalar BTF; retain their logical source layouts for linking | Pending WK. Core `number` and `string` lose their unsupported `printf_spec` register descriptions through WK's stages, with executable instructions unchanged. Four repaired V regression drivers still compile | Existing argument control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences, including signed fields, nested records and record results. Both globals independently accepted; 79 processed instructions under unchanged limits. Baseline rejects the record result; source-layout mismatches, pointers, floating fields, padding, unions, bitfields and annotations remain excluded |
| Check decoded reads from complete integer fields independently of their other scalar consumers; preserve the field load, tag arithmetic and lookup calls | Pending WK. Core `get_work_pool` from the 113 scalar-memory failures emits BPF with its tag-decoded load checked. Four repaired V regression units still compile. The queued nullable-memory rules cover core `find_mergeable_anon_vma` and `ip6_compressed_string`; remaining core examples require writable pointer handling | Existing integer-read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words, decoded reads, lookup paths and NULL inputs. Seven functions independently accepted; 447 processed instructions under unchanged limits. Three eligible graphs and nine exclusions pass; baseline rejects scalar memory |
| Carry closed read addresses through caller-owned scalar words before source offsets without a usable non-null fact; recheck prepared bodies and recognize existing five-argument readers | Pending WK. Largest V cluster: 172 nullable-memory failures in `181325`. Core `find_mergeable_anon_vma` emits BPF with the incoming address in a word slot and its same two checked source reads. All four repaired V regression units still compile | Existing forwarded-read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words and NULL/live links. Five globals independently accepted, 132 processed instructions under unchanged limits. Guarded and explicitly non-null interfaces stay unchanged in focused checks; writers, escapes, atomics and annotated sources remain excluded |
| Lower closed memcpy source addresses through checked byte readers even when the source arguments fit registers; recheck copies reconstructed by optimization | Pending WK. Largest V cluster: 172 nullable-memory failures in `181325`. Core `ip6_compressed_string` emits BPF through WK stages with its 16-byte source copy replaced by a checked byte loop | Existing argument control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; fixed copies, lengths 0–7, NULL zero-length inputs and loaded pointer bits covered. Seven globals independently accepted, 525 processed instructions under unchanged limits. Writers, unknown calls and annotated source inputs remain excluded |
| Recognize loaded callback results as scalar address bits; retain the logical function signature for linking and check the closed read graph | Pending WK. Largest V cluster: 172 nullable-memory failures in `181325`. Core `wq_worker_last_func` compiles through WK stages with three checked reads instead of three raw pointer loads | Existing read control extended for callback results: 4,096 paired native/eBPF KVM cases, zero differences across six words, all eight selectors, NULL/loaded alternatives and input callback bits. Seven globals independently accepted, 217 processed instructions under unchanged limits; baseline rejects scalar memory. Invocation, unknown callees and annotated input contracts remain excluded |
| Define unused reader arguments as scalar zeros in LLVM; preserve the untrusted address, source widths, alignment and volatility | Pending WK next full run. Four newly unmeasured bodies compile: `rcu_normal_store`, `rcu_expedited_store`, `deferred_probe_timeout_setup`, `mount_param`. Their WK drivers carried an unrelated stack pointer into a reader at depth eight | Existing forwarded-read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; five globals independently accepted, 111 processed instructions under unchanged limits. Real Linux parser passes the former driver failure and independently verifies its callers; `_parse_integer_limit` still exceeds the stock 8,193-jump limit, so no parser execution comparison is claimed |
| Recognize bounded indexed global address cells; check every possible source offset, retain the mapped cell load and check downstream reads | Pending WK. Whole-image LLVM verification adds 195 checked reads in 94 functions, including generated helpers, none lost. Core `bpf_ksym_find` compiles through frozen WK stages with three checked reads and its original root load, sequence reads and retry barrier | Existing global-read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; both selected roots, NULL/live links and guards covered. Function and readers independently accepted, 433 processed instructions under unchanged limits; baseline rejects scalar memory access |
| Close numeric address observations stored into declared mutable integer/enum output slots; retain exact widths, offsets and stores, including the non-null output ABI after BTF recovery | Pending WK. Whole-image LLVM verification adds 17 checked reads across six functions and five address descriptions, none lost. `array_map_direct_value_addr` and `array_map_direct_value_meta` compile with two checked reads each; WK `151459` rejected nullable input reads. `parse_header` was already admitted | Existing output control: 4,096 paired native/eBPF KVM cases, zero differences; 64-bit address identity, 32-bit offsets, unchanged error outputs and guards agree. Function and reader independently accepted, 267 processed instructions under unchanged limits; baseline rejects nullable input memory |
| Close loaded-address graphs across PHI/select choices; check every origin before copying bits into complete unowned slots | Pending WK. Whole-image LLVM verification adds six writer descriptions and seven checked reads, none lost. Core `hrtimer_update_next_event` gains a 640-byte writable requirement with both stores and executable sections unchanged; WK `151459` stopped at a store through its read-only untrusted record input. `rcu_segcblist_advance` was already admitted | Existing output control: 4,096 paired native/eBPF KVM cases, zero differences across six words; loaded/NULL choices, address identities and guards covered. Writer and reader independently accepted, 248 instructions under unchanged limits; baseline rejects nullable writer memory. Incoming/fabricated origins, writes through selected pointers, escapes, owned slots and atomic copies remain excluded |
| Treat const integer/enum union members as read aliases when a separate mutable numeric view covers the access; prove zero fills using complete pointer slots before overlapping short numeric views | Pending WK. Whole-image LLVM verification adds two writer descriptions, none lost: `inode_init_once` (504 bytes) and `vma_set_page_prot` (192 bytes). `inode_init_once` emits identical executable sections through WK stages; both previously rejected nullable memory | Existing output control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; zero fill, self-links, RCU NULL initialization, volatile writes, 32-bit atomic wraparound and guards covered. Writer independently accepted, 153 instructions under unchanged limits; baseline rejects nullable memory. Qualification/ownership, partial slots and nonzero pointer fills remain excluded |
| Keep read graphs closed across complete local pointer-slot copies; use exact stack/source layouts from declarations or whole-object assignment markers | Pending WK. Whole-image LLVM verification adds 85 checked reads in 29 functions, none lost; core `find_mergeable_anon_vma` emits BPF with two checked input reads and its original iterator/callee calls | Existing output control: 4,096 paired native/eBPF KVM cases, zero differences across six words, including NULL/live saved addresses. Caller, iterator reader and two memory readers independently accepted, 113 processed instructions under unchanged limits; baseline rejects nullable memory. Owned/RCU/const, partial/outside/dynamic/untyped slots and atomic graphs excluded; existing incoming-copy regressions pass |
| Retain a writable record contract when it saves an incoming read address and observes it through a compiled read-only callee; recheck bodies and preserve extracted read contracts | Pending WK. Whole-image LLVM verification adds one contract, none lost: `set_default_d_op`, 1,280 bytes. Its executable sections remain identical; WK `151459` rejects its nullable record access | Existing output control: 4,096 paired native/eBPF KVM cases, zero differences across six words; NULL/live inputs and saved-address identity covered. Writer, callee and reader independently accepted, 124 processed instructions under unchanged limits; baseline rejects nullable memory. Mutating/unknown callees, source annotations and partial/owned slots excluded; extraction and changed bodies checked |
| Recognize complete global pointer/address-word cells at fixed record and array offsets; retain cell loads, guards and ordering, and check downstream reads through ordinary readers | Pending WK. Whole-image LLVM verification adds 343 checked reads in 120 functions, with no lost read graphs. Core allocation routine `__absent_pages_in_range` emits BPF with four checked reads through `memblock.memory.regions` | Existing global-read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words. Three exports and two readers independently accepted, 477 processed instructions under the unchanged 1,000,000 limit; baseline rejects scalar memory access. Writes, escapes, annotated/atomic/partial cells, unions and dynamic cell offsets excluded |
| Carry numeric-only pointer inputs in address-word slots even for small signatures; retain hashes, comparisons and container offsets without granting a pointee | Pending WK. Whole-image preparation and LLVM verification pass; 303 additional argument profiles are compiler descriptions, not admissions. Core `__lookup_mnt` emits an address-word record through WK stages | 4,096 paired native/eBPF KVM cases, zero differences across six words. Hash and container observers independently accepted (307 instructions); previous compiler rejects nullable `container_of` arithmetic. Extracted interfaces and changed bodies checked; reads, writes, escapes and reconstructed index bases excluded |
| Preserve required memory null exclusion through constant byte offsets and pointer joins; retain actual object bounds | Two bodies restored in completed WK `181325` batches: `proc_pid_arch_status` and `seq_put_decimal_ull`. The latter's load still rejects separate callee `seq_put_decimal_ull_width` for nullable memory; mixed full-run delta +75; no per-rule attribution | Existing output control: 4,096 paired native/eBPF KVM cases, zero differences. Both globals independently accepted, 64 instructions under unchanged limits; old checker rejects `buffer + 8`. Stock KVM still rejects an out-of-object variant |
| Preserve decoded scalar atomic memory footprints through KOperation calls so writable argument analysis sees the original accesses | Four bodies restored in completed WK `181325` batches: `refcount_inc.3570` (four-byte contract), `ihold`, `iput_not_last` and `internal_container_klist_get` (504-byte contracts). Each load succeeds and independently accepts its named global; mixed full-run delta +75; no per-rule attribution | Original `refcount_inc.3570`: 4,096 paired cases, native canonical Linux and compiler-generated eBPF in separate KVM boots, zero differences across six words. All 128 edge selections cover zero, signed boundaries and saturation (512 saturated outputs). Independently accepted, 48 instructions under unchanged limits. Positive counters 1–256 also pass 4,096 pairs |
| Initialize literal undefined integer call operands after optimization, preserving defined arguments and prototypes | `free_area_init_core` body restored in completed WK `181325` batch; all three zone calls emit `r3 = 0`. Its load still rejects separate callee `init_currently_empty_zone` at a memory store without a terminating diagnostic; mixed full-run delta +75; no per-rule attribution | Existing output control in separate KVM boots: old ABI pass rejects `R3 is not a scalar`, repaired pass accepts with zero differences. Focused tests preserve pointers, defined integers, intrinsics, wide integers and host-target operands |
| Retain numeric length/count uses across real callees and extraction; check integer call results before treating pointer observations as numeric | Pending next WK full run. Whole-image preparation/LLVM verification passes; core `strstr` gains an untrusted needle input and one checked byte read (two total, no raw byte loads). Both versions emit BPF | Existing read control: 4,096 paired native/eBPF KVM cases, zero differences across six words, lengths 0–31 and equal/different buffers. Four globals independently accepted, 1,349 processed instructions under the unchanged 1,000,000 limit; baseline rejects the pointer result. Reconstruction, stores, unknown calls and integer memory indices stay excluded |
| Carry read-only input views through scalar-return callers as address words; follow pointer and decoded integer call results and check downstream reads | Pending next WK full run. Whole-image preparation adds 149 function profiles; core `kstrtoull`/`_kstrtoull` gain checked reads and retain source linking types. No isolated compilation gain | Existing read control: 4,096 paired native/eBPF KVM cases, zero differences across six words. Eleven globals independently accepted, 201 processed instructions under the unchanged 1,000,000 limit; baseline rejects a read through a scalar call result. Writes, escapes, atomics and unknown calls remain excluded |
| Retain bounded writer extents and return same-object cursors as scalar byte offsets; reconstruct the source view at calls | One confirmed newly admitted: `ip6_string` in WK `151459`, after rejection in `121314`. Both rules are present in the new compiler and absent in the old; isolated effect unavailable in the mixed +17 run. `put_dec_trunc8` and `put_dec_full8` still reject unbounded accesses | Existing bounded-writer and cursor-result controls: 8,192 paired native/eBPF KVM cases total, zero differences across six words. Writers independently accepted, 2,021/1,876 processed instructions under unchanged limits; old compilers reproduce nullable memory or pointer/scalar arithmetic failures |
| Check addresses calculated from ordinary source integer inputs; retain scalar interfaces, integer arithmetic, volatility and barriers | Pending WK full run containing this rule. Whole-image LLVM checks add 26 checked reads across 11 functions, nine with prior WK scalar-access rejections. Core `native_apic_mem_read` gains one checked read after assembly lowering and still compiles; these are lowering counts, not admissions | Existing read control compiled as separate units: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 NULL and 2,048 live states, all eight tags/elements, signed address words and 32-bit offsets. Six globals independently accepted; previous compiler rejects scalar memory access |
| Check reads through addresses stored in global integer words; retain cell loads, decoding and volatility | Pending next WK full run. Whole-image LLVM checks pass: 59 additional checked reads across 25 functions, including WK scalar-access rejection `early_ioremap_pmd` and six in core allocation function `krealloc_node_align_noprof`, which still hits an opcode failure; these are lowering counts, not admissions | Existing read control, compiled as separate units with shared source cells: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 NULL and 2,048 live states, all eight tags/elements. Five globals independently accepted; previous compiler rejects scalar memory access |
| Read pointer-derived integer indices through checked readers; carry incoming addresses in the existing argument record and retain source linking types | Pending next WK full run. Whole-image preparation adds four reader interfaces: `set_ps_flags`, `is_free_buddy_page`, `find_entry`, `find_subdir`; LLVM type/argument verification passes. The two core page functions gain checked reads; no isolated compilation gain | Existing read control compiled as separate units: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 NULL and 2,048 live inputs, backward offsets 0–3 and all eight elements. Four globals independently accepted; previous compiler rejects the negative offset |
| Carry incoming or mixed returned read views through caller-owned address words; check reads separately and retain source linking types | Pending next WK full run. Whole-image preparation describes 94 functions; LLVM type/argument verification passes. Core `strchr`, `strnchr` and `__next_zones_zonelist` gain checked reads and scalar result-compatible inputs; no isolated compilation gain | Existing read control, compiled as separate units: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,496 NULL and 1,600 live results, all eight byte offsets. Eight globals independently accepted; previous compiler cannot pass the returned scalar into the next reader's pointer interface |
| Retain a writer's complete source extent when it also calls a closed reader through an exact record or const subobject view | Pending next WK full run. Whole-image LLVM verification adds 12 writer contracts, none lost; core `mark_ptr_or_null_reg` gains its 112-byte contract and passes the linked non-null call check that failed previously | Existing link control compiled as separate units: 4,096 paired native/eBPF KVM cases, zero differences across six words; all eight tags, NULL/live cursors and limits 0–3. Six globals independently accepted; previous compiler rejects nullable writable memory |
| Check closed scalar-only reads through ordinary readers; erase native record identity only from the physical read interface, retaining source linking types | Pending next WK full run. Whole-image LLVM verification adds 4,968 checked reads; core `ip6_string` gains three while retaining stores, masks, shifts and joins | Existing read control: 4,096 paired native/eBPF KVM cases, zero differences across six words; volatile 8/16/32/64-bit fields, union-byte selection, signed bitfields and NULL-preserving forwarding. Eight globals independently accepted |
| Retain exact source records on extracted writer declarations; forward complete matching subobjects and check reads through compiled scalar address results | Pending next WK full run. Whole-image LLVM verification adds 885 checked reads; core `xas_find_conflict` and `xas_find` gain 56-byte state contracts and nine/eight checked reads, preserving stores, masks, joins and volatility | Existing link control, compiled as separate units: 4,096 paired native/eBPF KVM cases, zero differences across six words; all eight tags, NULL/live cursors and limits 0–3. Five globals independently accepted; previous compiler fails the required non-null call contract |
| Save loaded or decoded read cursors in complete unowned source slots; check origins and every downstream read separately | Pending next WK full run. Whole-image LLVM verification adds 100 checked reads; core `xas_find_marked` gains its 56-byte writer contract and 15 checked reads, retaining 11 stores, masks, joins and four volatile reads | Existing link control: 4,096 paired native/eBPF KVM cases, zero differences across six words; all eight tags, NULL/live cursors and iteration limits 0–3. Cursor, address reader and both word readers independently accepted; previous compiler rejects nullable memory |
| Retain complete read graphs and source prototypes on extracted callee declarations; recheck real bodies and remove stale profiles | Pending next WK full run. Whole-image LLVM verification passes; no isolated compilation gain in the three core diagnostics | Existing forwarded-link control compiled as separate units: 4,096 paired native/eBPF KVM cases, zero differences across six words; NULL/live links, scalar-only forwarding and a non-first pointer input. Both callers, callee and readers independently accepted; previous compiler rejects nullable memory |
| Follow full-width AND/OR/XOR address decoding in closed read graphs; retain masks and keys, check each dereference in ordinary readers | Pending next WK full run. Whole-image LLVM verification adds 17 checked reads, including ten in core `lookup_address_in_pgd_attr`; its masks, branches, stores and output contracts are unchanged | Existing encoded-address control: 4,096 paired native/eBPF KVM cases, zero differences across six words; all eight tags, high-bit restoration, XOR keys and 2,048 zero sentinels. Both decoders and readers independently accepted; previous compiler rejects scalar memory |
| Include returned loaded address bits in closed read graphs and writer-slot observations; keep the existing scalar result ABI and source result types | Pending next WK full run. Whole-image LLVM verification passes; core `xas_start` gains its 56-byte writer contract and six checked reads, retaining all three stores | Existing volatile-link control: 4,096 paired native/eBPF KVM cases, zero differences across six words; NULL, live-address and encoded-error results. Root and reader independently accepted. Previous compiler rejects nullable memory; a separate returned-pointee write remains rejected as scalar memory |
| Expand selected read-only `memcpy` sources into byte loads before extraction; carry their addresses in argument slots and check the loads in ordinary readers | Pending next WK full run. Whole-image LLVM verification passes; `vfs_path_parent_lookup` now emits BPF. Devres tracepoints pass the argument ABI, then fail assembly/opcode 22 | Existing ABI control: 4,096 paired native/eBPF KVM cases, zero differences across six words, including lengths 0–7, NULL inputs and aliased output scalars. Root, forwarding function and readers independently accepted; previous compiler fails stack arguments and `memcpy` codegen |
| Accept the retained read-graph attribute during address argument conversion; recheck available definitions | Pending next WK full run. Prepared address count remains 70; no isolated core compilation gain. `__ftrace_set_clr_event_nolock` compiles in both versions; its locking wrapper still fails x86 assembly lowering | Existing forwarded-copy control: 4,096 paired native/eBPF KVM cases, zero differences across six words; copying, NULL inputs and output aliases covered. Root and forwarding global independently accepted. Previous compiler fails stack arguments; changed writers, atomic reads, unknown calls and graph values remain excluded |
| Recover promoted pointer types through local/inlined pointer values, nested field loads, uniform source arrays and agreeing merges | Pending next WK full run. Whole-image LLVM verification passes; 11 additional source prototypes (16 pointer values), no lost prototypes. Core `invoke_bpf_prog` now emits BPF; previous compiler fails stack arguments | Existing promoted-argument control: 4,096 paired native/eBPF KVM cases, zero differences; both link selections and NULL/live payloads. Named global independently accepted. Conflicting source types, unknown merges and partial-element strides remain rejected |
| Bind known NULL pointer inputs at ordinary direct calls that still exceed four memory registers; compile the real specialized body with its remaining source types | Pending next WK full run. Whole-image preparation creates 33 bodies and passes LLVM verification; these are not admissions. Core `proc_dointvec` and `btf_resolve_size` now emit BPF through WK stages; tracepoint callers still fail the return-address opcode | Existing argument control: 4,096 paired native/eBPF KVM cases, zero differences across six words; conditional volatile writes and aliases covered. Specialized global independently accepted. Old per-function caller fails argument count; dynamic bindings, musttail and source-type mismatches remain protected |
| Close read-only argument graphs through ordinary callees, including non-first inputs and copies of loaded addresses into complete unowned slots; retain the read profile before extraction | Pending next WK full run. Largest active V compile cluster: 161 argument ABI failures. Preparation describes 14 additional address arguments and passes whole-image LLVM verification; `bpf_get_uprobe_info` emits BPF, while `arch_prepare_bpf_trampoline` still fails an inner callee ABI | Existing argument control: 4,096 paired native/eBPF KVM cases, zero differences across six words; all 16 NULL/link/output-alias combinations covered. Root and reader independently accepted. Previous compiler fails stack arguments; changed writer bodies and mismatched source records remain rejected |
| Keep caller-owned source return views on the caller debug frame after ordinary inlining | Pending next WK full run. WK `035116` reports 126 carrier failures, including 70 previously compiled functions; whole-image LLVM verification now passes and `console_on_rootfs` emits BPF through WK stages | Existing argument control: 4,096 paired native/eBPF KVM cases, zero differences; 2,048 NULL and 2,048 encoded errors. Named global independently accepted; old pass reproduces the debug-scope error; executable IR unchanged |
| Recover promoted pointer parameters from exact source field loads at every direct caller; retain the original logical prototype before extraction | Pending next WK full run. Preparation projects 25 pointer values in 15 functions and passes whole-image LLVM verification; these are not admissions. Core `check_reg_type` and `__process_kf_arg_ptr_to_graph_root` now emit BPF through WK's compiler stages | Existing argument control: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 NULL/live and direct/record-caller cases each. Promoted function, callers and readers independently accepted. Previous compiler fails stack arguments; incompatible pointer-field targets still fail linking |
| Make LLVM by-value record copies explicit in private callee storage; retain complete source prototypes before extraction | Pending next WK full run. Whole-image LLVM verification passes; six lowered arguments are not admissions. Core `arg_track_join` loses its stack-argument failure but still fails aggregate-return codegen | Existing argument control: 4,096 paired native/eBPF KVM cases, zero differences across six words, including an aliased output, private volatile writes and initialized padding. Root and reader independently accepted; previous compiler fails the by-value ABI; incompatible source members still fail linking |
| Pack inputs of pointer-returning functions; describe the physical return register as integer bits and retain the source pointer prototype for linking | Pending next WK full run. Core `mempool_create_node_noprof` now emits BPF through WK's compiler stages. Whole-image LLVM verification passes; 35 additional packed functions are not admissions | 4,096 paired native/eBPF KVM cases, zero differences across six words: 1,300 NULL and 2,796 encoded errors. Named global independently accepted. Previous compiler fails stack arguments or the stock pointer-return prototype check; source return-record mismatches still fail linking |
| Put converted address words in caller-owned argument slots, including numeric observations; allow fewer register arguments. Follow closed read chains and ignored forwarding, retaining source linking types | Pending next WK full run. Core `__bpf_trace_devres` emits one pointer, one scalar and a 32-byte record; whole-image lowering passes LLVM verification. WK's active earlier snapshot has +33 compilation gains from argument ABI, admission pending | 4,096 paired native/eBPF KVM cases with real pointer inputs, zero differences across six words; 2,048 NULL/live each. Named global independently accepted. Previous compiler rejects the real-pointer caller with `R2 is not a scalar`; limits unchanged |
| Give optimized unused/read-only arguments their actual access profile ahead of retained writer requirements; preserve logical source types when erasing pointees | Pending next WK full run; core `mm_free_global_asid` no longer describes `void *` as a non-null writable object. Source instructions unchanged; WK's latest table still reports its old prototype failure | Existing record control: 4,096 paired native/eBPF KVM cases, zero differences across six words. Stores disappear through ordinary optimization; unused and read-only globals independently accepted. Previous compiler fails its non-null call requirement |
| Carry excess closed read-only addresses in the caller-owned argument record, retaining four pointer registers; check the source scalar loads in ordinary global readers and retain logical linking types | Pending next WK full run; five address slots in four canonical functions described, not admissions. `ZSTD_buildFSETable_body_bmi2` now emits BPF through WK's compiler stages; whole-image LLVM verification passes | Existing argument control extended with five volatile inputs: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 NULL and 2,048 live addresses. Root and reader independently accepted, limits unchanged. Previous compiler reproduces stack-argument failure; typed linker rejects different source records |
| Describe by-value records split into exact LLVM pointer/scalar fields before extraction and ordinary argument packing; retain logical source layouts | Pending next WK full run; original `__copy_xstate_to_uabi_buf` now emits BPF through WK's compiler stages. Eight source prototypes projected, not admissions; whole-image LLVM verification passes | Generic split-record control: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 NULL and 2,048 live field values. Global independently accepted; previous compiler reproduces stack-argument failure; linker rejects a different record layout |
| Replace wholly unused excess pointer inputs with zero scalar arguments before packing; retain logical source types, caller operand effects and musttail prototypes | Pending next WK full run; `ftrace_cpudump_callback` and `irq_domain_xlate_onecell` now emit BPF through WK's compiler stages. Preparation retains native executable bytes | Existing argument control: 4,096 paired native/eBPF KVM cases, zero differences across six words; global independently accepted. Previous compiler reproduces stack-argument failures; linker still rejects different source pointer records for ignored arguments |
| Pass numeric-only excess pointer arguments as their scalar address values; retain source pointer types across extracted declarations and ordinary scalar packing | Pending next WK full run; core `__bpf_trace_devres` now emits BPF with one original pointer, three scalar registers and two scalar slots. Preparation retains its native executable bytes | Existing address-argument control: 4,096 paired native/eBPF KVM cases, zero differences; global independently accepted. Previous compiler reproduces stack-argument codegen failure; linker still rejects different source pointer records |
| Describe private LTO argument promotion/removal before whole-image extraction exports each body; retain source-sized scalar types and existing pointer identities | Pending next WK full run; core `__perf_tp_event_target_task` now emits BPF with four pointer registers and two scalar slots. Preparation leaves its executable instructions and physical source signature unchanged | Existing promoted-argument control: 4,096 paired native/eBPF KVM cases, zero differences; promoted global independently accepted. Unprepared control reproduces the stack-argument codegen failure |
| Describe source enclosing-record suffixes as required writable bytes; retain scalar accesses and check nested reads through word readers. Size WK test inputs from the compiled contract | Pending next WK full run; core `min_vruntime_cb_rotate` gains two 240-byte suffixes, preserves all ten store operations and its source signature. WK `191144` still rejects its old 24-byte member view | Existing enclosing-record control: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 each writing/inactive and NULL/live child paths. Global independently accepted; previous compiler reproduces nullable-memory rejection |
| Infer generic memory contracts from source arguments and access graphs when LLVM symbols differ from debug names; keep native BTF matching on the actual symbol | Pending next WK full run; core `btf_id_cmp_func.10397` gains two read-only untrusted arguments with identical executable bytes and source signature. WK `151701` stops at its unknown pointee size | Existing read-only control with a renamed LLVM symbol: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 each NULL/live paths, all eight byte-window offsets. Global independently accepted; previous compiler reproduces the unknown-size rejection |
| Describe union intervals that are mutable scalar storage in every alternative; preserve all accesses and ordering | Pending next WK full run; core `noop_dirty_folio` gains its writable record contract with identical executable bytes and source signature. WK `151701` rejects its nullable access at instruction 7 | Existing union/atomic control: 4,096 paired native/eBPF KVM cases, zero differences across six words; 1,920 atomic sets, 2,176 already-dirty paths, guard and pointer words unchanged. Global independently accepted; previous compiler reproduces nullable-memory rejection |
| Keep bounded scalar-record writer contracts while outlining closed nested pointer reads | Pending next WK full run; core `vfs_setpos` keeps its source signature, gains its 168-byte writer contract and emits BPF through WK's normal compiler stages. WK `151701` rejects its nullable access at instruction 13 | Existing mixed record control: 4,096 paired native/eBPF KVM cases, zero differences across six words; 1,760 writes, 2,336 unchanged paths, 2,048 each NULL/live links. Writer and both readers independently accepted; previous compiler reproduces nullable-memory rejection |
| Describe closed copies of loaded address representations through complete unowned output slots; retain output requirements across checked integer reads | Pending next WK full run; core `in_task_stack` gains its checked input reader and non-null output-record contract, preserving its source signature, comparisons and stores | Existing address-range control: 4,096 paired native/eBPF KVM cases, zero differences across six words; 1,512 inside, 2,584 outside, 64 wrapped ends. Root and integer reader independently accepted; previous compiler reproduces nullable-memory rejection |
| Preserve required writable extents through extracted callee declarations; require complete mutable scalar coverage | One confirmed newly admitted: `__file_ref_put` in WK `191144`; isolated rule total unavailable in the mixed +92 run. Core writer bytes and source signature are unchanged | Existing writer control compiled with separate caller types: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 writing paths, 2,048 inactive paths, 320 wrapping updates. Named global independently accepted; previous compiler cannot prove the required non-null call argument |
| Recognize BPF comparison intrinsics in closed numeric-use graphs; retain predicates, operands and branches | Pending next WK full run; prepared core `folio_pte_batch` gains its read-only folio contract with identical executable bytes and source signature | Generic comparison/read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; 3,968 greater and 128 less-or-equal cases. Independent global accepted; previous compiler rejects nullable arithmetic |
| Include bounded masked/guarded GEP intervals in scalar-buffer and record writer contracts; preserve accesses and atomic ordering | Pending next WK full run; six canonical parameters gain descriptions, including `find_get_entries`, `find_lock_entries` and `__e820__range_add`. WK `151701` still stops these core bodies at assembly or printk dependencies | Generic indexed-writer control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; 1,024 per index, 644 ordinary and 416 atomic wrapping updates. All three writers independently accepted; previous compiler rejects nullable arithmetic |
| Include fixed memcpy/memmove/memset intervals in scalar/void output-buffer contracts; retain overlap and source types | Pending next WK full run; original `hchacha_block_generic` gains a 32-byte output contract with identical executable sections | Generic fixed-buffer control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; 1,024 cases each unchanged, overlapping move, fill and move-then-fill. Independently accepted; previous compiler rejects nullable memory |
| Describe complete source pointer slots for NULL writes, zero fills and numeric observations; retain qualifiers and source types | One confirmed newly admitted: `arch_uprobe_init_state` in WK `191144`; isolated rule total unavailable in the mixed +92 run | Original `arch_uprobe_init_state` and `mutex_init_generic`: 8,192 paired KVM cases, zero differences; both independently accepted. Previous compiler reproduces the arch routine's nullable-store rejection with identical executable bytes |
| Carry complete writable record contracts through closed scalar-member calls; preserve non-null member addresses at calls | Pending next WK full run; seven source parameters gain the writer profile. Core `event_trigger_parse_num` has identical code with a writable output-record contract; its previous WK check stops at a callee prototype | Generic record/scalar-call control: 4,096 paired KVM cases, zero differences across six words; 2,048 writing and 2,048 unchanged paths, 320 wrapping updates. Wrapper independently accepted; previous compiler refuses its missing non-null contract |
| Describe integer bitfield storage units as required writable bytes; retain masks, access widths and source layouts | One confirmed newly admitted: `ptrace_fill_bp_fields` in WK `191144`; isolated rule total unavailable in the mixed +92 run. Its executable code is unchanged | Generic bitfield-output control: 4,096 paired KVM cases, zero differences across six words; 2,048 conditional writes and 2,048 unchanged high-field paths. Previous compiler rejects nullable storage |
| Describe fixed scalar/void output buffers by their required writable byte extent; retain source pointer types and instructions | Pending next WK full run; +10 parameter descriptions, not admissions. Core `get_avenrun` keeps identical code with a 24-byte output contract | Generic array-output control: 4,096 paired KVM cases, zero differences across six words; 2,048 conditional writes and 2,048 unchanged paths. Previous compiler rejects nullable output memory |
| Preserve scalar-record write contracts through closed calls and whole-image extraction; keep source record identity, offsets and calls | Pending next WK full run; +8 parameter descriptions, not admissions. WK currently rejects `radix_tree_iter_tag_clear` for nullable memory; core accounting/signal targets remain compilation-blocked | Generic record-output control: 4,096 paired KVM cases, zero differences across six words; 2,048 write and 2,048 unchanged paths, including 320 wrapping additions. Both record globals independently accepted; previous compiler refuses the wrapper’s missing non-null contract |
| Describe writable scalar fields from complete source record layouts; retain instructions and require non-null incoming objects | Pending next WK full run; +53 parameter descriptions, not admissions | Original core `__setparam_fair`: 4,096 paired KVM cases, zero differences across five fields and the return; both clamp limits, 960 interior values and 32 default-runtime cases. Previous compiler rejects nullable output memory with identical executable instructions |
| Preserve complete scalar-output contracts through closed writer calls and whole-image extraction; keep the calls and require non-null incoming objects | Pending WK's next full run; canonical LLVM analysis adds 110 parameter descriptions, not admissions | Generic scalar-output control: 4,096 paired KVM cases, zero differences across six words; 2,048 writes and 2,048 unchanged-output paths. Previous compiler refuses the wrapper's missing non-null contract |
| Retain numeric address observations and existing read-only/no-capture call contracts when describing read-only arguments | Pending WK's next full run; canonical LLVM verification adds 189 parameter descriptions, not admissions | Generic incomplete-record/field control: 4,096 paired KVM cases, zero differences across six words; live, NULL and encoded error pointers covered. Previous compiler rejects the incomplete pointee size |
| Describe bounded integer atomic writers as complete writable objects; keep atomic operations and ordering | Pending WK's next full run; both original global-lock routines emit BPF with four-byte contracts and unchanged code | Generic scalar-output control: 8,192 paired KVM cases, zero differences across six words; 4,096 atomic cases include 2,048 successful and 2,048 failed compare-exchanges and 1,065 wrapping additions. Previous compiler rejects nullable atomic memory |
| Describe conditional integer/enum outputs as complete writable objects; require non-null incoming objects even on nonwriting paths | Pending WK's next full run; canonical LLVM verification adds 207 parameter descriptions, not admissions | Generic scalar-output control: 4,096 paired KVM cases, zero differences across six result/state words; 2,048 writes and 2,048 unchanged-output returns. Three globals independently accepted; previous compiler rejects nullable output memory |
| Follow closed read graphs through encoded integer fields, low-tag masks and source address discriminators | Pending WK's next full run; whole-image LLVM verification outlines 4,123 reads versus 4,093, not admissions | Generic encoded-word/offset control: 4,096 paired KVM cases, zero stored-result differences; all seven readers independently accepted. Covers all eight tags, live bases, NULL sentinels and tagged/untagged tail addresses; previous compiler rejects nullable memory |
| Describe always-written integer/enum output pointees as complete writable memory; check non-null objects at incoming calls | Pending WK's next full run; whole-image LLVM verification adds 91 argument descriptions, not admissions | Generic 32/64-bit output and volatile update control: 4,096 paired cases in separate native/eBPF KVM boots, zero stored-result differences; both globals independently accepted. Previous compiler rejects nullable output memory |
| Full x86 barriers to system SC fences; late BPF exchange uses initialized stack storage | Not isolated in the mixed WK delta | Original `rcu_segcblist_init` / `rcu_segcblist_add_len`: 2,048 paired KVM cases, zero return or state differences |
| Default ELF visibility for global BPF exports preserves independent prototype checking | Not isolated in the mixed WK delta; `siginfo_layout` and `__printk_cpu_sync_put` independently admitted | Original core `siginfo_layout`: 4,096 paired cases, zero differences, eleven results |
| Carry extra integer arguments in a caller-owned array; retain logical scalar types for linking | Not isolated in the mixed WK delta | Generic seven-argument ABI control: 4,096 paired cases, zero differences; independently accepted global |
| Stock zero-extent read-only contract for unobserved void/primitive pointer arguments; NULL for unobserved direct-call operands | `__bpf_prog_ret1` newly independently admitted; isolated total unavailable | Original `__bpf_prog_ret1`: 4,096 paired cases, zero differences; independently accepted global |
| Keep up to four pointer arguments in registers for wide signatures; carry only integers in the array | Not isolated in the mixed WK delta | Generic nine-argument ABI control: 4,096 paired cases, zero differences, 3,076 results; independently accepted global |
| Select small immutable data-table contents directly; preserve actual pointer roots, modular GEP indices and dominating source index tests | Pending next WK full comparison; LLVM verification across the image passed (348 functions transformed, not an admission count) | Original `intel_pmu_event_map`: 4,096 paired cases, zero differences, nine results. Generic pointer-table control: 4,096 paired cases, zero differences, three results. Both independently accepted globals |
| Complete empty forward enum descriptions from one unannotated matching-image definition, including enum64 | Pending next WK full comparison; whole-image LLVM verification passed (four descriptions completed, not an admission count) | Generic nested-enum control: 4,096 paired KVM cases, zero differences, 1,236 results; independently accepted global |
| Project private prototypes after LLVM argument promotion/deletion before lowering wide signatures; retain fixed allocas in the new entry block | Pending next WK full comparison; whole-image LLVM verification passed (15 prototypes projected, not an admission count) | Generic promoted/deleted-argument control: 4,096 paired KVM cases, zero differences, 3,460 results; independently accepted global |
| Lower native SysV integer/pointer varargs to caller-owned GP/overflow storage; keep copied list offsets as separate scalar fields | `sscanf` newly independently admitted in WK `042115`; isolated total unavailable, its closure rejects at `vsscanf` | Generic native-ABI control: 4,096 paired KVM cases, zero differences, 3,968 results; independently accepted global. Covers signed integers, pointer dereference/equality, GP-to-overflow transition, observed GP offset, repeated start and copy |
| Pack valid direct-only targets independently of unrelated unrecoverable prototypes with the same LLVM shape; keep indirect groups consistent | Pending WK's next full run; whole-image LLVM verification packs 571 functions versus 568, not admission counts | C-derived ABI collision control: 4,096 paired KVM cases, zero differences, 4,086 results; independently accepted global. The old compiler leaves the unchanged C body unable to codegen when the unrelated declaration is present |
| Describe one-field integer records with their actual integer register BTF; retain original record layout for linking | Pending WK's next full run; whole-image LLVM verification corrected 128 descriptions in 101 functions, not admission counts | Original `pgprot2cachemode`: 4,096 paired KVM cases, zero differences, three results; independently accepted global |
| Resolve native types and stock argument contracts by executable symbol after debug-name changes; retain layout checks | Pending WK's next full run; full-image LLVM recovery retains 6,080 parameter contracts, not admissions | Original `__bpf_prog_ret1` with a renamed debug scope: 4,096 paired KVM cases, zero differences; independently accepted global |
| Emit zero-extent BTF for unobserved record/function pointers; preserve source types for linking | Pending WK's next full run; whole-image LLVM verification changes 2,418 argument descriptions in 1,978 exported bodies, not admissions | Original core `alloc_rt_sched_group`: 4,096 paired KVM cases, zero differences; independently accepted global. This configuration returns one |
| Infer non-null inputs from every direct caller of original private functions; carry complete generic memory contracts into stock BTF | Pending next WK full run; whole-image LLVM inference establishes 746 formal contracts, not admissions | Generic caller-owned record read/write control with Linux null-pointer semantics: 4,096 separate native/eBPF KVM cases, zero return or stored-field differences; independently accepted global |
| Lower 128-bit products and variable shifts into 64-bit limbs after optimization; retain carries and both result words | Pending WK's next full run; original core `delta_to_ns_safe` now emits BPF | Generic timekeeping-expression and full-width product control: separate native/eBPF KVM boots, 4,096 carry cases, zero differences; independently accepted `v_wide_high` |
| Describe read-only, non-escaping primitive/void inputs with stock untrusted memory; retain observed addresses and NULL checks | Pending WK's next full run; original `printk_parse_prefix` input contract corrected without instruction changes | Generic byte-window/void-read control: 4,096 cases in separate native/eBPF KVM boots, zero return or stored-value differences; both globals independently accepted |
| Describe read-only scalar field accesses through records/unions as generic fault-safe memory when no native contract matches; retain source types for linking | Pending WK's next full run; original core `task_prio` contract corrected without instruction changes | Generic record/union/bitfield control: 4,096 cases in separate native/eBPF KVM boots, zero return or stored-value differences; both globals independently accepted. Previous compiler rejects nullable pointer arithmetic |
| Prove read-only scalar memory from derived-address uses when volatile loads prevent LLVM attribute inference; preserve the loads | Pending WK's next full run | Original core `sched_task_on_rq`: 4,096 paired cases in separate native/eBPF KVM boots, zero differences, both results exercised; independently accepted global. Previous compiler rejects nullable memory |
| Outline read-only pointer-chain loads into ordinary global BPF functions with stock untrusted-memory arguments; return loaded bits as integers | `srcu_batches_completed` admitted in WK `060838`; comparable total unavailable (different L1 guest image) | Original core `srcu_batches_completed`: 4,096 paired cases in separate native/eBPF KVM boots, zero differences; root and both generated readers independently accepted. Previous compiler rejects nullable memory |
| Establish read-only pointer-chain contracts from address uses when volatile loads prevent LLVM attributes; preserve barriers | Pending WK's next full run | Generic volatile-link/full-barrier control: 4,096 paired cases in separate native/eBPF KVM boots, zero stored-result differences; both readers independently accepted. Previous compiler rejects nullable memory |
| Give equality-only incomplete-record and callback arguments zero-extent stock BTF; preserve address values and source types | Pending WK's next full run | Generic address-identity control: 4,096 cases in separate native/eBPF KVM boots, zero differences; both comparison globals independently accepted. Previous compiler rejects the unknown pointee size |
| Outline closed read graphs through pointers loaded from source globals; retain the global cell loads, guards and ordering | Pending WK's next full run | Generic global-table/nested-chain control: 4,096 cases in separate native/eBPF KVM boots, zero stored-result differences; both globals independently accepted. Previous compiler rejects a scalar memory access |
| Carry dominating NULL guards at every direct call into private input contracts; preserve the caller branches | Pending WK's next full run | Generic guarded read/write control: 4,096 cases in separate native/eBPF KVM boots, zero return or stored-field differences; update and caller independently accepted. Previous rule rejects nullable memory |
| Outline closed read graphs from void, indirect and array inputs; describe read-only indirect/array arguments as zero-extent memory | Pending WK's next full run | Generic volatile/indirect/indexed-array control: 4,096 cases in separate native/eBPF KVM boots, zero return or stored-result differences; all three readers independently accepted. Previous compiler rejects the unknown BTF pointee size |
| Check read-only enclosing-record views beyond the declared member through ordinary global readers; retain source address choices and linking types | Pending WK's next full run | Original core `ns_cmp`: 4,096 cases in separate native/eBPF KVM boots, zero differences; all three results exercised; root and reader independently accepted. Previous compiler rejects the negative member access |
| Read pointer fields used only as boxed integers through checked integer readers; retain source casts, masks and volatility | Pending WK's next full run | Original core `mp_irqdomain_ioapic_idx`: 4,096 cases in separate native/eBPF KVM boots, zero differences, 60 results; root and reader independently accepted. Previous compiler reproduces WK's non-scalar return rejection |
| Follow closed 64-bit integer address round trips, offsets and joins to checked reads | Pending WK's next full run | Generic offset/volatile-loop control: 4,096 cases in separate native/eBPF KVM boots, zero return or stored-result differences; all four readers independently accepted. Previous compiler rejects nullable memory |

Local-slot raw: `results/v-pointer-joins-20261009.tar.gz` (whole-image comparison,
core input/lowering, slot and incoming-copy tests, exact compiler sources/binaries,
separate KVM logs/comparison and baseline rejection). Types built from clean
`da5d495e` plus this rule; other stages frozen from WK `181325`. Image #108 is
referenced in place. The initial control lacked assignment-marker support and
rejected; only the final comparison executed 4,096 pairs. WK's active compiler
includes regression repairs `a03e02b1`/`480d7d97`; their admission recovery is pending.

Saved-read call raw: `results/v-saved-read-calls-20261009.tar.gz` (whole-image
writer comparison, core before/after objects and exact stages, source/callee
exclusion tests, separate KVM logs/comparison, baseline rejection and initial
name-query failure). Types and preparation built from clean `f4c71ab5` plus this
rule; other stages frozen from WK `181325`. Image #108 is referenced in place.
WK admission and regression recovery remain pending its next full run.

WK delta raw: `results/v-wk-delta-151459-20261009.tar.gz` (selected before/after
per-function records, frozen compiler identities, named delta and existing
differential comparisons). The two new admission losses stop before body
verification at non-null call checking; repair `480d7d97` predates this report
but follows frozen compiler `3bab68bc`. The earlier atomic/scalar regression
repair `a03e02b1` is also absent from that compiler. Recovery awaits WK.

Global-record raw: `results/v-global-record-addresses-20261009.tar.gz` (whole-image
read comparison, core before/after lowering, source-cell/extraction tests, exact
compiler binaries/snapshots, baseline rejection and separate KVM logs/comparison).
Types built from clean `4e3a2f29` plus this rule; WK `151459` stages with previously
committed `480d7d97`/`b6645c3e` subprogram/packet binaries. Runtime image #108, SHA
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Initial target-triple and verifier-name harness failures are retained and explained;
only the final comparison executed 4,096 pairs. WK admission/recovery pending.

Cursor-result raw: `results/v-cursor-offset-results-20261009.tar.gz`
(`core-summary.json`, whole-image LLVM logs, cursor/extraction/linking regressions,
`differential-final-after/`, earlier KVM failures, source/compiler snapshots).
Compiler base `66db43fe` plus this rule; other stages frozen from WK `091650`.
Core execution and WK admission delta are unmeasured. No separate whole-image
load loop ran; canonical files are referenced only.

Bounded-writer raw: `results/v-bounded-writer-loops-20261009.tar.gz`
(`global-root-contract-delta.json`, whole-image LLVM logs, `core-observations.json`,
`byte-writers-verified/`, separate KVM boots/verifier logs, compiler snapshots and
recipes). The final rule excludes large symbolic loop domains: an initial
comparison imposed unusable 1 GiB bitmap requirements. Executable bytes and
source linking types remain unchanged; no separate whole-image load loop ran.
Core execution, pointer-result admission and WK delta are unmeasured.

Integer-input raw: `results/v-integer-input-reads-20261009.tar.gz`
(`whole-changed-readers.json`, whole-image LLVM logs, `core-interfaces.json`,
`regression-final/`, separate KVM boots/verifier logs, compiler snapshots and
recipes). Actual source types exclude transported pointer words and annotated
inputs. Literal-address `apic_mem_wait_icr_idle` and output-buffer rejection
`ip6_compressed_string` remain unchanged. Core execution and WK delta are
unmeasured; no separate whole-image load loop ran.

Scalar-read raw: `results/v-scalar-read-20261009.tar.gz` (`whole-type-counts.json`,
`core-observations.json`, `records-complete/`, `chains/`, `writers/`,
`differential-final/`, `observations.json`, baseline logs and compiler snapshots).
The baseline load fails native record matching before the root is checked;
its eBPF execution has zero cases. The first after-run passed verification but
failed the harness's source-name match. Core execution and WK delta are unmeasured.



Record-forward raw: `results/v-record-forward-20261009.tar.gz` (`source-check.json`,
`core-observations.json`, `required-complete/`, `writer-complete/`,
`differential-final/`, baseline compiler failure, initial diagnostics, compiler
snapshots and `observations.json`). Core execution and WK admission increase
remain unmeasured.

Saved-cursor raw: `results/v-read-cursors-20261009.tar.gz` (whole-image LLVM
checks, `source-check.json`, `core-observations.json`, contract regressions,
`differential/`, baseline rejection, compiler snapshots and `observations.json`).
Core execution and WK admission increase remain unmeasured.

Forwarded-read raw: `results/v-forward-reads-20261009.tar.gz` (whole-image LLVM
checks, WK core rows and frozen stages, core comparisons, host exclusions,
separate native/eBPF KVM boots and stock verifier logs). Preparation retains
3,278 read-profile changes, including five removed after complete graph checks;
these are not admissions. The three core
bodies still compile in both versions. Regression expectations from the two
preceding rules are corrected; actual 32-bit address steps remain excluded.

Bitwise-read raw: `results/v-read-uses-20261009.tar.gz` (whole-image LLVM
checks, selected WK failure, frozen compiler stages, core before/after code,
host exclusions and separate native/eBPF KVM boots/verifier logs). The first
driver attempt failed raw map-pointer arithmetic; the executed comparison gets
address bits through a compiled field-reader export. The atomic-read exclusion
is LLVM-only because LLVM 18 BPF cannot select its unchanged atomic load.
Preparation retains the same 692 writer descriptions; checked-read totals are
5,671 versus 5,654, not admission counts.

Returned-read raw: `results/v-return-read-20261009.tar.gz` (host exclusions,
whole-image LLVM checks, frozen WK compiler stages, selected WK failures,
core before/after compilation, separate native/eBPF KVM boots and verifier logs).
The whole-image pass outlines 5,654 reads versus 4,473 and prepares ten additional
writer descriptions; these are compiler counts, not admissions. No separate
whole-image verifier batch was run.

Read-copy raw: `results/v-read-copy-20261009.tar.gz` (host tests, separate KVM
boots/verifier log, source/compiler snapshots, baseline failures, selected WK
rows, core compiler comparison and whole-image LLVM checks). The generic control
uses standard C semantics on both sides; Linux NULL-pointer-semantics diagnostics
stop at the existing non-null member proof. Eight additional address descriptions
and nine expanded copies are preparation counts, not admissions.

Enclosing-view raw: `results/v-enclosing-writers-20261008.tar.gz` (source/type
exclusions, record/union regressions, differential/baseline KVM, compiler/driver
snapshots, core source/store and entry-size checks, coverage audit and whole-image
LLVM verification). WK `191144` provides the three confirmed older-rule gains above;
its buffer entry failures motivate sizing from the compiled contract. The new
core body is compiled, with admission/execution unmeasured; stock limits unchanged.


Source-name raw: `results/v-source-names-20261008.tar.gz` (host and renamed
read/write regressions, separate KVM differential/baseline, verifier logs,
core source/code checks, coverage audit, whole-image LLVM verification,
compiler snapshots/plugins and initial test diagnostics). Core execution and
WK admission delta remain unmeasured; stock rules and limits unchanged.


Common-union raw: `results/v-common-union-20261008.tar.gz`
(`host/`, `records/`, `fills/`, `mixed-writers/`, `differential/`, `baseline/`,
execution artifacts, `core-*`, `wk-row.json`, source check, coverage audit,
`whole-image-verify.log`, compiler snapshots/plugins/patch, verification commands,
build logs, initial CLI diagnostic and rule checks). Whole-image LLVM verification passed; original core execution
and WK admission delta remain unmeasured. Stock rules and limits unchanged.

Mixed-record raw: `results/v-mixed-record-reads-20261008.tar.gz`
(`host/`, `records-final/`, `slots-final/`, `copies/`, `chains/`, `readonly/`,
`differential/`, `baseline/`, execution artifacts, `core-*`, `wk-row.json`,
coverage audit, `whole-image-verify.log`, rule checks and verification commands,
compiler snapshots/plugins/patch, build logs and initial diagnostics).
Whole-image LLVM verification passed; original core execution and WK admission
delta remain unmeasured. Stock verifier rules and limits unchanged.

Pointer-copy raw: `results/v-pointer-representations-20261008.tar.gz`
(`host-final-complete/`, `record-regression/`, `slots-regression/`,
`readonly-regression/`, `declarations-regression/`, `differential/`,
`baseline/`, `core-*`, `wk-row.json`, `differential-coverage.json`,
`coverage-audit.py`, `whole-image-verify.log`, compiler snapshots/patch,
build/core commands and scripts, source-signature check, `rule-checks.json`, initial diagnostics).
Whole-image LLVM verification passed. Core execution and WK admission delta
remain unmeasured; stock verifier rules and limits unchanged.

Extracted-writer raw: `results/v-extracted-writer-calls-20261008.tar.gz`
(`host-final/`, `record-regression/`, `differential/`, `baseline/`, `core-*`,
`*-contract.json`, `wk-row.json`, `differential-coverage.json`,
`coverage-audit.py`, `whole-image-verify.log`, compiler snapshots/patch,
build/representative commands and scripts, `rule-checks.json`, initial diagnostics).
Whole-image LLVM verification passed; core execution and WK admission delta
remain unmeasured. Stock verifier rules and limits unchanged.

BPF-comparison raw: `results/v-writer-observations-20261008.tar.gz`
(`record-host/`, `memory-host/`, `chains-host/`, `differential/`, `baseline/`,
`differential-coverage.json`, `coverage-audit.py`, `core-*`, `prepared-core-*`,
`whole-image-final-*`, `*-whole-image-final.log`, `wk-core-observation.json`,
`rule-checks.json`, compiler snapshots/patch, `initial-*`). Whole-image BPF
optimization and LLVM type verification passed: one additional parameter
description, not an admission. Original core execution and WK admission delta
remain unmeasured; stock rules/limits unchanged.

Bounded-index raw: `results/v-bounded-writer-indices-20261008.tar.gz`
(`bytes-final/`, `record-final/`, `self-links-regression/`, `differential/`,
`baseline/`, `differential-coverage.json`, `coverage-audit.py`,
`whole-image-final-verify.log`, `*-analysis.log`, `wk-canonical-observation.json`,
`rule-checks.json`, compiler snapshots/patch, `initial-*`). Whole-image LLVM
verification passed. Parameter descriptions are not admissions; original
core execution remains untested. Stock verifier rules and limits unchanged.

Fixed-intrinsic raw: `results/v-fixed-memory-intrinsics-20261008.tar.gz`
(`host-final/`, `differential/`, `baseline/`, `differential-coverage.json`,
`original-*`, `wk-observation.json`, `whole-image-verify.log`, `*-analysis.log`,
`rule-checks.json`, compiler snapshots/patch, `initial-*`). Whole-image LLVM
verification passed. One canonical source parameter gains the buffer profile;
this is not an admission count. WK `152148` still rejects the original output
access; original execution remains untested. Stock rules and limits remain.

Source-slot raw: `results/v-source-null-slots-20261008.tar.gz`
(`host-final-verified/`, `record-compatible/`, `tracepoint-differential/`,
`tracepoint-baseline/`, `differential/`, `baseline/`, `*-coverage.json`,
`tracepoint-*`, `core-*`, `compatible-*`, `bitfield-regression/`,
`member-regression/`, `rule-checks.json`, compiler snapshots/patch, `initial-*`).
Whole-image LLVM verification passed. Mutex initialization also passes the
old native-BTF profile; the arch routine isolates this source-layout change.
The initial hidden-root load was refused by the harness; linkage now runs
with the BPF triple. Stock verifier rules and limits remain unchanged.

Scalar-member raw: `results/v-scalar-member-calls-20261008.tar.gz`
(`host-final/`, `record-regression/`, `byte-regression/`, `differential/`,
`differential-coverage.json`, `core-*`, `whole-*.log`, `baseline-*.log`,
`wk-observation.json`, compiler snapshots/patch, `initial-static-check-failure/`).
Whole-image LLVM verification passed; tag counts are unchanged and do not
measure contract strength. Original core admission/execution remain unmeasured.

Bitfield-storage raw: `results/v-type-writer-spans-20261008.tar.gz`
(`host-*`, `record-regression-current/`, `differential*/`, `baseline/`, `core-*`, `whole-*.log`,
`rule-checks.json`, `differential-coverage.json`, `wk-observation.json`,
compiler snapshots/patch, `diagnostics/`). Whole-image LLVM verification passed;
the isolated parameter-tag count remains 8,265 and does not measure contract strength.
Original `ptrace_fill_bp_fields` retains its source ABI and executable bytes;
its admission and execution remain unmeasured. Stock rules and limits remain.

Fixed-output raw: `results/v-fixed-array-outputs-20261008.tar.gz`
(`host/`, `readonly-regression/`, `record-regression/`, `differential/`,
`baseline/`, `core-*`, `whole-image-*.log`, `rule-checks.json`,
`differential-coverage.json`, `wk-observation.json`, compiler snapshots/patch).
Whole-image LLVM verification passed. Original `get_avenrun` source ABI,
instructions and executable bytes are unchanged; its execution and admission
remain unmeasured. WK owns whole-image admission; stock rules and limits remain.

Forward-record raw: `results/v-forward-records-20261008.tar.gz`
(`host-final/`, `readonly-regression/`, `differential-final/`, `baseline/`,
`differential-coverage.json`, `whole-image*.log`, `rule-checks.json`,
`source-abi*`, `wk-observation.json`, `changed-contracts*`,
`prepare-diagnostic*`, `diagnostics/`, compiler snapshots/patch and `program.o`).
Preparation marks 393 required extents with unchanged
instructions and zero LLVM non-null attributes. The first KVM object loaded
but its encoded measurement names failed the harness match; the final run
uses ordinary component names. The differential is a compiler control.

Source-record raw: `results/v-source-records-20261008.tar.gz`
(`host-final/`, `readonly-regression/`, `differential-final/`, `baseline/`,
`differential-coverage.json`, `whole-image*.log`, `instruction-checks.json`,
`source-abi*`, `wk-observation.json`, `diagnostics/`, compiler snapshots/patch
and `program.o`). Both runs use the private source default 700000; source
signatures and executable instructions stay unchanged. Raw native codegen
still fails; the driver removes native backend attributes on both sides.

Forward-output raw: `results/v-forward-outputs-20261008.tar.gz`
(`host-final/`, `readonly-regression/`, `differential-final/`, `baseline/`,
`differential-coverage.json`, `whole-image*.log`, `whole-image-summary.json`,
compiler snapshots/patch and `program.o`). One-body extraction followed by O2
retains the required ABI; NULL-sensitive, offset and mismatched callees remain
excluded. Canonical preparation marks 843 arguments with unchanged instructions
and zero LLVM non-null attributes. WK's admitted delta remains pending.

Read-address-test raw: `results/v-read-address-tests-20261008.tar.gz`
(`host/`, `memory-host/`, `differential/`, `baseline/`, `diagnostics/`,
`differential-coverage.json`, `whole-image*.log`, `rule-checks.json`,
`wk-observation.json`, `core-*`, `source-abi*`, compiler snapshots/patch and
`program.o`). Original core `btf_record_equal` retains its instructions,
source linking types and real `bcmp` call; both inputs now use read-only views.
BPF codegen passes; original execution/admission remains unmeasured. The rule
adds no optimizer attributes, bounds, native identity or non-null requirement.

Scalar-atomic raw: `results/v-scalar-atomics-20261008.tar.gz`
(`host/`, `differential/`, `baseline/`, `differential-coverage.json`,
`whole-image*.log`, `rule-checks.json`, `wk-observation.json`, `1843-*`,
`1844-*`, `source-abi*`, compiler snapshots/patch and `program.o`).
Original `__acpi_acquire_global_lock` / `__acpi_release_global_lock` retain
source linking types, volatile reads, compare-exchanges and loops; their
execution/admission is unmeasured. Raw canonical argument counts stay unchanged:
these atomics become LLVM operations in WK's assembly stage. Stock limits stay.

Conditional-output raw: `results/v-conditional-outputs-20261008.tar.gz`
(`host-final/`, `differential/`, `baseline/`, `differential-coverage.json`,
`whole-image*.log`, `rule-checks.json`, `wk-observation.json`, `rcu-*`,
`source-abi*`, compiler snapshots/patch and `program.o`). Original core
`rcu_segcblist_nextgp` keeps its instructions, source linking types and
eight-byte output pointee; BPF codegen passes. Its execution/admission remains
unmeasured. NULL-sensitive outputs remain excluded; source-valid NULL on an
inactive path is outside this compiled ABI. Stock rules and limits unchanged.

Tagged-read raw: `results/v-tagged-reads-20261008.tar.gz`
(`host/`, `differential/`, `baseline/`, `diagnostics/`, `whole-image*.log`,
`differential-coverage.json`, `rule-checks.json`, `wk-observation.json`,
`page-*.log`, `page-*.ll.gz`, `page.o`, `source-abi*`, compiler snapshots/patch,
extraction commands and `program.o`). Original core `page_address_in_vma`
now has ten checked reads versus seven, with its source linking types retained;
BPF codegen passes, original execution and admission remain unmeasured. Of
4,096 paired inputs, 2,048 exercise the tagged branch; all stored results are
compared individually. The initial pointer-OR producer rejection and default
input-range coverage gap are retained. The control constructs equal tag bytes
through bounded offsets into aligned live storage in both separate guests.

Read-address raw: `results/v-read-addresses-20261008.tar.gz`
(`host/`, `differential/`, `baseline/`, `diagnostics/`, `whole-image*.log`,
`core-*.log`, `srcu*.ll.gz`, `srcu.o`, `rule-checks.json`,
`wk-observation.json`, `program.o`, `source-abi.cpp`, `source-abi.log`,
`compiler-rule.patch`, `*-types.cpp`, `product-subprograms.cpp`,
`build-*.log`, `extract*.log`, `extract-commands.json`, `*.log`).
Whole-image LLVM verification outlines 4,093 reads versus 3,964, not
admissions. Original core `srcu_readers_active` now emits BPF with five
checked reads and its source linking signature retained; execution is untested.
Masks used as addresses, narrowing, writes, atomics, unknown calls and assembly
remain excluded. The first exclusion-test failure and its corrected run are
retained. Stock verifier rules and limits unchanged.

Numeric-field raw: `results/v-numeric-fields-20261008.tar.gz`
(`host/`, `differential/`, `baseline/`, `whole-image*.log`,
`wk-observation.json`, `rule-checks.json`, `program.o`, `mp-source.bc.gz`,
`compiler-rule.patch`, `*-types.cpp`, `product-subprograms.cpp`,
`build-*.log`, `extract*.log`, `extract-commands.json`, `*.log`).
Whole-image LLVM verification outlines 3,964 reads versus 3,739, not
admissions. The reusable driver initializes the original 168-byte IRQ-domain
object's numeric pointer field with the same word in each VM; NULL, high bits
and signed 32-bit boundaries are exercised. Pointer reconstruction, stores,
unknown calls and assembly remain excluded. Stock rules and limits unchanged.

Read-view raw: `results/v-readonly-views-20261008.tar.gz`
(`host-product/`, `differential-final/`, `baseline/`, `diagnostics/`,
`whole-image*.log`, `ns-source.bc.gz`, `rule-checks.json`, `wk-observation.json`,
`program.o`, `build-*.log`, `source-abi.cpp`, `compiler-rule.patch`,
`product-types.cpp`, `before-types.cpp`). Whole-image LLVM verification passed:
3,739 reads outlined versus 3,487, not admissions. The reusable driver owns the
complete 256-byte aggregate and passes its member at offset 152 to the original
body. Reads inside a compatible native member keep that contract; writes,
escapes and explicit tags remain excluded. Source NULL choices and read
alignment remain. The BTF-only attempt's literal-address rejection is retained.
Stock verifier rules and limits are unchanged.

Read-root raw: `results/v-read-root-types-20261008.tar.gz`
(`host-product/`, `unobserved-product/`, `records-product/`,
`differential-product/`, `baseline-product/`, `core/`, `diagnostics/`,
`whole-image*.log`, `rule-checks.json`, `wk-observation.json`, `program.o`,
`build-*.log`, `compiler-rule.patch`, `product-types.cpp`, `before-types.cpp`).
Whole-image LLVM verification outlines 3,487 reads versus 3,377; these are not
admissions. Original core tracing comparator `cmp_instances` now emits six
reader calls; this is compiler-only evidence. Explicit inner tags, writes,
escapes and atomics remain excluded. Source widths, alignment, volatile reads,
indices and linking signatures remain; no trust or extent is added. The first
control load succeeded but its runner used the wrong encoded BTF root name;
that diagnostic is retained. Stock verifier rules and limits are unchanged.

Guarded-contract raw: `results/v-guarded-contracts-20261008.tar.gz`
(`host/`, `differential/`, `baseline/`, `whole-image*.log`, `rule-checks.json`,
`wk-observation.json`, `program.o`, `before.cpp`, `before-callsite.h`,
`build-*.log`). Whole-image LLVM verification passed: inferred non-null formals
increase from 746 to 1,024; these are not admissions. The control exercises
2,048 NULL and 2,048 non-NULL inputs. Mixed paths, non-dominating guards,
escapes and public interfaces remain excluded. Caller/callee dereferences
still establish no non-null fact under Linux's null-pointer semantics.
Guards supply only non-nullness; source types continue to supply extents.
Instructions, verifier rules and limits are unchanged.

Global-read raw: `results/v-global-read-roots-20261008.tar.gz`
(`host/`, `differential/`, `baseline/`, `core/`, `whole-image.log`,
`rule-checks.json`, `wk-observation.json`, `program.o`, `build-*.log`,
`image-control.cpp`). Original core `trace_find_tgid` now emits one checked
reader call; its volatile global cell load and acquire compiler barrier remain.
This core result is compiler-only. Whole-image LLVM verification passed with
424 additional reads outlined, not admissions. The KVM control exercises
NULL roots, nested NULL links, variable indices and the source range guard.
No pointer trust or extent is created; verifier rules and limits are unchanged.

Address-equality raw: `results/v-address-equality-20261008.tar.gz`
(`host/`, `memory/`, `records/`, `differential-called/`, `baseline-called/`,
`diagnostics/`, `whole-image.log`, `wk-observation.json`, `rule-checks.json`,
`program.o`, `build-*.log`, `image-control.cpp`). Host checks retain executable
bytes and linking signatures and exclude ordering, address encodings and
explicit contracts. Whole-image LLVM verification passed; 82 additional
argument contracts are not admissions. The control compares NULL, shared and
distinct data addresses and real callback addresses; callbacks are static and
their real bodies execute. Earlier callback input-builder failures remain in
`diagnostics/`. Verifier rules and limits are unchanged.

Read-effect raw: `results/v-read-effects-20261008.tar.gz`
(`host-barriers/`, `differential-owned/`, `baseline-owned/`, `core/`,
`diagnostics/`, `whole-image.log`, `wk-observation.json`, `rule-checks.json`,
`program.o`, `build-*.log`, `image-control.cpp`). Whole-image LLVM verification
passed. The core `rcu_segcblist_nextgp` read graph is lowered; its writable
output remains unchanged and is not claimed admitted. The control covers
2,048 NULL and 2,048 non-NULL links, not concurrent RCU lifetime. The earlier
input-builder pointer-select rejection remains in `diagnostics/`.

Pointer-chain raw: `results/v-readonly-chains-20261008.tar.gz`
(`host-product/`, `records/`, `primitive/`, `differential-final/`, `baseline/`,
`core/`, `diagnostics/`, `whole-image-product.log`, `srcu-source.bc.gz`,
`wk-observation.json`, `program.o`, `final-object.sha256`, `build-*.log`,
`image-control.cpp`). Reads retain their source width, alignment, address and
volatile behavior; source interface types remain available for linking.
Whole-image LLVM verification passed; its transformation counts are not admissions.
The reusable driver owns both complete source objects. This tests the SRCU
counter read, not concurrent RCU lifetime. Stock rules and limits are unchanged.

Volatile-read raw: `results/v-volatile-readonly-20261008.tar.gz`
(`host/`, `primitive/`, `unobserved/`, `differential/`, `baseline/`, `core/`,
`whole-image.log`, `sched-source.bc.gz`, `wk-observation.json`, `program.o`,
`build-*.log`, `image-control.cpp`). Whole-image LLVM verification passed.
The reusable driver owns source-sized storage; native and eBPF arms run the
original Linux body. Stock rules and limits are unchanged.

Record-read raw: `results/v-readonly-record-20261008.tar.gz`
(`host-contracts-final/`, `primitive-final/`, `unobserved-final/`,
`differential-final/`, `baseline-final/`, `core-task-prio/`, `whole-image.log`,
`wk-observation.json`, `program.o`, `diagnostics/`, `build-*.log`,
`image-control.cpp`). Whole-image LLVM verification passed. The differential
is a compiler control; stock rules and limits are unchanged.

Read-only memory raw: `results/v-readonly-memory-20261008.tar.gz`
(`host-final/`, `unobserved/`, `differential-level2/`, `baseline/`, `core-printk/`,
`whole-image-guards.log`, `wk-observation.json`, `program.o`, `diagnostics/`,
`build-*.log`, `image-control.cpp`). Whole-image LLVM verification passes.
The differential is a compiler control; stock rules and limits are unchanged.

Wide-integer raw: `results/v-wide-integers-20261008.tar.gz`
(`host-shifts/`, `differential-carries/`, `differential-shifts/`, `core-diagnostic/`,
`delta-source.bc.gz`, `program.o`, `diagnostics/`, `build-*.log`,
`whole-image-shifts.log`, `wk-observation.json`, `wk-delta-baseline-*.gz`).
Whole-image LLVM verification passes; no whole-image load loop was run.
The differential is a compiler control, not Linux-source coverage.

Caller-contract raw: `results/v-callsite-contracts-20261008.tar.gz`
(`host-metadata/`, `differential-current/`, `baseline-kvm/`, `unused-current/`,
`renamed-current/`, `diagnostics/`, `whole-image-*.log`, `image-control.cpp`,
`build-*.log`, `wk-observation.json`, `inspect.cpp`, `inspect.log`,
`cluster-functions.txt`, `program.o`, `final-object.sha256`).
The previous compiler rejects the control through nullable memory. Public,
unknown, weak, aliased and escaped inputs remain excluded; source dereferences
do not establish non-nullness. This is a compiler control, not Linux-source coverage.

Unused-pointee raw: `results/v-unused-pointee-20261008.tar.gz`
(`host-final/`, `existing/`, `renamed/`, `differential-bpf/`, `baseline-kvm/`,
`diagnostics/`, `whole-image-*.log`, `image-control.cpp`, `build-*.log`,
`alloc-rt-bpf.bc.gz`, `program.o`, `final-object.sha256`, `wk-observation.json`).
The previous compiler rejects the same scheduler body because its argument
reference size is unknown. Source-layout mismatches remain rejected at linking;
observed pointers, type tags and explicit argument contracts remain excluded.

WK's completed `20261008T042115Z` table records 13,268/20,965 compiled,
1,475 independently admitted bodies and 1,417 closure-complete functions:
+311 compiled, +31 admitted and +23 closure-complete from the previous full run.
It mixes compiler rules with a measurement-call repair; no isolated per-rule
total is available. Its compiler snapshot is `074d5f47`, before the integer-wrapper,
debug-name, unused-pointee and caller-contract rules above. The largest remaining
type cluster is invalid access through nullable memory (748).
Whole-image admission comes only from WK, with stock rules and limits unchanged.

Debug-name rule raw: `results/v-debug-name-contracts-20261008.tar.gz`
(`host/`, `existing/`, `differential/`, `whole-image-*.log`,
`wk-observation.json`, `wk-printk-*`, `rule-checks.json`, `program.o`,
`final-object.sha256`, `*.cpp`, `build-*.log`, `core-parameters.log`,
`cluster-contracts.log`, `printk-*.log`). WK's linked printk bodies lost
contracts after debug renaming; executable symbols identify the prototypes.
Duplicate native record names remain excluded under the stock matching rule.

Integer-wrapper raw: `results/v-scalar-value-abi-20261008.tar.gz`
(`host/`, `whole-image.log`, `differential-with-data/`, `differential/`,
`wk-observation.json`, `program.o`, `final-object.sha256`, `rule-checks.json`,
`build-*.log`, `extract*.log`). Host controls preserve instructions and reject
incompatible source records after register coercion. The original Linux body
and its actual table ran in separate native/BPF four-vCPU KVM boots.
The first extraction omitted the table definition and failed to link; the
completed test includes it. No whole-image load loop was run by this lane.

Prototype isolation raw: `results/v-abi-isolation-20261008.tar.gz`
(`host/`, `existing/`, `collision-differential/`, `whole-image-*.log`,
`unrelated-prototypes.log`, `collision-baseline*.log`, `wk-observation.json`,
`program.o`, `final-object.sha256`, `rule-checks.json`,
`measurement-name-mismatch/`). Escaped targets and indirect calls with a
conflicting prototype remain unchanged. The differential is a compiler
control, not Linux-source coverage; the measurement-plugin diagnostic
loaded successfully but failed the harness's source-name match.

Varargs raw: `results/v-native-varargs-20261008.tar.gz`
(`host-product2/`, `barrier-ssa2/`, `differential-product2/`,
`differential-ssa2/`, `whole-image-product2.log`,
`whole-image-late-product2.log`, `core-signatures-product2.log`,
`wk-observation.json`, `before-*.log`, `before-commands.json`,
`program.o`, `final-object.sha256`, `rule-checks.json`).
Both optimization paths ran the same 4,096 inputs in separate native/BPF
four-vCPU KVM boots. The earlier stock rejection lost the GP offset bounds
after a wide list copy; field copies followed by SROA preserve those bounds.
Standalone core `_printk`, `trace_event_printf` and `acpi_debug_print`
prototype lowering passed LLVM verification; their admission is unmeasured.
Floating/aggregate profiles and address-escaped variadic functions remain
unresolved. The differential is a compiler control, not Linux-source coverage.

New table rule raw: `results/v-constant-table-loads-20261008.tar.gz`
(`whole-image.log`, `host/summary.json`, `differential/comparison.json`,
`pointer-differential/comparison.json`, both `stock-verifier.log` files,
`wk-observation.json`). Host controls cover modular wraparound, source
index-based NULL tests, and exclusions for mutable, weak, externally
initialized, volatile, atomic, mismatched, poisoned and function tables.
The native source and BPF source execute in separate four-vCPU KVM boots.
Canonical IR/BTF/images are referenced in place.

Enum rule raw: `results/v-forward-enums-20261008.tar.gz`
(`host/summary.json`, `whole-image.log`, `enum-differential/comparison.json`,
`enum-differential/stock-verifier.log`, `before-kvm.log`, `kvm.log`).
The recorded `x86_del_exclusive` object previously lost BTF because its
nested `intel_cpu_type` callback return emitted a zero-sized enum. Stock
BTF now accepts the description; independent verification still rejects
its unbounded array access. The enum differential is a compiler control,
not Linux-source coverage.

Private argument rule raw: `results/v-lto-argument-types-20261008.tar.gz`
(`whole-image-final.log`, `host-verified/`, `existing-final/`, `differential2/`,
`program.o`, `final-object.sha256`, `wk-observation.json`, `rule-checks.json`,
`abi-*-codegen.log`, `abi-verified.log`, `control-baseline*.log`,
`entry-alloca-before.log`). Original `__perf_tp_event_target_task` and
`ZSTD_decompressSequencesLong_bmi2` now receive the physical ABI; direct
codegen of the raw perf extraction still fails on an unsupported instruction.
The differential is a compiler control, not Linux-source coverage.

Scalar output rule raw: `results/v-scalar-outputs-20261008.tar.gz`
(`host-final/`, `differential/`, `baseline/`, `diagnostics/`,
`whole-image*.log`, `rule-checks.json`, `wk-observation.json`, `clock-*.log`,
`clock-*.ll.gz`, `clock.o`, compiler snapshots/patch and extraction logs).
Original core `clocks_calc_mult_shift` keeps its five-argument signature and
instructions, with two four-byte output contracts; LLVM verification and BPF
codegen pass. Original execution remains untested. Host controls retain source
pointee widths and exclude optional/NULL-sensitive writers; a literal NULL
incoming call is rejected statically. The differential is a compiler control,
not Linux-source execution coverage. WK remains the whole-image load owner.

Private-preparation raw: `results/v-packet-bools-20261008.tar.gz`
(`host-final/`, `differential-final/`, `baseline/`, `core/`, `snapshots/`,
`program.o`, build/whole-image logs, patch, observation and notes JSON).
Whole-image preparation projects 396 debug signatures and passes LLVM verification;
this is not admission. Public mismatches and unidentified pointers remain excluded.
Core execution/admission is unmeasured; initial diagnostics are retained.

Pointer-result raw: `results/v-pointer-return-20261009.tar.gz`
(`host-results-verified/`, `host-address-final/`, `host-packets-verified/`,
`differential-complete/`, negative controls and initial KVM diagnostics,
core pool/trace before-after compiler outputs, whole-image LLVM logs,
coverage, WK rows, compiler sources/binaries). The trusted-return control still
fails stock checking with `R0 is not a scalar value (mem_or_null)`. The rule
retains executable instructions and grants no pointer authority. Core execution
and the WK admission delta remain unmeasured; `alloc_buffer` still hits GS assembly.

Address-slot raw: `results/v-chain-address-20261009.tar.gz`
(`host-final-verified/`, `packets-final-verified/`, `differential-complete/`,
`differential-forwarding/`, `baseline-slots/`, core before/after logs,
whole-image preparation/verification logs, coverage, WK observation,
compiler snapshots and binaries). The read-chain/ignored-forwarding control
also has 4,096 paired KVM cases with zero differences. Canonical core execution
and this rule's WK admission delta remain unmeasured.

Address-argument raw: `results/v-register-addresses-20261008.tar.gz`
(`host-final-passed/`, `existing-passed/`, `promoted-passed/`, `differential-prepared/`,
`baseline/`, `core/`, snapshots, compiler artefacts/diagnostics, coverage/observation
JSON and whole-image logs).
Four argument descriptions in whole-image preparation are not admissions;
LLVM verification passes. Core execution/admission is unmeasured.

Unused-argument raw: `results/v-unused-pointer-args-20261008.tar.gz`
(`host-final-complete/`, `existing-complete/`, `promoted-final/`,
`differential-verified/`, core/baseline logs and objects, whole-image preparation
and verification logs, coverage/observation JSON, snapshots and compiler patch).
Preparation adds 44 argument descriptions, not admissions; LLVM verification
passes. Trace/IRQ execution and WK admission delta remain unmeasured.

Optimized-profile raw: `results/v-entry-tags-20261009.tar.gz`
(`host-profile/`, `differential-complete/`, core prototype/byte comparisons,
WK rows, compiler snapshots and diagnostics). Source core execution and
the WK admission delta remain unmeasured; intermediate KVM failures are retained.

Read-address ABI raw: `results/v-read-address-abi-20261009.tar.gz`
(`host-complete/`, `existing-complete/`, `differential-complete/`,
`zstd-complete-compile/`, observations, whole-image preparation/verification,
compiler snapshots and diagnostics, including the initial scalar-register rejection).
Canonical source execution and WK admission delta remain unmeasured.

Split-record raw: `results/v-fragment-abi-20261008.tar.gz`
(`host-complete/`, `host-complete-final/`, `differential-complete/`,
`core/`, `core-prepared-final/`, baseline objects and logs, whole-image
preparation/verification logs, coverage/observation/notes JSON, native byte
comparisons, compiler snapshots and patch). Source xstate execution
remains untested; the initial control's pointer-selection rejection is retained.

Earlier raw: `results/v-whole-fences-20261007.tar.gz`,
`results/v-wk-type-diagnosis-20261007.tar.gz`,
`results/v-scalar-arg-packets-20261007.tar.gz`,
`results/v-zero-extent-arguments-20261008.tar.gz`,
`results/v-scalar-pointer-registers-20261008.tar.gz`.
Stock canonical admission image SHA256:
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Separate native/BPF execution image SHA256:
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`
(the canonical image's syscall test execution previously returned `-524`).

By-value raw: `results/v-byval-arguments-20261009.tar.gz`
(`v-promoted-pointer-20261009/`: host copy/type exclusions and regressions,
`differential-matching/` separate KVM logs, earlier diagnostics, core before/after
compiler outputs, whole-image LLVM logs, compiler sources/binaries and commands).
Core execution and WK admission delta are unmeasured; stock limits unchanged.

Promoted-pointer raw: `results/v-promoted-pointer-fields-20261009.tar.gz`
(`host-final-control/`, `regression-*/`, `differential-types/`, `baseline/`,
`core-*/`, whole-image LLVM logs, observations, compiler snapshots and artefacts).
The KVM run uses WK's full source-type recovery; initial input-selection and
narrow type-pass rejections are retained. Core execution and WK admission delta
are unmeasured; executable values and stock verifier limits are unchanged.

Type-ABI raw: `results/v-type-abi-20261009.tar.gz`
(`host-returns-only/`, `host-final-extracted/`, `regression-*/`,
`differential-returns/`, `differential-named/`, `baseline-forward/`, `core-*/`,
whole-image LLVM logs, WK rows, coverage/observation JSON, compiler snapshots
and artefacts). Core execution and both WK admission deltas remain unmeasured;
initial diagnostics are retained. Canonical IR/BTF/images are referenced only.

NULL-argument raw: `results/v-arg-read-graphs-20261009.tar.gz`
(`host-final-linked/`, `regression-address/`, `differential-final/`, `baseline/`,
`core-*/`, `final-core-*/`, whole-image preparation/verification logs, WK rows,
coverage/observation JSON, compiler snapshots/artefacts and initial diagnostics).
Core execution and the WK admission delta remain unmeasured. Existing address
slots are retained; no pointer capability is placed in a scalar slot.

Local-pointer raw: `results/v-local-pointer-20261009.tar.gz` (direct/chain
regressions, whole-image preparation/LLVM checks, WK rows, corrected core
compiler comparison, separate KVM boots and stock logs, baseline stack-argument
failure, source/compiler snapshots). Dynamic stack pointer-array selection
still rejects with scalar provenance; the execution control uses two constant
element loads. Core execution and WK admission delta remain unmeasured.

Read-contract raw: `results/v-type-forward-20261009.tar.gz` (contract tests,
whole-image preparation/LLVM checks, core compiler comparisons and WK rows,
separate native/eBPF KVM boots, baseline stack-argument failure, source/compiler
snapshots). Core execution and WK admission increase remain unmeasured.

Writer/read-view raw: `results/v-type-views-20261009.tar.gz`
(whole-image LLVM checks, exact compiler snapshots, WK prior rows, core compiler
and linked-call comparisons, declaration/read/writer regressions, separate KVM
boots and stock logs). Core execution and WK admission increase remain unmeasured.

Returned-read-view raw: `results/v-read-results-20261009.tar.gz` (whole-image
LLVM checks, core compiler comparisons, caller-fact/module-order/extraction
regressions, separate KVM boots and stock logs, exact source/binary snapshots).
Compiler base `8b49eaef` plus this rule; other stages frozen from WK `091650`.
Core execution and WK admission increase remain unmeasured; canonical files are
referenced only. The KVM execution image is the separately identified #108 image.

Indexed-read raw: `results/v-nullable-types-20261009.tar.gz` (whole-image LLVM
checks, core compiler comparisons, extraction/index/exclusion/repeat-pass tests,
separate native/eBPF KVM boots, baseline negative-offset failure, exact compiler
sources/binaries and commands). Compiler base `815b5264` plus the two type rules;
other stages frozen from WK `091650`. Core execution and WK admission increase
remain unmeasured. Canonical files are referenced only.

Global-address-word raw: `results/v-global-address-words-20261009.tar.gz`
(whole-image LLVM checks and changed-reader comparison, core compiler outputs,
source-type/exclusion regressions, separate KVM boots, exact source/binary
snapshots and commands). Initial driver pointer-tag rejection and duplicated-cell
mismatch are retained. Core execution and WK admission increase remain unmeasured;
canonical IR/BTF/images are referenced only.

Regression-repair raw: `results/v-wk-type-regressions-20261009.tar.gz`
(WK failures, four compiler comparisons, focused tests, separate native/eBPF
KVM boots and both baseline rejections, frozen compiler sources/binaries).
Compiler base `46c9f111` plus these repairs; execution image #108. Recovery is confirmed in the table above. Existing writer tests fail identically before/after on
`hidden_pointer` and `partial_union`; those diagnostics are retained.

Enclosing-atomic regression raw: `results/v-enclosing-atomic-regression-20261009.tar.gz`
(WK fifth loss and raw verifier failure, unchanged core executable sections,
7 positive/10 excluded views, separate native/eBPF KVM boots and old-type
rejection). Uses the compiler repair already pushed in `a03e02b1`; no new rule.
Compiler binaries are retained in `results/v-wk-type-regressions-20261009.tar.gz`.
Recovery for all five type regressions is confirmed in the table above.

Cursor-member regression raw: `results/v-cursor-member-regression-20261009.tar.gz`
(exact WK compiler recipe and failure, repaired object, focused call/byte-contract
tests, separate native/eBPF KVM boots, baseline compiler rejection, compiler
sources/binaries, stock out-of-object rejection and initial diagnostics).
The KVM execution image is #108; WK now confirms the caller body above.
No whole-image load loop ran;
canonical IR/BTF/images were referenced in place. WK now confirms caller recovery above.

Scalar-view-caller raw: `results/v-read-view-contracts-20261009.tar.gz`
(whole-image compiler check, core comparisons, extraction/exclusion tests,
separate native/eBPF KVM boots, baseline rejection, compiler sources/binaries).
Compiler base `480d7d97` plus this rule; other stages frozen from WK `151459`.
Execution image #108; core admission and new-rule admission awaits WK.

Second cursor regression raw: `results/v-seq-cursor-regression-20261009.tar.gz`
(exact WK recipe, baseline failure and repaired object; existing `480d7d97` rule).
Uses the same differential evidence and compiler retained in the cursor-member experiments.

Numeric-call read raw: `results/v-numeric-call-reads-20261009.tar.gz`
(whole-image compiler check, core read comparison, extraction/exclusion tests,
separate native/eBPF KVM boots, baseline rejection, compiler sources/binaries).
Compiler base `d46c16d8` plus this rule; other stages frozen from WK `151459`.
Execution image #108; core-body admission remains pending WK.

Numeric-only input raw: `results/v-numeric-address-inputs-20261009.tar.gz`
(whole-image LLVM checks, core compiler comparison, extraction/exclusion tests,
separate KVM boots, baseline rejection, compiler sources/binaries and commands).
Compiler base `6db9c4d8` plus this rule; other stages frozen from WK `151459`,
with the existing `480d7d97` call-contract repair. Execution image #108.
Core admission and new-rule admission awaits WK; no separate image load loop.

Union-alias/fill raw: `results/v-const-union-alias-20261009.tar.gz`
(whole-image description comparison, unchanged core executable sections/BTF,
focused tests, separate KVM boots, baseline rejection and initial diagnostics,
source/binary snapshots). Type source base `b47c9d38` plus these rules; other
stages frozen from WK `181325`. Execution image #108; kernel admission and
new-rule admission awaits WK. Canonical IR/BTF/images referenced only.

Loaded-address-join raw: `results/v-loaded-address-joins-20261009.tar.gz`
(whole-image comparison, core BTF/stores/executable sections, WK raw store
failures, focused tests, separate KVM boots, baseline rejection and initial
diagnostic, exact sources/binaries). Type base `0345cc29` plus this rule;
other stages frozen from WK `181325`, execution image #108. Kernel admission
and new-rule admission awaits WK; canonical files referenced only.

Scalar-address-output raw: `results/v-scalar-address-output-20261009.tar.gz`
(whole-image compiler comparisons, map compiler outputs, WK rows, focused
exclusions, separate KVM boots, initial diagnostics, exact sources/binaries).
Type/argument source base `fa93af72` plus this rule; other stages frozen from
WK `181325`, execution image #108. Kernel admission and earlier regression
recovery await WK; canonical files referenced only.

Indexed-global-cell raw: `results/v-indexed-global-cells-20261009.tar.gz`
(whole-image LLVM comparison, core compiler outputs and prior WK row, focused
exclusions, separate KVM boots, baseline rejection and initial diagnostics,
exact sources/binaries). Type source base `5c1c7a93` plus this rule; other
stages frozen from WK `181325`, execution image #108. Kernel admission and
new-rule admission awaits WK; canonical IR/BTF/images referenced only.

Regression confirmation raw: `results/v-wk-regression-check-20261009.tar.gz`
(seven WK objects, exact BTF/LLVM/disassembly, completed WK batch members and
per-function verdicts, real refcount native/eBPF KVM logs, commands and binaries).
WK compiler `0c4d4d1c`; no new compiler rule. Native uses canonical image #10;
eBPF execution uses existing image #108 with KOperations compiled against its
matching BTF. Canonical eBPF loading independently accepts the refcount body,
but test execution returns `-524`; that diagnostic is retained. Canonical assets
are referenced only; the completed build directory is removed.

Reader-register regression raw: `results/v-reader-registers-20261009.tar.gz`
(four WK failures and repaired compilations, focused exclusions, parser failure,
existing native/eBPF KVM control, commands and tested compiler binaries). Native
uses canonical Linux #10; eBPF execution uses existing #108. Canonical assets
are referenced only; whole-image admission remains WK's measurement.

Callback-result raw: `results/v-callback-result-reads-20261009.tar.gz`
(core compiler comparison, focused extraction/exclusion tests, separate native/eBPF
KVM boots, baseline failure and tested binaries). Other compiler stages are frozen
from WK `181325`; execution images are native #10 and eBPF #108. Core admission
awaits WK; canonical IR/BTF/images are referenced only.

Small-copy raw: `results/v-small-copy-reads-20261009.tar.gz` (original Linux
function compiler comparison, focused extraction/optimization/exclusion tests,
separate native/eBPF KVM logs, baseline codegen failure, initial driver diagnostic,
commands and tested binaries). Other stages frozen from WK `212020`; type binary
from the reader-register repair. Native image #10, eBPF image #108. Core admission
awaits WK; canonical IR/BTF/images referenced only. Completed lane build removed.

Nullable-read-offset raw: `results/v-nullable-read-offsets-20261009.tar.gz`
(core compiler comparison, four regression compilations, focused exclusions and
unchanged non-null interfaces, separate native/eBPF KVM logs, initial non-BPF
input diagnostic, commands and tested binaries). Other stages frozen from WK
`212020`; type binary from the reader-register repair. Native image #10, eBPF
image #108. Core admission awaits WK. Canonical assets referenced only; completed
lane build removed.

Decoded-word raw: `results/v-decoded-word-reads-20261009.tar.gz` (core compiler
comparison, four regression compilations, focused checks, separate KVM logs,
baseline rejection and initial diagnostics, tested sources/binaries). WK's
`__remove_hrtimer` diagnostic retains the unproved loaded writable argument;
this read rule supplies no write authority. Native image #10, eBPF image #108;
canonical assets referenced only. Admission awaits WK; completed build removed.

Indexed-scalar raw: `results/v-indexed-global-scalars-20261009.tar.gz` (core
compiler comparison, four regression compilations, focused checks, separate
KVM logs, independent baseline rejection and initial driver diagnostic,
tested sources/binaries). LLVM 18.1.3; native image #10, eBPF image #108;
canonical assets referenced only. Admission awaits WK; completed build removed.

Integer-record raw: `results/v-integer-record-abi-20261009.tar.gz` (two core
compiler comparisons, four regression compilations, focused layout/linking
checks, separate KVM logs, baseline rejection, frontend ABI diagnostic and
tested sources/binaries). LLVM 18.1.3; native image #10, eBPF image #108;
canonical assets referenced only. Admission awaits WK; completed build removed.

Private-pointer raw: `results/v-private-pointer-projection-20261009.tar.gz`
(focused source/prototype comparison, four regression compilations, exclusions,
separate KVM logs, baseline rejection, initial static-root diagnostic and tested
sources/binaries). Compiler source base `a6bd9913`; native image #10, eBPF #108;
canonical assets referenced only. Admission awaits WK; completed build removed.

Frozen-read raw: `results/v-frozen-pointer-reads-20261010.tar.gz` (focused core
lowering, four regression drivers, exclusions, exact compiler snapshots/binaries,
separate KVM comparison and baseline rejection). Compiler base `7a964c94`; other
stages frozen from WK `212020`. WK admission counts remain pending.


## WHOLE-IMAGE before the scalar-entry report condensation

# Whole-image type rules

WK `212020`: 2,829 own-body admissions (+20; 21 gained, one lost), without per-rule attribution. Its only loss is an unmeasured U driver jump-limit failure. Seven repaired V bodies are confirmed, including all four original V losses. Four later V regression drivers still compile; their independent admission awaits WK. No separate image round ran.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Remove native caller-extension promises from independent BPF-global integer formals; keep source widths and caller extensions | Pending WK; targets two recorded unbounded-table failures. `inat_get_opcode_attribute` / `inat_get_last_prefix_id` now emit byte masks through WK stages, with unchanged 7 / 11 instruction slots | Generic scalar ABI control: 4,096 paired separate native/eBPF KVM cases, zero differences across six words. Byte lookup, signed value and halfword lookup independently admitted; 46 processed instructions, unchanged limits. Baseline rejects the byte lookup; first control’s separate signed-offset rejection retained |
| Pack narrow immutable integer-table cells into at most 32 scalar words | Pending WK; `put_dec_trunc8` / `put_dec_full8` lose eight variable `decpair` reads through WK stages. Bodies grow 60→451 / 45→457 instructions | Generic table controls: 8,192 paired separate native/eBPF KVM cases, zero differences across six words, including 4,096 with four lookups in one function. Three source globals independently admitted; 21,013 processed instructions, unchanged limits. 867 host cases cover narrow cells and GEP wraparound; exclusions pass |
| Inline private aggregate-return calls before per-function extraction; preserve ordinary calls, source scopes and existing write declarations | Pending WK; `vsnprintf` and `bstr_printf` now emit BPF, versus baseline “only small returns supported”. Standalone aggregate exports remain unsupported; four repaired V drivers still compile | Generic ABI control: 4,096 paired separate native/eBPF KVM cases, zero differences across six words; two source globals independently admitted, 40 processed instructions under unchanged limits. Eligibility/exclusion checks and 1,024 host pairs pass |
| Packed-reader candidate deferred while U checks the memory model | 0 claimed; WK unchanged | Not run; focused LLVM check only |
| Follow frozen pointer/address words through closed read graphs | Pending WK; `perf_event_groups_first` emits four checked reads | Existing control: 4,096 paired separate native/eBPF KVM cases, zero differences; source globals/readers independently admitted |
| Recover promoted pointers through real private callers | Pending WK; `perf_event_groups_first` keeps its actual register/prototype | Existing promoted-read control: 4,096 paired KVM cases, zero differences |
| Check dynamically indexed complete scalar cells | Pending WK; `inactive_is_low` emits two checked reads | Existing global-array control: 4,096 paired KVM cases, zero differences |

Open: image-wide gains for queued rules, V driver regressions, and U's typed-memory-model result. Focused checks do not establish whole-image admission or boot. Writers, escapes, atomics, unknown calls and unsupported/annotated inputs retain their exclusions.

Raw: [results/v-table-fields-20261010.tar.gz](../../results/v-table-fields-20261010.tar.gz) (compiler snapshots, two focused source units/stages, host checks, baseline and both KVM controls), [results/v-packed-tables-20261010.tar.gz](../../results/v-packed-tables-20261010.tar.gz) (core inputs/stage diagnostics, frozen compilers, host controls, KVM logs and baseline rejection), [results/v-register-results-20261010.tar.gz](../../results/v-register-results-20261010.tar.gz) (compiler snapshots, focused inputs/diagnostics, control bitcode, both KVM serial logs and stock verifier output; includes the initial wrong-name diagnostic), [results/v-packed-read-checkpoint-20261010.tar.gz](../../results/v-packed-read-checkpoint-20261010.tar.gz), [results/v-frozen-pointer-reads-20261010.tar.gz](../../results/v-frozen-pointer-reads-20261010.tar.gz). Every rule, previous differential result, regression, restriction and evidence path remains in the full table in history.

[Full technical record and rounds](2026-10-10-v-verifier-rounds.md#whole-image).


## Nested-table report before condensation

# Whole-image type rules

WK `212020`: **2,829 own-body / 2,602 closure-complete**; +20 admissions (21 gained/one lost), no per-rule attribution. The loss is an unmeasured U jump-limit failure. Seven V repairs include all four original losses; four later drivers compile, independent admission pending.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Fold immutable nested-array loads using the complete modular offset; select original addresses/NULL and coalesce equal adjacent cells | Pending WK; targets two offset failures in shared decoder helpers. `inat_get_escape_attribute` / `inat_get_group_attribute` lose four table reads through WK stages; bodies grow 38→103 / 43→432 instruction slots | Generic nested-table control: 4,096 paired separate native/eBPF KVM cases, zero differences across six words; three source globals independently admitted, 297 processed instructions under unchanged limits. 181 host pairs cover implicit row zeroes, narrow indices, dependent lookups, row crossing and wraparound; nine exclusions pass |
| Remove native caller-extension promises from independent BPF-global integer formals; keep source widths and caller extensions | Pending WK; targets two recorded unbounded-table failures. `inat_get_opcode_attribute` / `inat_get_last_prefix_id` now emit byte masks through WK stages, with unchanged 7 / 11 instruction slots | Generic scalar ABI control: 4,096 paired separate native/eBPF KVM cases, zero differences across six words. Byte lookup, signed value and halfword lookup independently admitted; 46 processed instructions, unchanged limits. Baseline rejects the byte lookup; first control’s separate signed-offset rejection retained |
| Pack narrow immutable integer-table cells into at most 32 scalar words | Pending WK; `put_dec_trunc8` / `put_dec_full8` lose eight variable `decpair` reads through WK stages. Bodies grow 60→451 / 45→457 instructions | Generic table controls: 8,192 paired separate native/eBPF KVM cases, zero differences across six words, including 4,096 with four lookups in one function. Three source globals independently admitted; 21,013 processed instructions, unchanged limits. 867 host cases cover narrow cells and GEP wraparound; exclusions pass |
| Inline private aggregate-return calls before per-function extraction; preserve ordinary calls, source scopes and existing write declarations | Pending WK; `vsnprintf` and `bstr_printf` now emit BPF, versus baseline “only small returns supported”. Standalone aggregate exports remain unsupported; four repaired V drivers still compile | Generic ABI control: 4,096 paired separate native/eBPF KVM cases, zero differences across six words; two source globals independently admitted, 40 processed instructions under unchanged limits. Eligibility/exclusion checks and 1,024 host pairs pass |
| Packed-reader candidate deferred while U checks the memory model | 0 claimed; WK unchanged | Not run; focused LLVM check only |
| Follow frozen pointer/address words through closed read graphs | Pending WK; `perf_event_groups_first` emits four checked reads | Existing control: 4,096 paired separate native/eBPF KVM cases, zero differences; source globals/readers independently admitted |
| Recover promoted pointers through real private callers | Pending WK; `perf_event_groups_first` keeps its actual register/prototype | Existing promoted-read control: 4,096 paired KVM cases, zero differences |
| Check dynamically indexed complete scalar cells | Pending WK; `inactive_is_low` emits two checked reads | Existing global-array control: 4,096 paired KVM cases, zero differences |

Open: image-wide gains for queued rules, V driver regressions, and U's typed-memory-model result. Focused checks do not establish whole-image admission or boot. Writers, escapes, atomics, unknown calls and unsupported/annotated inputs retain their exclusions.

Raw: [results/v-nested-tables-20261010.tar.gz](../../results/v-nested-tables-20261010.tar.gz) (two source functions/WK stages, frozen compilers, host checks and separate KVM logs), [results/v-table-fields-20261010.tar.gz](../../results/v-table-fields-20261010.tar.gz) (compiler snapshots, two focused source units/stages, host checks, baseline and both KVM controls), [results/v-packed-tables-20261010.tar.gz](../../results/v-packed-tables-20261010.tar.gz) (core inputs/stage diagnostics, frozen compilers, host controls, KVM logs and baseline rejection), [results/v-register-results-20261010.tar.gz](../../results/v-register-results-20261010.tar.gz) (compiler snapshots, focused inputs/diagnostics, control bitcode, both KVM serial logs and stock verifier output; includes the initial wrong-name diagnostic), [results/v-packed-read-checkpoint-20261010.tar.gz](../../results/v-packed-read-checkpoint-20261010.tar.gz), [results/v-frozen-pointer-reads-20261010.tar.gz](../../results/v-frozen-pointer-reads-20261010.tar.gz). History retains every rule, prior result, regression, exclusion and evidence path.

[Full technical record and rounds](2026-10-10-v-verifier-rounds.md#whole-image).


## Public results and chained tables report before condensation

# Whole-image type rules

Last completed WK `212020`: **2,829 own-body / 2,602 closure-complete**; +20 admissions (21 gained/one lost), without per-rule attribution. The loss is unmeasured (U jump limit). Seven V repairs cover four original losses; four later drivers compile, admission pending.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Inline bound public aggregate-result calls; retain exported definitions/prototypes and source-write attribution | Pending WK; from 36 recorded call-result compiler failures. Focused `bpf_mkobj_ops` / `make_bad_inode` now emit 174 slots each; `adjust_scalar_min_max_vals` still fails on wide multiply/aggregate intrinsics | 4,096 separate native/eBPF KVM pairs, zero differences across six words, nested public returns and volatile writes; scalar containing global admitted, 38 processed instructions. 18 host eligibility/effect cases and 1,024 native pairs pass |
| Fold chained addresses and dense homogeneous integer record tables using the complete modular byte offset | Pending WK; two recorded offset failures. `base64_encode` / `HUF_selectDecoder` lose nine/four loads; bodies grow 132→1,068 / 27→458 slots. Targeted stock admission confirms the decoder body; base64 execution remains untested | Original `HUF_selectDecoder`: 4,096 separate native/eBPF KVM pairs, zero differences, all 16 rows and both returns; independent global success, 7,330 processed instructions. Generic control: 4,096 matching pairs, three globals admitted. 1,290 new host cases/eight exclusions pass |
| Immutable nested-array modular offsets; original addresses/NULL; adjacent-cell coalescing | Pending WK: `inat_get_escape_attribute` / `inat_get_group_attribute`, four reads removed; 38→103 / 43→432 slots | 4,096 separate native/eBPF KVM pairs, zero differences across six words; three globals admitted, 297 processed; 181 host pairs, nine exclusions |
| Remove native extension promises from independent integer formals; preserve widths/caller extensions | Pending WK: `inat_get_opcode_attribute` / `inat_get_last_prefix_id`, byte masks; unchanged 7/11 slots | 4,096 separate KVM pairs, zero differences across six words; three globals admitted, 46 processed; byte baseline rejects; signed-offset rejection retained |
| Pack narrow immutable cells into ≤32 scalar words | Pending WK: `put_dec_trunc8` / `put_dec_full8`, eight reads removed; 60→451 / 45→457 slots | 8,192 separate KVM pairs, zero differences across six words; three globals admitted, 21,013 processed; 867 host cases/exclusions |
| Inline private aggregate returns before extraction; preserve calls/scopes/write declarations | Pending WK: `vsnprintf`, `bstr_printf` emit BPF; standalone aggregate exports unsupported; four repaired drivers compile | 4,096 separate KVM pairs, zero differences across six words; two globals admitted, 40 processed; 1,024 host pairs/eligibility checks |
| Packed-reader candidate, deferred to U's memory model | 0 claimed | LLVM diagnostic only; differential test unrun |
| Frozen pointer/address words through closed read graphs | Pending WK: `perf_event_groups_first`, four checked reads | Existing 4,096 separate KVM pairs, zero differences; globals/readers admitted |
| Promoted pointers through real private callers | Pending WK: `perf_event_groups_first`, actual register/prototype retained | Existing 4,096 KVM pairs, zero differences |
| Dynamically indexed complete scalar cells | Pending WK: `inactive_is_low`, two checked reads | Existing 4,096 KVM pairs, zero differences |

Stock limits unchanged. **Open:** whole-image gains, driver regressions, U's typed-memory result. Focused controls establish neither whole-image admission nor boot. Memory-read rules retain their writer, escape, atomic, unknown-call and annotation exclusions; result inlining preserves source effects.

Raw: [bound public results](../../results/v-pure-results-20261010.tar.gz) (three affected core units, frozen compilers, host checks, separate KVM logs and missing-global failure), [results/v-type-next-20261010.tar.gz](../../results/v-type-next-20261010.tar.gz) (two affected WK units/stages, frozen compilers, host checks, separate KVM logs, target-order failure and restricted input samples), [nested tables](../../results/v-nested-tables-20261010.tar.gz), [scalar ABI](../../results/v-table-fields-20261010.tar.gz), [packed tables](../../results/v-packed-tables-20261010.tar.gz), [aggregate returns](../../results/v-register-results-20261010.tar.gz), [packed-read diagnostic](../../results/v-packed-read-checkpoint-20261010.tar.gz), [frozen reads](../../results/v-frozen-pointer-reads-20261010.tar.gz).

[Full table, exclusions, failures and evidence descriptions](2026-10-10-v-verifier-rounds.md#nested-table-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-v-nested-report-20261010.tar.gz).


## Checked-product report before condensation

# Whole-image type rules

Last completed WK `212020`: **2,829 own-body / 2,602 closure-complete**;
+20 (21 gained/one lost), no per-rule attribution. Loss unmeasured (U jump
limit). Seven repairs cover four original losses; four later drivers compile,
admission pending.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Lower scalar checked products to modular multiplication/high-word limbs; keep overflow flags | Pending WK: `adjust_scalar_min_max_vals` lowers ten intrinsics and emits 1,701 slots; exact baseline fails four `__multi3` calls | 4,096 separate native/BPF KVM pairs, zero differences/six words; 64 signed-minimum × −1 cases; three globals admitted, 452 processed; 214,380 host pairs/exhaustive byte inputs |
| Inline bound public aggregate results; retain exports/prototypes/write attribution | Pending WK: 36 recorded failures; `bpf_mkobj_ops` / `make_bad_inode` emit 174 slots each; standalone aggregate exports remain unsupported | 4,096 separate native/BPF KVM pairs, zero differences/six words, nested returns/volatile writes; containing global admitted, 38 processed; 18 host cases/1,024 native pairs |
| Chained addresses/dense homogeneous integer tables; complete modular byte offset | Pending WK: `base64_encode` / `HUF_selectDecoder` remove nine/four loads; 132→1,068 / 27→458 slots. Decoder admitted; base64 execution untested | Original decoder: 4,096 separate native/BPF KVM pairs, zero differences, 16 rows/both returns; global admitted, 7,330 processed. Generic: 4,096 matching pairs/three globals admitted; 1,290 host cases/eight exclusions |
| Nested-array modular offsets; original addresses/NULL; adjacent-cell coalescing | Pending WK: `inat_get_escape_attribute` / `inat_get_group_attribute`, four reads removed; 38→103 / 43→432 slots | 4,096 separate KVM pairs, zero differences/six words; three globals admitted, 297 processed; 181 host pairs/nine exclusions |
| Remove native extension promises from independent integer formals; retain widths/caller extensions | Pending WK: `inat_get_opcode_attribute` / `inat_get_last_prefix_id` byte masks; unchanged 7/11 slots | 4,096 separate KVM pairs, zero differences/six words; three globals admitted, 46 processed; byte baseline rejects; separate signed-offset failure retained |
| Pack narrow immutable cells into ≤32 scalar words | Pending WK: `put_dec_trunc8` / `put_dec_full8`, eight reads removed; 60→451 / 45→457 slots | 8,192 separate KVM pairs, zero differences/six words; three globals admitted, 21,013 processed; 867 host cases/exclusions |
| Inline private aggregate returns; preserve calls/scopes/writes | Pending WK: `vsnprintf`, `bstr_printf` emit BPF; standalone aggregate exports unsupported; four repaired drivers compile | 4,096 separate KVM pairs, zero differences/six words; two globals admitted, 40 processed; 1,024 host pairs/eligibility checks |
| Packed-reader candidate deferred to U's memory model | 0 claimed | LLVM only; differential unrun |
| Frozen pointer/address words through closed read graphs | Pending WK: `perf_event_groups_first`, four checked reads | Existing 4,096 separate KVM pairs, zero differences; globals/readers admitted |
| Promoted pointers through real private callers | Pending WK: `perf_event_groups_first` register/prototype retained | Existing 4,096 KVM pairs, zero differences |
| Dynamically indexed complete scalar cells | Pending WK: `inactive_is_low`, two checked reads | Existing 4,096 KVM pairs, zero differences |

Stock limits unchanged. **Open:** full-image gains, driver regressions,
typed-memory result; switch-table reads through selected pointers still lose
offset bounds (failed control retained). Overflow evidence:
`results/v-overflow-results-20261010.tar.gz` (`summary.json`,
`adjust-baseline-codegen.log`, `adjust.o`, `host/`, `differential-corner/`).
Focused controls establish neither image admission nor boot. Read rules retain
writer/escape/atomic/unknown-call/annotation exclusions; result inlining preserves effects.

Raw: [public results](../../results/v-pure-results-20261010.tar.gz),
[chained tables](../../results/v-type-next-20261010.tar.gz),
[nested tables](../../results/v-nested-tables-20261010.tar.gz),
[scalar ABI](../../results/v-table-fields-20261010.tar.gz),
[packed tables](../../results/v-packed-tables-20261010.tar.gz),
[private returns](../../results/v-register-results-20261010.tar.gz),
[packed diagnostic](../../results/v-packed-read-checkpoint-20261010.tar.gz),
[frozen reads](../../results/v-frozen-pointer-reads-20261010.tar.gz).
[Full table/failures/exclusions/evidence descriptions](2026-10-10-v-verifier-rounds.md#public-results-and-chained-tables-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-v-public-report-20261010.tar.gz).


## Original byte report before condensation

# Whole-image types

Completed WK `212020`: **2,829 admitted / 2,602 closed**; +20 (21 gained/one lost), unattributed. Loss unmeasured (U jump limit). Seven repairs/four original losses; four drivers compile, admission pending.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Lower checked products to modular/high-word multiplication; retain overflow flags | Pending WK: `adjust_scalar_min_max_vals` lowers ten intrinsics and emits 1,701 slots; exact baseline fails four `__multi3` calls | 4,096 separate native/BPF KVM pairs, zero differences/six words; 64 signed-minimum × −1 cases; three globals admitted, 452 processed; 214,380 host pairs/exhaustive byte inputs |
| Inline bound public aggregates; retain exports/prototypes/write attribution | Pending WK: 36 failures; `bpf_mkobj_ops` / `make_bad_inode` emit 174 slots each; standalone aggregate exports remain unsupported | 4,096 separate native/BPF KVM pairs, zero differences/six words, nested returns/volatile writes; containing global admitted/38 processed; 18 host cases/1,024 native pairs |
| Chained/dense homogeneous integer tables; modular byte offsets | Pending WK: `base64_encode` / `HUF_selectDecoder` remove nine/four loads; 132→1,068 / 27→458 slots. Decoder admitted; base64 execution untested | Original decoder: 4,096 separate native/BPF KVM pairs, zero differences, 16 rows/both returns; global admitted, 7,330 processed. Generic: 4,096 matching pairs/three globals admitted; 1,290 host cases/eight exclusions |
| Nested-array modular offsets; original addresses/NULL; adjacent-cell coalescing | Pending WK: `inat_get_escape_attribute` / `inat_get_group_attribute`, four reads removed; 38→103 / 43→432 slots | 4,096 separate KVM pairs match six words; three globals admitted, 297 processed; 181 host pairs/nine exclusions |
| Remove native extension promises from independent integer formals; retain widths/caller extensions | Pending WK: `inat_get_opcode_attribute` / `inat_get_last_prefix_id` byte masks; unchanged 7/11 slots. Current baseline also admits original `bpf_opcode_in_insntable` (six slots); no additional compiler rule | Original opcode: 4,096 separate native/BPF KVM pairs, all 256 byte inputs, zero differences/six words; global admitted, 12 processed. Driver now accepts integer widths 1–64. Prior control: 4,096 matching pairs/three globals, 46 processed; signed-offset failure retained |
| Pack narrow immutable cells into ≤32 scalar words | Pending WK: `put_dec_trunc8` / `put_dec_full8`, eight reads removed; 60→451 / 45→457 slots | 8,192 separate KVM pairs, zero differences/six words; three globals admitted, 21,013 processed; 867 host cases/exclusions |
| Inline private aggregate returns; preserve calls/scopes/writes | Pending WK: `vsnprintf`, `bstr_printf` emit BPF; standalone aggregate exports unsupported; four repaired drivers compile | 4,096 separate KVM pairs match six words; two globals admitted, 40 processed; 1,024 host pairs/eligibility checks |
| Packed-reader candidate deferred to U's memory model | 0 claimed | LLVM only; differential unrun |
| Frozen pointer/address words through closed read graphs | Pending WK: `perf_event_groups_first`, four checked reads | Existing 4,096 separate KVM pairs match; globals/readers admitted |
| Promoted pointers through real private callers | Pending WK: `perf_event_groups_first` register/prototype retained | Existing 4,096 KVM pairs match |
| Dynamically indexed complete scalar cells | Pending WK: `inactive_is_low`, two checked reads | Existing 4,096 KVM pairs match |

Stock limits unchanged. **Open:** WK gains, driver regressions, typed-memory model; selected-pointer switch tables lose bounds (failed control retained). [Overflow raw](../../results/v-overflow-results-20261010.tar.gz): summary, baseline codegen/log/object, host and corner controls. No image-admission/boot claim. Read rules retain writer/escape/atomic/unknown-call/annotation exclusions; result inlining preserves effects.

Raw: [public results](../../results/v-pure-results-20261010.tar.gz),
[original byte export](../../results/v-selected-tables-20261010.tar.gz) (baseline admission; dense-view candidate withheld, 1,112 host pairs only),
[chained tables](../../results/v-type-next-20261010.tar.gz),
[nested tables](../../results/v-nested-tables-20261010.tar.gz),
[scalar ABI](../../results/v-table-fields-20261010.tar.gz),
[packed tables](../../results/v-packed-tables-20261010.tar.gz),
[private returns](../../results/v-register-results-20261010.tar.gz),
[packed diagnostic](../../results/v-packed-read-checkpoint-20261010.tar.gz),
[frozen reads](../../results/v-frozen-pointer-reads-20261010.tar.gz).
[Full table/failures/exclusions/evidence descriptions](2026-10-10-v-verifier-rounds.md#checked-product-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-v-checked-product-report-20261010.tar.gz).


## Mutable array report before condensation

# Whole-image types

Completed WK `212020`: **2,829 admitted / 2,602 closed**; +20 (21 gained/one lost), unattributed. Loss unmeasured (U jump limit). Seven repairs/four original losses; four drivers compile, admission pending.
All gains await WK; native/BPF pairs run separately in KVM.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Branch mutable integer-array reads to actual constant-address loads; retain shared storage and updates | Pending WK: three offset failures (`cachemode2protval`, Intel/Zhaoxin event maps); original cache-mode body now independently admitted, 9→46 slots | Original cache mode: 4,096 separate native/BPF KVM pairs, all eight valid inputs, zero differences/six words; 50 processed. Exact baseline rejects its unbounded offset. Host: 352 pairs with mutable updates/wrapped addresses; eleven exclusions |
| Checked products: modular/high-word multiplication with overflow flags | Pending: `adjust_scalar_min_max_vals` lowers ten intrinsics; emits 1,701 slots; exact baseline fails four `__multi3` calls | 4,096 pairs, zero differences/six words; 64 signed-minimum × −1 cases; three globals admitted, 452 processed; 214,380 host pairs/exhaustive byte inputs |
| Inline bound public aggregates; retain exports/prototypes/write attribution | Pending: 36 failures; `bpf_mkobj_ops` / `make_bad_inode` emit 174 slots each; standalone aggregate exports remain unsupported | 4,096 pairs, zero differences/six words, nested returns/volatile writes; containing global admitted/38 processed; 18 host cases/1,024 native pairs |
| Chained/dense homogeneous integer tables; modular byte offsets | Pending: `base64_encode` / `HUF_selectDecoder` remove nine/four loads; 132→1,068 / 27→458 slots. Decoder admitted; base64 execution untested | Decoder: 4,096 pairs, zero differences, 16 rows/both returns; global admitted, 7,330 processed. Generic: 4,096 matching pairs/three globals admitted; 1,290 host cases/eight exclusions |
| Nested-array modular offsets; original addresses/NULL; adjacent-cell coalescing | Pending: `inat_get_escape_attribute` / `inat_get_group_attribute`, four reads removed; 38→103 / 43→432 slots | 4,096 pairs match six words; three globals admitted, 297 processed; 181 host pairs/nine exclusions |
| Remove native extension promises from independent integer formals; retain widths/caller extensions | Pending: `inat_get_opcode_attribute` / `inat_get_last_prefix_id` byte masks; unchanged 7/11 slots. Baseline admits original `bpf_opcode_in_insntable` (six slots); no new rule | Original opcode: 4,096 pairs, all 256 byte inputs, zero differences/six words; global admitted, 12 processed. Driver supports integer widths 1–64. Prior control: 4,096 matching pairs/three globals, 46 processed; signed-offset failure retained |
| Pack narrow immutable cells: ≤32 scalar words | Pending: `put_dec_trunc8` / `put_dec_full8`, eight reads removed; 60→451 / 45→457 slots | 8,192 pairs, zero differences/six words; three globals admitted, 21,013 processed; 867 host cases/exclusions |
| Inline private aggregate returns; preserve calls/scopes/writes | Pending: `vsnprintf`, `bstr_printf` emit BPF; standalone aggregate exports unsupported; four repaired drivers compile | 4,096 pairs match six words; two globals admitted, 40 processed; 1,024 host pairs/eligibility checks |
| Packed-reader candidate deferred to U's memory model | 0 claimed | LLVM only; differential unrun |
| Frozen pointer/address words through closed read graphs | Pending: `perf_event_groups_first`, four checked reads | Existing 4,096 pairs match; globals/readers admitted |
| Promoted pointers through real private callers | Pending: `perf_event_groups_first` register/prototype retained | Existing 4,096 pairs match |
| Dynamically indexed complete scalar cells | Pending: `inactive_is_low`, two checked reads | Existing 4,096 pairs match |

Stock limits unchanged. **Open:** WK gains, driver regressions, typed-memory model; selected-pointer switch tables lose bounds (failed control retained). [Overflow raw](../../results/v-overflow-results-20261010.tar.gz). No image-admission/boot claim. Read rules retain writer/escape/atomic/unknown-call/annotation exclusions; result inlining preserves effects.

Raw: [public results](../../results/v-pure-results-20261010.tar.gz),
[mutable array reads](../../results/v-finite-loads-20261010.tar.gz) (three affected WK rows; original baseline rejection and fixed execution),
[original byte export](../../results/v-selected-tables-20261010.tar.gz) (baseline admission; dense-view candidate withheld, 1,112 host pairs only),
[chained tables](../../results/v-type-next-20261010.tar.gz),
[nested tables](../../results/v-nested-tables-20261010.tar.gz),
[scalar ABI](../../results/v-table-fields-20261010.tar.gz),
[packed tables](../../results/v-packed-tables-20261010.tar.gz),
[private returns](../../results/v-register-results-20261010.tar.gz),
[packed diagnostic](../../results/v-packed-read-checkpoint-20261010.tar.gz),
[frozen reads](../../results/v-frozen-pointer-reads-20261010.tar.gz).
[Full report/rounds](2026-10-10-v-verifier-rounds.md#original-byte-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-v-original-byte-report-20261010.tar.gz).


## Record field report before condensation

# Whole-image types

Completed WK `212020`: **2,829 admitted / 2,602 closed**; +20 (21 gained/one lost), unattributed. Loss unmeasured (U jump limit).
WK gains pending; pairs: separate native/BPF KVM.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Mutable record fields at constant source addresses; non-power-of-two strides require no-wrap bounds | Pending WK: two core offset failures (`ktime_get_ntp_seconds`, `ntp_tick_length`), both 7→4 slots; NTP independently admits in focused check | Varied updates: 4,096 KVM pairs, zero differences/six words; two exports independently verified, 266 processed. Original NTP: 4,096 matching pairs, zero-initialized field only; baseline rejects its unbounded offset. Host: 5,200 pairs/100 updates; wrapped 24-byte stride counterexample retained |
| Finite mutable-array reads at source constant addresses; preserve storage/updates | Pending: three offset failures (`cachemode2protval`, Intel/Zhaoxin event maps); original cache-mode global admits, 9→46 slots | Cache mode: 4,096 pairs/eight valid inputs, zero differences/six words; 50 processed. Exact baseline rejects its unbounded offset. Host: 352 mutable-update/wrapped-address pairs; eleven exclusions |
| Checked products: modular/high-word multiplication/overflow flags | Pending: `adjust_scalar_min_max_vals` lowers ten intrinsics; emits 1,701 slots; baseline: four failing `__multi3` calls | 4,096 pairs, zero differences/six words; 64 signed-minimum × −1 cases; three globals admitted, 452 processed; 214,380 host pairs/exhaustive byte inputs |
| Bound public aggregate inlining; retain exports/prototypes/write attribution | Pending: 36 failures; `bpf_mkobj_ops`/`make_bad_inode` emit 174 slots each; standalone aggregate exports remain unsupported | 4,096 pairs, zero differences/six words, nested returns/volatile writes; containing global admitted/38 processed; 18 host cases/1,024 native pairs |
| Chained/dense homogeneous tables; modular byte offsets | Pending: `base64_encode`/`HUF_selectDecoder` remove nine/four loads; 132→1,068 / 27→458 slots. Decoder admitted; base64 execution untested | Decoder: 4,096 pairs, zero differences, 16 rows/both returns; global admitted, 7,330 processed. Generic: 4,096 matching pairs/three globals admitted; 1,290 host cases/eight exclusions |
| Nested-array modular addresses/NULL/adjacent-cell coalescing | Pending: `inat_get_escape_attribute`/`inat_get_group_attribute`, four reads removed; 38→103 / 43→432 slots | 4,096 pairs match six words; three globals admitted, 297 processed; 181 host pairs/nine exclusions |
| Remove independent integer extension promises; preserve widths/caller extensions | Pending: `inat_get_opcode_attribute`/`inat_get_last_prefix_id` byte masks; unchanged 7/11 slots. Baseline admits original `bpf_opcode_in_insntable` (six slots); no new rule | Opcode: 4,096 pairs, all 256 byte inputs, zero differences/six words; global admitted, 12 processed. Driver integer widths 1–64. Prior: 4,096 matching pairs/three globals, 46 processed; signed-offset failure retained |
| Narrow immutable cells: ≤32 scalar-word packing | Pending: `put_dec_trunc8`/`put_dec_full8`, eight reads removed; 60→451 / 45→457 slots | 8,192 pairs, zero differences/six words; three globals admitted, 21,013 processed; 867 host cases/exclusions |
| Private aggregate inlining; preserve calls/scopes/writes | Pending: `vsnprintf`, `bstr_printf` emit BPF; standalone aggregate exports unsupported; four repaired drivers compile | 4,096 pairs match six words; two globals admitted, 40 processed; 1,024 host pairs/eligibility checks |
| Packed reader deferred to U memory model | 0 claimed | LLVM only; differential unrun |
| Frozen pointer/address words: closed read graphs | Pending: `perf_event_groups_first`, four checked reads | Existing 4,096 pairs match; globals/readers admitted |
| Promoted pointers through private callers | Pending: `perf_event_groups_first` register/prototype retained | Existing 4,096 pairs match |
| Dynamic complete scalar cells | Pending: `inactive_is_low`, two checked reads | Existing 4,096 pairs match |

Stock limits unchanged. **Open:** WK gains/driver regressions/typed-memory; selected-pointer tables lose bounds (failed control retained). [Overflow raw](../../results/v-overflow-results-20261010.tar.gz). No image-admission/boot claim. Exclusions: writer/escape/atomic/unknown-call/annotation; inlining preserves effects.

Raw: [public](../../results/v-pure-results-20261010.tar.gz),
[record fields](../../results/v-core-offsets-20261010.tar.gz) (`summary.json`, `wk-affected.json`, `differential-{baseline,fixed,control}/`, `core-codegen/`, `host/`),
[mutable reads](../../results/v-finite-loads-20261010.tar.gz),
[byte export](../../results/v-selected-tables-20261010.tar.gz) (baseline admitted; dense-view withheld, 1,112 host pairs only),
[chained](../../results/v-type-next-20261010.tar.gz),
[nested](../../results/v-nested-tables-20261010.tar.gz),
[scalar ABI](../../results/v-table-fields-20261010.tar.gz),
[packed](../../results/v-packed-tables-20261010.tar.gz),
[private returns](../../results/v-register-results-20261010.tar.gz),
[packed diagnostic](../../results/v-packed-read-checkpoint-20261010.tar.gz),
[frozen](../../results/v-frozen-pointer-reads-20261010.tar.gz).
[Full report/rounds](2026-10-10-v-verifier-rounds.md#mutable-array-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-v-mutable-array-report-20261010.tar.gz).


## Immutable field report before condensation

# Whole-image types

Completed WK `212020`: **2,829 admitted / 2,602 closed**; +20 (21 gained/one lost), unattributed. Loss unmeasured (U jump limit).
WK gains pending; pairs: separate native/BPF KVM.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Exact immutable scalar fields in mixed/padded records; shared row-offset proof | Pending WK: one offset failure (`intel_pt_validate_hw_cap`); three reads folded, focused global admits (46→153 slots in the diagnostic pipeline) | Varied capability words: 4,096 matching KVM pairs/all 18 descriptors/both returns; global independently verified, 2,348 processed. Original: 4,096 matches, zero-initialized words only; baseline rejects unbounded offset. Host: 61 pairs/five exclusions; six existing table tests pass |
| Mutable record fields/constant source addresses; non-power-of-two strides: no-wrap bounds |  two offset failures (`ktime_get_ntp_seconds`, `ntp_tick_length`), 7→4 slots each; focused NTP independent admission | Updates: 4,096 pairs match/six words; two exports independently verified, 266 processed. Original NTP: 4,096 matching pairs/zero-initialized field only; baseline rejects unbounded offset. Host: 5,200 pairs/100 updates; wrapped 24-byte stride counterexample retained |
| Finite mutable-array constant-address reads; retain storage/updates | three offset failures (`cachemode2protval`, Intel/Zhaoxin event maps); original cache-mode global admits, 9→46 slots | Cache mode: 4,096 pairs/eight valid inputs, match/six words; 50 processed. Baseline rejects unbounded offset. Host: 352 mutable-update/wrapped-address pairs; eleven exclusions |
| Checked products: modular/high-word multiplication/overflow flags | `adjust_scalar_min_max_vals` lowers ten intrinsics; 1,701 slots; baseline: four failed `__multi3` calls | 4,096 matches/six words; 64 signed-minimum × −1 cases; three globals admitted, 452 processed; 214,380 host pairs/exhaustive byte inputs |
| Public aggregate inlining; retain exports/prototypes/write attribution | 36 failures; `bpf_mkobj_ops`/`make_bad_inode` 174 slots each; standalone aggregate exports unsupported | 4,096 matches/six words, nested returns/volatile writes; containing global admitted/38 processed; 18 host cases/1,024 native pairs |
| Chained/dense homogeneous tables; modular offsets | `base64_encode`/`HUF_selectDecoder` nine/four loads removed; 132→1,068/27→458 slots. Decoder admitted; base64 execution untested | Decoder: 4,096 pairs, match, 16 rows/both returns; global admitted, 7,330 processed. Generic: 4,096 matches/three globals admitted; 1,290 host cases/eight exclusions |
| Nested-array modular addresses/NULL/coalescing | `inat_get_escape_attribute`/`inat_get_group_attribute`, four reads removed; 38→103/43→432 slots | 4,096 matches/six words; three globals admitted, 297 processed; 181 host pairs/nine exclusions |
| Independent extension promises removed; widths/caller extensions preserved | `inat_get_opcode_attribute`/`inat_get_last_prefix_id` byte masks; 7/11 slots unchanged. Baseline admits `bpf_opcode_in_insntable` (six slots); no new rule | Opcode: 4,096 matches/six words/all 256 byte inputs; global admitted/12 processed. Driver integer widths 1–64. Prior: 4,096 matches/three globals, 46 processed; signed-offset failure retained |
| Narrow immutable cells: ≤32 scalar-word packing | `put_dec_trunc8`/`put_dec_full8`, eight reads removed; 60→451/45→457 slots | 8,192 matches/six words; three globals admitted, 21,013 processed; 867 host cases/exclusions |
| Private aggregate inlining; calls/scopes/writes preserved | `vsnprintf`, `bstr_printf` emit BPF; standalone exports unsupported; four drivers compile | 4,096 matches/six words; two globals admitted, 40 processed; 1,024 host pairs/eligibility checks |
| Packed reader deferred to U memory model | 0 claimed | LLVM only; differential unrun |
| Frozen pointer/address words: closed read graphs | `perf_event_groups_first`, four reads | Existing 4,096 matches; globals/readers admitted |
| Promoted pointers through private callers | `perf_event_groups_first` register/prototype retained | Existing 4,096 matches |
| Dynamic complete scalar cells | `inactive_is_low`, two checked reads | Existing 4,096 matches |

Stock limits unchanged. **Open:** WK gains/driver regressions/typed-memory; selected-pointer tables lose bounds (failed control retained). [Overflow raw](../../results/v-overflow-results-20261010.tar.gz). Image-admission/boot unclaimed. Exclusions: writer/escape/atomic/unknown-call/annotation; inlining preserves effects.

Raw: [public](../../results/v-pure-results-20261010.tar.gz),
[immutable fields](../../results/v-constant-fields-20261010.tar.gz) (`summary.json`, `wk-affected.json`, `differential-{baseline,original,control}/`, `host/`, `regression-*/`, `native-before.log`),
[record fields](../../results/v-core-offsets-20261010.tar.gz),
[mutable reads](../../results/v-finite-loads-20261010.tar.gz),
[byte export](../../results/v-selected-tables-20261010.tar.gz) (baseline admitted; dense-view withheld/1,112 host-only pairs),
[chained](../../results/v-type-next-20261010.tar.gz),
[nested](../../results/v-nested-tables-20261010.tar.gz),
[scalar ABI](../../results/v-table-fields-20261010.tar.gz),
[packed](../../results/v-packed-tables-20261010.tar.gz),
[private returns](../../results/v-register-results-20261010.tar.gz),
[packed diagnostic](../../results/v-packed-read-checkpoint-20261010.tar.gz),
[frozen](../../results/v-frozen-pointer-reads-20261010.tar.gz).
[Full report/rounds](2026-10-10-v-verifier-rounds.md#record-field-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-v-record-field-report-20261010.tar.gz).
