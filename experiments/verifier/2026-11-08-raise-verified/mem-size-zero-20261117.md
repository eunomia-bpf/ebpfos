# 150 rows: `PTR_TO_MEM` with no tracked size

Census 917, full-log classification. **150 loads** stop at
`R<n> min value is outside of the allowed memory range` with a pointer whose
printed type is `mem(sz=0)`.

| Pointer printed | Rows |
|---|---:|
| `mem(sz=0)` | 120 |
| `rdonly_untrusted_mem(sz=0)` | 18 |
| `rdonly_mem(sz=0)` | 6 |
| *(type not on the refusing line)* | 6 |

Sample (`perf_trace_balance_dirty_pages`):

```
5: (bf) r8 = r1                  ; R1=mem(sz=0) R8=mem(sz=0)
...
20: (79) r1 = *(u64 *)(r8 +96)
invalid access to memory, mem_size=0 off=96 size=8
R8 min value is outside of the allowed memory range
```

## The defect

`mem_size = 0` is set where the size is **not tracked** (`mark_reg_...`'s
`PTR_TO_MEM` branch, verifier.c:2599; the `bpf_rdonly_cast` void return,
:18784), not where the region is zero bytes. `__check_mem_access` tests
`off >= 0 && (u64)off + size <= mem_size`, so with `mem_size == 0` **every**
access fails, for both the minimum and the maximum pass of
`check_mem_region_access`. The pointer has no region, so there is nothing to
bound against.

## Change

`check_mem_region_access` (verifier.c:7455) returns 0 for
`mem_size == 0 && base_type(reg->type) == PTR_TO_MEM` after the existing
signed-floor test, which needs no size. Kernel `6f62d6e8f`, parent pin in
`910fa216dc` (pushed to `ebpfos/v7.1.8`).

The gap keeps its own guards: the untrusted form's loads are `BPF_PROBE_MEM`
(fault yields zero), and the trusted form reaches this path only from an
access the BTF view already covered. Only those two callers pass through
`__check_mem_access`, both inside this function.

`verifier.o` builds; the pre-existing `class` warning is unchanged.
