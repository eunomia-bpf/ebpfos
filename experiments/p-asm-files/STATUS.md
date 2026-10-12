# Assembly lane

Current stage: [declared native set](../../docs/native-set.md). No new lifting
or KOperations; landed KOperations remain. P identifies the smallest original
native boundary; SC resolves its prototype/dispatch; WK registers and measures.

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
