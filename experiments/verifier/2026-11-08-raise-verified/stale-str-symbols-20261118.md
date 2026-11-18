# The `.str.N` rows are a stale preparation, and they are 9,810 units wide

Census 950 reported 18 functions whose verification stopped at
`ldimm64 failed to find the address for kernel symbol '.str.<n>.<id>'`, plus
2 other `load_infrastructure` rows (20 total). Four of those 18 had been
verified by an earlier census. This record says what they are and how far the
defect reaches.

## What the name is

A lowered unit names a kernel string literal `.str.<stream>.<id>`: `<id>`
identifies the literal and is stable across links, `<stream>` is the string
section's index in the module the literal was emitted into, and it changes
when the link changes. `check_ld_imm` resolves the whole name through
`kallsyms_lookup_name`, so a name whose stream index no longer matches the
image is simply absent:

```
units/0_1502/lowered.bc   .str.97.10450      <- lowered 2026-11-17 08:36
inputs/linked-ir.bc        .str.95.10450      <- linked 2026-11-18 02:26
inputs/native.vmlinux      .str.95.10450      <- linked 2026-11-18 02:28
```

The unit's source did not change (it is byte-identical to `src/0_1502.bc`);
the link did.

## How wide

Every `.str.<stream>.<id>` name in every `units/*/lowered.bc` checked against
the symbol table of the image the census loads:

| | |
|---|---:|
| units with a `lowered.bc` | 33,461 |
| distinct `.str` names they reference | 53,116 |
| names that resolve in the image | 16,155 |
| names absent from the image | **36,961** |
| **units holding at least one absent name** | **9,810** |
| `lowered.bc` newer than `linked-ir.bc` (02:26) | 0 |

The most frequent absent names are shared literals across many units:
`.str.4.23159` 3,441 times, `.str.606.32604` 3,298, `.str.1.24722` 1,006.

No name is in `linked-ir.bc` but missing from the image (0), so the image and
the linked IR agree; only the units disagree with both. The units are stale as
one corpus, not in patches.

## Why only 18 rows show it

Verification stops at its first failure. A function with an absent `.str`
name usually fails earlier on something else, so the string never resolves and
the row is counted under the earlier class. The 18 rows are the functions
that got far enough for the name to be the first failure. As the earlier
classes are fixed, more of the 9,810 units' functions will stop here, so this
is a **future blocker, not 18 rows**.

It also means the 18 rows are not a verifier gap: no rule changed them, and
four of them were verified before the relink.

Of census 950's 31,693 objects, **9,192 belong to a unit holding an absent
name** (5,136 verified, 3,289 rejected, 595 incomplete, 154 budget, 18
load_infrastructure). Those verdicts are not wrong today - a name that is
never reached changes nothing - but they were measured on a unit whose string
index no longer matches the image, so any verdict that did depend on a literal
is not reproducible against the current link.

## The repair

Re-lower the units against the current link (`make -f tools/aot/tree.mk
T=<tree> verified-lower`), which is the pipeline's own step and rebuilds only
what its rules select. Nothing in the verifier should be relaxed to accept a
name the image does not have.

Measured, because the obvious "match the id alone" idea looks safe and is not
proven here: in this image each `<id>` occurs under exactly one stream
(14,972 ids, 1,213 streams, 0 ids in more than one stream). So on *this*
image an id-only lookup would resolve to the right literal for every absent
name. That is a property of this link, not of the scheme — the id is a
per-module index, and two modules' literals may share one. Re-lowering needs
no such assumption and is what the pipeline already does.

Until the units are re-lowered, every census number is measured on this stale
corpus, and the `.str` rows must be read as preparation, not as refusals.