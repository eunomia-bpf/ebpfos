# Persistent cache collector readback

The existing collector's completed sweep records **193,199,325,184→189,999,460,352 allocated bytes**, below the decimal200GB bound; it removes3,504 unlinked generated blobs while retaining actual links and active claims. [Small extract](cache-bound.csv). No second collector or full cache traversal starts. Raw copied receipt: `results/wk-vfs-core-once-20261016T063735Z/cache-bound-0746/collector.json.gz`. This is the collector's bounded inventory, not an independent concurrent whole-cache size measurement or a PVC free-space delta.
