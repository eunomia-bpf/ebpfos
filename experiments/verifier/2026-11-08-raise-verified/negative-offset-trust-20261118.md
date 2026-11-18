# The negative-offset family: 1,002 rows, and who each one waits for

Census 934's `R<n> is ptr_<t> invalid negative access: off=<n>` family is
**1,002 rows** by exact diagnostic text. The 2026-11-17 19:55 change
(`51e0ffc78`) was meant to admit the fault-guarded ones; the replay on 9472
showed it reached none of the ones the census reports, and this record says
which rows each condition actually covers.

## The family splits three ways

Split by whether the log carries `relies on verifier option B` and by the
access type of the rejecting instruction:

| | reads | writes |
|---|---:|---:|
| carries option B | **858** | 25 |
| no option-B line | 112 | 7 |

## Why 883 rows failed the guard, mechanically

`check_mem_access()` samples `bool probe_read = reg->type & PTR_UNTRUSTED;`
(verifier.c:9913) and then calls `use_source_invariant(env, reg)`
(verifier.c:9916). That function, when a component's source-use coordinate
matches, does:

```c
reg->type &= ~(PTR_MAYBE_NULL | PTR_UNTRUSTED);
if (base_type(reg->type) == PTR_TO_BTF_ID)
        reg->type |= PTR_TRUSTED;
```

So by the time `check_ptr_to_btf_access()` tests `reg->type & PTR_UNTRUSTED`
for a negative `off`, the bit is gone for exactly the programs that carry the
option-B line — 883 of 1,002. The guard was true for nobody it was written
for. `verbose()` prints the type after the rewrite too, which is why the
family prints a bare `ptr_<t>` and never `untrusted_<t>`.

## The fix and its exact coverage

`cdda6bfb9` tests `probe_read || (reg->type & PTR_UNTRUSTED)` — the
access-time fact, the same disjunction option A uses 60 lines below
(verifier.c:9437). Coverage:

| rows | reachable now | why |
|---:|---|---|
| 858 | **yes** | option B stripped the bit; `probe_read` kept it |
| 112 | 44 | `untrusted_` at the load and no option-B line; the other 68 are `trusted_`/plain |
| 25 | no | a **write**; `atype != BPF_READ` still refuses, by design |
| 7 | no | a write without option B |

So the change can move up to **902** rows; the census measures how many.

## Two things this does *not* claim

- A trusted pointer's negative displacement stays a refusal. `PTR_TRUSTED`
  means the read is not fault-guarded, so a negative offset from one really
  is an out-of-object read until the BTF walk says otherwise.
- A write stays a refusal regardless of trust: there is no fault-handled
  store, and Native stored through the same address, so admitting one would
  need a different argument than this one.
