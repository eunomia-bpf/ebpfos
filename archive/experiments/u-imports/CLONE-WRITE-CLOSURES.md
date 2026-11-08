# Private descriptor cloning — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The retained C++ compiler admits a complete source descriptor-copy protocol
in a private compiled caller context. Source IR, saved raw BTF, config and
admission image are canonical Linux `2d3e88d9f` / LLVM18.1.3. Native Linux
runs separately as the oracle; no native implementation is bound into the
compiled program.

| Original source body | Compiled | Stock admitted | Running | New |
| --- | ---: | ---: | ---: | ---: |
| `bpf_dynptr_clone` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_is_null` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_is_rdonly` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_init` | 1 | 1 | 1 | 0 |
| `bpf_dynptr_set_rdonly` | 1 | 1 | 1 | 0 |
| `bpf_dynptr_set_null` | 1 | 1 | 1 | 0 |

Every selected body is a complete singleton closure. All six original
prototypes and bodies remain as static source subprograms in one fixture
program. Closure auditing finds zero external source implementations.
The clone's original memcpy/memset survives unchanged. No new compiler rule,
kernel change, native registration, trust helper or bytecode rewrite is used.

The C++ write analysis records eleven field entries: constructor/setter/clear
footprints plus the clone's two full public `bpf_dynptr.__opaque` words on
each copy/NULL-clear path. Its report names nine integer-declared leaves, one
pointer clear and one pointer argument store. The opaque words can contain
a real pointer; the footprint is not a claim that their contents are scalar
or that ownership transfers. Actual pointer spill/reload state is checked by
the stock verifier in the linked caller. The compiler still refuses copies
through explicitly typed pointer leaves.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-dynptr-range-closures-20261007.tar.gz](../../results/u-dynptr-range-closures-20261007.tar.gz), `results/u-dynptr-range-closures-20261007/repeat`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#clone-write-closures).
