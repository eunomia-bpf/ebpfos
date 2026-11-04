# Complete write-table transport, 2026-10-15

**Functions active together: 0.** L1 now accepts the complete table's 842-record
size, instead of returning `E2BIG` above 256 records. Twelve KVM transport
controls pass, including validation of the final record and failed copies.
This establishes metadata delivery, not admission or execution of the 135
scheduler functions. The rebuilt image requires their per-CPU bindings to be
emitted again before the next whole-component load.

Raw evidence is `results/rt-scheduler-transport-20261015-03/`.
[Counts](../../archive/experiments/rt-live/transport-data/counts.csv), [KVM controls](../../archive/experiments/rt-live/transport-data/transport.csv),
[native workloads](../../archive/experiments/rt-live/transport-data/native.csv),
[storage controls](../../archive/experiments/rt-live/transport-data/layout-controls.csv),
[layout refusal](../../archive/experiments/rt-live/transport-data/storage-layout.csv) and
[every selected function](../../archive/experiments/rt-live/transport-data/functions.csv) are committed.
Regenerate with `transport_extract.py --raw
results/rt-scheduler-transport-20261015-03 --selection
results/rt-scheduler-publication-20261015-02/preparation/selection.json.gz
--out archive/experiments/rt-live/transport-data`.

## Loader change and actual KVM results

Kernel `05b8a1dbb6b9f4a0a7fb9b05e3b45e151b4054b0` removes the one-page
component-metadata allocation cap. `bpf_prog_load` computes the copy size
with `check_mul_overflow` and uses the existing `kvmemdup_bpfptr` allocation,
copy and cleanup path. The 842 records require 13,472 bytes. This changes a
metadata resource limit; instruction/state budgets and verifier analyses are
unchanged. Each record still requires a nonzero type, an existing function
index and width 1–8. Field ownership, pointer value, address-space, nullability
and modeled-lifetime checks remain unchanged. Submission still requires
component permission and administrative capability.

The same load-only control binary runs in separate four-CPU KVM guests on the
previous and rebuilt native Linux images. Its two-instruction program never
executes or accesses storage. The deliberately unused declarations test copy
and validation, not source-field write permission.

| Request | Previous kernel | Updated kernel |
|---|---|---|
| 0 / 256 records | load / load | load / load |
| 257 / 842 records | `E2BIG` / `E2BIG` | load / load |
| Final record: zero type, invalid owner, zero or oversized width | `E2BIG` | `EINVAL` |
| Count/pointer mismatch | `EINVAL` | `EINVAL` |
| Unreadable 842-record table | `E2BIG` | `EFAULT` |
| Metadata without component permission | `EPERM` | `EPERM` |

All twelve outcomes match each kernel's interface. The binary expects the
updated interface, so its baseline exit status is intentionally 1; the
extractor checks the baseline's actual errnos against its page cap. An initial
updated-image attempt used an older libbpf archive: nonzero load-option tail
bytes were refused in userspace. Its negative rows carry no kernel-check
credit. The corrected controls use the raw syscall, while retaining the
original failed attempt under `native-control/` and corrected output under
`native-control-02/`.

Both separate native BusyBox workloads exit 0, retain actual TSC before and
after, and produce identical output. These are native/native workload
controls. There is no compiled source differential or per-call timing sample.

## Rebuilding the matching execution image

The old aggregate machine object has no retained constituent syscall object
to replace. The available original native archive still has all 1,046 input
objects, so the image builder replays Linux's saved commands and rebuilds all
321 owners affected by the five changed BPF headers. This includes the native
registration object, rebuilt separately by the relinker; there are 320 explicit
replacement objects. Native registration selection retains the original base
declarations plus the complete linked component's existing native imports and
their declaration metadata. Linux registers iterator kfuncs normally.
This is a native image rebuild, not a whole-image eBPF batch.

The source snapshot is kernel `82f7f089e` with the exact syscall change later
committed as `05b8a1dbb`. Linux's normal LTO, object tooling, BTF preparation,
resolver and boot-image tools build the image. No new KOperation is introduced.
The rebuilt image SHA-256 is
`1e7b550a4476b75d38c22a97a600f6c6182c818b8647bcab0eae54693f945e96`.

The committed PX2 diagnostic linker resolves the retained object's 79
instruction uses through their symbolic metadata. A read-only audit then has
zero ID-binding failures. This is host preparation only: changing descriptor
IDs does not repair storage coordinates, validate a native-call ABI or establish
that the old component is ready to execute.

## Permissions preserve the actual storage boundary

`field_relocate.cpp` translates exact owner/type/offset/width declarations.
Generated storage-wrapper names contain image-local type IDs, so matching
their spelling across images fails. The tool instead requires the real native
VAR identity and equal complete C storage layout, including embedded members,
offsets, widths, array extents, qualifiers and declaration contracts. It
preserves the nominal type and qualifiers at pointer targets. Permission to
write a pointer cell supplies no authority or lifetime proof for its pointee;
unrelated objects reached through that pointer need not share its layout
version. This uses the boundary of the compiler's existing source-object
layout classifier, and is not a call-ABI compatibility check.

The initial full reachable-graph comparison refused `rq` through a distant
`bpf_attach_type` enum extension (60 versus 61 enumerators). That comparison
does not demonstrate a change in `rq`'s own storage. Thirteen host controls
distinguish irrelevant pointee contents from changes to the actual root,
field offsets, array extent, pointer target, qualifiers or contracts. The
same-image control reproduces all 842 original declarations byte-for-byte.

The complete cross-image table still refuses: the containing
`__percpu_layout` is 159,104 bytes in the previous image and 159,040 in the
rebuilt image. Raw `percpu-graph-difference.log.gz` records this actual storage
boundary difference. Neither a nominal match nor descriptor rebinding can
authorize old whole-area coordinates against that changed layout. The tool
validates the entire table before opening its outputs; this refusal creates
no partial table. Earlier prototype tools' incomplete files remain raw
diagnostics and are not load inputs.

The next step is to emit the complete retained 135-function cohort against
this execution image with U's typed-global and symbolic per-CPU binding path,
then regenerate its source write table and load the whole component. The old
cohort's 132 checked bodies on its previous image remain historical evidence;
this round neither withdraws those verdicts nor establishes them on the new
image. No function subset is activated. Whole-set direct binding, caller/context
compatibility, quiescence, rollback and real-call TSC distributions remain open.

Exact source snapshots, binaries, Linux rebuild objects, images and failed
attempts are retained in the verified raw archive. The owned build tree is
deleted after publication; the earlier raw archives remain retained inputs.
