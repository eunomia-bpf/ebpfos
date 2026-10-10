# Address lowering erased an already complete record-copy interface

WK's 2026-10-10 ready checkpoint lost `copy_irq_alloc_info`, previously
admitted in `212020Z`. The source copies or clears a complete 72-byte record.
Its read-only source also matched address-word copy lowering, which expanded
the memcpy during preparation. That destroyed the transfer graph used by the
existing record-representation ABI. Later lowering loaded a pointer from the
source's first eight bytes and copied through that value. The verifier stopped
at the destination byte store; the destination had become an untrusted BTF
record rather than bounded writable memory.

The correction gives the existing complete-copy interface precedence in
`idioms/address_value_arguments.h`, both before preparation mutates copies and
before later address selection. It preserves the original memcpy, addresses,
extent and NULL branch. It adds no write authority, pointer provenance or new
contract. Dynamic/partial address reads still use their existing analysis;
wide interfaces which cannot fit registers remain an ABI problem.

Evidence: `results/u-copy-regression-20261010.tar.gz` retains the original
canonical unit, frozen and corrected preparations, exact commands, stock KVM
verifier logs and separate native outputs. The [control](../../tests/record-copy-regression/)
checks the actual original body, not a rewritten copy routine. WK's next full
run must measure its admission delta. This is a precedence failure between two
valid analyses: compare source argument meaning after preparation, not just
instruction counts (both failing and restored bodies had 30 instructions).

The added NULL test caller initially omitted retained parameter metadata.
LLVM emitted an unnamed global FUNC parameter; kernel BTF loading rejected
it and libbpf retried without BTF. This was refused as a control success.
Explicitly retaining the diagnostic `ctx` variable restores the named
prototype; original Linux parameter descriptions are unchanged. Initial
failures remain in the same raw archive.

Current rules: [design P2–P4](../design.md#required-properties) and
[regressions before new rules](../implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).
