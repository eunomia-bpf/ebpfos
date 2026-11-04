# Returning steps for the real radix lookup

**Question.** Can generic LLVM backedge cuts admit `__radix_tree_lookup` and
execute its complete restart/descent behavior, preserving its answer and both
caller outputs under unchanged stock limits?

**Setup.** Reuse the exact small function retained by the earlier
[height/retry study](../../native-abi/radix-retry-ranking/README.md). The parser's C++ loop
cut carries both loop states; caller output cells follow the spill fields.
Separate native and stock-JIT KVM guests test 320 private path histories, at
depths 1/3/6/11 with up to 65 staged root replacements. Both outputs are enabled.

**Result.** The unsplit reader rejects for an infinite loop after 137 processed
instructions. Primitive and sixteen-call group verify independently. All
640 compiled completions match native answers, parent/slot outputs, 148,976
ordered source events and final fixture contents, with zero errors. Outputs
remain untouched across all 33,228 pending returns. The record uses 248 bytes,
including the two output cells.

| Calls per entry | BPF slots / JIT bytes | Verifier work / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 324 / 1,721 | 519 / 36 | 31,360 |
| 16 | 387 / 2,006 | 567 / 42 | 1,868 |

**What it teaches.** The actual compiler cut handles externally driven
restart work, retaining source PHIs and completion-time output stores. Derive
caller output-cell addresses from the typed record argument rather than
spilling those addresses as scalars. Native history execution uses the real
source with observation hooks; the uninstrumented original also matches all
320 final stable snapshots. This is a finite private-fixture result, with
diagnostic nofault reads. RCU lifetime, SMP publication, typed source pointers,
optional NULL output arguments and compiled re-entry remain open.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native controls](native.csv), [preparation and run](attempts.csv).
Raw: `results/proto-radix-lookup-verified-steps-20261012-01/`. Earlier
`20261011-01/` and `-02/` retain the missing prepared module and inspection of
the saved unit; neither runs a guest. All raw is compressed. Canonical
IR/BTF and images are not copied; no whole-image batch or product edit runs.

```sh
python3 experiments/proto/archive/loops/radix-lookup-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/radix-lookup-verified-steps/extract.py --raw results/<fresh-run>
```

The retained selected unit, existing image and libbpf paths are in `run.py`.
C++ transforms LLVM and uses libbpf; C is diagnostic fixture code. Python
only orchestrates guests and extracts tables.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
