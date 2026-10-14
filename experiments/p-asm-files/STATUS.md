# Assembly lane

Current stage: [declared native set](../../docs/native-set.md). No new lifting
or KOperations; landed KOperations remain. P identifies the smallest original
native boundary; SC resolves its prototype/dispatch; WK registers and measures.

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

[BusyBox returning-call stack facts/CSV](native-stack-facts-20261013.md): **841 overlapping
BusyBox closures**, P-owned losses 0. Source `do_arch_prctl_64` newly compiles;
**0 new admissions**: actual named-body KVM check reaches a maybe-NULL task-field
store at 29 processed instructions (V/U). Existing frame proofs persist per call;
20 effect calls/four stores remain, four RSP reads/one restore close. One generic
KVM family differential passes 8,192 cases; 15 host controls pass, no Linux entry
execution. Same 153-entry image and `.build/p-native-stack-facts-20261013/source-unit/native.bc`
are ready for WK source joining; no new hardware lifting or KOperation.

[BusyBox source extern declarations/CSV](native-extern-debug-20261013.md): **841 overlapping
BusyBox closures**, P-owned losses 0. **1 source-profile original FS-reader named body admits**
in paired KVM loads (open -2 → load 0, 105 processed); entry uninvoked.
Complete source types and matching VAR metadata are retained before extraction;
33 host controls pass, pointer/write authority unchanged. V: `boot_cpu_data` resolves.
WK same 153-entry image and `.build/p-native-extern-debug-20261013/source-unit/native.bc`
are ready before source linking; whole-run/canonical admission remains pending.

[BusyBox CPU-context boundaries/CSV](native-cpu-getters-20261013.md): **841 overlapping BusyBox
closures**, P-owned losses 0. Bulk **210 / 153 / 57**, image `de7f6a7f825d`.
Source `x86_fsbase_read_task` newly compiles; **0 admits**: KVM open stops on
`boot_cpu_data` object VAR metadata, while the image VAR exists (V).
Three getter sites bind with original pointer type and nullable contract.
Canonical pointer frames/DF/CPU storage remain; source syscall reaches a named
register backend stop. Three controls and registration boot pass; the same-config source-unit replay
is ready before linking at `.build/p-native-cpu-getters-20261013/source-unit/native.bc`.

[BusyBox native-call declarations/CSV](native-call-declarations-20261013.md): **841 overlapping BusyBox
closures**, P-owned WK losses 0. Boolean ABI preparation abort repaired;
two source-profile preemption CALLs now bind through existing checked lowering.
**0 admissions**: canonical DF/CPU storage and source GS storage remain.
Twenty host controls pass; no guest or native-entry differential. V/U/SC:
prototype availability supplies no CPU state or DF fact; WK image unchanged.

[BusyBox debug/preemption boundaries/CSV](native-core-boundaries-20261013.md): WK `140427Z`
ranks this class at **841 overlapping BusyBox closures**; P-owned losses 0.
Bulk **207 declared / 150 registered / 57 unavailable**, image `278cb70f36ce`.
Two original callers gain ten checked imports; `__show_regs` newly compiles,
**0 admissions measured**. Sixteen compiler controls and registration boot pass.
V/SC: inline thunk register ABI and ordinary caller dependencies remain;
WK takes the image at its next boundary. No native-entry differentials.

[BusyBox status conversion/CSV](native-status-shifts-20261013.md): completed WK
`140427Z` ranks `do_arch_prctl_64` at **841 BusyBox closures**; P-owned losses 0.
Two original user-store sites now bind (canonical native calls 6→8);
53 paired host controls pass. **0 newly admitted**: CPU storage and preemption
call ABI remain; no source body emits or KVM fixture is substituted.
V/SC: the two original preemption thunks are next, at 841 closures each.

[BusyBox FPU caller binding/CSV](native-fpu-callers-20261013.md): save/restore boundaries
rank **839 / 838 overlapping BusyBox closures**, each with 613 waiting native
callers in completed WK `084455Z`. Nine affected originals gain ten imports;
45 host controls pass. Original object binding clears the caller's data extern;
**0 newly admitted**: KVM rejects `init_fpstate` with “R1 must be referenced or
trusted”. V: native pointee/type binding supplies no trust or FPU ownership.
Current 201 / 144 / 57 image stays `9cd3b57d8af9`; WK full effect pending.

[BusyBox GS boundary/CSV](native-gs-boundary-20261013.md): WK `084455Z` ranks the native
selector boundary at **839 BusyBox closures / 614 waiting native-set callers**.
Bulk 201 declared / 144 registered / 57 unavailable; five real callers gain
nine checked imports. `load_gs_index` admits in scoped KVM; other three assembly
stops remain. Image `9cd3b57d8af9` is ready for WK's next boundary.
V: original scalar ABI and caller CPU/IRQ/pointer obligations remain checked;
no native-entry differential or new KOperation.

[Stopped RDPMC diagnostics/CSV](rdpmc-20261012.md) are pushed; the unfinished
extension and oracle selection are withdrawn, with zero KVM runs. Raw is
compressed. Fixture-free #23's image is unchanged at
`.build/p-file-user-window-native/image`. Earlier lifting evidence remains in
[assembly batch](BATCH.md) and git history.
