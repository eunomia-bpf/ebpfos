# One ELF helper became separate JIT text for each entry

**Question:** Does a common ELF helper share executable text across
separately loaded entry programs, or only within one loaded program?
[Previous control](../../loops/loop-shared-body-reuse/analysis.md) measured reuse
among several callers within one program.

**Setup:** One ELF object defines one global noinline sixteen-step helper,
eight distinct global noinline recurrences, and nine entries. The combined
entry dispatches each record to its selected recurrence. Each separate
entry filters for one selector and calls that recurrence. Recurrences
bound count with `n & 127`, use an i32 countdown, apply distinct seed XORs
and result additions, and inline the 8/4/2/1 remainders. Every update
`x = x * 1664525 + 1013904223` writes a volatile field.

Clang/LLVM 18.1.3, O2, native x86/BPF v3. Load the object once with libbpf,
with all nine entries enabled and a separate verifier log buffer per entry.
Keep all programs loaded simultaneously. Public program information supplies
IDs, function addresses, lengths and translated slots; direct byte comparison
checks the actual JIT helper copies. ELF symbols confirm one helper definition.
The object's one 6,160-byte `.data` map supplies all BPF inputs and readbacks;
every entry's checked writes are visible through that one map descriptor.

One-vCPU/4-GiB KVM on unchanged canonical stock Linux 7.1.8 #10, ordinary
BTF scalar signatures, stock verifier and JIT. Four 256-record tables have
zero, 15, 112 or `i & 127` counts, four seeds and evenly cycling selectors.
The combined entry processes all 256 records; each separate entry processes
32 selected records. Attach only one BPF entry to raw getpid at a time.
Native entries execute separately in user space on matching inputs. An
independent single-step oracle checks batch sums, final fields and unchanged
inputs. This control measures loaded text and proof work, without timing.

**Result:** Object load returned `rc=0`; all nine entries have distinct
program IDs and JIT text. Saved `errno=22` on success has no failure meaning.
All **72 batch sums and final fields** matched: 36 BPF / 36 native. Eight
additional checks (four tables × BPF/native) match the sum of separate
entries and the last selector's final field to the combined entry.
These are aggregate checks, not per-input or dynamic store-event proofs.

| Loaded set | Programs / functions | JIT bytes | Helper copies / bytes | Translated slots |
|---|---:|---:|---:|---:|
| Combined entry | 1 / 10 | 4,389 | 1 / 355 | 736 |
| Eight separate entries | 8 / 24 | 7,639 | 8 / 2,840 | 1,248 |
| Both kept loaded | 9 / 34 | 12,028 | 9 / 3,195 | 1,984 |

All **nine helper byte sequences are identical**, each 355 bytes, but their
address intervals are disjoint. For example, combined uses
`0xffffffffa0000350`, leaf0 `0xffffffffa0001598`, and leaf7
`0xffffffffa000334c`. The single ELF symbol and shared data did not produce
shared executable storage between loaded entries in this stock path.
Within the combined program, all eight recurrences use one helper copy.

Separate entries add **3,250 JIT bytes** over combined: **2,485** from
seven extra helper copies, **765** from entry text (999 versus 234), with
recurrence totals equal at 3,800. Every recurrence is 475 bytes. Leaf0's
entry is 124 bytes; the others are 125. These are reported function bytes,
not total allocated kernel memory; padding and metadata are excluded.

Combined reports 37,007 processed instructions, 2,407 total states and
232 peak states. Each separate entry reports 8,558 / 315 / 66; summed
processed/total work is 68,464 / 2,520. Those sums are work across eight
verifications, not simultaneous state usage or one verifier budget.
Each processed limit stays 1,000,000. Filtered entries and dispatch also
differ, so the proof-work difference cannot be assigned solely to copying.
All 18 ELF functions have zero emitted BPF stack sizes; machine frames remain.
Actual JIT code retains 15 remainder stores per recurrence and 16 per helper.

**What it teaches:** ELF reuse and loaded-program reuse are different.
Count each loaded entry's complete JIT closure when estimating text;
sharing source/helper names or data does not establish executable sharing.
[Lesson](../../../../../archive/lessons/px2-entry-helper-text-sharing.md).

The filtered entries reorder intermediate volatile writes when run separately.
Matching aggregate sums/final fields does **not** make them a faithful
replacement for the combined entry. No product grouping rule, Linux-function
admission, cross-component binding mechanism or performance claim follows.

**Data/raw:** [results.csv](results.csv) (nine rows), [totals.csv](totals.csv)
(three), [checks.csv](checks.csv) (72), [aggregates.csv](aggregates.csv)
(eight), [functions.csv](functions.csv) (34); together 12,009 bytes.
[Raw](../../../../../results/proto-entry-helper-text-sharing-20261010): about
3.6 MiB compressed sources/commands, IR, ELF symbols, objects, native/JIT
code, complete KVM serial/archive, stock logs and outputs. Initial and final
orchestration/extraction sources are retained. Originals remain until this
analysis and extracts are pushed; compressed evidence remains thereafter.
Canonical IR/BTF/image stay in place; no whole-image batch or product edits.

```sh
python3 experiments/proto/archive/runtime/entry-helper-text-sharing/run.py --out results/proto-entry-helper-text-sharing-NEW --iterations 256
python3 experiments/proto/archive/runtime/entry-helper-text-sharing/extract.py --out results/proto-entry-helper-text-sharing-NEW --csv-dir experiments/proto/archive/runtime/entry-helper-text-sharing
```

**Next:** How do eight-step versus sixteen-step shared groups with inline
remainders trade cycles and JIT text on the same count distributions?
