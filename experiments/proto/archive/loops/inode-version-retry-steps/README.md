# Conditional inode-version retry steps

**Question:** Can `inode_maybe_inc_iversion` collapse to an atomic add like
the previously measured OR retries? What must a bounded step retain when
a failed compare-exchange changes the queried bit?

**Setup:** One native KVM module compares a source-style reader, a three-phase
reader and two deliberately incorrect alternatives on private inodes with
identical staged writes. Linux's exported function supplies a separate
stable-input control. A second KVM guest loads two small scalar BPF fixtures
on the unchanged canonical stock verifier, without executing their entries.

**Result:** All 1,152 source/step cases match answers, final words and complete
recorded event arrays. There are 72 cases where a failed CAS leads to false;
a prechecked atomic add gives the wrong answer in all 72 and differs in
answer or memory in 744 cases overall. Discarding the CAS-updated expected
word differs in 684 cases, including 612 diagnostic watchdog expirations.
The unbounded scalar fixture rejects after 196 processed instructions;
one phase admits at 67 BPF slots and 76 processed instructions.

**What it teaches:** This conditional update needs the observed old word,
queried-bit decision, original force argument and initial barrier/re-read
phase. Pending remains distinct from false and true. The 16-byte native
cursor excludes the retained inode and force argument. Finite staged native
comparisons and scalar fixture admission do not establish a compiler
transformation, SMP ordering, typed inode authority or compiled re-entry.

[Analysis](analysis.md), [cases](cases.csv), [summary](summary.csv),
[admission](admission.csv), [state sizes](shapes.csv), [guests](guests.csv),
[attempts](attempts.csv), [saved WK row](wk.csv).
Raw: `results/proto-inode-version-retry-steps-20261011/`, compressed and retained.
No product change, whole-image batch or timing study.

```sh
python3 experiments/proto/archive/loops/inode-version-retry-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/inode-version-retry-steps/extract.py --raw results/<fresh-run>
```

The runner reads the existing native image, archived headers and canonical
stock image in place. Native C implements the diagnostic; C++ uses libbpf;
Python only builds, transports and extracts. The stock guest transport is
reused from `atomic-or-retry-collapse/run.py` and snapshotted in raw output.
