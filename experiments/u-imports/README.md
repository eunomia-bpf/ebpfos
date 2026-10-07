# U: effect idioms and complete source closures

Current contract: [implementation](../../docs/implementation.md),
[architecture](../../docs/design.md), [status](STATUS.md).
Native imports, generated native registrations, native caller argument helpers,
tracing entries, takeover routes and their drivers have been removed. The old
import experiment's [README](../../docs/history/toolchain-before-end-state/u-imports-native/README.md)
and recorded rounds are historical evidence, not reproduction recipes.

U owns locking, allocation/ownership, reference counts and writes. Designs and
limits are in [idioms](../../docs/idioms/README.md). Compiler implementations
use LLVM C++ and libbpf's C BTF API. Source/BTF/AST analyses grant no permissions,
pointer trust or ownership. Every source callee must be compiled in the tested
closure; native Linux runs separately as the differential oracle.

Current scoped private-storage tests use `run-write-closures.py` with `--pilot`
`fields`, `buffers`, `hchacha`, `minmax`, `counters` or `refcount32`. They use the canonical source
IR/BTF, retained C++ passes and exact final objects, in separate four-vCPU KVM
arms. See [field results](WRITE-CLOSURES.md), [buffers](BUFFER-CLOSURES.md),
[HChaCha](HCHACHA-CLOSURES.md), [min/max](MINMAX-CLOSURES.md) and
[numeric counters](COUNTER-CLOSURES.md) and [32-bit counters](REFCOUNT32-CLOSURES.md) for
commands, kernel identities and limits. These are not arbitrary shared-object
or ownership proofs. Read-only frontier/report tools may inspect recorded old
results; they do not supply a runtime implementation.
