# C++ cut authority build (2026-10-05)

`cut_authority.cpp` replaces the C registration generator and the removed
Python field and source-fallback projections. It reads the cut splitter's
binding/function tables, M3's ownership TSV, and the matching image's BTF.
It emits a kernel `BTF_ID_FLAGS` include, a status table, a per-root C++
splitter fallback table, and per-program scalar field declaration candidates.
The fallback table is consumed by `split.cpp --denied-native-targets`; the
field table has the loader's existing per-program column format. No source or
IR text is parsed.

The same C++ tool now emits the splitter's BTF FUNC inventory directly from
the matching image (`--btf-functions`). The retained Python census runner
invokes that mode, replacing its separate C BTF-name helper. On the pinned
image it emitted 20,536 FUNC records, byte-identical to the previous helper's
output. Re-running the C++ authority step reproduced all 18 kfunc entries,
3,205 fallback edges and 307 field rows byte for byte. A re-split of cohort
root 1316 again produced a `get_random_u16` definition and marked it
`compiled_denied_kfunc`. Raw output: `results/u-cpp-import-cut-20261005/`.

The generated registration is currently installed only for the sleepable
syscall hook. For `--program-type RAW_TRACEPOINT`, the C++ cut now marks 63
BTF-eligible names `program_type_not_registered` instead of emitting a
misleading syscall include; the raw-hook include has zero entries and the
source fallback table has 3,252 edges. It still emits 307 raw-tracepoint
field candidates, which the L1 field callback can check per loaded program.
The syscall output remains byte-identical to the previous 18-entry set.

`split.cpp --native-authority-report` now consumes the C++ status table
directly. For root 1316 it compiled in `get_random_u16` and recursively
resolved unavailable source-backed imports; its closure grew from 27 to 72
definitions, leaving one native candidate and seven missing-BTF fallbacks.
That is a host cut result, not BPF codegen or verifier admission. It exposes
the cost of compiling effects for which no safe native kfunc contract exists;
the per-root `--denied-native-targets` mode remains available for measured
incremental retries. Raw split: `results/u-cpp-import-cut-20261005/cut-report/`.

The re-split now treats the report's `eligible` rows as the complete generated
native set. A compiled-in callee can expose a deeper native call that was
absent from the first split's binding table; that call must not be assumed
registered. A regression fixture checks both an unlisted second-level callee
and an explicitly eligible one. On the pinned image, root 1316 moved from
72 definitions and one native candidate to 73 definitions and zero native
candidates: `_get_random_bytes` became a source fallback. The runner accepts
`--native-authority-report` and includes its content hash in resume inputs.
Raw split: `results/u-authority-closure-20261005/`. This is a host cut result;
codegen, verifier admission and composed execution were not rerun. The latest
exact-image cut remains 891 compiled / 224 admitted, with no measured change.

The same source fallback and compiled-provider choice now applies to targets
in whole-LTO indirect-call inventories. The cut previously inspected those
targets only for missing BTF and wide ABI, so a BTF-visible target absent from
the generated kfunc set could still dispatch natively. The LLVM fixture now
checks that a denied callback target is compiled in and does not increment
the native-call counter, while an admitted provider is recorded as a compiled
export. No pinned-cohort codegen or guest load was run for this correction;
compiled, admitted and composed deltas are unmeasured.

On the pinned `f696333e3` image and the 1,031 selected cut units, the C++
generator found 1,363 distinct native import candidates. With the same
18-entry syscall-hook budget, its generated kfunc include and status table
were byte-identical to the prior C generator. The C++ source fallback table
has 3,205 root/callee edges whose BTF contract is not registered and whose
source body exists in the linked unit. A real split of root 1316 consumed that
table: `get_random_u16` changed from `native_candidate` to
`compiled_denied_kfunc` and appears as a definition in the output bitcode.
This is a host compiler result, not a verifier admission.

The field output has 307 rows for 142 selected programs, after excluding 16
programs with candidates from more than one component. Each row matches a
unique exact-image BTF struct member by name, byte offset, member type ID,
scalar size and non-bitfield status. For example, `hrtimer_reprogram` retains
`hrtimer_cpu_base.expires_next` at BTF ID 36527, offset 24, size 8. These
are M3 ownership **candidates**, not proof of exclusive ownership or a grant
until a component's loader supplies its own rows to the kernel. Pointer
fields remain excluded; the stock BTF access checker still runs.

`--field-load-dir` now emits the loader's three-column BTF ID, offset and size
files directly from the C++ authority build, with a relative `programs.tsv`
index. The directory must be empty so declarations from an earlier build
cannot be reused by accident. On the pinned image, all 307 rows matched the
review table exactly across 142 per-program files; a second write to the same
directory was rejected without changing existing declarations. The physical
field set is identical to the earlier 307-row output. M3's newer type-version
hashes changed some review rows, while BTF IDs, offsets and sizes did not.
Raw build output: `results/u-field-decls-cpp-20261005/`. The existing kernel
load API accepts this numeric format; this build step did not load a new BPF
program or change the last 891 compiled / 224 admitted result. Composed
execution remains unmeasured in the unified pipeline.

Raw build output and comparison: `results/u-audit-20261005/`. No BPF object
or image changed in this step, so the last exact-image cut remains
**891 compiled / 224 admitted**, with **165** native-permission,
**0** exclusive-map and **0** unregistered-effect first failures. The new
unified end-to-end pipeline has no completed KVM round yet; running-count
change is unmeasured, and no composed gain is claimed. Arena compatibility
provides isolation, not verification.

The field build now emits every BTF struct ID with the same exact M3 layout
version and matching scalar member. The prior one-ID condition discarded
fields when identical BTF records appeared twice. On the same matching-image
R cut table (1,031 selected units) and M3 ownership file, the before/after
candidate output is **381 / 153 programs → 423 / 160 programs**: 44 rows
added, two removed when another component candidate made one program
multi-owner. This is a candidate table, not an ownership proof or admission.
The focused four-vCPU guest consumed the C++ generated two-ID numeric file
for a test-only `task_struct.flags` declaration: undeclared load rejected
(`fd=-13`), declared load admitted (`fd=3`), and a mismatched file was
rejected before load. This probe did not attach or execute the program and
does not assert M3 ownership of `task_struct.flags`. Raw output:
`results/u-field-handoff-20261005/`. Canonical BPF codegen and admission
were not rerun; the latest exact-image cut remains **891 / 224** and the
unified composed count remains unmeasured.

The cut now handles an import that has a native address but no source body
and no permitted kfunc contract without aborting the entire split or leaving
it as a native call. It records `unavailable_native_import` for that root,
leaves its unit empty, and continues to emit other selected roots. Both
orchestrators report that first failure distinctly. The LLVM fixture built
a denied declaration and a healthy sibling in one pass; the denied root was
empty, the sibling unit was emitted, and the binding table named the denied
symbol. On the current 1,031-unit cut inventory, all 3,881 native-candidate
edges have source bodies, so this branch affects zero current roots. Raw
count: `results/u-unavailable-import-20261005/`. There was no new cohort
codegen or guest load; the latest unified checkpoint is 369 built objects,
with admitted and composed counts unmeasured.

The unified orchestrator now uses the C++ authority build as an optional
two-cut step. The first cut supplies import sites; `cut_authority.cpp` emits
the matching-image BTF registration include and admission report. A second
cut consumes that report, and the same C++ binary emits M3-owned scalar
field declarations from the final function table. The generated registration
include is a kernel build input; field files are passed to the guest loader.
The hook type is explicit, so a syscall-only registration cannot authorize
raw tracepoint imports.

On a matching-image two-root diagnostic, raw tracepoint registration had
zero eligible imports. `arch_align_stack` hit an unavailable source-less
native import and emitted no unit; `rw_verify_area` emitted and compiled one
object. Stopping traversal at the first unavailable import reduced the
discarded root's visited closure from 35,004 to 1,174 definitions without
changing that 1/2 build result. Raw:
`results/u-authorized-unified-20261005/round-short/`. This is a host build;
no guest admission or composed execution was run. The last full unified
checkpoint remains 369 built with admission and composition unmeasured;
historical exact-image cut remains 891 compiled / 224 admitted.

The cut now resolves every indirect inventory target through its ordinary
native/import decision. Previously it visited only source-backed fallback
targets, so a declaration used solely through a callback could be absent
from `bindings.tsv` and therefore from generated kfunc authority. The LLVM
fixture checks that a permitted indirect declaration is recorded as a
native candidate, while a denied source-less declaration blocks its root.
Static-call `__SCT__` trampolines remain lane I key resolutions and are not
treated as native imports; their target inventory is still visited.

On three matching-image BusyBox roots, the provisional C++ authority report
grew from **2 to 51 import candidates**. Both versions built **1/3 objects**:
`rw_verify_area` built, while `notifier_call_chain` and `filp_flush` stopped
at an unavailable source-less target after the authoritative cut. The new
first unavailable target is `arch_bpf_timed_may_goto`. Raw before/after:
`results/u-indirect-authority-20261005/{round-before,round-final}/`.
This closes a manifest omission; it does not establish a compilation or
admission gain. The latest full unified checkpoint remains 369 built, with
stock admission and composed execution unmeasured.

The unified recipe can now build `cut_authority.cpp` and its BTF model from
the same committed C++ revision as its LLVM passes. The opt-in
`--build-cut-authority --program-type RAW_TRACEPOINT|SYSCALL` arguments put
the tool path and hook type in the extraction configuration; optional
`--field-ownership` adds the C++ field output. Python only copies complete
C++ files and invokes the compiler. On the recorded full matching-image cut
bindings, this prepared binary reported **1,507 distinct imports** and zero
eligible registrations for the non-sleepable raw tracepoint hook. Its field
declaration output contained **423 rows for 160 programs** and was byte
identical to the earlier C++ result. Raw build and tables:
`results/u-authority-recipe-20261005/`; build directory
`.build/u-authority-recipe/`. This builds tables only; the latest complete
unified compiler checkpoint is now **778/1,031** objects, with stock
admission and composed execution still unmeasured.

The recipe now builds `split.cpp` from that same committed revision too.
Previously an external splitter binary could omit indirect inventory imports
that the pinned C++ authority tool would otherwise classify. On the same
three-root matching-image cohort, the paired binaries were byte-identical to
the separately tested ones, the authority and field tables matched byte for
byte, and the result remained **51 candidates / 1 of 3 objects built**.
`notifier_call_chain` and `filp_flush` still stop at an unavailable source-less
target. Raw: `results/u-authority-paired-20261005/`. This is a host compiler
check; no stock-verifier admission or composed execution was measured.

Kernel `aa8878771` now accepts the C++ kfunc include as the
`EBPFOS_CUT_IMPORTS_INCLUDE` Kbuild input to its one syscall-hook set. The
checked-in include remains the default. Using the reused U kernel build's
`vmlinux` BTF and the recorded full cut bindings, C++ emitted 80 typed kfunc
entries; both default and generated `imports-generated.o` builds passed.
Kbuild's saved command lists the generated file as an input dependency. Raw
include, report, build logs and command:
`results/u-kernel-authority-20261005/`. The object build does not establish
that a full kernel linked, booted, or admitted any new BPF program; the
latest full unified compiler checkpoint remains 776/1,031 with stock
admission and composed execution unmeasured.

The slot-form recipe now rejects `--program-type SYSCALL` when generating
authority for a `RAW_TRACEPOINT` slot entry. Without this check the recipe
overwrote the entry hook's program type and could select the syscall-only
kfunc set for a raw tracepoint program. The mismatch failed before any build
directory was created; raw diagnostic:
`results/u-hook-authority-20261005/reject.log`. The latest full slot-form
checkpoint remains **60/1,031 compiler candidates** with stock admission and
composition unmeasured; this recipe correction has no measured count change.

BTF type ID zero denotes a void function result. The C++ classifier now
continues through the ordinary argument checks for such imports, then keeps
effect-unknown void calls out of the generated kfunc set. On the pinned 1,507
imports, this resolves the old 728 `unsupported_return` first reasons into
590 mutable-pointer effects, 113 void results needing effect semantics, 12
unsized pointers, two foreign pointers and one unsupported argument; ten
aggregate returns remain unsupported. The generated 80-entry syscall include
is byte-identical to the prior one, and the raw-tracepoint include still has
zero registrations. Thus this improves the decision table without asserting
that BTF alone can safely register lock, release, scheduling or IRQ effects.
Raw reports: `results/u-void-authority-20261005/`. The latest full validated
slot-form cohort remains **60/1,031 compiler candidates**, with admitted and
composed counts unmeasured; compiled/admitted/composed movement from this
classifier change is **0 / unmeasured / unmeasured**.

The generated 80-entry syscall include was also linked into the reused U
kernel build and booted in a four-vCPU KVM guest. A load-only BPF object
calls `get_random_u64`, a name present in the C++ generated include. The
stock verifier rejected the ordinary sleepable syscall program with
`calling kernel function get_random_u64 is not allowed` (`-EACCES`) and
admitted the identical object with `BPF_F_EBPFOS_COMPONENT` (load result
zero). The guest rebooted cleanly. This confirms that the generated BTF ID
registration reached the running kernel and remained scoped to component
programs; it does not show execution of the kfunc, a BusyBox component, or
composition. Raw link and boot logs:
`results/u-void-authority-20261005/{kernel-link.log,bzimage-build.log}`;
raw guest and image hash: `results/u-generated-kfunc-final-20261005/`.
The latest unified cohort still has **60/1,031 compiler candidates**;
compiled/admitted/composed movement for that cohort is **0 / unmeasured /
unmeasured**.

The cut's indirect inventory now excludes a function address used only as an
integer call encoding, as well as addresses retained only in `.discard.*`,
`llvm.used` or `llvm.compiler.used`. These references cannot supply a C
function pointer to an indirect call; ordinary pointer tables, callback
arguments and static-call keys remain candidates. A host fixture checks all
three excluded paths while its direct, indirect and static callback
differentials still pass.

On the pinned image, `arch_bpf_timed_may_goto` was used only as a 32-bit BPF
call offset, and `blake2s_update` was retained only by discard/compiler
metadata. The largest open-call signature inventory fell from 1,367 to 807
functions. A full two-cut extraction and BPF codegen rerun of all 1,031
BusyBox roots removed the spurious `arch_bpf_timed_may_goto` bindings but
still built **13/1,031** objects, the same as the current authority-cut
baseline. The first unavailable import shifted to the genuine assembly call
`write_ibpb` in 839 roots; two first stop at `asm_load_gs_index` and two at
`blake2s_compress_avx512`. The stock verifier and composed workload were not
run, so their changes are unmeasured. Raw cut, fixture and build:
`results/u-callback-cut-20261005/`; baseline:
`results/m2-unified-validated-slot-20261005/current-slot/`.
