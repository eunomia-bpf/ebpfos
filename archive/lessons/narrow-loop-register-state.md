# Narrow source words can carry wider target register state

A source loop with two four-bit LLVM PHIs still exhausted the stock verifier's
1000000-instruction budget. BPF instruction selection carried unobserved high
register bits across the backedge and masked only later uses. Those bits were
irrelevant to the source result but remained visible verifier state. A source
period proof did not make the target register representation canonical.

Preserve the source word's ordinary zero-extension at the backedge. The stock
BPF passthrough intrinsic keeps that scalar operation through instruction
selection without a runtime call or memory effect. The emitted four-bit ANDs
are checked normally; the representative then loads at 4142 instructions
and matches 2048 complete records on separate native Linux. This supplies
neither a verifier-budget change nor a pointer or memory contract.

[Rule, failed attempts and paired group evidence](../archive/experiments/u-imports/affine-read-states-20261014/analysis.md)
show that xattr still hits the 8193-jump limit after the repair. Never promote
a smaller scalar control's admission to an admission of the source group.
