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

[Stopped RDPMC diagnostics/CSV](rdpmc-20261012.md) are pushed; the unfinished
extension and oracle selection are withdrawn, with zero KVM runs. Raw is
compressed. Fixture-free #23's image is unchanged at
`.build/p-file-user-window-native/image`. Earlier lifting evidence remains in
[assembly batch](BATCH.md) and git history.
