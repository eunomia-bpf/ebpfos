# Packed access-count capacity

**Question.** Can a wrapping packed reservation count falsely permit migration
while real continuations still retain field access? Does rejecting a reservation
at capacity, or completing the work before copying, preserve the admitted updates?

**Setup.** The fixture assigns eight bits of a 64-bit atomic word to two phase
bits and six count bits. Each reservation adds 4 and masks to 255: capacity is
63. Sixty-four separate parent entries each increment a counter and transfer a
reservation to their own continuation record before returning. They are real
executed entries and records, not a seeded count. Four policies omit copying,
copy at wrapped zero, reject reservation 64, or finish all continuations before
copying. Four trials per policy run in separate native Linux and stock-JIT KVM
guests. The deliberately small representation makes the boundary measurable;
it is not the product's counter width.

**Result.** All **four wrapping-copy trials per guest** report zero with 64
pending records, admit copying, and send every later continuation increment to
the marker. All **four capacity-guard trials** reject the last reservation with
75, reject early copying with 16, complete all 63 admitted continuations, then
copy correctly. All **four drain-first controls** preserve all 64 updates.
The unchanged controls demonstrate that wrapping arithmetic alone can balance
again after completion; using the false zero to copy exposes the failure.

Native and JIT match **32 trials / 4,176 source entries**. Each guest admits and
releases 1,020 reservations. All **16 loads admit**: 194 BPF instructions,
1,008 JIT bytes, one function and unchanged 1,000,000 verifier work limit.
First builds, both guests and first extraction pass; unexpected errors and
recursion misses are zero.

**What it teaches.** A zero count can mean that the representation wrapped,
rather than that reserved work finished. The capacity guard preserves the count
but explicitly rejects an operation; draining before copying preserves every
admitted operation. This finite arithmetic/protocol measurement proves neither
a production count bound nor general quiescence.

[Analysis](analysis.md), [cases](cases.csv), [events](events.csv),
[summary](summary.csv), [admission](admission.csv), [attempts](attempts.csv),
[maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed evidence remains under
`results/proto-migration-access-capacity-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-capacity/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-capacity/extract.py --run results/NEW-RUN
```

C is fixture input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.
