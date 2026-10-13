# Assembly lane

Current stage: [declared native set](../../docs/native-set.md). No new lifting
or KOperations; landed KOperations remain. P identifies the smallest original
native boundary; SC resolves its prototype/dispatch; WK registers and measures.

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

[Scalar extern binding/CSV](native-global-reads-20261013.md): three original callers clear extern
opening; **0 newly admitted**. Repaired image `f8f116a8505e` retains
143 native registrations and all 234 previous VAR names. Twenty compiler
controls and three paired KVM loads pass their recorded checks. U retry and
V buffer-argument failures remain. Priority correction: the earlier 838 is
reverse source-graph reach, not a current WK BusyBox blocker count. Stop that
cohort; take only BusyBox-ranked extern/native-boundary failures next.

[PMU source callers/CSV](native-pmu-callers-20261013.md): existing early boundary
preservation/import adds 45 native sites in 26 originals; `x86_perf_event_update`
newly compiles, no scoped compilation loss. Sixteen controls pass. Its real
KVM load stops before verification at the live `x86_pmu` data extern; admissions
0 measured. Source module `.build/p-native-pmu-callers-20261013/native.bc` uses
image `75764d09c4ff`; 838 saved BusyBox paths, containing WK acceptance pending.

[APIC register bulk/CSVs](native-apic-registers-20261013.md): all 200 declarations /
143 registered / 57 failures, image `75764d09c4ff`; original EOI/MMIO/I/O-APIC
reads carry the existing checked scalar bounds. Registration boot passes;
33 source-reference roots retain identical output and zero new direct imports.
SC: EOI code-value/dispatch obligations remain; V: hardware accesses are native.
No native-entry differentials or new KOperations; WK caller acceptance pending.

[BusyBox APIC boundaries/CSVs](native-busybox-ipi-20261013.md): destination-field,
shortcut, ICR wait/timeout and MMIO write join the native set. All 197 declared /
140 registered / 57 failures; six direct IPI callers gain six checked native
sites. Final image `36307174e694` includes U's existing-service registration
repair; registration boots pass, caller admission remains WK work.
V: hardware-body scalar accesses are native; caller argument/lifetime/IRQ
contracts remain checked. Priority follows 838–840 saved BusyBox paths.

[Checked user stores/CSVs](native-user-write-20261013.md): 14 additional native
imports in six callers; `bpf_task_fd_query_copy` and `__x64_sys_sendfile` newly
compile, zero original admissions measured. Thirty caller controls and nine
read-regression controls pass. Bulk 192 declarations / 135 registered / 57
failures; one bounded registration boot, no native-entry differentials.
WK next-boundary image `7d62b346d571`; remaining ordinary dependencies stay open.

[Self-IRET callers/CSVs](native-iret-callers-20261013.md): existing exact-frame
import clears all seven PUSH compilation failures; original `do_sync_core`
newly admits in scoped KVM. Two further native-only callers stop at an unsupported
`boot_cpu_data` extern; four retain ordinary dependencies. Bulk 188 declarations /
131 registered / 57 preparation failures; no native-entry differential, new
matcher or KOperation. WK image `1efb1060a403`; whole-image acceptance pending.
Next SC/P: IRQ-stack callback contract, 22 callers; `do_softirq` and
`page_fault_oops` reach 838 overlapping recorded BusyBox paths.

[Bulk opaque records/CSVs](native-objects-20261013.md): all 187 declarations
processed, 130 registered (+5), 57 preparation failures. Existing kernel-BTF
object checks retain trust, identity and NULL obligations; untyped buffers stay
refused. Eleven retained caller bodies gain 12 native sites in a scoped check;
seven host controls and one owned registration boot pass. No per-entry
differential or original admission claimed. WK next-boundary image `85e24419e96b`;
the largest P FPU dependency is registered, remaining caller closure stays open.

[Stopped RDPMC diagnostics/CSV](rdpmc-20261012.md) are pushed; the unfinished
extension and oracle selection are withdrawn, with zero KVM runs. Raw is
compressed. Fixture-free #23's image is unchanged at
`.build/p-file-user-window-native/image`. Earlier lifting evidence remains in
[assembly batch](BATCH.md) and git history.
