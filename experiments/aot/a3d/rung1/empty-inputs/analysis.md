# Missing and explicitly empty compiler results

## Question

Can AOT preparation distinguish a missing compiler result from an explicitly
empty completed result, including a source batch whose backend refuses every
body, while retaining ordinary native behavior?

## Setup

The configured rung1 source producer is active at `/var/tmp/IMAGE/matched-compiled`.
It has not yet written `compilation.json` and has no legacy `rows` directory.
The existing packager tries its legacy directory fallback. Its glob silently
returns an empty set for the absent directory, then the shared CSV writer
indexes the absent first row. The direct reproduction raises `IndexError`;
it does **not** publish an empty export plan. An initial hypothesis that it
published such a plan was not confirmed and is not claimed here.

The same indexing bug also prevents valid explicit empty results, including
the packager's existing all-backend-refused path. The shared writer now accepts
an optional declared schema and formats empty rows. Census packaging and
re-emission share their preparation schema and use that writer; re-emission's
separate empty-table branch is removed. The legacy reader iterates its required
directory, so missing results raise the ordinary file error. No function is
screened and no compiler or JIT decision is replaced.

Focused units cover missing results, completed empty source and legacy inputs,
synthetic backend-refusal receipts, stale chunk retirement and unchanged
nonempty compilation/packaging. The actual active producer is retried only
for the missing-result diagnostic, without changing or compiling its inputs.

For the execution control, an explicit empty completed source fixture prepares
an empty export plan. The existing manifest and normal Kbuild link use the
retained rung1 native object in the sole IMAGE build directory. Native inputs
are hard-linked into the separate fixture directory; the canonical startup
AOT image is preserved. The retained Linux 7.1.8 source and pahole tool are the
same as the current rung1 cohort, not a clean pinned source claim. Separate
native and empty-plan identity-image KVM boots run the existing BusyBox and
virtio workloads, comparing stdout and stderr.

## Results

| Case | Result |
| --- | --- |
| Actual unfinished source before | Unrelated first-row IndexError |
| Missing result after | FileNotFoundError; no empty export published |
| Explicitly empty source and legacy results | Header-only table and empty plan prepared |
| Synthetic backend-refusal receipts | Accepted as backend failures; ordinary pipeline bugs still fail |
| Empty result replacing chunked table | Earlier chunks retired; empty table reads correctly |
| Existing nonempty source packaging | Real compiler input and BPF object control passes |
| Empty replacement-plan image | Normal Kbuild link completes |
| Native versus identity KVM | BusyBox and virtio match on both streams |

## Limits

Backend-refusal receipts in the focused unit are synthetic; this control
claims no new real backend refusal or verifier/JIT decision. KVM exercises
an empty replacement plan and therefore native execution. It supplies no
compiled-body execution evidence and does not complete rung1. The actual
complete-source producer continues unchanged. MEASURE owns coverage results.

## Conclusion

The shared metadata writer handles empty results without a special pipeline.
Missing source results remain missing input, while explicitly empty completed
results preserve native identity behavior through the existing link and KVM
boot path. Full-source rung1 export and boot remain open.
