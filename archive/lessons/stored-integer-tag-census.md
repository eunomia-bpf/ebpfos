# Stored pointer encodings had no ptrtoint ancestor

A tagged pointer loaded from integer storage can carry a real Linux address even though the current SSA graph contains no pointer-to-integer conversion. Requiring that ancestor misses stored encodings.

## What happened

On 2026-10-06, 03192afa inspected unlock_page, anon_pipe_put_page and page_cache_pipe_buf_release. Their compound-head words were loaded as integers, tested, subtracted, selected with a fallback address and converted with inttoptr. An integer-address SSA walk increased tag candidates from 59 to 99 roots and projected load-rejected candidates from 40 to 70. First-failure associations rose from 330 to 336 of 367 classified historical failures; 23 host fixtures passed. Raw: `results/m2-idiom-pointer-flows-20261006.tar.gz`. This read-only measurement changed neither lowering nor the stock verifier and ran no new KVM experiment. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-stored-integer-pointer-tags), [commit](https://github.com/eunomia-bpf/ebpfos/commit/03192afa).

## Root cause

The earlier detector recognized locally formed pointer encodings but omitted encodings whose producer was outside the current SSA body. Inference: local conversion ancestry was treated as a complete account of stored representations. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-stored-integer-pointer-tags), [commit](https://github.com/eunomia-bpf/ebpfos/commit/03192afa).

## Options and trade-offs

Requiring ptrtoint is precise for local construction but loses stored encodings. Treating every integer operation as pointer arithmetic overcounts flags and indexes. Following actual integer address flow to inttoptr costs analysis and yields candidates only: it supplies no allocation, discriminator, lifetime or write authority. Faithful stock lowering must preserve the source encoding and atomicity; candidate growth proves no performance or admission gain. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-stored-integer-pointer-tags), [commit](https://github.com/eunomia-bpf/ebpfos/commit/03192afa).

## Decision and rule location

The read-only detector added stored-address flow. [Tagged-pointer design](../history/idioms/tagged-pointers.md) requires producer/storage contracts and source discriminators. [Value versus control dependence](value-flow-versus-control-dependence.md) separately limits which SSA operands carry the value. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-stored-integer-pointer-tags), [commit](https://github.com/eunomia-bpf/ebpfos/commit/03192afa).

## Notice it early

Include integer-loaded compound-head encodings alongside direct ptrtoint encodings; retain selected fallback addresses. Pair positive cases with ordinary integer flags and unrelated address indexes. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-stored-integer-pointer-tags), [commit](https://github.com/eunomia-bpf/ebpfos/commit/03192afa).
