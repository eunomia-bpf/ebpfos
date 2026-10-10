# A packet-mode flag change does not establish a pipe message boundary

The [native KVM prototype](../../experiments/proto/packet-mode-existing-buffer/README.md)
changed the writer's `O_DIRECT` flag between two actual pipe writes. In all
16 ordinary-to-packet cases whose old buffer had room, the target write
merged into that ordinary buffer. Eight full-page controls forced allocation
of a new packet buffer. In all 24 packet-to-ordinary cases, the existing
packet stayed queued and the new write allocated a separate ordinary buffer.
Both unchanged modes and actual reads were checked in 96 cases.

Linux's merge path consults the existing buffer's `PIPE_BUF_FLAG_CAN_MERGE`,
not the writer's current packet flag. Only allocation assigns new flags from
current file state. Reads also consult buffer flags: enabling packet mode
still allowed a large read to cross both writes, while disabling it left an
old packet boundary in force. Even an old ordinary full page followed by a
new packet can be returned together by one sufficiently large read.

Queued buffer flags embody earlier decisions and affect subsequent writes
and reads. A migration or wait restart that preserves only current file flags
and bytes can change Linux behavior. Those old decisions must survive along
with retained data; the current mode is insufficient to classify the queue.

The [analysis and adjacent CSV](../../experiments/proto/packet-mode-existing-buffer/analysis.md)
cover `results/px1-packet-mode-existing-buffer-20261010a/`, with 28,995 bytes of
key data and retained compressed raw. Every target byte was retained, while
short reads discarded 32,808 bytes from old packet seeds. This bounded native
experiment does not establish compiled replacement, reclamation, generated
migration or verifier admission. Native flag-update timings are not component
switch timings.
