> Current native-boundary policy is in [compilation](../../docs/design/compilation.md),
> indirect-call guarantees in [verifier scope](../../docs/design/verifier-scope.md), and
> current counts in [WK STATUS](../../experiments/wk-whole-kernel/STATUS.md).
> The dated decisions and results below are historical. Later decisions in
> [changes.md](../../docs/design/changes.md) supersede the 200-entry target, checked
> dispatch, per-site assembly wrappers and old limits.

# Declared native set

Maintainer decision, 2026-10-12:

> “按我说的做” — “先不要上限” — “也不需要报两套数字, 最好这个 声明过的原生集合 不超过 200 个函数” — “不要改原文”

This is the plan for the current stage (maintainer: “补充说明这是目前的阶段性方案,
后面在思考如何进一步做”); how to go further from here will be decided later.

This page records the decision on its own; the existing documents keep their
wording. Where they say that native code and eBPF do not coexist, this page
is the maintainer's later decision for the functions listed below.

Maintainer, 2026-10-13: register the remaining declarations in one generic
BTF-driven step and one image, list failed entries, then repair the largest
caller failure class. Entries need no separate study or family differential.

## Open boundary for BusyBox (maintainer decision, 2026-10-14)

Maintainer: “进展? 解释一下?” — “为啥还差这么多?? 是不是路径不对?” — chose “放开，先测再推”
(open the native boundary; measure first, then push).

Why. WK's worklist (`archive/history/wk-runs/wk-20261013T184705Z-busybox-worklist/`)
shows that the 1,012 BusyBox path closures share one large closure of 8,639
bodies. 841 paths each wait on more than 1,000 functions that are not admitted
(up to 7,664), because indirect calls pull every possible target into it. Only
65 of the 1,012 executed functions admit their own body; 705 are never
checked, because one of their callees does not compile. Under the 200-entry
set, 80% of paths would need 7,227 repairs plus 248 bindings.

Decision for this stage:

- Any function called from BusyBox-executed code that is not yet admitted as
  eBPF may stay the original native Linux code. It is called through an
  L1-registered kfunc checked against its BTF prototype, under the same rules
  as the declared set. These entries are generated from WK's per-function
  verdicts, not chosen by hand. A function leaves the set as soon as its eBPF
  form is admitted. The 200-function target does not apply to these entries.
- BusyBox metric: the number of the 1,012 BusyBox-executed functions that run
  as verified eBPF, where every call goes either to admitted eBPF or to a
  registered native function. Indirect calls use the checked L1 dispatch described below (maintainer, 2026-10-15).
- Measure first: run one scoped check of the 1,012 functions with the open
  boundary. WK's whole-image run adopts the boundary only after that result
  is published.
- Native bodies keep Linux's own safety. The boundary checks types,
  nullability, trusted pointers, references and sizes at every call.

Workstreams. P generates the registration from BTF in one image, with no
per-entry tests, and scales it past any registration capacity limit. WK
generates the boundary list and runs and publishes the scoped measurement,
including the causes for the functions that still fail. U, V and SC take the
largest failure groups among the 1,012 functions. RT switches admitted
BusyBox functions.


## Whole-image own-body measurement (maintainer, 2026-10-17)

Measure all 20,965 canonical original bodies independently with the latest
compiler and the content-addressed caches. Every callee outside the measured
original body uses its actual checked native boundary. Missing registrations,
ABI adapters or contracts are boundary refusals; no placeholder body or
unchecked native call substitutes for them. Compiler-generated outlining may
retain real helper bodies, but another original Linux body cannot become eBPF
support in this measurement. Publish each admitted original for RT as soon as
its real KVM receipt is available and refresh after compiler rules land.
This own-body measurement does not establish compiled closure or execution at
the original entry; keep those results separate.

## Whole-subsystem cuts (maintainer, 2026-10-15)

The target is the entire scheduler, `kernel/sched` (827 original functions).
The optional next scope is VFS core, `fs/*.c` (1,684). Every inside original
body stays eBPF; outside functions require checked native kfuncs. The BTF/ELF
registrar adds eligible live APIs with their original prototypes and flags.
No outside eBPF fallback, placeholder, new KOperation or verifier relaxation.

The context-switch assembly belongs in the smallest native primitive.
`__switch_to_asm` has original machine code but no BTF FUNC prototype in the
measured image, so its binding remains unavailable; P/SC must supply the
original checked ABI before callers can admit. Its existing declaration is
`struct task_struct *__switch_to_asm(struct task_struct *, struct task_struct *)`
in `kernel/arch/x86/include/asm/switch_to.h:9`; the source declaration alone
is not registration or a checked lifetime/effect contract. No scheduler policy or full
scheduler function is moved into the declared native set for this reason.
[Complete source selections and measurement](../../experiments/wk-module-cut/README.md).


P's [bulk registration handoff/CSV](../../experiments/p-asm-files/busybox-open-20261014.md)
provides **1,383 / 1,480** generated boundary symbols: **1,338 new**, 45 existing,
97 unavailable with reasons. The one image registers **1,524 distinct IDs** in
an owned KVM boot. The ordinary registry is allocation-sized; prototype,
filter, KOperation and per-program limits remain. WK scoped image:
`.build/p-busybox-open-20261014/image`; definition:
`experiments/p-asm-files/busybox-open-20261014.def`. No entry differential or
caller admission claim. The 1,012-function check precedes full adoption.

P's [original-source ABI retention/CSVs](../../experiments/p-asm-files/native-body-retention-20261014.md)
adds **25** original native entries across 16 unchanged source units, covering
39 distinct BusyBox paths: boundary **1,408 / 1,480**, 72 unavailable with
reasons. One owned KVM boot registers **1,549 IDs, return 0**. Four original
interfaces remain above five BPF arguments; no call checker is relaxed.
WK next scoped image: `.build/p-native-body-retention-20261014/image`;
definition: `experiments/p-asm-files/native-body-retention-20261014.def`.
No per-entry test or caller admission claim; SC keeps indirect target closure,
V keeps pointer contracts, and WK measures the callers before full adoption.

P's [identical native helper aliases/CSVs](../../experiments/p-asm-files/native-equivalent-aliases-20261014.md)
checks the 15 unavailable aliases on 16 BusyBox paths in one group: two exact
body/source-type matches gain bindings on two paths, with 13 non-matches
retained. Boundary availability is **1,410 / 1,480**; image and **1,549 native
IDs stay unchanged**. WK's compiler definition adds only two source aliases:
`experiments/p-asm-files/native-equivalent-aliases-20261014.def`.
Scoped image-ABI imports add one native call to each affected caller;
stock caller admissions remain for WK, with no new native-entry test or guest.

P's [native body C ABI entry/CSVs](../../experiments/p-asm-files/native-physical-abi-20261014.md)
clears the largest current native-ABI stop: **22 BusyBox caller roots, 12
newly compile**; body admission awaits WK. The entry calls the actual optimized
original implementation with its retained live-formal types, never guessed
values. Final owned KVM registration: **1,549 IDs, return 0**. WK's next scoped
image is `.build/p-native-physical-abi-20261014/image`, with
`experiments/p-asm-files/native-physical-abi-20261014.def`.
Six remaining indirect stops are SC's; four other prototypes are P/V's.
Availability stays **1,410 / 1,480**, and caller layout/extent obligations remain.

P's [argument-count ABI bulk/CSVs](../../experiments/p-asm-files/native-count-bulk-20261014.md)
processes the remaining **35 BusyBox roots / 23 interfaces** together using
the existing exporter. Twelve interfaces are replaced by actual-body C entries;
**12 of 19 affected caller roots newly compile**, admission awaits WK.
Eleven interfaces retain explicit refusal reasons. All 1,430 original
functions/declarations in ten modules stay unchanged. One owned KVM boot
registers **1,549 IDs, return 0**; availability **1,410 / 1,480** stays.
WK next scoped image: `.build/p-native-count-bulk-20261014/image`, with
`experiments/p-asm-files/native-count-bulk-20261014.def`; prior mutex export kept.
Seven affected roots retain ABI stops; V keeps the promoted byte/native
pointer diagnostic and type/extent work. SC keeps indirect target closure.

P’s [retained ABI regression recovery/CSVs](../../experiments/p-asm-files/native-unused-formals-20261014.md)
processes all nine interfaces behind20 WK compilation losses: four exports
remove only formals with no executable uses; **12 affected BusyBox roots
compile0 →12**, stock admission pending. Five interfaces remain refused.
All1,086 original functions/declarations remain intact, and live contracts
stay. One owned KVM boot registers **1,549 IDs, return0**. WK next image:
`.build/p-regression-native-20261014/image`; definition
`experiments/p-asm-files/native-unused-formals-20261014.def`. Prior mutex/count
exports stay; V retains pointer/layout checks and SC indirect target closure.

P’s [native-formal follow-up/CSVs](../../experiments/p-asm-files/native-unused-followup-20261014.md)
exports the two remaining supported interfaces on5 BusyBox roots together:
**0 →5 scoped compilations**, recovering17/20 losses with the previous step.
The rule recognizes Boolean debug conversions and wholly unused readonly
parameters while retaining live types and all preconditions/contracts.
397 existing functions/declarations stay intact. Owned KVM registration:
**1,549 IDs, return0**. WK next image
`.build/p-native-unused-followup-20261014/image`; definition
`experiments/p-asm-files/native-unused-followup-20261014.def`. All prior
exports stay. Caller admissions remain WK pending; three live specialization
stops remain. V keeps pointer/layout checks; SC keeps indirect targets.

P’s [remaining source frontier/CSVs](../../experiments/p-asm-files/native-source-frontier-20261014.md)
examines all70 unavailable boundary entries together:14 original C providers
across11 units yield10 usable bindings. Availability **1,420/1,480**,60 remain;
four source aliases need live specialization. One owned KVM registration:
**1,563 IDs, return0**. All1,549 previous BTF prototype graphs stay identical;
15 scoped caller checks preserve8 compilations, gain/loss0, admission pending.
WK next image `.build/p-native-source-frontier-20261014/image-final`, definition
`experiments/p-asm-files/native-source-frontier-20261014.def`. No per-entry
execution/differential; V keeps caller ABI/type checks, SC indirect targets.

P’s [current-checker frontier/CSV](../../experiments/p-asm-files/native-strict-frontier-20261014.md)
refreshes the latest1,563-ID image with WK’s committed `215e4ffe8` verifier:
all prototype graphs unchanged, owned KVM registration0, existing load-only
controls0 / -22. WK next image `.build/p-native-strict-frontier-20261014/image`,
definition `native-source-frontier-20261014.def`; availability1420/1480 stays,
caller admission pending. V keeps caller types and SC indirect target closure.

P’s [formatted native bindings/CSVs](../../experiments/p-asm-files/formatted-bindings-20261014.md)
add25 guarded call entries on21 of40 BusyBox roots. Stock `__str` checks strings;
Linux formatter bodies stay. KVM1588 IDs register, load controls0/−13; all1563
old BTF graphs unchanged. Compilation23→23; caller admission remains WK pending.
Next image `.build/p-formatted-bindings-20261014/image`,
definition `formatted-bindings-20261014.def`. SC keeps indirect/callback bindings,
V caller types and unsupported pointer profiles.

P’s [native scalar-load projection/CSVs](../../experiments/p-asm-files/native-projected-loads-20261014.md)
process5 ABI candidates together:3 exports,4 BusyBox callers compile0→4,
no losses; admission among1,012 remains WK pending. The leading caller blocks245
overlapping paths. KVM5,625 IDs/all registration0; one generic16,384-pair family,
no per-entry tests. WK image `.build/p-native-binding-bulk-20261014/scalar-loads/image`,
SHA4ea1f49743d1, `native-projected-loads-20261014.def`; capture separate.
342 originals and all5,622 prior BTF graphs unchanged. V keeps caller typing;
SC keeps indirect/code-value closure.

## What it is

- A declared list of Linux functions that stay as the original native code
  and are called from compiled eBPF through kfuncs registered by the L1
  kernel. Their source is unchanged; nothing is rewritten by hand.
- Target size: at most 200 functions. There is no hard cap.
- Every call into the set is checked by the verifier against the kfunc
  prototype (argument types, nullability, trusted pointers, reference
  acquire and release, pointer and byte-count pairs). The bodies run as the
  original Linux code and are not replaced at run time.
- Everything outside the set is unchanged: compiled automatically,
  verified, and switchable by the runtime.

## Assembly in this stage

Maintainer, 2026-10-12: “kprog / koperation 的要不先不急着做, 这些涉及底层汇编的先用
kfunc 替代? 顶部的系统逻辑用 ebpf”. In this stage no new KOperations are
built: functions whose bodies are low-level assembly (inline or in .S files)
are provided as kfuncs from the declared set, and the system logic above
them is compiled to eBPF. KOperations already landed stay as they are.

## How entries are chosen

- Primary candidates (maintainer, 2026-10-12: “有些底层的函数可以用 kfunc 代替” —
  “就是和硬件打交道的汇编的那些”): functions whose bodies talk to hardware
  through assembly: interrupt-flag changes, control and descriptor-table
  registers, MSRs, port I/O, the user-access window, trap instructions,
  TLB and cache maintenance. Take the smallest out-of-line function around
  the instruction so its callers stay eBPF; where Linux inlines the
  instruction sequence into a caller, the original sequence is emitted as a
  small native function and registered, without rewriting it.
- From WK's blocking-callee ranking: functions that block the most
  compiled functions and whose eBPF form is not admitted yet.
- Each entry records the function, the current blocking cause, and the workstream
  that owns its eBPF form. An entry leaves the set when its eBPF form is
  admitted.

## Measurement

One set of numbers: WK's headline counts a kfunc call into the declared set
as a satisfied dependency.

Completed WK `wk-20261012T212637Z` uses eleven registered entries and records
393 satisfied native call edges. Of 342 original callers of these entries,
45 admit their own bodies and 32 admit with closure; these are included in the
single headline count. The APIC binding family still blocks 13,266 compiled
functions, counting originals and auxiliaries together. The entry rows below
retain their original addition-time source counts. The existing hardware
boundaries remain the candidates for registration; no new KOperation is added.
[Completed analysis and CSV](wk-runs/wk-20261012T212637Z.md).

## Entries

[Native value ABI bulk/CSVs](../../experiments/p-asm-files/native-abi-bulk-20261015.md)
adds four checked physical entries, giving 5,639 registered IDs. All 5,635 prior
FUNC graphs and original machine payloads stay intact. Five BusyBox callers
compile 0→3; admission remains WK pending. Fixed integer-array values use the
existing record/packet path; no new KOperation or per-entry differential. WK:
`.build/p-native-binding-bulk-20261014/abi-bulk/image`, compiler definition
`experiments/p-asm-files/native-abi-bulk-20261015.def`.

[BusyBox binding-target bulk/CSV](../../experiments/p-asm-files/binding-target-bulk-20261014.md):
**245 declared / 186 registered / 59 unavailable**, image `b7928a4c3dfb`.
Four original PMU/fgraph trampolines borrow exact original FUNC prototypes
through checked ELF static keys; seven BusyBox callers each block 841 paths.
Registration succeeds; six native calls are marked, no caller admission run.
SC keeps indirect sets; V retains explicit NULL argument obligations. WK image:
`.build/p-binding-target-bulk-20261014/image`; no per-entry differential.

[BusyBox binding bulk/CSV](../../experiments/p-asm-files/native-binding-bulk-20261013.md):
**241 declared / 182 registered / 59 unavailable**, image `9c2866817e64`.
Twenty-five original PMU/APIC bindings added from callback-member BTF in one
bulk; 28 affected callers each cover 841 overlapping BusyBox paths, with **0
new admissions**. P takes native imports, extern data and direct-binding
availability across the 248 greedy_80 bindings; SC retains indirect target
sets. Existing pointer contracts (V/U) and bit64 registration (U) still reject.
WK image is `.build/p-native-binding-bulk-20261013/image`; no entry differential.

[BusyBox scalar extern metadata/CSV](../../experiments/p-asm-files/native-extern-members-20261013.md)
repairs the caller VAR through the existing complete scalar-read interface.
The same 157-entry image and seven native imports remain. Paired xstate loads
clear the metadata stop and expose its real trace callee (SC/V), with zero new
admissions. WK's bound source unit is
`.build/p-native-extern-members-20261013/source-unit/native.bc`; no new native
entry, hardware lifting or KOperation.

[BusyBox CR4 dependency bulk/CSV](../../experiments/p-asm-files/native-cr4-update-20261013.md):
**214 declared / 157 registered / 57 unavailable**, image `4c2f896b38d4`.
The original out-of-line CR4 update covers the 841-path xstate caller class in
WK `184705Z`. Registration succeeds; paired source loads clear its native
boundary and expose the `__tracepoint_write_msr` caller-BTF gap (P/V).
No new admission, hardware lifting, KOperation or native-entry differential.
WK handoff includes the complete bound source xstate unit before source linking.

[BusyBox debug-register/XCR bulk/CSV](../../experiments/p-asm-files/native-xcr-debug-20261013.md):
**213 declared / 156 registered / 57 unavailable**, image `c7a04cb694ad`.
Three original scalar header functions cover the 841-path caller class in
WK `184705Z`; source debug/xstate callers and canonical xstate now emit.
Registration boot passes; no new admission or entry differential. Existing
per-CPU registration remains U work; `cr4_update_irqsoff` is the next P/V native
boundary. WK handoff includes `source-units/` before source linking.

[BusyBox returning-call stack facts/CSV](../../experiments/p-asm-files/native-stack-facts-20261013.md)
retains existing source-frame proofs on replacement call sites. The source
`do_arch_prctl_64` body now emits; real KVM stops at its incoming maybe-NULL
task-field store (V/U), with zero new admissions. Same 153-entry image; WK's
source-unit input is `.build/p-native-stack-facts-20261013/source-unit/native.bc`.
No new native entry, hardware lifting or KOperation.

[BusyBox source extern declarations/CSV](../../experiments/p-asm-files/native-extern-debug-20261013.md)
retains complete original source types and matching extern VAR metadata before
source-unit extraction. With the same 153-entry image, the original source
FS-reader named body admits in paired KVM loads; no native entry is tested or
added. WK's next source join can use
`.build/p-native-extern-debug-20261013/source-unit/native.bc`; whole-run impact
remains pending. V: `boot_cpu_data` caller-object BTF now resolves.

[BusyBox CPU-context bulk/CSV](../../experiments/p-asm-files/native-cpu-getters-20261013.md):
**210 declared / 153 registered / 57 unavailable**, image `de7f6a7f825d`.
Original current-task/FS-base boundaries cover the 841-path class; one source
reader emits, no admission (caller extern metadata). Pointer result stays
nullable and canonical reconstruction stays refused; WK next boundary pending.

[BusyBox debug/preemption boundary bulk/CSV](../../experiments/p-asm-files/native-core-boundaries-20261013.md):
**207 declared / 150 registered / 57 unavailable**, image `278cb70f36ce`.
WK `140427Z`: 841 overlapping BusyBox closures; six original boundaries added,
`__show_regs` newly compiles, no measured admission. V/SC inline call ABI remains;
WK containing run pending. No native-entry differentials.

[BusyBox selector boundary/CSV](../../experiments/p-asm-files/native-gs-boundary-20261013.md):
201 declared / 144 registered / 57 unavailable, image `9cd3b57d8af9`;
original selector entry blocks 839 BusyBox closures / 614 native-set callers
in WK `084455Z`. Five scoped callers gain nine checked imports;
`load_gs_index` admits in KVM, full-run effect pending. V caller contracts remain.

[Scalar extern binding readback/CSV](../../experiments/p-asm-files/native-global-reads-20261013.md):
image `f8f116a8505e` retains the same 200 declarations / 143 registered /
57 unavailable; ordinary allocated VAR metadata is restored with real ELF
extents and unchanged stock validation. Three original callers clear extern
opening, none newly admits. Their current BusyBox blocker count is unestablished;
reverse source reach is not a path-blocking count. WK image selection pending.

[APIC register bulk handoff/CSVs](../../experiments/p-asm-files/native-apic-registers-20261013.md):
all 200 declarations processed; 143 registered, 57 failures unchanged, image
`75764d09c4ff`. Three additional original register primitives retain configured
scalar bounds. One owned registration boot passes; 33 caller-reference roots
have zero additional direct imports. Code values/dispatch remain SC; WK pending.

[BusyBox APIC bulk handoff/CSVs](../../experiments/p-asm-files/native-busybox-ipi-20261013.md):
all 197 declarations processed, 140 registered in image `36307174e694`,
57 preparation failures. Five original hardware boundaries include the
BusyBox destination-field blocker; six direct callers gain checked native
imports. Image-BTF preference avoids duplicate header emission. Final image
includes U's existing-service registration repair; WK admission pending.

[Checked user-store caller handoff/CSVs](../../experiments/p-asm-files/native-user-write-20261013.md):
all 192 declarations processed, 135 registered in image `7d62b346d571`,
57 preparation failures. Four original checked macro boundaries add 14 native
sites in six callers; two original bodies newly compile. Thirty caller controls,
nine read-regression controls and one KVM registration boot pass; WK admission
pending, no native-entry differential.

[Self-IRET caller handoff/CSVs](../../experiments/p-asm-files/native-iret-callers-20261013.md):
all 188 declarations processed; 131 registered in image `1efb1060a403`, with
57 preparation failures. Original `iret_to_self` uses the existing exact-frame
import; seven callers newly compile and `do_sync_core` admits in scoped KVM.
No native-entry differential or new KOperation; WK next-boundary counts pending.

[Bulk opaque-record handoff/CSVs](../../experiments/p-asm-files/native-objects-20261013.md):
all 187 declarations processed; 130 register in image `85e24419e96b`, five
additional, with 57 remaining preparation failures listed. Existing kernel-BTF
object checks carry flexible records; unsized byte buffers remain refused.
One owned KVM registration boot returns zero; eleven retained caller bodies
gain twelve marked native sites in a scoped check. WK consumes the image at
its next boundary; original caller admission is pending.

Next-boundary [bulk handoff and failed-entry CSV](../../experiments/p-asm-files/native-bulk-20261013.md):
all 182 declarations processed; 116 registered in image `55dc6d5a6721`,
including 79 additional entries; 66 preparation failures listed. Its registration
returns zero in KVM. WK's active 32-import run remains unchanged.

Latest [private GS writer handoff/CSV](../../experiments/p-asm-files/native-gs-writer-20261013.md):
all 183 declarations processed; 117 register in image `e1949e02a1e8`,
with the same 66 preparation failures. WK consumes it at the next boundary.

[Source-prototype update/CSVs](../../experiments/p-asm-files/native-source-prototypes-20261013.md):
all 183 declarations processed; 120 register in image `533673dfcfd0`,
with 63 preparation failures. Three original assembly declarations supply
missing FUNC prototypes; array-decayed pointers remain refused. WK next boundary.

[User-read register ABI/CSVs](../../experiments/p-asm-files/native-user-read-20261013.md):
187 declared / 124 registered, with the same 63 preparation failures; the
four checked Linux macro boundaries preserve status and value. Nine saved
callers compile and 1,408 separate-native observations match; WK admission pending.

[Checked user-copy boundary/CSVs](../../experiments/p-asm-files/native-user-copy-20261013.md):
187 declared / 125 registered, 62 preparation failures. Original `_copy_to_user`
replaces the unchecked raw-copy candidate; 42 block-copy observations match.
Saved canonical sysinfo still requires the early boundary; WK next image `1cebc9028178`.

| Function | Blocking cause when added | Owner of the eBPF form |
|---|---|---|
| `_copy_from_user` | nullable pointer arithmetic after the access window | V / P |
| `copy_from_kernel_nofault` | maybe-NULL argument to a trusted parameter | V |
| `__mod_zone_page_state` | maybe-NULL memory access | U |
| `_prb_read_valid` | maybe-NULL pointer arithmetic | U |
| APIC read/write binding targets | target set not closed | SC |
| APIC EOI binding (`__SCT__apic_call_eoi`) | 12,862 compiled roots blocked by missing binding in WK `212637`; original selected-driver hardware dispatch | SC |
| APIC native-EOI binding (`__SCT__apic_call_native_eoi`) | 12,862 compiled roots blocked by missing binding in WK `212637`; original hardware dispatch without the EOI override | SC |
| APIC ICR-read binding (`__SCT__apic_call_icr_read`) | 12,862 compiled roots blocked by missing binding in WK `212637`; original selected-driver 64-bit register read | SC |
| APIC ICR-write binding (`__SCT__apic_call_icr_write`) | 12,862 compiled roots blocked by missing binding in WK `212637`; original selected-driver register write | SC |
| APIC ICR-idle binding (`__SCT__apic_call_wait_icr_idle`) | 12,862 compiled roots blocked by missing binding in WK `212637`; original hardware completion wait | SC |
| APIC CPU-IPI binding (`__SCT__apic_call_send_IPI`) | 12,862 compiled roots blocked in saved WK `212637`; original selected-driver CPU dispatch | SC |
| APIC self-IPI binding (`__SCT__apic_call_send_IPI_self`) | Missing selected-driver IPI dispatch on CORE and BusyBox paths, including `arch_irq_work_raise` | SC |
| APIC all-CPU IPI binding (`__SCT__apic_call_send_IPI_all`) | Missing selected-driver hardware broadcast in the common core | SC |
| APIC all-but-self IPI binding (`__SCT__apic_call_send_IPI_allbutself`) | Missing selected-driver hardware broadcast in the common core | SC |
| APIC mask IPI binding (`__SCT__apic_call_send_IPI_mask`) | 12,862 compiled roots blocked in WK `212637`; original selected-driver mask dispatch | SC |
| APIC mask-all-but-self binding (`__SCT__apic_call_send_IPI_mask_allbutself`) | 12,862 compiled roots blocked in WK `212637`; original selected-driver mask dispatch excluding this CPU | SC |
| `native_save_fl` | IRQ flags read: original existing .S body; registered-image differential passes, WK callers pending | P (SC prototype/dispatch) |
| `iret_to_self` | Original self-IRET serialization sequence; seven PUSH callers in WK `084455Z`, exact inline-frame import | P (SC prototype/dispatch) |
| `__default_send_IPI_dest_field` | Original xAPIC ICR destination/vector writes and completion wait; WK BusyBox next-layer scalar-access blocker (maintainer: 845 paths; saved 084455Z: 840) | P / V / SC |
| `__default_send_IPI_shortcut` | Original xAPIC shorthand IPI write and NMI wait selection; 838 saved WK BusyBox paths | P / V / SC |
| `apic_mem_wait_icr_idle` | Original xAPIC ICR completion polling; 838 saved WK BusyBox paths | P / V / SC |
| `apic_mem_wait_icr_idle_timeout` | Original xAPIC bounded NMI ICR completion polling with retry accounting; 840 saved WK source paths | P / V / SC |
| `native_apic_mem_write` | Original configured MMIO MOV/XCHG alternative; 838 saved WK BusyBox paths; retain exact header body | P / V / SC |
| `native_apic_mem_eoi` | Original xAPIC EOI register write; 838 saved WK BusyBox paths and three unresolved native bindings; caller IRQ/context obligations remain | P / V / SC |
| `native_apic_mem_read` | Original xAPIC MMIO register read; smallest hardware boundary alongside the EOI/write family on saved BusyBox closures | P / V / SC |
| `native_io_apic_read` | Original I/O APIC index write and data read; 838 saved WK BusyBox paths; configured APIC index and register contracts, caller device/locking obligations remain | P / V / SC |
| `native_irq_disable` | IRQ disable: original inline body registered; one original caller admits in scoped KVM, WK pending | P (SC prototype/dispatch) |
| `native_irq_enable` | IRQ enable: original inline body registered; three originals compile and balanced IRQ family matches; WK admission pending | P (SC prototype/dispatch) |
| `native_local_irq_save` | IRQ flags and halt: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_local_irq_restore` | IRQ flags and halt: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_safe_halt` | IRQ flags and halt: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_halt` | IRQ flags and halt: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_read_cr0` | Control registers and PKRU: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_read_cr2` | Control registers and PKRU: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_write_cr2` | Control registers and PKRU: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `__native_read_cr3` | Control registers and PKRU: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_write_cr3` | Control registers and PKRU: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_read_cr4` | Control registers and PKRU: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `rdpkru` | Control registers and PKRU: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `wrpkru` | Control registers and PKRU: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_write_cr0` | Control registers and PKRU: existing out-of-line Linux function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_load_gdt` | Descriptor tables and task/LDT registers: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_load_idt` | Descriptor tables and task/LDT registers: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_store_gdt` | Descriptor tables and task/LDT registers: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `store_idt` | Descriptor tables and task/LDT registers: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_load_tr_desc` | Descriptor tables and task/LDT registers: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_set_ldt` | Descriptor tables and task/LDT registers: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `__rdmsr` | MSR recovery: original header body registered; type-9 warning/zero differential passes; WK callers pending | P (SC prototype/dispatch) |
| `__wrmsrq` | MSR and performance counters: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_read_msr_safe` | MSR recovery: original header body registered; eight-byte output checks and family differential pass; WK callers pending | P (SC prototype/dispatch) |
| `native_write_msr_safe` | MSR and performance counters: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_read_pmc` | MSR and performance counters: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `rdmsr_safe_regs` | MSR and performance counters: existing .S function; source boundary/registration pending | P (SC prototype/dispatch) |
| `wrmsr_safe_regs` | MSR and performance counters: existing .S function; source boundary/registration pending | P (SC prototype/dispatch) |
| `__inb` | Scalar port I/O: original BUILDIO expansion; source boundary/registration pending | P (SC prototype/dispatch) |
| `__outb` | Scalar port I/O: original BUILDIO expansion; source boundary/registration pending | P (SC prototype/dispatch) |
| `insb` | String port I/O: original BUILDIO expansion; source boundary/registration pending | P (SC prototype/dispatch) |
| `outsb` | String port I/O: original BUILDIO expansion; source boundary/registration pending | P (SC prototype/dispatch) |
| `__inw` | Scalar port I/O: original BUILDIO expansion; source boundary/registration pending | P (SC prototype/dispatch) |
| `__outw` | Scalar port I/O: original BUILDIO expansion; source boundary/registration pending | P (SC prototype/dispatch) |
| `insw` | String port I/O: original BUILDIO expansion; source boundary/registration pending | P (SC prototype/dispatch) |
| `outsw` | String port I/O: original BUILDIO expansion; source boundary/registration pending | P (SC prototype/dispatch) |
| `__inl` | Scalar port I/O: original BUILDIO expansion; source boundary/registration pending | P (SC prototype/dispatch) |
| `__outl` | Scalar port I/O: original BUILDIO expansion; source boundary/registration pending | P (SC prototype/dispatch) |
| `insl` | String port I/O: original BUILDIO expansion; source boundary/registration pending | P (SC prototype/dispatch) |
| `outsl` | String port I/O: original BUILDIO expansion; source boundary/registration pending | P (SC prototype/dispatch) |
| `raw_copy_from_user` | User access window and REP recovery: original complete inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `_copy_to_user` | Checked original user-copy boundary retains access_ok, alternatives and REP recovery; replaces the unchecked raw-copy candidate | P (SC prototype/dispatch) |
| `__clear_user` | User access window and REP recovery: original complete inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `native_flush_tlb_global` | TLB maintenance: existing out-of-line Linux function; source boundary/registration pending | P (SC prototype/dispatch) |
| `clflush` | Cache maintenance and serialization: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `clflushopt` | Cache maintenance and serialization: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `clwb` | Cache maintenance and serialization: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `wbinvd` | Cache maintenance and serialization: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `wbnoinvd` | Cache maintenance and serialization: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `serialize` | Cache maintenance and serialization: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `__mb` | Hardware memory fences: original barrier macro; source boundary/registration pending | P (SC prototype/dispatch) |
| `__rmb` | Hardware memory fences: original barrier macro; source boundary/registration pending | P (SC prototype/dispatch) |
| `__wmb` | Hardware memory fences: original barrier macro; source boundary/registration pending | P (SC prototype/dispatch) |
| `__loadsegment_fs` | Segment selectors: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `asm_load_gs_index` | Original out-of-line selector load/recovery; WK 084455Z: 839 BusyBox closures, 614 native-set callers; supplied with its original C prototype | P / V / SC |
| `native_load_gs_index` | Segment selectors: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `x86_fsbase_read_cpu` | FS/GS bases: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `x86_fsbase_write_cpu` | FS/GS bases: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `__wrgsbase_inactive` | 13,376 compiled functions blocked (12,961 originals) in `wk-20261013T025513Z`: SWAPGS remains unlowered; smallest existing out-of-line GS writer, retaining both swaps and FRED/XenPV selection; original CPU-owned, IRQ-disabled context remains required; registered with low-canonical scalar contract in `e1949e02a1e8`, WK admission pending | P (SC prototype/context) |
| `x86_gsbase_read_cpu_inactive` | Original IRQ/CPU-feature envelope registered; GS family matches; WK admission pending | P (SC prototype/dispatch) |
| `x86_gsbase_write_cpu_inactive` | Original IRQ/CPU-feature envelope registered with low-canonical scalar bound; GS family matches; WK admission pending | P (SC prototype/dispatch) |
| `current_save_fsgs` | Original IRQ-guarded FS/GS snapshot envelope registered; `copy_thread` dependency, WK admission pending | P (SC prototype/dispatch) |
| `native_cpuid` | CPU queries: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `rdtsc` | CPU timestamps: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `rdtsc_ordered` | CPU timestamps: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch_get_random_longs` | Hardware entropy: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch_get_random_seed_longs` | Hardware entropy: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `memset16` | Typed string stores: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `memset32` | Typed string stores: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `memset64` | Typed string stores: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `variable__ffs` | Integer scans: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `__fls` | Integer scans: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `variable_ffs` | Integer scans: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `fls` | Integer scans: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `fls64` | Integer scans: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `__arch_hweight32` | Population count: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `__arch_hweight64` | Population count: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch_atomic_add` | Atomic integer arithmetic: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch_atomic_sub` | Atomic integer arithmetic: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch_atomic_inc` | Atomic integer arithmetic: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch_atomic_dec` | Atomic integer arithmetic: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch_atomic_fetch_add` | Atomic integer arithmetic: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch_atomic_cmpxchg` | Atomic integer arithmetic: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch_atomic_xchg` | Atomic integer arithmetic: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch_set_bit` | Bit updates: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch_clear_bit` | Bit updates: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch___set_bit` | Bit updates: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch___clear_bit` | Bit updates: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch___change_bit` | Bit updates: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch_test_and_set_bit` | Bit updates: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `arch_test_and_clear_bit` | Bit updates: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `csum_fold` | Checksum carry arithmetic: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `copy_mc_enhanced_fast_string` | Machine-check copy: existing .S C-callable leaf; SC prototype check pending; source boundary/registration pending | P (SC prototype/dispatch) |
| `blake2s_compress` | BLAKE2 SIMD compression: original C SIMD envelope; source boundary/registration pending | P (SC prototype/dispatch) |
| `copy_to_nontemporal` | Non-temporal copy: existing .S C-callable leaf; SC prototype check pending; source boundary/registration pending | P (SC prototype/dispatch) |
| `csum_partial_copy_generic` | Checksum copy: existing .S C-callable leaf; SC prototype check pending; source boundary/registration pending | P (SC prototype/dispatch) |
| `copy_page` | Page copy/clear: existing .S C-callable leaf; SC prototype check pending; source boundary/registration pending | P (SC prototype/dispatch) |
| `sha256_finup_2x_arch` | SHA256 SIMD compression: original C SIMD envelope; source boundary/registration pending | P (SC prototype/dispatch) |
| `sha256_blocks_ni` | SHA256 SIMD compression: original C SIMD envelope; source boundary/registration pending | P (SC prototype/dispatch) |
| `sha256_blocks_avx` | SHA256 SIMD compression: original C SIMD envelope; source boundary/registration pending | P (SC prototype/dispatch) |
| `sha256_blocks_avx2` | SHA256 SIMD compression: original C SIMD envelope; source boundary/registration pending | P (SC prototype/dispatch) |
| `sha256_blocks_ssse3` | SHA256 SIMD compression: original C SIMD envelope; source boundary/registration pending | P (SC prototype/dispatch) |
| `write_ibpb` | Branch prediction barriers: existing .S C-callable leaf; SC prototype check pending; source boundary/registration pending | P (SC prototype/dispatch) |
| `clear_bhb_loop` | Branch prediction barriers: existing .S C-callable leaf; SC prototype check pending; source boundary/registration pending | P (SC prototype/dispatch) |
| `memcpy` | Memory copy/move/set: existing .S C-callable leaf; SC prototype check pending; source boundary/registration pending | P (SC prototype/dispatch) |
| `memmove` | Memory copy/move/set: existing .S C-callable leaf; SC prototype check pending; source boundary/registration pending | P (SC prototype/dispatch) |
| `memset` | Memory copy/move/set: existing .S C-callable leaf; SC prototype check pending; source boundary/registration pending | P (SC prototype/dispatch) |
| `nop_func` | Native no-op leaf: existing .S C-callable leaf; SC prototype check pending; source boundary/registration pending | P (SC prototype/dispatch) |
| `save_fpregs_to_fpstate` | XSAVES64 exception recovery; 843 historical BusyBox roots blocked; configured extent and fpregs ownership required | P (SC prototype/dispatch) |
| `restore_fpregs_from_fpstate` | XRSTORS64 exception recovery; 841 historical BusyBox roots blocked; configured extent, XFD and CPU ownership required | P (SC prototype/dispatch) |
| `kernel_fpu_begin_mask` | LDMXCSR lowering unavailable; 842 historical BusyBox roots blocked; original IRQ/no-nesting ownership scope required | P (SC prototype/dispatch) |
| `kernel_fpu_end` | compiled, own body not checked: missing `__local_bh_enable_ip`; 841 historical BusyBox roots blocked; balance original begin on the same CPU | P / U (SC prototype/dispatch) |
| `xsaves` | XSAVES64 exception recovery; independent supervisor-state extent and mask required; registration pending | P (SC prototype/dispatch) |
| `xrstors` | XRSTORS64 exception recovery; initialized independent supervisor state and CPU ownership required; registration pending | P (SC prototype/dispatch) |
| `__monitor` | CPU monitor/wait: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `__monitorx` | CPU monitor/wait: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `__mwait` | CPU monitor/wait: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `__mwaitx` | CPU monitor/wait: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `text_poke` | Instruction patching: existing out-of-line Linux function; source boundary/registration pending | P (SC prototype/dispatch) |
| `__sti_mwait` | CPU monitor/wait: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `x86_idle_clear_cpu_buffers` | CPU buffer clearing: original inline function; source boundary/registration pending | P (SC prototype/dispatch) |
| `__const_udelay` | 13,230 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `ktime_get_with_offset` | 13,206 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `fwnode_property_read_int_array` | 13,205 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `strncpy_from_user` | 13,204 compiled roots blocked: assembly: opcode=STAC; effect instruction requires its lowering: STAC | P |
| `native_write_cr4` | 13,203 compiled roots blocked: assembly: opcode=MOV64cr; control-register transfer requires its image descriptor | P |
| `ktime_get_real_ts64` | 13,201 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `fwnode_get_next_child_node` | 13,200 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `ktime_get` | 13,200 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `ktime_get_ts64` | 12,866 compiled original roots blocked in joined `wk-20261012T212637Z`: types: LLVM ERROR: unresolved indirect call target set before BPF code generation; original low-level monotonic timespec reader | SC |
| `strnlen_user` | 13,200 compiled roots blocked: assembly: opcode=STAC; effect instruction requires its lowering: STAC | P |
| `__next_mem_range` | 13,199 compiled roots blocked: codegen: unsupported argument ABI | V |
| `__ns_ref_active_get` | 13,199 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `__ns_ref_active_put` | 13,199 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `__wake_up_common` | 13,199 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `check_zeroed_user` | 13,199 compiled roots blocked: assembly: opcode=STAC; effect instruction requires its lowering: STAC | P |
| `__irq_disable` | 13,198 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `__irq_domain_activate_irq` | 13,198 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `__next_mem_range_rev` | 13,198 compiled roots blocked: codegen: unsupported argument ABI | V |
| `__vfs_getxattr` | 13,198 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `_prb_commit` | 13,198 compiled roots blocked: assembly: opcode=STI; effect instruction requires its lowering: STI | P |
| `clockevents_shutdown` | 13,198 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `filter_match_preds` | 13,198 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `folio_mark_dirty` | 13,198 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `kallsyms_lookup_names` | 13,198 compiled roots blocked: codegen: BPF stack limit exceeded | U |
| `native_io_delay` | 13,198 compiled roots blocked when added: OUT8ir / unbound incoming AL; original boot-selected void boundary registered; four-strategy differential passes; WK caller gains pending | V (P native boundary; SC prototype/dispatch) |
| `__d_lookup_rcu_op_compare` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `__perf_event_stop` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `__rdgsbase_inactive` | 13,197 compiled roots blocked: assembly: opcode=SWAPGS; effect instruction requires its lowering: SWAPGS | P |
| `__vfs_removexattr` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `bpf_selem_unlink_storage_nolock_misc` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `clockevents_exchange_device` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `cpuidle_play_dead` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `default_idle` | 13,197 compiled roots blocked at VERW when added; original idle envelope registered, balanced IRQ/idle family matches; WK admission pending | P (SC smaller inline boundary) |
| `event_sched_out` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `event_triggers_call` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `fwnode_property_present` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `hlt_play_dead` | 13,197 compiled roots blocked: assembly: opcode=VERWm; memory instruction requires its lowering: VERWm | P |
| `irq_chip_compose_msi_msg` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `ktime_get_real_ts64_mg` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `mwait_idle` | 13,197 compiled roots blocked: assembly: opcode=VERWm; memory instruction requires its lowering: VERWm | P |
| `play_dead_common` | 13,197 compiled roots blocked: assembly: opcode=CLI; effect instruction requires its lowering: CLI | P |
| `special_mapping_close` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `special_mapping_fault` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `special_mapping_mremap` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `trace_init_iter` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `ebpfos_native_get_user_1` | Original checked `do_get_user_call` macro for 1-byte values, emitted as a C-callable status/sized-output boundary around the unchanged custom RAX/RDX `.S` entry; user address is opaque to eBPF; syscall/exec small-return frontier | P / SC |
| `ebpfos_native_get_user_2` | Original checked `do_get_user_call` macro for 2-byte values, emitted as a C-callable status/sized-output boundary around the unchanged custom RAX/RDX `.S` entry; user address is opaque to eBPF; syscall/exec small-return frontier | P / SC |
| `ebpfos_native_get_user_4` | Original checked `do_get_user_call` macro for 4-byte values, emitted as a C-callable status/sized-output boundary around the unchanged custom RAX/RDX `.S` entry; user address is opaque to eBPF; syscall/exec small-return frontier | P / SC |
| `ebpfos_native_get_user_8` | Original checked `do_get_user_call` macro for 8-byte values, emitted as a C-callable status/sized-output boundary around the unchanged custom RAX/RDX `.S` entry; user address is opaque to eBPF; syscall/exec small-return frontier | P / SC |
| `ebpfos_native_put_user_1` | Original checked `do_put_user_call` macro for 1-byte values, retaining Linux range checks and fault status; C value/user-address boundary for compiled callers | P / SC |
| `ebpfos_native_put_user_2` | Original checked `do_put_user_call` macro for 2-byte values, retaining Linux range checks and fault status; C value/user-address boundary for compiled callers | P / SC |
| `ebpfos_native_put_user_4` | Original checked `do_put_user_call` macro for 4-byte values, retaining Linux range checks and fault status; C value/user-address boundary for compiled callers | P / SC |
| `ebpfos_native_put_user_8` | Original checked `do_put_user_call` macro for 8-byte values, retaining Linux range checks and fault status; C value/user-address boundary for compiled callers | P / SC |

| `native_get_debugreg` | Original debug-register getter; __show_regs: 841 BusyBox closures | P / V |
| `__preempt_count_add` | Original single CPU-local preemption counter update; do_arch_prctl_64: 841 BusyBox closures | P / U |
| `__preempt_count_sub` | Original CPU-local preemption counter update; do_arch_prctl_64: 841 BusyBox closures | P / U |
| `__preempt_count_dec_and_test` | Original CPU-local decrement-and-test; do_arch_prctl_64: 841 BusyBox closures | P / U |
| `preempt_schedule_thunk` | Original .S entry around the scheduling call; WK 140427Z: 841 BusyBox closures | P / V / SC |
| `preempt_schedule_notrace_thunk` | Original .S entry around the scheduling call; WK 140427Z: 841 BusyBox closures | P / V / SC |

| `get_current` | Original typed CPU-current-task getter; do_arch_prctl_64 / x86_fsbase_read_task: 841 overlapping BusyBox closures; nullable result and source context contracts retained | P / U / V |
| `rdfsbase`, `wrfsbase` | Smallest original FS-base register boundaries inside BusyBox task readers/writers; 841 overlapping closures; source CPU-feature guard retained | P / V / SC |

| `native_set_debugreg` | Original debug-register setter: `hw_breakpoint_restore` and `use_temporary_mm`, each 841 BusyBox closures in WK 184705Z | P / V / SC |
| `xgetbv` | Original XCR getter: `copy_fpstate_to_sigframe`, 841 BusyBox closures in WK 184705Z | P / V / SC |
| `xsetbv` | Original XCR setter: `fpu__init_cpu_xstate`, 841 BusyBox closures in WK 184705Z | P / V / SC |

| `cr4_update_irqsoff` | Original IRQ-disabled CR4 shadow/hardware update; `fpu__init_cpu_xstate` blocks 841 BusyBox closures in WK 184705Z; original caller CPU/IRQ obligations retained | P / V / SC |

| `__SCT__apic_call_wakeup_secondary_cpu` | Original apic.wakeup_secondary_cpu static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__apic_call_wakeup_secondary_cpu_64` | Original apic.wakeup_secondary_cpu_64 static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_add` | Original x86_pmu.add static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_assign` | Original x86_pmu.assign static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_commit_scheduling` | Original x86_pmu.commit_scheduling static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_del` | Original x86_pmu.del static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_disable` | Original x86_pmu.disable static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_disable_all` | Original x86_pmu.disable_all static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_drain_pebs` | Original x86_pmu.drain_pebs static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_enable` | Original x86_pmu.enable static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_enable_all` | Original x86_pmu.enable_all static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_filter` | Original x86_pmu.filter static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_get_event_constraints` | Original x86_pmu.get_event_constraints static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_late_setup` | Original x86_pmu.late_setup static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_limit_period` | Original x86_pmu.limit_period static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_pebs_disable` | Original x86_pmu.pebs_disable static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_pebs_disable_all` | Original x86_pmu.pebs_disable_all static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_pebs_enable` | Original x86_pmu.pebs_enable static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_pebs_enable_all` | Original x86_pmu.pebs_enable_all static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_put_event_constraints` | Original x86_pmu.put_event_constraints static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_read` | Original x86_pmu.read static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_sched_task` | Original x86_pmu.sched_task static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_schedule_events` | Original x86_pmu.schedule_events static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_set_period` | Original x86_pmu.set_period static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_start_scheduling` | Original x86_pmu.start_scheduling static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_stop_scheduling` | Original x86_pmu.stop_scheduling static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |
| `__SCT__x86_pmu_update` | Original x86_pmu.update static-call trampoline; 841 BusyBox paths in WK 184705Z; native binding only, SC retains indirect-target closure | P / SC |

| `__SCT__amd_pmu_test_overflow` | Original declared static-call trampoline; typed original C FUNC `amd_pmu_test_overflow_topbit`; 841 WK greedy_80 BusyBox paths | P / SC |
| `__SCT__fgraph_func` | Original declared static-call trampoline; typed original C FUNC `ftrace_graph_entry_stub`; 841 WK greedy_80 BusyBox paths | P / SC |
| `__SCT__intel_pmu_set_topdown_event_period` | Original declared static-call trampoline; typed original C FUNC `x86_perf_event_set_period`; 841 WK greedy_80 BusyBox paths | P / SC |
| `__SCT__intel_pmu_update_topdown_event` | Original declared static-call trampoline; typed original C FUNC `intel_pmu_topdown_event_update`; 841 WK greedy_80 BusyBox paths | P / SC |
WK extends this table from its ranking, staying within the 200-function target.

The completed-compilation checkpoint `wk-20261013T025513Z` adds only
`__wrgsbase_inactive`, giving **183 declarations before the four checked user-read boundaries**. This existing
private hardware envelope also remains an ordinary call from `__switch_to`;
the public GS wrapper does not replace that call. Its source reach includes
843 BusyBox-path functions (699 currently compiled), with overlapping blockers.
The body is uncompiled at SWAPGS; declaration supplies no registration,
admission or predicted closure gain. The active 32-import run and queued
116-import image stay fixed. [Selection and CSV](wk-runs/wk-native-gs-boundary-selection-20261013.md).

The joined native wave adds only `ktime_get_ts64`, giving **170 functions currently declared**. The adjacent clock getters were already selected; all three remain uncompiled in this wave. [Current ranks, named compiler delta and CSV](wk-runs/wk-20261012T212637Z-compiled-name-delta.md). This declaration is not a registration or an admission gain.

The ranked extension contains 44 additional original-source functions: **50 functions in the initial ranked extension**, including the first six. Counts are overlapping compiled roots blocked in completed `wk-20261012T115821Z`; every added entry has no admitted eBPF form in that cohort. [Ranking/CSV and accounting evidence](wk-runs/wk-native-set-accounting-20261012.md). Native registration and admission gains remain pending; these counts are not projected gains.

The hardware-first extension adds 122 smallest original source boundaries from [P’s per-family handoff](../../experiments/p-asm-files/native-boundaries-20261012.md), giving **172 functions total**. [Selection, source contracts and skipped-ABI CSV](wk-runs/wk-native-boundary-selection-20261012.md). The six initial hubs remain first; the hardware/low-level boundaries precede broader ranked entries. Registration and matching-image verifier checks remain pending.

The pinned verifier requires referenced or trusted typed struct arguments
without a separate registration flag. The native set keeps those checks and
the supported `KF_SLEEPABLE` restriction for `_copy_from_user`.

The [FPU ownership selection/CSV](wk-runs/wk-native-fpu-selection-20261012.md) adds the original `kernel_fpu_begin_mask`/`kernel_fpu_end` pair, giving **174 functions total**. The four task/supervisor state boundaries were already declared. Preserve P’s [source contracts](../../experiments/p-asm-files/native-fpu-boundaries-20261012.md), dynamic extent, CPU ownership and balanced begin/end context; registration and matching-image admission remain pending.

APIC calls use the original `__SCT__apic_call_read` and
`__SCT__apic_call_write` dispatch entries, with BTF prototypes preserved from
`struct apic.read` and `struct apic.write`. Their register argument is checked
against `arg:max:4092` and `arg:align:16`: the complete 32-bit access stays in
the 4 KB APIC page and uses the native register stride. These are argument
checks on the original native API; no driver body or trampoline is wrapped.
The current validation configuration disables x2APIC; these MMIO bounds do
not establish the supported MSR register set for an x2APIC configuration.

The [EOI/ICR family check/CSV](../archive/experiments/sc-static-calls/NATIVE-APIC-20261013.md)
adds five original hardware bindings through the same list. Its twenty-five-entry
scoped image loads `ack_lapic_irq`; thirteen permission/import controls pass.
The original execution protocols and WK whole-image results remain pending.

The [scalar IPI check/CSV](../archive/experiments/sc-static-calls/NATIVE-IPI-20261013.md)
adds the original self/all/all-but-self trampolines. Their shared-list BTF
contracts preserve `void(int)`, restrict vectors to 0–255 and retain destructive
permission checks. The twenty-nine-entry scoped image loads
`arch_irq_work_raise`; fifteen contract controls pass. Hardware execution and
WK whole-image admission remain pending.

The [mask dispatch check/CSV](../archive/experiments/sc-static-calls/NATIVE-MASK-20261013.md)
adds the original mask and mask-all-but-self trampolines, preserving their
`void(const struct cpumask *, int)` prototypes. Twenty span/reference/vector/
permission controls pass on the thirty-one-entry image. Two original callers
reach verification but retain unbounded vector/CPU-derived offset refusals;
this step gains no original admission. WK whole-image closure remains pending.

The [first-six implementation and key data](../archive/experiments/sc-static-calls/NATIVE-SET-20261012.md)
register the executable list in `kernel/include/linux/ebpfos_native_set.def`.
Four original callers load in scoped KVM checks; the zone and ringbuffer
boundaries retain their trusted-pointer obligations. WK's full-run admission
and closure-complete counts remain pending.

## Existing-interface choices

The executable list's entries were checked against the pinned kernel's stock
helpers and kfuncs before registration. Reuse requires identical returns,
partial writes, faults and execution context. The remaining declared source
boundaries await their own interface and context selection.

| Declared entry | Stock interface considered | Choice and semantic reason |
|---|---|---|
| `_copy_from_user` | `bpf_copy_from_user`, user-copy dynptr kfuncs | Register original: uncopied count and retained prefix differ from whole-buffer clearing / errno. |
| `copy_from_kernel_nofault` | `bpf_probe_read_kernel`, kernel-read dynptr kfunc | Register original: a failed copy retains completed destination writes; helper clears them. |
| `__mod_zone_page_state` | Stock helper/kfunc registry | Register original: no interface with this zone accounting operation; retain trusted zone and bounded enum. |
| `_prb_read_valid` | BPF ringbuf helpers | Register original: printk ringbuffer reader, cursor, record and line-count semantics differ. |
| APIC read binding | Kernel-read helper | Register original dispatch: selected APIC driver semantics are not a generic memory read. |
| APIC write binding | Stock helper/kfunc registry | Register original dispatch: no interface with the selected APIC driver's write operation. |
| APIC EOI binding | IRQ-save/restore helpers and kfuncs | Register original trampoline: interrupt acknowledgment through the selected APIC driver differs from changing CPU interrupt flags. Keep `KF_DESTRUCTIVE` and the original IRQ/CPU protocol. |
| APIC native-EOI binding | IRQ-save/restore helpers and kfuncs | Register original trampoline: this dispatch retains Linux's native EOI callback rather than its override. Keep `KF_DESTRUCTIVE` and the original IRQ/CPU protocol. |
| APIC ICR-read binding | Kernel-read helper | Register original trampoline: selected-driver register ordering and 64-bit ICR composition differ from a generic memory read. |
| APIC ICR-write binding | Stock helper/kfunc registry | Register original trampoline: no identical ICR/IPI interface; preserve both original `u32` arguments and `KF_DESTRUCTIVE`. Original CPU, IRQ and destination obligations remain. |
| APIC ICR-idle binding | Stock helper/kfunc registry | Register original trampoline: hardware completion polling has no identical helper. Preserve the original wait and execution context. |
| Source current-CPU GS read | `bpf_get_smp_processor_id` | Reuse helper 8 only when the complete selected-kernel helper body matches the source instruction, external per-CPU storage binding, constraints and result width. Retain its actual helper call and stock range; no native-set entry or KOperation is added. [Published matcher/CSV](../archive/experiments/sc-static-calls/STOCK-CPU-PUBLISHED-20261013.md). |
| APIC CPU-IPI binding | Stock CPU-mask and signal helpers | Register the original trampoline: CPU sets and userspace signals do not send this hardware IPI. Preserve `void(int, int)`, configured CPU index `0..NR_CPUS-1`, vector `0..255`, and `KF_DESTRUCTIVE`. The configured array bound does not establish online/destination or IRQ protocol. |
| APIC self-IPI binding | Stock helper/kfunc registry | Register original selected-driver trampoline: no identical hardware self-interrupt interface. Preserve `void(int)`, bound the vector to eight bits and keep `KF_DESTRUCTIVE`; original interrupt/context obligations remain. |
| APIC all-CPU IPI binding | Stock helper/kfunc registry | Register original selected-driver trampoline: BPF program fan-out does not send a hardware IPI to all CPUs. Preserve `void(int)`, the eight-bit vector and destructive-call permission. |
| APIC all-but-self IPI binding | Stock helper/kfunc registry | Register original selected-driver trampoline: no identical hardware broadcast excluding the current CPU. Preserve `void(int)`, the eight-bit vector and destructive-call permission. |
| APIC mask IPI binding | `bpf_cpumask_*` kfuncs | Reuse stock mask allocation/release for control inputs; these APIs manipulate CPU sets and do not send hardware interrupts. Register the original trampoline with its `const struct cpumask *` and `int` prototype, full mask span, nonnull input, vector 0–255 and destructive-call permission. |
| APIC mask-all-but-self IPI binding | `bpf_cpumask_*` kfuncs | Register the original selected-driver trampoline: no identical mask hardware dispatch excluding this CPU. Retain the same mask/vector contracts; acquired control masks remain borrowed and must be released by their caller. |
| `__const_udelay` | Stock helper/kfunc registry | Register original: no calibrated CPU-delay interface with this loop-count scaling and selected delay implementation. |
| `ktime_get_with_offset` | `bpf_ktime_get_ns`, `bpf_ktime_get_boot_ns`, `bpf_ktime_get_tai_ns`, coarse clock helper | Register original: normal seqcount-consistent REAL/BOOT/TAI snapshot differs from fast/coarse reads. Actual enum bounds restrict the offset to 0–2. |
| `ktime_get` | `bpf_ktime_get_ns` | Register original: regular seqcount-consistent monotonic read and suspended-clock warning differ from the helper's NMI-safe fast reader. |
| `ktime_get_ts64` | Monotonic and coarse clock helpers | Register original: complete normalized monotonic timespec snapshot; scalar-only BTF requires a writable, nonnull 16-byte output. Fast/coarse values do not preserve this snapshot. |
| `ktime_get_real_ts64` | Boot/TAI/coarse clock helpers | Register original: complete regular realtime snapshot, not another clock domain or a fast/coarse sample; actual BTF requires a writable, nonnull 16-byte output. |
| `native_read_cr4` | Kernel-read helper / CPU-state kfuncs | Retain and register the original inline body: a memory or shadow-state read does not read the current CPU's CR4. Restore only an exact original source frame. |
| `native_write_cr4` | Stock helper/kfunc registry | Register the unchanged original envelope, preserving pinned-bit repair/retry/warning; no equivalent CR4 writer. Stock `KF_DESTRUCTIVE` requires `CAP_SYS_BOOT`; original caller CPU/IRQ/shadow obligations remain. |
| `native_irq_disable` | `bpf_local_irq_save`, `bpf_res_spin_lock_irqsave` | Register the unchanged zero-argument CLI body: stock APIs also write a flags buffer and track saved IRQ state or acquire a lock. Keep `KF_DESTRUCTIVE` and the original caller CPU/IRQ protocol; no IRQ transition is executed in the scoped checks. |
| `strncpy_from_user` | `bpf_copy_from_user_str`, `bpf_probe_read_user_str` | Register original: length excludes NUL, truncation preserves count bytes without forcing NUL, faults retain partial writes. |
| `strnlen_user` | User-string copy kfunc/helper, `bpf_strlen` | Register original: length includes NUL, overlong result exceeds count, faults return zero; no destination copy. |
| `check_zeroed_user` | User-copy helper/kfunc | Register original: returns 1/0/`-EFAULT` while checking the complete native access window without copying. |

Source evidence: [user-copy helper](../../kernel/kernel/bpf/helpers.c),
[kernel-read helper](../../kernel/include/linux/bpf.h),
[user-string helpers](../../kernel/kernel/trace/bpf_trace.c),
[original user copy](../../kernel/include/linux/uaccess.h),
[original nofault copy](../../kernel/mm/maccess.c),
[original string copy](../../kernel/lib/strncpy_from_user.c),
[original length](../../kernel/lib/strnlen_user.c),
[original regular clock](../../kernel/kernel/time/timekeeping.c), and
[original zero check](../../kernel/lib/usercopy.c).

The [hardware-window implementation/CSVs](../archive/experiments/sc-static-calls/NATIVE-USER-WINDOW-20261012.md)
extends the executable list to ten entries with the original calibrated delay
and three complete user-access windows. Two original delay callers newly load
in scoped KVM; the three user-path callers retain their recorded barriers.
All 58 separate-native/eBPF diagnostic observations match. WK's full-run
admission and closure-complete counts remain pending.

The [memory boundary correction/CSV](../../experiments/p-asm-files/native-memory-selection-20261012.md)
consolidates five entries under the original public `memcpy`, `memmove` and
`memset` boundaries, giving **169 functions after that correction**. Their
`__memcpy`, `__memmove` and `__memset` source aliases map to those same native
entries; they are not additional bodies. Local `memcpy_orig`/`memset_orig`
stay inside the original CPU-alternative dispatchers and are not imported
as independent C APIs. Historical selection counts above remain snapshots;
the source list now registers fourteen functions. The
[fourteen-entry IRQ image and differential/CSVs](../../experiments/p-asm-files/native-irq-differential-20261012.md)
match 4,096 complete flags snapshots in separate KVM guests. The retained
thirteen-entry image is unchanged; original caller counts await WK measurement.

The [original void-boundary check/CSV](../archive/experiments/sc-static-calls/NATIVE-VOID-20261012.md)
registers fifteen entries at kernel `f48f3ed6b`, adding the original IRQ-disable
body. `play_dead_common` loads with its exact source write authority; empty
authority, missing destructive permission and ordinary imports reject. The
separate image and frozen list leave the queued images unchanged. Original
execution, remaining callers and WK whole-image/closure counts remain pending.

The [regular clock check/CSV](../archive/experiments/sc-static-calls/NATIVE-CLOCK-20261012.md)
registers the already-declared clock getter without changing its body. The same
three original caller objects reject on the ten-entry image and admit on the
eleven-entry image; eight enum controls pass. These are load checks, with no
clock execution or whole-image gain claimed.

The [safe MSR boundary/CSVs](../../experiments/p-asm-files/native-msr-20261012.md)
registers the original header body and preserves its source call ABI before
optimization. Its frozen fifteen-entry image matches 4,096 read/status pairs;
NULL, short and read-only outputs reject. Already-inlined argument-bearing
frames and original caller admission remain SC/WK work.

The [unchecked MSR follow-up/CSVs](../../experiments/p-asm-files/native-msr-apic-20261012.md)
registers the original type-9 primitive. A combined family matches 4,096
safe/unchecked pairs, retaining warning/stack behavior. Unsupported canonical
inline frames refuse unchanged rather than aborting; reconstruction and WK
admission remain pending. Its frozen seventeen-entry image excludes concurrent
clock additions and does not replace WK's queue.

[TRAP boundary readback/CSV](../../experiments/p-asm-files/native-trap-boundaries-20261013.md)
hands SC/WK the original BUG/WARN prototypes, code-address use and
architectural-entry obligations; no additional registration is claimed.

The [original inline CR4 check/CSV](../archive/experiments/sc-static-calls/NATIVE-INLINE-CR4-20261012.md)
adds list-driven original header-body retention and exact zero-argument scalar
frame restoration. Two original TLB callers load; the other three retain
map-ownership or ordinary-callee barriers. Hardware calls were not executed.

The [delay initializer check/CSV](../archive/experiments/sc-static-calls/NATIVE-DELAY-IDENTITIES-20261012.md)
finds that importing a native function does not materialize its address in
global data: libbpf skips the emitted data relocation. Emission now refuses
remaining native data addresses after callback lowering; retention lists remain valid.
No delay registration or original admission is added by this check.

The [regular clock family check/CSV](../archive/experiments/sc-static-calls/NATIVE-REGULAR-20261012.md)
registers these three already-declared readers at `36c6e2e77`, through the
shared list and unchanged original timekeeping object. The identical original
hrtimer dispatcher rejects on the fifteen-entry image and loads on the scoped
eighteen-entry image; twelve output/import controls pass. The source pin also
contains the previously landed safe-MSR entry, excluded from this frozen image.
No function execution or WK whole-image gain is claimed.

The [configured CPU-IPI check/CSV](../archive/experiments/sc-static-calls/NATIVE-CPU-20261013.md)
adds the original single-CPU trampoline to the shared list. A generic count
contract carries the actual C configuration into BTF; two unchanged original
callers load, eleven controls pass, and WK whole-image acceptance is pending.

## Checked indirect calls (maintainer, 2026-10-15; PoC)

The current class mechanism uses a typed L1 entry, checking a kernel function's
BTF prototype and its native C ABI catalog before the call. The first eight entries below are the original PoC exports (unregistered
and unadmitted at that checkpoint); later requests record their own status. Pointer,
context, size, reference and result checks remain with the ordinary importer
and P's registration. Stronger declared native effects refuse; raw JIT/module
addresses have no lease and refuse. [Report/CSV](../archive/experiments/sc-static-calls/CHECKED-DISPATCH-20261015.md).

| Generated entry | Choice / existing-interface comparison |
|---|---|
| `__ebpfos_checked_p193` | New typed dispatch; no stock arbitrary kernel-function call with this source prototype |
| `__ebpfos_checked_p197` | Same mechanism; preserves the distinct source write prototype |
| `__ebpfos_checked_p200` | Same mechanism; typed iterator-call prototype |
| `__ebpfos_checked_p823` | Same mechanism; void callback prototype |
| `__ebpfos_checked_p1659` | Same mechanism; integer callback prototype |
| `__ebpfos_function_ref_autoremove_wake_function` | Typed linked symbol reference; stock lookup has credential/error semantics |
| `__ebpfos_function_ref_rcu_free_old_probes` | Same reference mechanism; name lookup cannot identify a private definition in general |
| `__ebpfos_function_ref_tp_stub_func` | Same reference mechanism; independent of current task credentials |
| `__ebpfos_function_ref___bpf_call_base` (existing registration,reused) | Exact original symbol address,including integer data encodings. Stock name lookup retains credential/error behavior;`bpf_get_func_ip` names the current attachment. Neither has these linked-reference semantics. [Class evidence](../archive/experiments/sc-static-calls/ENCODED-REFERENCES-20261016.md);no new registration |
| `__ebpfos_function_ref_pollwake` (requested) | Original linked symbol reference; stock name lookup has different credential/error semantics. [Exact request/evidence](../archive/experiments/sc-static-calls/WK-CHECKED-REQUESTS-20261016.md); full native prototype and registration remain pending |

Stock `bpf_loop` invokes a bounded BPF callback; `bpf_tail_call` changes the
program without returning; `bpf_get_func_ip` reports the current attachment's
function. Stock `bpf_kallsyms_lookup_name` does perform name lookup, but can
return `-EPERM` from current credentials and `-ENOENT`, and does not identify
a particular private definition. It is not equivalent to an infallible linked
C function reference in every task/context. The configured definitions in
`kernel/include/uapi/linux/bpf.h` and `kernel/kernel/bpf/syscall.c` supply these
return/error distinctions; no exact stock interface replaces these entries.
P supplies the real image/registration and published eBPF ABI entries; WK
supplies class disappearance and closure counts. The full class is not yet removed.


The [complete scheduler class check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-DISPATCH-20261015.md)
requests 30 typed dispatch entries and 32 exact symbol-reference accessors.
[Each entry and its existing-interface choice](../archive/experiments/sc-static-calls/SCHEDULER-DISPATCH-20261015-entries.csv)
is recorded separately; the stock-helper semantics comparison above applies.
The C++ provider consumes the requests in the original native module, retaining
private definitions and refusing missing/incompatible originals. These 62
requests are not registrations. P must supply the matching linked image before
WK enables the lowering; scheduler admission and published eBPF target leases
remain pending.


The [scheduler trace-probe continuation/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-PROBES-20261015.md)
recovers 43 declared probe prototypes from the typed source initializers and
advances 41 calls through the same dispatch. P's combined request set is now
57 dispatch entries plus the same 32 references; each new entry's stock/native
choice is in that report's entry CSV. These remain requests, not registrations;
two wide calls, four missing source types and actual module admission remain.


The [remaining scheduler call-type group/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-VALUE-TYPES-20261015.md)
advances all four calls in three functions using retained source declarations
and typed SSA/field flow, without changing receiver permissions. The combined
P handoff is 59 dispatch types and 32 references; only two types are new and
all per-entry choices are in its CSV. These remain unregistered requests.
Two wide calls, actual module admission and entry execution remain pending.


The [wide scheduler dispatch ABI/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-WIDE-ABI-20261015.md)
adds two source prototypes with typed pointer registers and a checked scalar
buffer, completing source lowering for all 152 scheduler indirect calls. Its
combined handoff contains 61 dispatch types and 32 references; each new entry's
stock/native choice is in the CSV. These are unregistered requests. Ordinary
buffer-size checking, exact native length checks and original pointer types
remain; no allocated frame or pointer-to-scalar argument packing. WK admission,
configured-image safe abort, published eBPF ABI lifetimes and execution remain
unproven; host SIGILL is not a KVM component-abort result.

[Complete source-forwarding consumers/CSVs](../../experiments/p-asm-files/native-forwarding-complete-20261015.md) register three original matching-image APIs together: `ignore_event`, nullable `trace_event_format`, and `trace_seq_vprintf`. They preserve the trace filter/format/output semantics; stock formatting helpers have different destinations and ABIs. The linked definition and per-entry reasons are in that report. All5,807 IDs register in real KVM; scheduler admission and common in-place execution remain WK/RT work.


The [checked-call metadata index/CSVs](../archive/experiments/sc-static-calls/CHECKED-INDEX-20261015.md)
(kernel `5b36c7cb7`) replaces per-call symbol/BTF scans for every typed dispatcher.
It preserves exact starts, the physical-ABI catalog, full prototype checks,
native effect restrictions and live core/init-text lifetime checks. The existing
ramfs class driver passes 192 native/BPF matches and 576 refusals; no new source
admission or registration is claimed. P must import the guard, type header and
new `checked_dispatch_index.h` together when producing the matching image.

P’s [native checked-provider class](../../experiments/p-asm-files/native-checked-class-20261015.md) applies all93 scheduler requests before native optimization:61 dispatch and23 reference exports register,9 reference prototypes refuse. The272-ID diagnostic image exercises ordinary registration beyond256; it is not a replacement for WK’s5,807-entry image. The coherent159-function source replay advances149 functions, all152 calls and52 addresses, with no LLVM verification failures. Actual loaded JIT matching-ABI calls go directly to the original native symbol. The pinned linear guard cost is measured separately from SC’s newer indexed guard; common-image integration, scheduler admission and in-place execution remain pending.

P’s [indexed native-provider replay](../../experiments/p-asm-files/native-indexed-class-20261015.md) builds the complete SC5b36c7cb7 guard through the generic relinker, replacing any retained guard member. All84 class exports/272 registered prototypes remain;256 KVM comparisons and7 guard predicates pass. Checked int_sqrt costs126.25ns/call in two copies, including body; matching ABI stays a direct original call at38.75–40ns. This is the272-ID class image, not WK’s5,807-entry image; provider composition, module admission and in-place execution remain pending.

SC [native-BTF finalization/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-BTF-FINALIZE-20261015.md)
lands ordinary libbpf deduplication in the C++ native-image preparer, after all
generated descriptions and before ID resolution. The real provider's nine
measured type-pair failures clear with the unchanged L1 comparator; all 1,939
incompatible pairs still refuse. P must rebuild the matching image/IDs and
retain `finalize_btf.h` with the preparer; WK owns source admission. The separate
nine source-export refusals, indexed-guard integration and safe failure/entry
lifetimes remain open. No entry, helper substitution or verifier policy changes.

P’s [original context-switch assembly class](../../experiments/p-asm-files/native-context-assembly-20261015.md) extends WK’s current5,807-ID native image to5,808, retaining __switch_to_asm directly from asm/switch_to.h in a type-only object. All14 sets register in KVM and all5,807 previous prototype graphs match. The real __schedule caller gains one checked native call and both source arms verify as LLVM. The36 source-reaching scheduler roots are not admission credit. WK handoff: .build/p-native-binding-bulk-20261014/context-assembly/final (SHAc431e6a202d5), with the linked compiler/capture definitions in the report. No wrapper or KOperation; BPF context-switch execution and module admission remain unmeasured. Checked-dispatch provider composition remains separate.


The [reference ABI repair/census](../archive/experiments/sc-static-calls/SCHEDULER-REFERENCE-ABI-20261015.md)
keeps the existing23 reference exports and nine refusals. Exports now check the
same native ABI attributes as the callable catalog, since addresses can escape
through callback registration. Exact source/native BTF confirms the nine type
conflicts (32 source/self controls pass); P must supply matching original native
types for those14 uses. No new native entry or finalization protocol is added;
WK matching-image admission, safe abort and published eBPF lifetimes remain open.


The [status dispatch repair/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-CHECKED-STATUS-20261015.md)
replaces native failure traps with an initialized scalar status and a BPF-visible
exception. [All 61 entries and stock-interface choices](../archive/experiments/sc-static-calls/SCHEDULER-CHECKED-STATUS-20261015-entries.csv)
are recorded separately. P consumes `scheduler-status-20261015.requests.json`
(`checked_status: true`) in the original module, then links/registers the new
`__ebpfos_checked_status_p<ID>` entries; old names retain their historical ABI.
Object pointers remain ordinary typed arguments. Reuse stock `bpf_throw(u64)`
for the exceptional BPF exit; its cookie returns `-EPROTOTYPE` in the tested
entry context. Its image FUNC, exact prototype and kfunc tag must exist or calls
remain unchanged. It is not called from native dispatch. Reference lifetime and
lock obligations remain visible to the verifier; the live-file leak control
refuses. No new KOperation or kernel verifier change. The 61 entries remain
requests pending P's matching image and WK's scheduler admission; the nine
reference type conflicts and published eBPF entry leases remain unresolved.


The [retained-record callback type rule/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-PROJECTED-CALL-TYPES-20261015.md)
adds seven signature requests to the existing checked-status mechanism, not
seven native function bodies. [Per-entry choices](../archive/experiments/sc-static-calls/BUSYBOX-PROJECTED-CALL-TYPES-20261015-entries.csv)
compare stock `bpf_loop`/`bpf_tail_call` semantics; neither supplies a returning,
typed arbitrary kernel call. P can consume `busybox-projected-types-20261015.requests.json`
with the same typed-register/status ABI and guard. Stock `bpf_throw` remains the
BPF failure exit. These are requests only; scheduler provider registration,
source admission and published eBPF target lifetimes remain pending.


The [declared callback type rule/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-DECLARED-CALL-TYPES-20261015.md)
requests eight more prototypes through the existing checked-status dispatcher.
[Each stock/native choice](../archive/experiments/sc-static-calls/BUSYBOX-DECLARED-CALL-TYPES-20261015-entries.csv)
retains typed object registers and the BPF-visible failure exit; `bpf_loop` and
`bpf_tail_call` do not supply these returning arbitrary kernel calls. P input:
`busybox-declared-types-20261015.requests.json`. No native function body or
KOperation is added. Raw JIT targets still refuse without safe publication;
provider registration and WK source admission remain pending.


The [callback field-choice rule/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-CALL-TYPE-CHOICES-20261015.md)
adds two prototype requests to the existing checked-status mechanism:
`busybox-call-choices-20261015.requests.json`. [Per-entry stock/native choices](../archive/experiments/sc-static-calls/BUSYBOX-CALL-TYPE-CHOICES-20261015-entries.csv)
retain typed pointer registers and stock `bpf_throw` on the BPF failure path;
stock loop/tail-call interfaces do not supply these returning kernel calls.
These are not native body additions or registrations. P integration, safe
eBPF publication and WK source admission remain pending.


The [SSA call-type rule/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-JOINED-CALL-TYPES-20261015.md)
adds seven signature requests via `busybox-joined-types-20261015.requests.json`.
[Each existing-interface comparison](../archive/experiments/sc-static-calls/BUSYBOX-JOINED-CALL-TYPES-20261015-entries.csv)
keeps typed pointer registers and the checked-status/BPF-exception protocol;
loop/tail-call helpers do not supply these returning arbitrary kernel calls.
All previous provider requests and source IDs stay. No native body or KOperation
is added. P registration, safe eBPF publication and WK admission remain pending.


SC indexed callback signatures, 2026-10-15:
[complete indexed group/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-INDEXED-CALL-TYPES-20261015.md)
adds three requests to the existing typed checked-status mechanism:
`6230(ptr,ptr)->void`, `6332(ptr,ptr,ptr)->i32`,
`11996(ptr,i8,i8)->void`. Stock `bpf_loop` has index/context BPF callback
semantics and `bpf_tail_call` does not return; neither has these returning
native call semantics. Keep the existing L1 guard, typed pointer registers,
scalar packet and BPF-visible failure path. Per-entry choices are in the
adjacent entries CSV. These are requests pending P registration, with no new
native original body or KOperation; two four-pointer calls still refuse.


SC callback table layout requests, 2026-10-15:
[scoped group/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-CALLBACK-LAYOUTS-20261015.md)
adds `__ebpfos_checked_status_p191(ptr,i64,i32)->i64` and
`__ebpfos_checked_status_p628(ptr,i64,i64,i64,i64)->i64`. Both reuse the existing
L1 checked-status mechanism with one typed pointer register and respectively
32/48 initialized scalar-packet bytes. Stock `bpf_loop` has index/context BPF
callback semantics; `bpf_tail_call` does not return. Neither supplies this
returning arbitrary typed native call. Per-entry choices are in the adjacent
CSV; P registration remains pending. No new original native body or KOperation.


SC affine callback joins, 2026-10-15: [complete group/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-AFFINE-CALL-TYPES-20261015.md)
adds six requests to the existing checked-status L1 mechanism. `bpf_loop`
accepts an index/context BPF callback and `bpf_tail_call` does not return;
neither matches these arbitrary kernel-call arguments, returns and failure
semantics. Object pointers stay in typed registers; only scalars, target bits
and initialized status enter the size-checked packet. These are requests, not
additional registered native original bodies or KOperations; P registration
and WK admission remain pending.

| Entry | Original parameters → return | Typed pointer registers / packet bytes | Choice |
|---|---|---:|---|
| `__ebpfos_checked_status_p5893` | `ptr, ptr → void` | 2 / 16 | Existing checked-status L1 dispatch; no stock semantic equivalent |
| `__ebpfos_checked_status_p6258` | `ptr → void` | 1 / 16 | Existing checked-status L1 dispatch; no stock semantic equivalent |
| `__ebpfos_checked_status_p6482` | `ptr, ptr, ptr → i32` | 3 / 16 | Existing checked-status L1 dispatch; no stock semantic equivalent |
| `__ebpfos_checked_status_p6485` | `ptr, i64, ptr, ptr → i32` | 3 / 24 | Existing checked-status L1 dispatch; no stock semantic equivalent |
| `__ebpfos_checked_status_p12351` | `ptr, ptr → i32` | 2 / 16 | Existing checked-status L1 dispatch; no stock semantic equivalent |
| `__ebpfos_checked_status_p12353` | `ptr, ptr → void` | 2 / 16 | Existing checked-status L1 dispatch; no stock semantic equivalent |


SC fixed scalar packets, 2026-10-15: [class group/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-FIXED-DISPATCH-20261015.md)
adds 19 requests to the existing checked-status L1 mechanism. Stock `bpf_loop`
uses index/context BPF callbacks and `bpf_tail_call` does not return; neither
matches these original arbitrary kernel-call arguments, returns and failure
semantics. Four object pointers stay in typed registers. Complete scalar-only
packet BTF supplies the fixed span; native NULL checks precede its reads, and
BPF still handles failure with checked status/stock exception. No verifier
change, native original body or KOperation. These remain P registration
requests; WK admission and safe eBPF publication remain pending.

| Entry | Original parameters → return | Typed pointers / packet bytes | Choice |
|---|---|---:|---|
| `__ebpfos_checked_status_p1355` | `ptr, ptr, ptr, ptr → i32` | 4 / 16 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p1495` | `ptr, ptr, ptr, ptr → i32` | 4 / 16 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p1548` | `ptr, ptr, i64, i32, ptr, ptr → i32` | 4 / 32 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p1553` | `ptr, ptr, i64, i32, i32, ptr, ptr → i32` | 4 / 40 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p1581` | `ptr, ptr, ptr, ptr, i64, i64 → i64` | 4 / 32 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p1585` | `ptr, ptr, ptr, ptr → i32` | 4 / 16 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p2530` | `ptr, ptr, ptr, i64, ptr, i64 → i64` | 4 / 32 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p5994` | `ptr, ptr, ptr, i64, ptr → i64` | 4 / 24 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p5996` | `ptr, ptr, ptr, ptr, i64, i32 → i64` | 4 / 32 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p6227` | `ptr, ptr, ptr, ptr → i32` | 4 / 16 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p6252` | `ptr, ptr, ptr, ptr → void` | 4 / 16 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p6254` | `ptr, ptr, ptr, ptr → i1` | 4 / 16 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p8190` | `ptr, ptr, ptr, ptr → ptr` | 4 / 16 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p8777` | `ptr, ptr, ptr, ptr → void` | 4 / 16 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p12676` | `ptr, ptr, ptr, i32, ptr → i32` | 4 / 24 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p13403` | `ptr, ptr, ptr, ptr, i32, i32 → void` | 4 / 32 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p13438` | `ptr, ptr, ptr, ptr → void` | 4 / 16 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p13465` | `ptr, ptr, ptr, i64, ptr → void` | 4 / 24 | Existing checked-status L1; no stock semantic equivalent |
| `__ebpfos_checked_status_p13486` | `ptr, ptr, ptr, i64, i64, i64, i64, i32, ptr → void` | 4 / 56 | Existing checked-status L1; no stock semantic equivalent |


SC split-global callback types, 2026-10-15: [complete gap group/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-FRAGMENT-CALL-TYPES-20261015.md).
`__ebpfos_checked_status_p6304` (`i32 (const char *)`; one typed pointer and16-byte
scalar target/status packet) uses the existing checked-status L1 mechanism.
Stock `bpf_loop` requires an index/context BPF callback, and `bpf_tail_call` does
not return to this caller; neither supplies this returning arbitrary kernel
call with prototype checking. [Per-entry choice/source evidence](../archive/experiments/sc-static-calls/BUSYBOX-FRAGMENT-CALL-TYPES-20261015-entries.csv)
and [request](../archive/experiments/sc-static-calls/busybox-fragment-types-20261015.requests.json)
are for P registration; no new native body, KOperation or admission is claimed.


SC complete historical indirect class, 2026-10-15:
[2,194-member check/CSVs](../archive/experiments/sc-static-calls/IMAGE-CHECKED-CLASS-20261015.md)
provides [one combined checked-status/reference request](../archive/experiments/sc-static-calls/image-checked-class-20261015.requests.json)
with1084 prototypes/255 symbols. [Every entry's choice and priority](../archive/experiments/sc-static-calls/IMAGE-CHECKED-CLASS-20261015-entries.csv)
reuses the existing L1 checked dispatch or typed symbol getter. Stock bpf_loop
uses BPF index/context callbacks and bpf_tail_call does not return; neither
supplies arbitrary returning kernel calls or typed kernel-symbol addresses.
All727 previous logical requests remain, with473 dispatch and139 reference
additions. These are P registration requests, not new native original bodies,
KOperations, bindings or admissions. Full source/native graph and ABI checks stay.


SC complete storage-callback views, 2026-10-15: [group/CSVs](../archive/experiments/sc-static-calls/IMAGE-STORAGE-CALL-TYPES-20261015.md)
adds eight source sites and one prototype6407 to the existing checked-status L1
mechanism. [Four per-entry choices](../archive/experiments/sc-static-calls/IMAGE-STORAGE-CALL-TYPES-20261015-entries.csv)
check stock helper semantics first; bpf_loop's index/context callback and
bpf_tail_call's nonreturning transfer do not match these returning kernel calls.
[Combined1085/255 requests](../archive/experiments/sc-static-calls/image-storage-call-types-20261015.requests.json)
preserve all prior entries. No new original native body or KOperation is added;
P's actual source/native graph checks and registration remain required.


SC single-integer C-record callback ABI, 2026-10-15:
[complete class and CSVs](../archive/experiments/sc-static-calls/IMAGE-RECORD-CALL-ABI-20261015.md).
Stock `bpf_loop` and `bpf_tail_call` use different callback, return/error and
state semantics; neither supplies this checked kernel C invocation. Reuse the
existing checked-status L1 substrate. The complete original C-record prototype
remains in its native guard witness; only its exact integer representation is
transported. No original Linux body becomes a substitute native kfunc.

| Entry | Original arguments → return | Typed pointers / packet | Choice |
|---|---|---|---|
| `__ebpfos_checked_status_p11825` | `pnp_dev *`, `pm_message_t` → `int` | 1 pointer / 24 bytes; event i32 | Existing guarded-dispatch factory; new registration pending P |
| `__ebpfos_checked_status_p11837` | `pnp_card_link *`, `pm_message_t` → `int` | 1 pointer / 24 bytes; event i32 | Existing guarded-dispatch factory; new registration pending P |

[Two-entry extension request](../archive/experiments/sc-static-calls/image-record-call-abi-20261015.requests.json)
and [complete 1,087-dispatch/255-reference requests](../archive/experiments/sc-static-calls/image-record-call-abi-20261015.combined.requests.json)
retain every earlier request. Six native C cases/1,542 host pairs and generated
BPF callers validate this ABI only; actual-image registration, original source
admission and closure remain WK/P obligations. No new KOperation or verifier change.

SC scheduler static bindings, 2026-10-16: [28 existing per-entry choices](../archive/experiments/sc-static-calls/SCHEDULER-STATIC-NATIVE-20261016-entries.csv) retain P's original mutable assembly trampolines; no stock BPF helper implements these binding-specific updates and dispatch semantics. No new registration is requested. [The scoped check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-STATIC-NATIVE-20261016.md) resolves30 final-unit calls only after source initializer obligations clear; ordinary image/ABI/contract checks and verifier checks remain required.

SC reference-provider layout handoff, 2026-10-16:
[All124 missing references and normalized groups](../archive/experiments/sc-static-calls/REFERENCE-PROVIDER-LAYOUT-20261016.md)
retain their original native/getter choices and every refusal.99 first fail
at `file`: canonical168B versus published P native IR160B, including all nine
scheduler getters (13 source callers/14 uses). The same existing exporter
emits124/124 on matching canonical IR/BTF and0/124 on that P native IR. P must
repair native source/layout compatibility before provider generation and
registration; no metadata-only declaration or prototype relaxation supplies it.

Callback-union entries (2026-10-16): `__ebpfos_checked_status_p102` and
`__ebpfos_checked_status_p104` use the existing generated L1 checked-status
mechanism with separate complete mutable/const prototypes. No stock helper
performs the same typed returning kernel-call dispatch. Request registration
through P; both are absent from the measured image. [Per-entry choices and
checks](../archive/experiments/sc-static-calls/UNION-CALL-TYPES-20261016.md),
[two-entry request delta](../archive/experiments/sc-static-calls/union-call-types-20261016.requests.json).

Source-layout prerequisite (2026-10-16): canonical2d3e88d9f retains the route
fields removed by29b9b93fd. The complete missing-reference group has105 such
first refusals; the measured image's90 configured scheduler callback targets
also fail the actual full-type comparator despite present witnesses. Align
canonical IR/BTF and native image to post-removal layouts before registering
providers; do not restore coexistence fields or replace typed checks with
register shapes. [Exact fields, targets and inputs](../archive/experiments/sc-static-calls/REMOVED-ROUTE-TYPES-20261016.md).


### Source-callsite dispatch entries (SC, 2026-10-16)

| Declared L1 entry | Exact stock helper/kfunc equivalent | Choice |
|---|---|---|
| `__ebpfos_checked_status_p7579` | None supplies prototype-checked returning kernel calls | Existing checked-status generator; P registration pending |
| `__ebpfos_checked_status_p10258` | None supplies prototype-checked returning kernel calls | Existing checked-status generator; P registration pending |
| `__ebpfos_checked_status_p10260` | None supplies prototype-checked returning kernel calls | Existing checked-status generator; P registration pending |

[Complete source-view group, requests and controls](../archive/experiments/sc-static-calls/SOURCE-CALLSITE-TYPES-20261016.md).
The legacy `stub_0` source site supplies a historical call signature only; no
removed route field, routing service or stub body is restored.


### Expanded record dispatch entry (SC, 2026-10-16)

| Declared L1 entry | Exact stock helper/kfunc equivalent | Choice |
|---|---|---|
| `__ebpfos_checked_status_p3782` | None supplies this typed returning kernel-call dispatch | Existing typed L1 generator with exact SysV record expansion; P registration and callable-catalog refresh pending |

[Complete remaining ABI-conflict group and original target checks](../archive/experiments/sc-static-calls/SOURCE-RECORD-EXPANSION-20261016.md).
The source `membuf` prototype stays intact; its pointer is an ordinary typed
argument, while only its integer field joins the scalar/status packet.


### NULL-projected checked dispatch (SC, 2026-10-16)

| Declared L1 entry | Exact stock helper/kfunc equivalent | Choice |
|---|---|---|
| `__ebpfos_checked_status_p3375_null2` | None;stock bpf_loop has a BPF callback and different return semantics | Existing L1 checked-status generator;full C witness and literal NULLs retained;P registration pending |
| `__ebpfos_checked_status_p12985_null20` | None;stock bpf_loop has a BPF callback and different return semantics | Existing L1 checked-status generator;full C witness and literal NULLs retained;P registration pending |
| `__ebpfos_checked_status_p1447_null16` | None;stock bpf_loop has a BPF callback and different return semantics | Existing L1 checked-status generator;full C witness and literal NULLs retained;P registration pending |

[Complete class,requests and controls](../archive/experiments/sc-static-calls/NULL-DISPATCH-20261016.md).


### Missing runtime native bindings (SC, 2026-10-16)

The [complete80-caller check/CSVs](../archive/experiments/sc-static-calls/NATIVE-BINDING-GROUP-20261016.md) finds six catalog entries absent from the current RT image. Replay existing generators into that image; declarations alone do not supply the original native bodies.

| Declared entry | Exact stock helper/kfunc equivalent | Choice |
|---|---|---|
| `__ebpfos_cpu_instance_72756e717565756573` | `bpf_per_cpu_ptr` takes a per-CPU pointer,returns read-only memory,and lacks the producer’s explicit offset-array capacity check | existing permanent per-CPU producer for `runqueues`;current RT registration/body pending |
| `__ebpfos_native_packet_bpf_trace_run5` | None accepts this scalar-tail call ABI | existing native scalar-tail adapter for `bpf_trace_run5`;current RT registration/body pending |
| `__ebpfos_cpu_instance_646c5f70756c6c5f68656164` | `bpf_per_cpu_ptr` takes a per-CPU pointer,returns read-only memory,and lacks the producer’s explicit offset-array capacity check | existing permanent per-CPU producer for `dl_pull_head`;current RT registration/body pending |
| `__ebpfos_cpu_instance_646c5f707573685f68656164` | `bpf_per_cpu_ptr` takes a per-CPU pointer,returns read-only memory,and lacks the producer’s explicit offset-array capacity check | existing permanent per-CPU producer for `dl_push_head`;current RT registration/body pending |
| `__ebpfos_cpu_instance_72745f70756c6c5f68656164` | `bpf_per_cpu_ptr` takes a per-CPU pointer,returns read-only memory,and lacks the producer’s explicit offset-array capacity check | existing permanent per-CPU producer for `rt_pull_head`;current RT registration/body pending |
| `__ebpfos_cpu_instance_72745f707573685f68656164` | `bpf_per_cpu_ptr` takes a per-CPU pointer,returns read-only memory,and lacks the producer’s explicit offset-array capacity check | existing permanent per-CPU producer for `rt_push_head`;current RT registration/body pending |

### Per-process function-view publication (PP, 2026-10-16)

| Declared L1 entry | Stock interface considered | Choice and semantic reason |
|---|---|---|
| `bpf_ebpfos_function_view_open_pure` | `bpf_sys_bpf`, `bpf_sys_close` | BPF commands and file close do not create an immutable, native-prototype-checked function table that owns every verified program graph. Add one cold publication service; reuse ordinary descriptors and stock close afterwards. |
| `bpf_ebpfos_function_view_compose` | `dup`, `dup3` | Descriptor duplication aliases the whole table; it cannot replace selected typed exports while sharing the remaining program graphs. Copy already checked bindings into one immutable table at cold publication, retaining ordinary program references. |

The [verified runtime publication run/CSVs](../archive/experiments/pp-process-versions/manager-analysis.md)
executes the existing generic pure-function contract through a verified
sleepable syscall manager. The service requires CAP_SYS_ADMIN, snapshots a
whole array of source descriptors/native and compiled function IDs, prepares
every binding before publication, and returns an ordinary file descriptor.
Program type, ABI, independent-global verification and bare-context checks
remain the existing binding contract. No raw callback address is accepted.
This is a policy-free lifetime/binding service, not an extra native source
body or a policy-call wrapper. Process inheritance and object operations keep
the selected table through existing Linux file references; policy calls add
no table lookup. Other BPF program contexts cannot invoke this service.

The [view-derivation run/CSVs](../archive/experiments/pp-process-versions/compose-analysis.md)
adds cold composition by native export identity. Its verified manager imports
only existing view descriptors; it accepts no code address. A complete flat
table retains unchanged program graphs, drops overridden references and
publishes only after every import resolves uniquely. Existing publication
contracts remain the authority for imported bindings. CAP_SYS_ADMIN, sleepable
syscall context and snapshotting remain unchanged. Source views and managers
can close before use; ordinary fdinfo exposes generation/native/program IDs
for sharing and lifetime diagnostics, without callback addresses. Separate
native/compiled KVM runs use two derived BusyBox policy groups concurrently;
no policy call enters the service.


### Destructive typed dispatch (SC, 2026-10-16)

The [complete effect class/CSVs](../archive/experiments/sc-static-calls/DISPATCH-EFFECTS-20261016.md) generates separate `__ebpfos_checked_destructive_status_p...` entries for all1,085 registered status providers. Each [entry choice and flags](../archive/experiments/sc-static-calls/DISPATCH-EFFECTS-20261016-providers.csv) uses typed L1 dispatch:stock bpf_loop has a BPF callback ABI and bpf_tail_call does not return,so neither supplies the arbitrary native prototype. Existing KF_DESTRUCTIVE provides CAP_SYS_BOOT admission;pointer results retain KF_RET_NULL. Plain entries and other effects keep their restrictions. The [coherent8,459-ID native image and KVM receipt](../archive/experiments/sc-static-calls/L1-DISPATCH-REFRESH-20261016.md) now build/register all1,085 entries and preserve all7,374 prior contracts. P/WK must coalesce the frozen7bdb guard delta with newer L1 changes,then remeasure the scheduler cut;runtime publication remains required. No new KOperation.

### Per-process memory component boundary (RT, 2026-10-19)

The [two-export memory component](../../experiments/rt-live/memory-component-20261019-01-analysis.md)
adds the original `__vm_munmap(unsigned long,size_t,bool)->int` to its scoped
native registration input with `KF_SLEEPABLE | KF_DESTRUCTIVE`. Stock BPF
helpers provide no equivalent operation on the calling process's VMAs. The
existing original-body/native-ABI builder retains the exact C body and prototype;
this is a declared native dependency,not a new KOperation or compiled writer.
The existing ksys_mmap_pgoff scalar-tail boundary remains. Both syscall wrappers
are freshly checked on the resulting image;full VMA ownership logic remains
native. [Declaration input](../experiments/rt-live/memory-component/native-abi.def).
