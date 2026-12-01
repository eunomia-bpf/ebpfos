# The ordinary-memory benefit trades off against VMA headroom

The already proposed C change to `mm/vma.c:is_mergeable_anon_vma` defers
populated shared-anonymous-VMA merging only for one mm user, map_count<128
and more than 16 remaining map slots. It is ordinary memory code with no
extension hook. It is verified and live-selected here without a new source
policy. [Prior live measured benefit](catalog-memory-analysis.md),
[prior whole-source proposal](source-analysis.md).

This resource control is negative usefulness evidence. Eight retained
three-page regions start at 17 arena/29 total VMAs. The revised policy leaves
33/45 after protection updates; native and unchanged compiled copies retain
17/29. The 16 extra VMAs carry 3,072 bytes of `vm_area_struct` payload at the
actual guest BTF size 192, excluding slab rounding, Maple Tree nodes and all
other metadata. This is no total-memory estimate.
[Per-guest resources/outcomes](catalog-state-resources.csv).

The source predicate's guard limits future decisions. It does
not remove existing VMAs when the maintainer later lowers the mapping limit.
All three revised boots fail allocation under a 37-VMA limit. Restoring
native code leaves the failure. Ordinary protection pairs repair the known layout and
restore allocation at the same limit, with sampled data/COW preserved and
all allocations freed. Five native/unchanged-copy boots do not fail.
No default-locked library, fork-worker, larger-pool or broad application
benefit is added. The earlier positive unlocked throughput result and the
negative/resource limits must both appear in a paper. No general state
recovery, inverse migration or security equivalence is established.

Raw: `results/ev-eval-20261017-37/`. [Runner](../catalog_state_run.py), [reader](../catalog_state_report.py).
Linux 7.1.8 #6, image SHA256
`1f87687bce82d890bce59c55df9bc8243787feeb0c98cd20ff8224f76d4ecbd1`,
four vCPUs/2 GiB; actual before/after TSC readbacks, no separate cross-CPU
clock proof. EV36's controller/manager/original/revised/faulty objects are
reused unchanged; the existing revised body came from complete Linux C.
GCC 13.3.0 builds the new C client, Clang 18.1.3 the BPFv3 counter;
the reused C++ controller was built with Clang 18.1.3. Bodies target BPFv4.
The inherited 2,048-subprogram cap (upstream 256) and million-instruction limit
remain explicit. Only one ordinary memory entry is replaced, with other
kernel code native. No kernel/product-runtime/verifier/JIT/authority/budget
or policy change; no scheduler policy or whole-image batch.
