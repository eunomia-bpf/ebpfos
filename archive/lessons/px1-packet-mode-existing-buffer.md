# A packet-mode flag change does not establish a pipe message boundary

Changing the writer's current pipe mode does not reclassify already queued
buffers. A compiler runtime or component migration that reconstructs the queue
from bytes and current file flags can therefore change later writes and reads.

## What happened

On 2026-10-10 [79b470da1](https://github.com/eunomia-bpf/ebpfos/commit/79b470da1840baccc997412ba9b0495bf22a6102)
published the [native KVM prototype](../../experiments/proto/archive/process-versions/packet-mode-existing-buffer/README.md), which
changed the writer's `O_DIRECT` flag between two actual pipe writes. In all
16 ordinary-to-packet cases whose old buffer had room, the target write
merged into that ordinary buffer. Eight full-page controls forced allocation
of a new packet buffer. In all 24 packet-to-ordinary cases, the existing
packet stayed queued and the new write allocated a separate ordinary buffer.
Both unchanged modes and actual reads were checked in 96 cases.

## Root cause

Linux's merge path consults the existing buffer's `PIPE_BUF_FLAG_CAN_MERGE`,
not the writer's current packet flag. Only allocation assigns new flags from
current file state. Reads also consult buffer flags: enabling packet mode
still allowed a large read to cross both writes, while disabling it left an
old packet boundary in force. Even an old ordinary full page followed by a
new packet can be returned together by one sufficiently large read.

## Options and trade-offs

Reclassifying every queued buffer from the current mode is simple but changes
the measured Linux histories. Draining before changing mode would introduce a
different protocol, with extra waiting and potentially different observable
results. Retaining each buffer's flags, lengths, bytes and ownership preserves
earlier decisions at migration and typed-storage effort. A runtime that keeps
the existing objects can avoid rebuilding this state, but must still establish
their lifetime across replacement. Those migration choices are inferred, not
tested replacements. No BPF program loaded here, so stock memory and lifetime
checks remain separate obligations. Native flag updates measured 290–740 ns;
target writes include copying, allocation and scheduling, including a 29,420 ns
outlier. Neither establishes migration cost. [Native analysis and CSV](../../experiments/proto/archive/process-versions/packet-mode-existing-buffer/analysis.md).

## Decision and rule location

Queued buffer flags embody earlier decisions and affect subsequent writes
and reads. A migration or wait restart that preserves only current file flags
and bytes can change Linux behavior. Those old decisions must survive along
with retained data; the current mode is insufficient to classify the queue.

The [analysis and adjacent CSV](../../experiments/proto/archive/process-versions/packet-mode-existing-buffer/analysis.md)
cover `results/px1-packet-mode-existing-buffer-20261010a/`, with 28,995 bytes of
key data and retained compressed raw. Every target byte was retained, while
short reads discarded 32,808 bytes from old packet seeds. This bounded native
experiment does not establish compiled replacement, reclamation, generated
migration or verifier admission. Native flag-update timings are not component
switch timings.

[Design Components and Execution](../../docs/design.md) own data fields, live state and
continuations; the compiled implementation must preserve the actual Linux
queue decisions. This prototype adds no product migration rule or verifier
exception. [Source and observed histories](../../experiments/proto/archive/process-versions/packet-mode-existing-buffer/analysis.md).

## Notice it early

Test mode changes with both spare-capacity and full-page ordinary buffers and
with old packet buffers. Compare returned bytes, removed bytes, remaining
flags and EOF separately; short packet reads discard bytes they do not return.
[All 96 cases](../../experiments/proto/archive/process-versions/packet-mode-existing-buffer/measurements.csv).

## Related lessons

[Sleeping writes and live packet mode](px1-sleeping-pipe-packet-mode.md),
[sleeping pipe views](px1-sleeping-pipe-views.md),
[store events versus final values](store-event-versus-final-value.md),
[interleaved serial records](interleaved-serial-records.md).
