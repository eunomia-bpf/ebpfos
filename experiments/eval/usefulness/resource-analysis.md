# A faster memory policy reaches resource limits earlier

The already verified/live-switched is_mergeable_anon_vma policy retains its
protection-loop benefit, but it is **not a general improvement**: it increases
metadata and teardown cost and makes mprotect fail sooner at a mapping limit.
This is ordinary memory code with no extension hook; no scheduler policy is
used. Raw: `results/ev-eval-20261016-06/resources{,-sized}/`.
[All 640 cases](resource-samples.csv), [summaries](resource-summary.csv).

Two independent native/compiled pairs isolate this one existing entry, rather
than replacing 200 unrelated entries. Each compiled guest alternates four
samples per version. The C workload creates 64/512/4,096 three-page faulted
regions separated by guards, changes the middle page's protection, repeats
eight rounds, checks data and unmaps. Sixteen additional allocation/protection/
unmap cycles use 128 regions. All 640 cases clean up every arena VMA.

The second pair reports these medians; the first shows the same count and
limit behavior:

| Regions | VMA count old → new | Extra VMA struct payload | Repeated pair old → new | Unmap old → new |
|---|---:|---:|---:|---:|
| 64 | 129 → 257 | 24 KiB | 2.286 → 0.857 µs | 76 → 138 µs |
| 512 | 1,025 → 2,049 | 192 KiB | 2.527 → 0.915 µs | 697 → 1,190 µs |
| 4,096 | 8,193 → 16,385 | 1.5 MiB | 2.839 → 0.950 µs | 5.65 → 9.87 ms |

The guest BTF reports sizeof(vm_area_struct)=192 and sizeof(maple_node)=256.
Payload estimates multiply extra VMA count by 192; they exclude slab padding,
allocator slack, maple nodes and other records and are not total resident-memory
measurements. The first pair cannot read the slab sysfs object size; its size
and estimated-byte cells stay blank. The second pair reads the real guest BTF
through the existing libbpf API. Both actual type tables remain in raw.

For mapping-limit pressure, each benchmark creates 512 regions, then sets the
**guest Linux vm.max_map_count** to its current process count plus 512. This
changes no verifier budget and never touches the host. Native and unchanged
compiled code complete all 512 protection pairs. The new policy completes
256, then the next pair returns **ENOMEM (12)** in all eight changed-version
samples across both guests. One failed operation can leave a partial split;
the test records resulting counts, preserves data and successfully unmaps.
Every case restores the guest's original 65,530 limit.

For churn, changed-version protection work is about 2.05 µs/pair versus
2.53 µs unchanged in the second pair, but unmap rises 145→276 µs per arena.
Across the first pair's corresponding medians, unmap rises 144→275 µs.
The narrow steady-loop gain omits this lifecycle cost. Whole benchmark
commands also include an earlier application error under the changed policy,
so their elapsed-time reduction cannot be called equivalent-work speedup.

The separate compiler/OS safety tests still reject an unsafe scalar-address
replacement and restore entry bindings. This does not make the resource
regression acceptable for an agent asked to preserve application success.
A revised policy needs a bounded fragmentation/resource objective and a native
changed-policy oracle before a general usefulness claim. The initial
[63–64% loop result](memory-analysis.md) remains valid for its workload;
these additional costs qualify its interpretation. Kernel/image/compiler
limitations remain unchanged; no whole-image batch or product lowering changes.
