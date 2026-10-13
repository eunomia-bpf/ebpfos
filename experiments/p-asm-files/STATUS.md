# Assembly lane

Current stage: [declared native set](../../docs/native-set.md). No new lifting
or KOperations; landed KOperations remain. P identifies the smallest original
native boundary; SC resolves its prototype/dispatch; WK registers and measures.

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

[Native declaration repair/CSVs](native-declarations-20261013.md): 179 callers
lose their local BTF import during extraction; their earlier missing compiled
dependencies remain the primary WK barrier. Both extractors now
retain 215 declarations across all 179 affected originals; LLVM instruction
bodies agree. Two boundary controls and 4,096 separate-native comparisons
pass; four guests reclaimed. Original WK admission/closure gains pending.

[Bulk native handoff/CSVs](native-bulk-20261013.md): all 182 declarations
processed in one step; 116 register (79 additional), 66 preparation failures
listed. One image boots and registration returns zero; guest reclaimed. WK
next-boundary image is `55dc6d5a6721`. WK's primary caller ranking is missing compiled dependencies (179/297), then
unresolved indirect targets (44); the extraction repair addresses the later
object-opening metadata loss.

[Original I/O delay/CSVs](native-io-delay-20261013.md): declared `native_io_delay`
registered with its original zero-argument interface and boot-selected strategy.
All 14 callers import; twelve compile and two retain indirect-call stops. Four
strategies match 16,384 compiled/4,096 separate native cases; three permission
controls pass and eight guests are reclaimed. WK dependency/admission gains pending.

[IRQ family repair/CSVs](irq-family-20261013.md): all 128 original CLI/STI
blockers and 11 callbacks checked together. Five originals/four callbacks
add compilation after the matcher fix; 98 originals/11 callbacks now have
products, with zero IRQ refusals. Fresh 4,096 comparisons and 28 host controls
pass; both guests reclaimed. Code landed in shared SC `108723b46`; WK gains pending.

[GS register envelopes/CSVs](native-gsbase-20261013.md): three original IRQ/CPU
feature envelopes registered. One family matches 4,096 compiled/1,024 native
cases; eight contract controls pass and both guests are reclaimed. Writer
bounds reject noncanonical/unbounded scalars. WK gain pending; the private
`__switch_to` calls retain their source-context obligation for SC.

[Idle hardware boundary/CSVs](native-idle-20261013.md): original `default_idle`
is registered, retaining buffer clearing and STI/HLT adjacency. One IRQ/idle
family matches 4,096 compiled/1,024 native cases; three direct contract controls
pass and both guests are reclaimed. WK gain pending; SC's smaller inline-frame
recovery remains. Prior IRQ image's reported import count is corrected to 26.

[Queued-image copy contracts/CSV](copy-contracts-20261013.md): 11 existing
copy/REP controls pass. Nonzero NULL and wrong-space inputs reject; empty
copies admit. Shared family preparation and internal-map loader setup avoid
per-control guests/ownership stops. No new KOperation or original gain.

[IRQ-enable boundary/CSVs](native-irq-enable-20261013.md): original primitive
registered; three originals (two BusyBox paths) move from STI refusal to
compilation. Balanced regions match 4,096 candidate/1,024 native cases; both
permission controls reject and both guests are reclaimed. WK admission pending.

[TRAP boundary readback/CSV](native-trap-boundaries-20261013.md): original
BUG/WARN declarations captured. `BUG_func` imports with zero calls; its
alternative-patching address remains an obligation. WARN's varargs frame and
architectural exception entry remain SC work. No new registration or execution.

[Unchecked MSR follow-up/CSVs](native-msr-apic-20261012.md): original `__rdmsr`
is registered; one combined family matches all 4,096 safe/unchecked read pairs.
Unsupported canonical frames now refuse unchanged instead of aborting; 54 host
groups pass. Both guests reclaimed. SC frame recovery and WK admission pending.

[Safe MSR boundary/CSVs](native-msr-20261012.md): the original header body is
registered; 4,096 read/status pairs match and three invalid output contracts
reject in KVM. Generic source-address retention preserves the call ABI; a shared
retry-archive path bug is fixed. Four guests reclaimed; WK callers pending.

[IRQ flags differential/CSVs](native-irq-differential-20261012.md): 4,096 complete
snapshots and IF outputs match in separate four-CPU KVM guests. The shared
fourteen-entry image reuses existing objects in place and regenerates link
metadata; thirteen old contracts and default CR4 instructions are unchanged.
Both guests are reclaimed. WK original caller counts remain pending.

[Boundary handoff/CSV](native-boundaries-20261012.md): 183 source records across
50 families, including 69 source-associated WK assembly symbols. Custom
register, FPU, user-address and architectural-entry obligations are explicit;
no new admission or execution is claimed.

[Stopped RDPMC diagnostics/CSV](rdpmc-20261012.md) are pushed; the unfinished
extension and oracle selection are withdrawn, with zero KVM runs. Raw is
compressed. Fixture-free #23's image is unchanged at
`.build/p-file-user-window-native/image`. Earlier lifting evidence remains in
[assembly batch](BATCH.md) and git history.
