# Pipe ring growth resumes an entered sleeping write

**Question.** Does growing a full pipe wake an already sleeping writer,
while a rejected shrink leaves its original wait intact?

**Setup.** A native KVM client uses a two-slot ordinary pipe and one kernel
thread calling real `kernel_write`. The call sleeps either before producing
bytes or after producing two full pages. The client requests a rejected
one-slot shrink, a same-size replacement or four-slot growth. Two progress
states, three paths, one/seven-byte tails, 3/20 ms holds and two repetitions
give 48 cases. The probe observes the actual write wait entry and pipe ring.

**Result.** All 48 corrected cases pass. Growth completes all 16 original
writes without a reader drain. Rejected and same-size requests leave 32 calls
blocked with the same wait entry and function until a read frees a slot.
Every same-size case records one additional voluntary context switch after
resize, consistent with a wake and recheck of the still-full ring. Each
worker enters and returns from `kernel_write` once. All 393,408 read bytes
match, with 48 EOFs and no repeated prefix or history errors. Growth-to-write
return takes 19,150–244,570 ns in this run, without a latency guarantee.

**What it teaches.** A ring change can let an entered call make progress
without restarting it. Successful same-size replacement still has a wakeup
effect, although it creates no space. Linux resumes against live capacity
and buffer state while preserving previously produced bytes.

**Evidence.** [Analysis](analysis.md), [key CSV](measurements.csv),
[runtime lesson](../../../../../archive/lessons/px1-sleeping-pipe-ring-resize.md), and
[updated completion lesson](../../../../../archive/lessons/px1-completion-token-second-wait.md).
Raw: `results/px1-sleeping-pipe-ring-resize-20261010a/` and
`results/px1-sleeping-pipe-ring-resize-20261010b/`, twelve retained gzip files,
42,758 bytes. The adjacent CSV has 56 records, 36,856 bytes. The first guest
failed a probe check after its observer consumed a private completion token;
its original sources and failure are retained. The corrected probe uses a
persistent private completion. Four exact console insertions, including TSC
instability notices, are retained as reversible JSON strings.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/sleeping-pipe-ring-resize \
  --out results/px1-sleeping-pipe-ring-resize-new-run
python3 experiments/proto/archive/process-versions/sleeping-pipe-ring-resize/extract.py \
  --run results/px1-sleeping-pipe-ring-resize-new-run \
  --out experiments/proto/archive/process-versions/sleeping-pipe-ring-resize/new-measurements.csv
```

The existing kernel image is read in place. The probe changes no native pipe
or wait fields and pins no pages. This is native Linux, not BTF migration,
eBPF switching or code retirement. No whole-image batch ran.
Next question: can restoring the old capacity after growth fail because
the resumed writer has already occupied the new slots?
