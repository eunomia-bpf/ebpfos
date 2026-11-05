# U: effect idioms and complete source closures

Current contract: [implementation](../../docs/implementation.md),
[architecture](../../docs/design.md), [status](STATUS.md).
Native imports, generated native registrations, native caller argument helpers,
tracing entries, takeover routes and their drivers have been removed. The old
import experiment's [README](../../archive/history/toolchain-before-end-state/u-imports-native/README.md)
and recorded rounds are historical evidence, not reproduction recipes.
The native-cut object/binding selectors and obsolete AST semantics launcher
are removed too. They have no current build or load consumer; current closure
tests compile and admit every source callee together, without a native choice.

U owns locking, allocation/ownership, reference counts and writes. Designs and
limits are in [idioms](../../archive/history/idioms/README.md). Compiler implementations
use LLVM C++ and libbpf's C BTF API. Source/BTF/AST analyses grant no permissions,
pointer trust or ownership. Every source callee must be compiled in the tested
closure; native Linux runs separately as the differential oracle.

Current scoped private-storage tests use `run-write-closures.py` with `--pilot`
`fields`, `buffers`, `hchacha`, `minmax`, `counters`, `refcount32`, `nullwrites`
or `borrows` / `clone` / `inodecounts`.
They use the canonical source
IR/BTF, retained C++ passes and exact final objects, in separate four-vCPU KVM
arms. See [field results](WRITE-CLOSURES.md), [buffers](BUFFER-CLOSURES.md),
[HChaCha](HCHACHA-CLOSURES.md), [min/max](MINMAX-CLOSURES.md) and
[numeric counters](COUNTER-CLOSURES.md), [32-bit counters](REFCOUNT32-CLOSURES.md)
and [pointer clearing](NULL-WRITE-CLOSURES.md), plus the
[borrowed descriptor lifecycle](BORROW-WRITE-CLOSURES.md) and
[private descriptor cloning](CLONE-WRITE-CLOSURES.md) and
[inode byte accounting](INODE-COUNT-CLOSURES.md), for
commands, kernel identities and limits. These are not arbitrary shared-object
or ownership proofs. Read-only frontier/report tools may inspect recorded old
results; they do not supply a runtime implementation.
