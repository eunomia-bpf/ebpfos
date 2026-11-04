# Literal comparison boundaries and result projection

The compiler question is whether separate verification of each literal
comparison improves the previously measured `lookup_constant` specialization,
and whether retaining only its observed equality result helps. WK STATUS's
blockers/next layer and the existing prototypes were checked first. Historical
WK184705Z selects this loop-bound function on 842 overlapping BusyBox paths;
U already admits the caller body and still rejects its real `strcmp`.
Generic cuts/source bounds are controls, not new discoveries or WK gains.

`results/proto-constant-table-outline-20261014-preflight/` contains successful
focused C++ preparation and emission without a guest. It reuses the previous
prototype's small complete canonical extraction, never canonical IR/BTF/images.
The source supplies three immutable tables, fifteen literals, actual comparison
bodies and configured layout. Source NULL/NUL bytes eliminate residual loops
after ordinary LLVM peeling. The README records exact boundaries, argument and
result types, no-cut state, and the generic control's two cuts and every spill.

`results/proto-constant-table-outline-20261014-01/` runs separate native and
compiled KVM guests: 2,184 originals and 6,552 compiled comparisons, zero
errors. Plain outlined comparisons increase verifier work from 424/474/440 to
498/591/538. Each source comparison is independently checked, including its
bounded query reads. A smaller parent is not smaller total verification.

`results/proto-constant-table-outline-20261014-02/` adds equality-result
projection only after checking the source call's sole use is `== 0`/`!= 0`.
Returning that predicate removes unused ordering computations. Separate native
and compiled KVM passes all 2,184 originals/8,736 comparisons, zero errors;
all 30 outlined helper instances have named independent global successes.
Projected work is 421/479/439, saving 77/112/99 against outlined ordering.
Its 284/333/305 slots and 1,464/1,706/1,567 JIT bytes still exceed inline's
242/298/277 and 1,202/1,487/1,390. Caller sizes fall 172/228/207→42/38/34,
but these small tables do not justify an unconditional outlining rule.

The independent report reconstructs every original read from actual table
bytes and queries. The generic control matches 47,168 reads; each specialized
form matches 17,324 query reads, with folded immutable reads explicitly absent.
All final 8,192-byte inputs and 15,140 control pending records match; all
128 captured words are checked at each pending return. Specialized forms have
no cuts or cursor state and never return pending. Completion/invalid entries
and result sentinels pass. Coverage includes NUL suffixes, high bytes, long
queries, every actual key and signed i32 selected/fallback bits. Private
pointer encodings do not establish live authority, lifetime or fault behavior.

The optional publication audit verifies identical original cases, original
read histories, all 6,552 previous compiled histories/final inputs and every
pending frame between 01 and 02. Their eight prior objects have identical
BPF code sections. The five generic/inlined controls also have identical code
to the previous published source-peeling prototype. These are code-section
comparisons, not whole-ELF identity claims. Tables and source extraction agree.

The reused KVM image is Linux 7.1.8 #6, LLVM/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`,
including already approved generic checker extensions. Actual logs retain the
unchanged 1,000,000-instruction budget. The generic uncut form rejects after
73,747 work at 8,193 jumps; no rejection is bypassed. C++ snapshots, selected
IR, objects, commands, raw failures, identities and histories stay compressed;
temporary work is removed. Python only orchestrates/reports. No product change,
new native entry/KOperation, changed checker/limit or whole-image run occurs.
There is no timing, generic-original admission or BusyBox closure gain claim.
