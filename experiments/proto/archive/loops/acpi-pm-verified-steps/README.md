# Returning steps for the PM-timer retry

**Question.** Can a generic loop cut admit the CPU part of Linux's actual
`acpi_pm_read_verified`, preserving its three ordered timer samples, retry
predicate and middle-sample result, with verifier limits unchanged?

**Setup.** Select this one leaf from durable canonical Linux IR and reuse the
parser prototype's C++ backedge cut. LLVM decodes its three native `IN32rr`
sites. A separate native KVM guest runs the original leaf and an observation
clone against QEMU's PM timer, recording 128 sample streams. Another 846
scripted streams cover sample orderings, ties, 24-bit wraparound, discarded
upper bits and 0–1,024 retries. A separate stock-JIT guest replays those
inputs through the compiled source branches. No whole-image run.

**Result.** Unsplit rejects: `infinite loop detected at insn 8`. Both returning
forms admit and pass all 1,948 comparisons, zero errors. Each preserves
202,128 port-sample requests and 202,128 port-global reads. An 88-byte record
keeps its result untouched through 70,470 pending returns combined.

| Calls per entry | BPF slots | JIT bytes | Processed instructions | Pending returns |
|---:|---:|---:|---:|---:|
| 1 | 162 | 822 | 196 | 66,402 |
| 16 | 225 | 1,107 | 271 | 4,068 |

The step verifies independently in both forms; the group does too. The
processed-instruction limit remains 1,000,000. An earlier successful run
inherited hidden visibility and checked the step inside callers. Restoring
public visibility leaves the emitted instructions unchanged and reduces the
group's verifier work from 2,060 to 271.

**What it teaches.** Cut after all three source reads and the retry decision;
resume with a fresh triple. A compiler cannot recover a finite retry bound
from this source. Recorded device inputs make the comparison reproducible,
but this admits the CPU algorithm with a sample provider. Live port execution
by BPF, port authority, timing and compiled same-CPU re-entry remain open.
The uninstrumented native baseline reads at different times; its value
is retained, not claimed equal to the recorded middle sample.

See [analysis](analysis.md), [measurements](measurements.csv),
[comparisons](cases.csv), [native results](native.csv),
[earlier caller-checked run](private-step.csv), [port instructions](port-sites.csv),
[hardware setup](hardware.csv) and [attempts](attempts.csv).
Compressed raw: `results/proto-acpi-pm-verified-steps-20261012-01/`, `-02/`
and `-03/`. The first controller build fails before any guest runs.

```sh
python3 experiments/proto/archive/loops/acpi-pm-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/acpi-pm-verified-steps/extract.py \
  --raw results/proto-acpi-pm-verified-steps-20261012-03 \
  --attempt results/proto-acpi-pm-verified-steps-20261012-01 \
  --attempt results/proto-acpi-pm-verified-steps-20261012-02
```

## Compiler shape for U

The [exact shared cut, state and resumption description](../../../../../archive/experiments/proto/archive/loops/integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
