# Assembly lane

Current stage: [declared native set](../../docs/native-set.md). No new lifting
or KOperations; landed KOperations remain. P identifies the smallest original
native boundary; SC resolves its prototype/dispatch; WK registers and measures.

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

[Fixed native scalar effects/CSV](native-scalar-effects-20261013.md): complete
retained bodies supply fixed nonescaping parameter accesses; every caller
storage domain still checks. Scoped 60-caller feedback removes 110 opaque
calls and 440 private-slot writes across 57 bodies, with no new unknown site.
45 host controls pass and caller instructions match; other writes keep fields
open. No new KVM, native-entry test, registration or original admission;
SC/WK consume the generic source-effect repair at their next boundary.

[Native caller dependencies/CSV](native-caller-dependencies-20261013.md):
1,663 missing dependencies reach the 179 waiting callers. Unresolved indirect
targets lead: 1,144 dependencies / 178 callers; xattr blocks 176 callers and
845 BusyBox paths in separately labelled later WK context. The repair remains
SC's source writer/effect closure. WK now retains automatic caller/path ranks;
27 host reporting controls pass, no new admission or KVM. Per-entry native
tests stopped; further registration is bulk only.

[Caller scalar output slots/CSVs](pointer-native-frames-20261013.md): 110
imports restored across 57 of 60 scoped Linux callers; 22 frames unchanged.
The completed 4,096 observations match separate native Linux. No new entry,
image or KOperation; original admission remains WK. Next: rank and repair the
179 native callers' uncompiled dependencies; bulk-only further registration.

[Constant native-frame arguments/CSVs](constant-native-frames-20261013.md):
the same 344-caller cohort gains 94 imports across 58 callers, with no prior
native-call-count loss. Restored frames total 796; 254 refusals remain.
4,096 separate-native observations match after constant fault writes and a
discarded fault read. No new KOperation/image; original admission remains WK.

[Scalar native-frame arguments/CSVs](scalar-native-frames-20261013.md): one
cohort covers 344 callers; 702 complete effect frames restored across 262.
Computational lowering remains. 4,096 separate-native MSR observations match,
including 1,024 fault-zero recoveries; 64 host groups pass. No new KOperation,
registration or image. Retired WK backend artifacts leave caller codegen and
admission for the next batch; existing image `1cebc9028178` remains the handoff.

[Checked user-copy boundary/CSVs](native-user-copy-20261013.md): original
`_copy_to_user` registered, 125 total / 187 declared, 62 preparation failures.
42 separate-native block-copy observations match; three valid/three refused
load contracts. Checked source import precedes LTO; saved canonical sysinfo
still needs the early boundary. WK image `1cebc9028178`; original admission pending.

[Checked user-read ABI/CSVs](native-user-read-20261013.md): four original
Linux macro boundaries registered, 124 total / 187 declared; all nine saved
syscall/exec callers now compile. Three valid/nine total ABI controls and
1,408 separate-native cases pass. No new KOperation; WK admission pending.
Next-boundary image and failure list are in the report; 63 preparation
failures remain. Both successful guests exit; one failed setup guest is retained.

[Source prototype repair/CSVs](native-source-prototypes-20261013.md): all 183
declarations processed; 120 register, three additional original assembly
functions. The remaining 63 preparation failures are listed. Actual C
prototypes supply ABI; array-decayed pointers retain extent refusals. Generic
host controls and one owned registration boot pass; guest reclaimed. WK
next-boundary image is `533673dfcfd0`; admission and closure gains pending.

[Private GS writer/CSVs](native-gs-writer-20261013.md): all 183 declarations
processed; 117 register, one additional, and the same 66 preparation failures
remain. Original 12-byte body and both swaps are unchanged; low-canonical
scalar/destructive contracts retained, caller IRQ/CPU context still required.
One registration boot returns zero and is reclaimed. WK next-boundary image
is `e1949e02a1e8`; admission and BusyBox deltas remain pending.

[Stopped RDPMC diagnostics/CSV](rdpmc-20261012.md) are pushed; the unfinished
extension and oracle selection are withdrawn, with zero KVM runs. Raw is
compressed. Fixture-free #23's image is unchanged at
`.build/p-file-user-window-native/image`. Earlier lifting evidence remains in
[assembly batch](BATCH.md) and git history.
