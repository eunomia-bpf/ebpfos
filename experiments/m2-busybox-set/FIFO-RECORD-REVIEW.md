# FIFO record and backing-extent review — 2026-10-07

**98/21,462 configured-image functions confirmed closure-complete (0.4566%),
in checked private caller contexts.** Six new roots are `__kfifo_in_r`,
`__kfifo_out_r`, `__kfifo_out_peek_r`, `__kfifo_len_r`, `__kfifo_skip_r`
and their shared compiled `kfifo_out_copy_r`. The constructor is repeated.
A distinct tighter byte-FIFO selection repeats four previously admitted
roots. Totals:52 selections/81,984 separate native/BPF pairs/zero differences.
These six new roots are outside the BusyBox trace. Complete subsystem,
concurrent migration-and-back and two-view KVM tests remain zero.

## Source and admission

Frozen U commits767bb03b and31cbc5ac provide the unchanged selected Linux
bodies from the saved canonical IR/BTF. The C++ LLVM pipeline, committed
drivers and generated type declarations replay source, closure, final and
native-oracle IR, generated header and the entire ELF byte-for-byte. Shared
uncommitted source edits are excluded by the recorded frozen sources and a
VFS overlay. The constructor has51 ordinary inlined source instructions;
debug scopes alone earn no credit: the full replay connects those instructions
to the source extraction and the loaded object. Every other record root,
including the shared copy helper, remains in the same admitted program.

| Selection | Private backing | Stock analyzed instructions | Max / total / peak states | New roots |
| --- | ---: | ---: | --- | ---: |
| Byte FIFO, capacities8/16, byte elements | 32 bytes | 25,093 | 7 / 943 / 189 | 0 |
| Record FIFO, capacities8/16, headers1/2 bytes | 64 bytes | 39,939 | 9 / 1,328 / 282 | 6 |

Both exact objects pass fresh four-vCPU KVM admission on canonical Linux
`2d3e88d9f`, image hash`b068d04e…`, stock verifier hash`54413fe4…`, unchanged
1,000,000-instruction limit. Differential execution is the recorded separate
four-vCPU native/BPF runs on U's identified Linux7.1.8+#9 image
`171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`;
no new differential execution on the canonical image is claimed here.

The first byte-FIFO replay mis-mapped an absolute report path and failed to
write an oracle field-contract report. Its command and diagnostic are retained.
Correcting that orchestration path and resuming reproduces all artifacts;
this error is not a product compiler attempt or verifier rejection.

## Independent state review

Each selection has1,024 pairs, with all51,200 reported values checked per
arm, including intermediate cursors, complete active backing/output bytes,
unchanged input, inactive backing tails and guards. The byte model is a
logical byte queue; absent tail words of the smaller32-byte allocation must
report zero, without inventing storage beyond that allocation.

The record model is a deque of whole payloads plus a physical ring, independent
of the producer's array implementation. Occupancy is the sum of header and
payload lengths. A zero-length record occupies a header and is distinct from
an empty FIFO. A truncated consuming read copies the requested prefix but
advances past the entire record; peek leaves it intact and skip consumes it.

| Record operation / corner case | Observations per arm |
| --- | ---: |
| Accepted / rejected puts | 1,388 / 660 |
| Zero-length records | 126 |
| Wrapped puts / wrapped headers | 261 / 18 |
| Consuming / truncated consuming reads | 694 / 277 |
| Peeks / truncated peeks | 694 / 289 |
| Skips / wrapped copies | 694 / 127 |

Tests reject incorrect truncated-read cursor advancement, an empty-record
interpretation, a missing header bank and invented smaller-backing tail data.
The5 new controls,4 existing byte-FIFO controls and29 existing closure/graph/
milestone accounting tests pass (38 total). These host checks validate the
report; they are not execution or general refinement proofs.

## Retained failures and limits

The old32-byte caller object rejects at value_size112/off112/size1 after1,968
instructions (states4/69/56). The finite16-byte prototype still rejects at
value_size96/off96/size1 after1,835 instructions (states4/65/52), including
a fresh canonical four-vCPU reload. Both report `R9 max value is outside of
the allowed memory range`. Their distinct object hashes add two historical
load controls, bringing the total to34; no BPF case executes for either.
Eleven distinct compiler attempts remain unchanged. Controls are caller
contexts, not whole-function verdicts.

Admission depends on source-created descriptors, finite caller scalar facts
and nonaliasing borrowed buffers. It does not prove independently admitted
consumers, arbitrary extents/element sizes, allocation, ownership transfer,
general storage lifetime, shared synchronization, fault handling or concurrent
records. No blanket FIFO idiom coverage follows. Native-effect callees remain
compiled closure dependencies. Conditional closure coverage and candidate
envelopes are recomputed in [IDIOMS.md](IDIOMS.md) and [MILESTONE.md](MILESTONE.md).

Raw:`results/m2-fifo-record-round-20261007.tar.gz`: frozen C++/drivers,
selected source/closure/final/oracle units and exact objects, replay identities
and failures, native/BPF output, independent numeric checks, fresh canonical
admissions/control and report inputs. Whole kernel IR and guest images remain
under `/workspaces/canonical/20261006-2d3e88d9f/`. Every archived payload is
read back before deleting this lane's expanded results and replay build.
