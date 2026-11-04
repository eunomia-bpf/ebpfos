# Native registers for on-demand scheduler entries, October 16

**Functions linked in place: kernel/sched140, up from139; peak140 active together.**
`group_balance_cpu` joins the preceding139 in a later publication wave. All140
bindings update and restore in KVM. Eight linked names belong to WK's canonical
BusyBox trace; this is membership, not new execution evidence. Other image
modules are not rerun. Per-function hits, state/result differentials and
median/tail nanosecond costs remain unmeasured. No timing study is run.

Raw: `results/rt-register-20261016-01/`. Extract with
`register_review.py --run RAW --out EXTRACTS`.
[Module counts](../../archive/experiments/rt-live/register-data/modules.csv), [all140 linked functions/cost cells](../../archive/experiments/rt-live/register-data/functions.csv),
[47 candidate outcomes](../../archive/experiments/rt-live/register-data/candidates.csv), [register classes](../../archive/experiments/rt-live/register-data/register-counts.csv),
[canonical BusyBox members](../../archive/experiments/rt-live/register-data/busybox-members.csv), [guest outcomes](../../archive/experiments/rt-live/register-data/arms.csv),
[publication progress](../../archive/experiments/rt-live/register-data/progress.csv), [entry bytes](../../archive/experiments/rt-live/register-data/entry-bytes.csv),
[journals](../../archive/experiments/rt-live/register-data/journals.csv), [BusyBox blocks](../../archive/experiments/rt-live/register-data/workload.csv),
[JIT root extents](../../archive/experiments/rt-live/register-data/jit-roots.csv), [compiler controls](../../archive/experiments/rt-live/register-data/host-controls.csv)
and [shared parser controls](../../archive/experiments/rt-live/register-data/shared-parser-controls.csv) retain the evidence.

This consumes the47 `needs_register_abi_lowering` rows from the
[preceding retained-source delta](refresh-analysis.md), using their exact WK
source members from `results/wk-sched-compiler-refresh-20261016T013806Z/sched/admitted-sources.zip`.
There is no new WK827-function cut or whole-image batch. The frozen native
import/storage/compiler tools and current RT native image stay the preceding
inputs. Their unchanged historical2,048-subprogram image limit is not an
upstream256-budget admission claim; no budget is raised here.

The old entry audit correctly refused scalar-tail packets: existing Linux
callers pass registers, not that compiler-private packet. The new C++
`register_entry.cpp` validates the common packet descriptor, complete logical
source/native BTF layouts, widths, result and original register positions.
It constructs the actual native signature, stores pointers as pointers into
private compiler storage, inlines the old implementation and private packet
readers, and lets ordinary LLVM SROA/InstCombine eliminate that storage.
Only debug-unused scalar formals may stand in unused native pointer slots;
used scalar address bits refuse. Original source write ownership survives
inlining, including the original name before temporary `.packed` renaming.

There is one emitted native-ABI body and no runtime packet adapter or second
old implementation. Already matching signatures are unchanged. Existing packed
callers, unsupported signatures and packets that cannot be eliminated remain
refused. Every resulting body still goes through actual emission, independently
verified load and cold native-entry checks. Typed Linux globals/field authority
are unchanged; no private map substitutes for a Linux object. `build-entry.sh`
installs this tool alongside `entry-abi`; the component builder finds it
automatically. `--register-entry` is a global tool-path override, not per-function
configuration. Python orchestrates units; all IR changes are in C++.

Of47 candidates,43 restore register signatures. Nine emit entries, eight of
which stop at the existing L1 replacement interface's **scalar-or-void result
restriction before instruction verification**: `__pick_first_entity`,
`__pick_root_entity`, `pick_earliest_pushable_dl_task`,
`pick_next_pushable_dl_task`, `pick_next_pushable_task`, `pick_task_idle`,
`pick_task_rt`, `pick_task_stop`. These are not failed source differentials or
instruction-budget rejections. P/V: typed pointer-result replacement needs its
actual result/lifetime contract; returning address bits as an integer is not a
fix. `group_balance_cpu` loads twice and links as the next ready function.

The other34 restored trace wrappers fail the unchanged emitted entry type
comparison: their compiled first argument requires `bpf_raw_tp_link`, while
the original native FUNC exposes `void *`. No type check is removed and no
nominal input is inferred from arbitrary bits. P/V/SC retain that caller-contract
obligation. Three candidates (`cpupri_find`, `dl_scaled_delta_exec`,
`dl_server_init`) retain a compiler packet, so preparation emits no replacement.
The six-argument `__probestub_sched_compute_energy_tp` retains the five-register
interface refusal. All38 preparation/entry refusals and eight result-interface
refusals keep native bindings. The baseline's previous three distinct load
refusals remain, with a second `set_next_task_idle` artifact attempted again;
there are12 refusal attempts in the successful full arm, not12 new failures.

Three primary four-CPU KVM guests cover separate native Linux, joint compiled
publication and forced workload failure. The first wave installs139; the next
point publishes all newly verified arrivals (one passes this time). Both
versions of140 actual JIT destinations match. An invalid later export leaves
the earlier139 installed. Reverse rollback restores all140 original16-byte
prefixes and preserves still-active earlier waves. Each compiled arm passes
1,117 entry-byte observations, with zero controller errors. The extract also
decodes installed `e9 rel32` bytes independently against the queried targets.
Each primary compiled arm retains280 JIT dumps with exact root extents.

The positive arm completes20 BusyBox blocks, including two started after the
full140-function cohort/version checks. Every complete block matches the
separate native run: CPU3 offline/online, eight RR workers, nine interval checks
and console/file operations. The failure arm completes17 matching blocks, then
kills the workload and restores both waves; its341-byte partial tail gets no
complete-block credit. All guests retain TSC and report no kernel fault.
This checks bounded workload output and binding rollback, not reversal of
source effects, physical code retirement, or every function's execution.
Published graphs stay resident for suspended frames as before.

The native ELF has **zero confirmed direct calls or tail jumps** to this
standalone `group_balance_cpu` export. The scoped scanner confirms instruction
alignment inside each candidate owner, not just byte matches. Indirect/address-
taken callers and execution hits are not established. Binding a standalone
entry does not rewrite computations already inlined into native callers.
Thus the headline is140 linked entries, not140 functions observed running
under BusyBox. All140 lie in kernel/sched (98 logic/42 probe stubs); the canonical
BusyBox intersection is8/1,012 and gets no new execution credit this round.

The actual machine-code audit is [every root/helper instruction](../../archive/experiments/rt-live/register-data/jit-instructions.csv),
[native instructions](../../archive/experiments/rt-live/register-data/native-instructions.csv), [two actual calls](../../archive/experiments/rt-live/register-data/code-calls.csv)
and [native caller readback](../../archive/experiments/rt-live/register-data/native-callers.csv). The native export
is34 bytes/10 static instructions including landing/padding. The JIT root is
106 bytes/37 instructions and calls the same69-byte/22-instruction read helper
twice. These are static lists, not dynamic instruction counts or timings.
The existing native entry gets one five-byte JMP to that root; the verification
load driver is absent from this call path. The instruction tables identify:

- Stock JIT landing/alignment, frame setup, saves/restores and return code.
- Checked-use NULL guards/traps on source accesses, retained without a stronger
  incoming non-NULL proof.
- Two actual source-memory read-helper calls, eight zeroing instructions for
  their unused scalar arguments, and register-convention copies.
- A mask after a wide helper read, where native code uses a byte load.
- The read helper's own frame, NULL check and ordinary x86 BPF probe-memory
  address-range/fault-zero path (`bpf_jit_comp.c`), followed by its actual load.

A generic attempt to inline the actual-object read helpers is **withdrawn**.
Its two additional KVM guests leave the group function native: the first pointer
loaded from the40-byte memory input becomes a scalar, then its child access
fails `R1 invalid mem access 'scalar'` after16 processed instructions. The raw
failure retains the `mem(sz=40)` and scalar transitions. U/V: the missing class
is a verified typed incoming object/loaded-pointer relationship; neither the
packet's bits nor its write authority supplies it. The diagnostic139-count
arms are labelled withdrawn, not promoted to the progress row. Keep the
successful140-entry cohort and checked read helpers. There is no JIT fork,
new code cache, source-specific fast path, unsafe pointer cast, or weakened
verifier check. No zero-overhead/few-nanosecond whole-body claim is made.

The final default installation reproduces all nine KVM-input ELFs and field
tables byte for byte ([production controls](../../archive/experiments/rt-live/register-data/product-controls.csv));
[explicit CLI](../../archive/experiments/rt-live/register-data/final-object-controls.csv) and
[installed suite](../../archive/experiments/rt-live/register-data/installed-object-controls.csv) controls also match.
Nine host compiler controls compare4,386 complete return/two-word-state cases
against independently compiled original C, retain write-owner metadata and
refuse malformed layouts/descriptors/used scalar address bits. The shared parser
refactor passes96 controls/8,738 host pairs. None of these host comparisons is
promoted to KVM source-function execution or a general semantic proof.

Initial fixture IR attribute placement, a false retained-allocation check using
a RAUW-tracking handle, a test that counted debug calls as machine calls, and
a mismatched32/64-bit BTF diagnostic are retained raw. Corrected controls use a
deleting value handle, actual machine operations and a matched32-bit image for
the unsupported transport-width case. The parser comparison initially supplied
the current linker as its historical baseline; the final run uses the actual
pre-promotion parser baseline. The first isolated link builds omitted the
ownership header/implementation; complete dependencies are captured in the
successful build. No failed attempt receives admission or execution credit.

The raw `sources/` package contains the C++/Python sources, complete local
compiler dependencies, exact build/preparation/KVM commands, code-audit readers
and retained candidate metadata. Actual JIT bytes/export addresses, all frontend
and verifier diagnostics and native disassembly remain for the continuing code
and contract audit. Kernel and cold publication controller code are unchanged;
no new KOperation or whole-image eBPF batch is involved.

After cb30f8c82 pushed this analysis and extracts, retire850,354,626 logical
bytes of completed candidate/guest builds, duplicate source/control trees and
the preceding cited refresh raw root ([retirement](../../archive/experiments/rt-live/register-data/retirement.csv)).
Keep the current nine emitted object/IR/field inputs,140-entry JIT/refusal/code
evidence, compiler suite, native images and shared SDK/provider inputs. Two
owned RT build roots remain. Restore the existing build script's executable
mode; its contents were already verified.
