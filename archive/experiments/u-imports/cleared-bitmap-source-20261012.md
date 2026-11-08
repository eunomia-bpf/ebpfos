# Timer bitmap loop: preserve the complete-source argument facts

The scoped core check reproduces `hrtimer_bases_first`'s loop rejection
using WK's actual prepared unit. Whole-source inference proves its two
output-address formals non-null: both callers pass real object addresses.
Those facts survive ABI conversion as checked contracts on physical
arguments1 and2. The real KVM load reaches `infinite loop detected at
insn103`, with186 processed instructions. No original admission or
execution follows. [CSV extract](cleared-bitmap-source-20261012.csv).

An older isolated source extraction lacks these pre-extraction facts. Its
separate preparation cannot rediscover callers that were already removed;
it rejects nullable output memory after96 processed instructions. That
artifact does not identify the actual whole-image loop barrier. These are
different source/preparation inputs, not an isolated nullability-rule gain.
No unchecked annotation or caller placeholder repairs the missing facts.

The source loop carries a32-bit word and its selected-bit index together,
clears that bit, then exits when the remaining word is zero. A finite
progress rule must prove the index selects a bit of the exact carried word
on both initial and backedge paths. Its existing BSF lowering is scalar
shift/select arithmetic, optimized into a vector reduction and coupled
index PHI; it is not the cursor family handled by `bitmap_scan_bounds.h`.
No new progress rule or counter is landed here. Array index validity and
pointer lifetime remain independent of a potential32-visit proof.

Raw: `results/u-cleared-bitmap-20261012/`, compressed complete KVM serial,
actual loader/verifier triplets, compiler commands, scoped source/objects,
caller facts and identities. Input is only the selected original function,
or WK163930's retained prepared unit6347 in
`results/wk-20261012T163930Z/units/6347.bc.gz`; canonical input and images
stay in place. Both use the frozen U consumers, including the existing
nonzero-cursor plugin and actual verbose-load recovery loader, against
image `537ff7025036`, four CPUs/1GiB, unchanged verifier limits. The original
entry is never executed. No native differential or new rule acceptance is
claimed by these load-only diagnostics. Annotations+0/total1, new
KOperations0; WK's next full measurement and zone/ring proofs remain open.
