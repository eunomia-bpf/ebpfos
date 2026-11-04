# Packet mode and an existing pipe buffer

**Question.** When an ordinary Linux pipe buffer has room, does enabling packet
mode make the next write a new packet, or merge it into that old buffer?

**Setup.** A C++ client in a native four-CPU KVM guest writes a one-byte,
seven-byte or full-page seed to an actual pipe, changes the writer's
`O_DIRECT` flag with `fcntl(F_SETFL)`, then writes `A` or `ABCDEFG`. The pipe
has two-page capacity. A small native module observes buffers under the pipe
mutex. A one-byte or 8192-byte first read, followed by complete draining,
checks byte history. Both unchanged modes and both change directions, two
tail sizes and two repetitions give 96 cases. Neither write waits for pipe space or restarts.

**Result.** All 16 ordinary-to-packet cases with room in the seed buffer merged
the target write into that ordinary buffer. The eight full-page controls in
that direction allocated a separate packet buffer. All 24 packet-to-ordinary
cases preserved the existing packet and allocated a separate ordinary
buffer. Actual reads verified the entire returned history: a large read
crossed both writes after ordinary-to-packet changes, while an existing
packet stopped the first read after packet mode was disabled. Every target
byte was retained; short reads discarded 32,808 seed bytes from old packets.
The native flag-changing syscall took 290–740 ns in the 48 changed cases;
this is not component replacement latency.

**What it teaches.** Current file flags do not describe all queued bytes. Old
buffer flags decide whether a later write merges and whether a read stops or
discards data. A mode change is not a message boundary. Migration and wait
resumption must preserve queued buffer state alongside current object flags.

**Evidence.** [Analysis](analysis.md), [small key data](measurements.csv), and
[lesson](../../../../../archive/lessons/px1-packet-mode-existing-buffer.md). Raw:
`results/px1-packet-mode-existing-buffer-20261010a/` (five compressed files,
23,572 bytes, retained). The CSV has 101 records and is 28,995 bytes. This
native semantic experiment does not demonstrate compiled eBPF replacement or
stock-verifier admission. No whole-image batch ran.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/packet-mode-existing-buffer \
  --out results/px1-packet-mode-existing-buffer-new-run
python3 experiments/proto/archive/process-versions/packet-mode-existing-buffer/extract.py \
  --run results/px1-packet-mode-existing-buffer-new-run \
  --out experiments/proto/archive/process-versions/packet-mode-existing-buffer/new-measurements.csv
```

The existing small runner uses the kernel image in place. The extractor
rejoins only two exact observed console insertions; retain and analyze any
different interleaving before adapting it.

Next question: does transferring a file page into an ordinary pipe with
`splice()` change whether a later write can merge into its buffer?
