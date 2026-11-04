# A pipe can retain shared file storage and methods after the file closes

A queued pipe buffer can retain a live shared page and its stored methods
after the source file closes. Preserving only bytes or current file flags
loses both future source mutations and the references relevant to retirement.

## What happened

On 2026-10-10 [9f1b1717c](https://github.com/eunomia-bpf/ebpfos/commit/9f1b1717c70fb03f3b72693a472b543a92b9b8c7)
published the [native KVM prototype](../../experiments/proto/archive/process-versions/spliced-pipe-page-ownership/README.md), which
compared ordinary writes with file-to-pipe `splice`. All 48 spliced seeds
retained the actual source page and never merged with a later ordinary write,
even for a one-byte seed. Copy controls used independent pages and merged in
all 32 cases with room. Both pipe endpoints stayed in ordinary mode.

The spliced buffer had flags 0, a retained file offset and a different
operations table from the later anonymous buffer. Flags 0 describe an
ordinary stream buffer that cannot merge. All 24 changes to a spliced source's
first byte appeared in pipe reads; copied queue bytes remained unchanged.
Queued data therefore included live shared storage, rather than only a
snapshot of its byte values.

In all 24 spliced cases that closed the source before reading, the first
page's file-cache mapping disappeared while its queued data and stored
confirm/release methods remained. Reads still returned every queued byte.
The module dropped its temporary source-file and folio references before
close; they did not extend the measured lifetime.

GCC/G++ 13.3.0 native code ran in four-vCPU/512-MiB KVM on Linux
7.1.8-b809cfaaf37b-dirty #63 with QEMU 8.2.2 and GNU ld 2.42.
No BPF compiler, verifier or JIT ran. [Actual setup and scope](../../experiments/proto/archive/process-versions/spliced-pipe-page-ownership/analysis.md).

## Root cause

The splice path retains the source folio, offset, length and page-cache
operations in the pipe buffer; consumption later confirms/releases that page.
The held queue reference survives removal of the source cache mapping.
Copy controls instead retain independent anonymous pages. These are observed
state differences supported by the source walkthrough, not a general
reference-count or eventual-reclamation proof.
[Source paths and measurements](../../experiments/proto/archive/process-versions/spliced-pipe-page-ownership/analysis.md).

## Options and trade-offs

Copying all queued bytes simplifies migration but suppresses later mutations
of the shared source. Treating every ordinary buffer as mergeable can change
shared file data. Retaining the actual page, metadata and operations preserves
sharing at ownership/lifetime-analysis effort. Draining before migration may
delay replacement and changes the protocol; source close alone is insufficient
quiescence. These replacement choices are inferred, not executed controls.
The design's typed fields and effect ledger must describe live references;
stock pointer checks and Linux reference discipline still apply to compiled
code. Syscall timings include guest scheduling, and copy timings omit the
source read: no fair full copy/splice comparison or replacement latency is
measured. [Native timing and limits](../../experiments/proto/archive/process-versions/spliced-pipe-page-ownership/analysis.md).

## Decision and rule location

Migration must preserve sharing and the decisions in buffer metadata.
Turning a shared buffer into an independent byte copy can suppress later
source changes; treating every ordinary buffer as mergeable can alter shared
file storage. Retirement must follow queued page and operation references:
closing the original file does not remove all objects that can still use
those methods. This experiment retained native code and did not execute a
migration or unload an old implementation.

[Analysis and the adjacent 41,952-byte CSV](../../experiments/proto/archive/process-versions/spliced-pipe-page-ownership/analysis.md)
cover `results/px1-spliced-pipe-page-ownership-20261010a/`, with retained
compressed raw. There are 96 cases, 480 actual buffer snapshots, 131,712
returned bytes and zero byte loss. These bounded native observations do not
prove general reclamation, compiled replacement or stock-verifier admission.

[Design Components, Safety and Per-process kernels](../../docs/design.md) own
typed shared data, operation bindings and retirement. The native control
publishes no migration implementation or new verifier rule.

## Notice it early

Compare the actual queued page with the source page before dropping diagnostic
references. Mutate the source, close its last descriptor, then inspect queued
methods and read every byte. Include copied and full-page controls; a valid
final byte count cannot establish page independence or code quiescence.
[All cases and snapshots](../../experiments/proto/archive/process-versions/spliced-pipe-page-ownership/measurements.csv).

## Related lessons

[Old buffer modes](px1-packet-mode-existing-buffer.md),
[sleeping pipe views](px1-sleeping-pipe-views.md),
[queued descriptor ownership](scm-rights-lifetimes.md#px1-scm-rights-queued-file),
[store events versus final values](store-event-versus-final-value.md).
