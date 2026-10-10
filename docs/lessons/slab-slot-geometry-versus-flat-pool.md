# Flat allocator pools placed objects across slab page boundaries

A flat sequence of object addresses can fit a byte reservation while violating Linux slab geometry. Objects, folio tags, compound tails and allocator metadata must describe the same allocation layout.

## What happened

The September 9 [slab geometry record](https://github.com/eunomia-bpf/ebpfos/blob/f6bba530/results/slab-geometry-20260909/README.md) found non-power-of-two objects crossing independently tagged page boundaries, missing compound tails and uninitialized slab/cache/node metadata. The repair allocated complete minimum-order folios and enumerated page-local slots, then partitioned them among four CPU sheaves. Raw results/slab-geometry-20260909/actual-bytes.json decoded 11,624 objects, 156 per-CPU sheaves and 32 tail/head relationships; runtime size 24,617,792 bytes fit the original reservation. A first generator failure from variable shadowing remains /tmp/slab-geometry-first-failure.log. This is host generation/byte validation; execution_ready remained zero and the scalar cache-pointer KVM rejection remained unresolved.

## Root cause

The old enumeration used object_base + i * stride independently of the source allocator’s page/folio layout. The record identifies the geometry and metadata omissions; the local variable error is a separate reported generation defect whose exact identifier is not given.

## Options and trade-offs

A flat pool is easy to generate but changes page identity and allocator indexing. Following source folio geometry and metadata costs layout work and additional pages: this repair changed 8,480 objects/688 pages to 11,624 objects/800 pages. Compiling the real allocator/bootstrap avoids a second maintained allocator representation but requires closure and stock admission. Larger reservations cannot repair wrong object geometry. No allocation throughput, concurrent refill/free correctness or BusyBox result follows from static bytes.

## Decision and rule location

The frozen diagnostic layout was repaired; that execution route was retired. [Design P1/P4/Bootstrap](../design.md) owns actual compiled initialization and allocator behavior; [AGENTS.md Product architecture](../../AGENTS.md) excludes persistent native substitutes. Complete allocator bootstrap remains open.

## Notice it early

Decode actual object addresses and slab/folio fields using source layouts. Check every object fits its tagged folio, compound tails name their head and index arithmetic matches the real allocator.
