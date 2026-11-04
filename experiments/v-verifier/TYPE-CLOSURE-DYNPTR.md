# Source-created pointer-union descriptors, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The complete original `bpf_dynptr_init`, `bpf_dynptr_set_rdonly`,
`bpf_dynptr_adjust` and `bpf_dynptr_data` bodies are compiled, admitted and
running in four-vCPU KVM. **2,048 paired returns and forty-word states match
the separately run native source oracle, with zero differences.** The exact
object also passes canonical stock admission and the unchanged
source/body/execution checker. This proves a private LOCAL descriptor's
active pointer alternative, transitions and returned pointer identities.
Dereferencing an adjusted returned view remains rejected and unproven.

Use a complete owned backing allocation and the source constructor export.
The constructor stores the actual live pointer, the LOCAL discriminator,
the bounded initial offset and size in the exact source layout. Subsequent
compiled exports consume that representation. No integer is guessed to be
a pointer, no native function is imported, and no Linux body is rewritten.

The descriptor is the complete **16-byte `bpf_dynptr_kern`**: its first
eight bytes are a pointer union, followed by the encoded size at byte eight
and the offset at byte twelve. Only the `data` alternative is active here;
the driver passes actual 64-byte private backing storage or NULL. Source
exports establish and preserve the LOCAL type bits and read-only flag.
Layouts and enum values come from frozen matching BTF through libbpf's C API.
The extractor's generic enum option supports ENUM and ENUM64; Python only
orchestrates and reports.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-dynptr-views-2d3e88d-20261007.tar.gz](../../results/v-dynptr-views-2d3e88d-20261007.tar.gz), [results/v-dynptr-views-canonical-20261007.tar.gz (record)](../../archive/history/data/v-dynptr-views-canonical-20261007.tar.gz.md), [results/v-dynptr-views-2d3e88d-20261007-returned-access-control.tar.gz (record)](../../archive/history/data/v-dynptr-views-2d3e88d-20261007-returned-access-control.tar.gz.md), [results/v-dynptr-views-join-20261007.json (record)](../../archive/history/data/v-dynptr-views-join-20261007.json.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-dynptr).
