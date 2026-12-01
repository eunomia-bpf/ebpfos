# Case study 5: the untrusted container's verified kernel view

Question ([docs/case-studies.md](../../../docs/case-studies.md) §5): a container
whose processes may only execute kernel functions the verifier proved memory
safe, while trusted services on the same machine keep the full kernel
(io_uring included). The case's own claim is *not* "the whole kernel is
verified"; it is **the functions a service's real path reaches are verified,
and that share is measured on the paths a service actually walks**.

The risk the case itself states: "the view's function depends on the verified
share of the paths common services walk; measure that share and the classes of
the gap first". This record is that measurement. It is the first number the
case needs, and it is not the whole-image share.

## Setup

- Image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`,
  153,146,536 B, kernel `28a07c914`, read 2026-11-18.
- Verdicts: census 950, `raw/verified-census-20261118T040227Z`, 17 batches at
  the frozen settings (6144 MiB / 4 load jobs / 60 CPU-s / batch 2048).
  Whole image: **21,369 of 31,693 = 67.4 % verified**
  ([record](../../verifier/2026-11-08-raise-verified/census-950-final-20261118.md)).
- Call graph: `objdump -d` over the image's `.text`, 20,536 functions with
  outgoing calls and 69,487 edges, joined to the census by definition name
  after stripping `.isra.N` / `.constprop.N` / `.cold.N` / `.llvm.N`, the same
  normalisation the census's own names use.
- Every path is the transitive closure of one real syscall-side entry, not a
  function list: `ovl_read_iter`, `ovl_write_iter`, `ovl_fsync`, `ovl_mmap`,
  `ovl_lookup`, `ovl_permission`, `ovl_copy_up`, `ovl_copy_up_flags`,
  `ovl_copy_up_start`.

The closure includes functions outside overlayfs that those entries call
(page cache, VFS, locking, the allocator), because those are exactly the
functions the untrusted view would have to cover.

## Result

| Path from a real entry | Reachable | Census covers | Verified | Share |
|---|---:|---:|---:|---:|
| read / write / fsync / mmap | 2,185 | 2,027 | 1,220 | **60.2 %** |
| copy-up (`ovl_copy_up*`) | 1,697 | 1,535 | 921 | **60.0 %** |
| lookup / permission | 1,355 | 1,230 | 732 | **59.5 %** |
| all of the above (union) | 2,424 | 2,237 | 1,371 | **61.3 %** |
| whole image, for comparison | 31,693 | 31,693 | 21,369 | 67.4 % |

**The paths a real service walks are worse than the image average, by 6-8
points.** A container's I/O path is 60 %, not 67 %. That is the honest number
for the case, and it is the one the design's risk paragraph predicted the case
would need.

`Census covers` excludes 187 reachable functions with no census row at all
(compiler-generated helpers and assembly entries, excluded from the
denominator by `docs/measurement.md`'s definition rule), so every share is
computed over the definitions the number is defined on.

## Where the 866 refusals on these paths sit

Union of the three paths, each refused definition counted once by its own
terminating diagnostic:

| Rows | Status | Class |
|---:|---|---|
| 98 | incomplete | `load worker ended during this load (signal 9)` — guest OOM, not a verdict |
| 94 | rejected | `R# invalid mem access 'scalar'` |
| 69 | rejected | `invalid access to memory, mem_size=N off=N size=N` |
| 62 | rejected | `R# invalid mem access 'untrusted_ptr_or_null_'` |
| 59 | rejected | `program of this type cannot use helper bpf_unspec#N` |
| 37 | rejected | `same insn cannot be used with different pointers (scalar vs untrusted_)` |
| 26 | rejected | `R# is ptr_list_head invalid negative access: off=-N` |
| 26 | rejected | `R# invalid mem access 'ptr_or_null_'` |
| 22 | budget_exceeded | `load CPU budget exceeded: 60 seconds` |
| 19 | rejected | `R# invalid mem access 'trusted_ptr_or_null_'` |
| 17 | rejected | `value -N makes trusted_ptr_ pointer be out of bounds` |
| 13 | rejected | `R# max value is outside of the allowed memory range` |

Two of these are already diagnosed in this workstream and are next in the class
order: the `untrusted_ptr_or_null_` shape (the 608-row image-wide family that
grew +48 in census 950) and the address-mark gap that `rb_erase` shows
(`r5 = *(u64 *)(r1+0)` reads an `unsigned long` field inside a field view, so
`outside_field_view` and `probe_read` are both false and the word takes no
address mark). Measured on census 950: **327 of its 1,435 `invalid mem access
'scalar'` rows** have exactly that load-defined base (another 738 are a plain
`rX = rY` copy of such a value). Neither is a case-study change; both raise
this case's number through the same generic rules.

The 98 `signal 9` rows are the ±86-row guest-OOM noise the census record
states: at frozen settings they move between runs, so they are counted as
not verified, never as a verdict.

## What this record does and does not claim

- It measures the **verified share of the paths**, which is the case's own
  risk item. It does not claim a container ran unprivileged, that a CVE exploit
  was blocked, or any performance ratio: those need the guest arms below, and
  the deadline for their first runs is 2026-11-20 12:00 UTC.
- The call graph is static (`objdump` call targets). An indirect call whose
  target set does not close is not walked, so a path's true reach can be
  larger; the share would then be measured on a superset, not a subset — the
  direction of the error is stated here rather than assumed away.

## Next: the guest arms this plan needs

Each arm one boot of the AOT isolation image in KVM, following
[case study 1](../case1-per-process-config/plan.md)'s runner rather than a
second harness:

1. `native` — Native kernel, no view: a CVE-2023-0386 (overlayfs copy-up,
   uid/gid not transferred) copy-up sequence on the untrusted side surfaces the
   file with the wrong owner; this is the positive control that the attack
   works on the unmodified kernel.
2. `verified-view` — the same sequence with only verified bodies bound to the
   untrusted container's cgroup. Expected: the exploit's outcome changes
   because one body on the path is the verified version. The measured variable
   is the copy-up path's verified share, which is the 60.0 % above.
3. `trusted-service` — PostgreSQL or nginx on the same machine, untouched by
   the rule: its throughput must stay at the native value, which is the case's
   "trusted processes keep the full kernel" clause.

The arms' pass criterion is per definition, not per impression: a wrong-owner
file in arm 1 and not in arm 2, and the trusted service's throughput within
its own measured variance of arm 1.
## Reproducing this table

`python3 -m experiments.case5-verified-view.paths` — `--vmlinux` the image,
`--census` the census directory, `--root` each entry (repeatable), `--out` the
per-function table. The tool is the one used for the numbers above; the graph
it retains (`<out>.graph.json`) lets a later run skip the 15-second
disassembly and compare a new census against the same edges.
