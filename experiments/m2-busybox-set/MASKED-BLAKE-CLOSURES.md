# Original ALPS and assembly Blake2s closures

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The checked private-fixture headline increases **80→83/21,462 (0.3867%)**:
`alps_decode_pinnacle`, `alps_decode_rushmore` and
`blake2s_compress_ssse3`. The repeated ALPS button decoder adds no unique
image credit. Two selections add **2,048 paired cases, zero differences**;
44 completed selections total 73,792 pairs. Arbitrary kernel caller contexts
remain unmeasured.

| Selection | Complete compiled source closure in one admitted program | Fresh canonical stock load | Separate native/BPF execution |
| --- | --- | --- | --- |
| ALPS masked writes (`f2c8628b`) | Both original decoders and `alps_decode_buttons_v3` | 1,759 analyzed instructions; states 4/44/44; four named bodies including driver | 1,024 pairs; 42 reported words, three full40-byte snapshots |
| Blake2s SSE assembly (`7459a75e`) | Original configured `blake2s_compress_ssse3` | 19,861 instructions; states 4/65/62; two named bodies including driver | 1,024 pairs; 50 reported words/all128-byte state and256-byte source |

Both exact objects pass new four-vCPU KVM loads on the saved canonical
`20261006-2d3e88d9f` stock image, under the unchanged 1,000,000 limit.
This step changes reporting only; no compiler or kernel code is modified.

ALPS: canonical extraction, source/prepared IR, source BTF header, 22 write
records, ten bitfield records, final IR and exact object reproduce
byte-for-byte. The recorded hash-matched C++ declaration tool is used;
subprogram passes are rebuilt from frozen committed sources/headers.
Fresh read-only C++ graphs match the producer's source/final graphs and
confirm all three actual source bodies inside the verified program.
All eight flag bits are covered by whole named declarations; no byte-wide
field authority is inferred from one-byte storage accesses.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Historical raw paths: `results/m2-masked-blake-round-20261007.tar.gz` and `results/m2-masked-blake-round-20261007` (retired after publication). The [preserved analysis and CSV extracts](../../archive/history/data/m2-masked-blake-round-20261007.tar.gz.md) retain the recorded observations.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#masked-blake-closures).
