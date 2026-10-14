# Assembly lane

Current stage: [open BusyBox native boundary](../../docs/native-set.md). No new
lifting or KOperations; landed KOperations remain. P registers WK's generated
frontier in bulk from BTF; SC closes indirect targets; WK measures the callers.

[Identical helper aliases/CSVs](native-equivalent-aliases-20261014.md): **15
aliases on 16 BusyBox paths → 2 new bindings on 2 paths**, **1,410 / 1,480
provided**, 70 unavailable. Complete body/global/callee and logical source
comparisons; 11 generic controls and four scoped image-ABI checks pass.
Two affected callers gain one native call each. **Own-body admissions
unmeasured**; same 1,549-ID image, no new guest or native-entry differential.
WK compiler definition: `native-equivalent-aliases-20261014.def`; SC keeps
indirect sets, V keeps pointer/extent contracts.

[Original-source ABI retention/CSVs](native-body-retention-20261014.md): **25 new
native entries**, **1,408 / 1,480 provided**, **72 unavailable**; 16 original
units cover 39 distinct BusyBox paths. Generic ABI/BTF controls pass, one
owned KVM boot registers 1,549 IDs (return 0). Four interfaces retain >5-argument
call stops. **Own-body admissions unmeasured**, no entry differential.
WK next scoped image: `.build/p-native-body-retention-20261014/image`;
SC keeps indirect sets, V keeps pointer contracts. P regressions 0.

[Boundary reasons/CSV](boundary-reasons-20261014.md): all **97 unavailable**
entries lack exact BTF prototypes; 61 also lack code and 15 also need aliases.
Generic host controls pass; generated definition and image unchanged, **no
new registration or admission claim**. WK's 1,012-function check remains pending.

[Open BusyBox boundary/CSV](busybox-open-20261014.md): **1,480 requested**, **1,383
provided** (1,338 new / 45 existing), **97 unavailable** with reasons. One image
registers 1,524 distinct IDs in bounded, owned KVM. Generic allocation supports
thousands of ordinary kfuncs; prototypes, filters and per-program limits remain.
WK scoped handoff: `.build/p-busybox-open-20261014/image` and
`busybox-open-20261014.def`. **Caller admissions unmeasured**, 1,012-function
check before full adoption. No per-entry differential; 248 bindings paused,
SC keeps indirect target closure.

[BusyBox binding availability/CSV](binding-availability-20261014.md): **841
overlapping BusyBox paths each**, seven scoped callers; **one new body
admission: `x86_pmu_disable`**. Generic native extern import permits complete
scalar reads and pointer-versus-NULL comparisons only, with no callable or
pointee capability. 67 host controls pass; paired KVM uses identical real
compiler-derived write authority and unchanged executable IR. P owns binding
availability across all 248 greedy_80 targets; SC keeps indirect sets. Same
182-entry image, no per-entry differential or new KOperation; WK pending.

[BusyBox binding-target bulk/CSV](binding-target-bulk-20261014.md): **841
 overlapping BusyBox paths each**, **four newly provided bindings**; all
 **245 / 186 / 59**, image `b7928a4c3dfb`, ready for WK. Exact original
FUNC prototypes and ELF keys; 23 generic metadata controls and one bounded
registration boot pass. Seven source callers pass ABI import (0→6 marked
calls); own-body admission unmeasured. P owns binding availability, SC keeps
indirect sets, V retains NULL update-argument contracts. Deleted thin-archive
inputs recovered in place; current verifier/BTF kept. No entry differential.

[BusyBox binding bulk/CSV](native-binding-bulk-20261013.md): **841 overlapping
BusyBox paths each**, 27 original PMU/APIC declarations → **25 registered**;
all **241 / 182 / 59**, image `9c2866817e64`, ready for WK. Paired 28-caller
check: 21 compile per arm, 42 KVM loads, **0 new admissions**; six loads reach
the verifier, then retain pointer contracts (V/U) or existing bit64 registration
(U). P owns import/extern/direct-binding availability across 248 greedy_80
bindings; SC keeps indirect target sets. No per-entry differential or execution.

[BusyBox scalar extern metadata/CSV](native-extern-members-20261013.md): **841 overlapping
BusyBox closures**, P-owned losses 0. The existing scalar interface now retains
VAR metadata with unread incomplete pointees; 21 new/33 existing host controls
pass, source instructions and seven native imports unchanged. Paired actual
xstate loads clear `__tracepoint_write_msr` VAR BTF, then retain the real
`do_trace_write_msr` dependency (SC/V); **0 admissions**, no entry execution.
Same 157-entry image and `.build/p-native-extern-members-20261013/source-unit/native.bc`
are ready for WK source joining; no new native entry or KOperation.

[BusyBox CR4 dependency bulk/CSV](native-cr4-update-20261013.md): **841 overlapping
BusyBox closures**, P-owned losses 0 in WK `184705Z`. All **214 / 157 / 57**,
image `4c2f896b38d4`; original `cr4_update_irqsoff` added through bulk BTF selection.
Fixed-input source imports 6→7; both source/canonical arms emit, **0 admissions**.
Paired actual source loads clear the ordinary CR4 dependency and expose missing
caller BTF for `__tracepoint_write_msr` (V/P); canonical control retains its real
trace callee. No entry differential or Linux entry execution. WK image and
`.build/p-native-cr4-update-20261013/source-units/xstate.native.bc` are ready.

[BusyBox debug-register/XCR bulk/CSV](native-xcr-debug-20261013.md): **841 overlapping
BusyBox closures each**, P-owned losses 0 in WK `184705Z`. All **213 / 156 / 57**,
image `c7a04cb694ad`; three unchanged scalar header boundaries added in one bulk.
Source imports 8→16, canonical 5→7; source debug restore/xstate init and canonical
xstate init newly emit, **0 admissions**. Real loads expose existing per-CPU
KOperation registration (U) and `cr4_update_irqsoff` native dependency (P/V).
No entry differential or Linux entry execution; registration boot passes.
WK image and `.build/p-native-xcr-debug-20261013/source-units/` are ready.

[Stopped RDPMC diagnostics/CSV](rdpmc-20261012.md) are pushed; the unfinished
extension and oracle selection are withdrawn, with zero KVM runs. Raw is
compressed. Fixture-free #23's image is unchanged at
`.build/p-file-user-window-native/image`. Earlier lifting evidence remains in
[assembly batch](BATCH.md) and git history.
