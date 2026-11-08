# Private borrowed descriptor lifecycle — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ source-write analysis accepts a direct pointer argument stored into
one complete BTF pointer field with the same stripped pointee type. It records
the argument index and keeps the original store. This declaration grants no
pointer trust, ownership, lifetime or publication permission: the stock
verifier checks the actual linked caller and pointer spill/reload.

| Original source body | Compiled | Stock admitted | Running | New |
| --- | ---: | ---: | ---: | ---: |
| `bpf_dynptr_init` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_set_rdonly` | 1 | 1 | 1 | 1 |
| `__bpf_dynptr_is_rdonly` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_set_null` | 1 | 1 | 1 | 0 |

Each is a complete singleton source closure from the configured image. One
compiled fixture links all four unchanged bodies as static subprograms with
their original prototypes. There are zero external source implementations.
The constructor stores its actual pointer argument, offset and encoded size;
the source setter/getter implement the read-only flag; the null setter clears
the complete descriptor. Seven write records describe five scalar leaves,
one NULL pointer clear and one pointer argument store. The C++ BTF header
emitter supplies the exact descriptor and enum declaration; fixture assertions
check the original ABI. No kernel, verifier, bytecode or native registry is
changed.

The previous C++ rule rejects this same four-body source extraction with
`non-scalar write needs a separate contract` (`old-rule-selected.log`). With
the rule, the exact final object passes fresh canonical four-vCPU KVM stock
admission: **332 analyzed instructions**, unchanged **1,000,000** limit,
**five JIT subprograms**, **759 JIT bytes**. The loader records all four source
bodies plus the driver from the actual admitted kernel BTF.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-borrow-writes-closures-20261007.tar.gz](../../results/u-borrow-writes-closures-20261007.tar.gz), `results/u-borrow-writes-closures-20261007/repeat`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#borrow-write-closures).
