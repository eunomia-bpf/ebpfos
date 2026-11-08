# Carried bitmap progress: timer core admission

The generic C++ rule proves that a loop clears one set bit of its carried
word on every visit, then exposes the source's finite bound to the verifier.
Canonical `hrtimer_bases_first` now admits on the same fixture-free L1 image:
its named body and both real generated read helpers pass. The before object
rejects an infinite loop at 186 processed instructions; the after object
loads successfully at 81,269. This is **one focused original admission**;
next WK acceptance remains pending. [CSV extract](bitmap-word-20261012.csv),
[source proof](../../docs/idioms/constant-loop-counts.md).

| Check | Result |
|---|---|
| Expected gain from WK115821 | One core loop-bound rejection; actual prepared unit6347 has no unresolved callee stop |
| Same-image original before/after | Reject / admit; 186 /81,269 processed; limits unchanged |
| Actual after load | rc0/errno0; 165 instructions; named timer and two real read helpers safe |
| Compiler controls | 22 word/index controls and 21 existing cursor controls pass |
| Representative separate-native KVM | 2,048/2,048 ordered scalar results and five packet guards match |
| Annotations / new KOperations | +0, manual U total1 /0 |

The source checks its initial 32-bit word for zero, carries its selected
index with that word, clears `1 << index`, and continues only for a nonzero
remainder. The compiler checks both initial and backedge index/word pairs.
It recognizes either `cttz` or the complete scalar/vector low-bit search:
low-bit zero tests select successively shifted or unchanged words; distinct
power-of-two terms encode those choices without carries. The optimized
last-bit complement is checked too. The original arithmetic is retained.
Different or stale words, wrong scans, altered weights/choices, missing
vector lanes and literal undefined/poisoned initial words refuse.

For a nonzero word, that index names a set bit. The update clears exactly
one bit and preserves the rest, so the number of set bits strictly decreases.
At most 32 visits can occur; the 64-bit form permits 64. The new scalar
iteration predicate is therefore redundant. Every source visit, early exit,
access and write remains. It proves no array capacity, pointer validity,
publication state, lifetime or execution context and changes no verifier
budget. Write authority is byte-identical in the original pair. No kernel
code, assembly descriptor, source guard or manual annotation changes.

The input is WK163930's actual retained prepared unit, including its two
checked non-null output contracts. The before objects and complete KVM
triplets are those of the preceding
[timer source check](cleared-bitmap-source-20261012.md); other compiler
consumers, source, authority and verifier image are identical. All reached
callee bodies remain real globals. The after log names the timer and both
read helpers as safe; function-info membership alone supplies no verdict.
The original entry is never executed. Closure-complete counts and whole-image
attribution remain WK's work.

The product loader retains failed ENOSPC attempts at 8/16/32MiB. Its 64MiB
attempt loads the identical after object and retains the complete 38,816,939-byte
level2 log. Failed earlier loads are not relabeled. Stock work limit is
1,000,000; after total states 3,001, peak 170, maximum per instruction 37.
Diagnostic capacity changes no analysis limit.

The representative C source uses the same binary low-bit search and
carried word/index loop. The pass actually matches it before lowering.
Separate native Linux and candidate KVM boots match zero, full, all 32
one-bit positions, alternating, high-bit and deterministic random masks;
the high 32 input bits are also preserved and intentionally excluded by
the source's unsigned 32-bit conversion. Each selected bit contributes to an
ordered result with defined unsigned wrap, independently checked from the
input. This finite comparison is not a proof for every mask or execution
of the original timer's kernel objects.

Two final negative controls reject literal undefined and poisoned initial
words. Rebuilding with those refusals produces byte-identical original and
differential objects to the actual KVM objects. A final comparison script
initially lacked its private output directory; the retained host refusal
was repaired, then exact object equality verified. It is not a compiler or
verifier regression.

Raw: `results/u-bitmap-word-20261012/`, compressed complete serial/guest
outputs, actual loader triplets including saturated attempts, source,
objects, commands, controls and identities. Replay:
[bitmap-word-20261012.py](bitmap-word-20261012.py). LLVM18.1.3; four-CPU,
1GiB KVM; candidate image `537ff7025036`, separate canonical native image
`b068d04e3e74`, reused in place. Frozen U consumers remain unchanged except
the zero-count plugin; full hashes are in the CSV. No canonical IR, BTF or
image is copied. Latest WK fixed-hub check642267a97196 still reports0/0/0
on9534c876d19e and does not measure this timer. Zone/ring nullability,
publication/lifetime and retry-loop termination remain open.
