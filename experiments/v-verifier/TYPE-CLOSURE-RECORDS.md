# Record cursor/copy closures, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

`rb_iter_head_event` passes with its original `rb_event_length` callee:
**one new configured-image function admitted and running, 1,024 paired
returns and forty-word post-states, zero differences**. Both source bodies
remain direct BPF subprograms. Exact-object canonical stock admission and
M2's source/body/execution evidence join succeed. The callee was already
counted; this adds one function. Neither candidate root is BusyBox-traced.

`rb_validate_buffer` compiles with the same original decoder but fails stock
admission at the record cursor's alignment. Its separate native oracle
completes 1,024 cases; there is no paired execution or accepted gain. This
is an outstanding range/alignment obligation, class (b), rather than missing
BTF or an invalid BPF instruction form.

The pinned original IR is Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57`,
LLVM 18.1.3. Recursive extraction and the C++ closure audit retain every
source callee, with no imported globals or unresolved indirect calls. The
iterator's complete final graph contains the eBPF entry, fixture constructor,
`rb_iter_head_event` and `rb_event_length`. The validator has the analogous
four-body graph. No source algorithm is reproduced in the fixture.

Fixture declarations come through libbpf's C BTF API from the pinned raw BTF,
SHA256 `2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The changed shared ELF is recorded but not used for type generation or
re-pinned. Source layouts are a 16-byte page header with a flexible tail,
64-byte page descriptor, 96-byte iterator and four-byte event header.

The driver constructs private whole source objects. These selected reader
closures have no construction export to invoke. The iterator receives a real
96-byte initialized source tail and a persistent 64-byte test-owned output
buffer. The latter is ordinary BPF data-map storage, not a native subsystem
import; the separate native oracle uses its own static buffer. Private source
objects remain stack-backed, including their actual typed pointer fields.
Pointer results compare NULL, output identity, or unexpected identity.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-record-iterator-repeat`.

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-records).
