# Option B over a memory pointer (227 rows)

Census `raw/verified-census-20261117T122029Z`, batches 000-009 (10 of 17).

| Retained text | Rows |
|---|---:|
| `R invalid mem access 'mem_or_null'` | 227 |
| of which the log already prints an option-B line | 61 |

The shape, from `do_getname_kernel` (`fs/namei.c:255`) through the inlined
`strlen` (`lib/string.c:420`):

```
3: (bf) r1 = r8                  ; R1=mem_or_null(id=1,sz=1)
4: (0f) r1 += r7                 ; R1=mem_or_null(id=1,sz=1) R7=0
6: (71) r1 = *(u8 *)(r1 +0)
R1 invalid mem access 'mem_or_null'
```

`strlen`'s `for (sc = s; *sc != '\0'; ++sc)` dereferences its `const char *`
parameter without checking it: the source's own invariant (option B). The
compiler already records that use - 61 of the rows print an option-B line -
but `use_source_invariant` matched `PTR_TO_BTF_ID` only, so a
`PTR_TO_MEM | MEM_RDONLY` parameter was never relaxed.

The BTF pointer and the memory pointer differ in what the pointee carries,
not in whether the source checked the use, so the coordinate match now
applies to both. `PTR_TRUSTED` is added for a BTF pointer as before; a
`PTR_TO_MEM` has no such modifier, so clearing `PTR_MAYBE_NULL` and
`PTR_UNTRUSTED` is the whole change for it.

Top sites among the 227: `string.c:420` 24, `vsprintf.c:659` 12,
`atomic.h:53` 10, `string.c:283` 10, `sysctl.c:585` 8.

Two limits, both outside this rule:

- 16 rows annotate the failing access `file:0`: the compiler emitted no
  line number for the inlined body, and the coordinate (`line << 10 | col`)
  can never equal 0. Those need the compiler to carry the location.
- The guard still excludes managed lifetimes, other address spaces and
  per-cpu/RCU/alloc objects, so only an ordinary memory pointer is relaxed.

Kernel `01ed07e03`, built into `verifier.o` (15:33); redemption needs the
next Native image (job 922).

## Why 246 of the 392 `mem_or_null` rows stay refused

`use_source_invariant` matches a decl-tag coordinate against the **failing
instruction's** `line_col`, and the emitter
(`tools/componentizer/whole_kernel/bpf_codegen.cpp:269`) writes
`(line << 10) | (col & 1023)` for each source use it can place. Two gaps
follow, both measured in this census:

- 17 rows fail at a use whose `getDebugLoc()` has no line, so the emitter
  returns early and the coordinate 0 is never listed. `cap_inode_getsecurity`
  is one: the load is a stack reload at `commoncap.c:0`.
- The rest fail at an instruction that is not the source use the tag names -
  the pointer was spilled and reloaded, and the reload's line differs from
  the tagged one.

So option B's own coordinate is correct; the coverage limit is in which
instruction carries the debug location, on the compiler side.
