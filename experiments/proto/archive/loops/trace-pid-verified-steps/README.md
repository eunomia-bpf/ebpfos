# Sparse PID lookup across two sequence retries

**Question.** Can the unchanged generic loop cut admit
`trace_pid_list_is_set` while preserving sparse lookup indices, waiting for
an even counter, and replacing the tentative result after failed sequence
validation? WK `140427Z` records a loop rejection on **841 overlapping BusyBox
paths**. The leading and next-layer loops already have measured prototypes;
this lookup had none. Counts overlap and do not predict additive gains.

**Setup.** Extract one original function from canonical LLVM 18.1.3 IR in
place. Reuse the existing PAUSE/barrier/memory-bit-test lowering and the
existing C++ loop cut, with no new KOperation or saved-state encoding.
Separate native/BPF four-vCPU KVM guests use the existing Linux 7.1.8 #63
GCC-built diagnostic image, stock verifier/JIT semantics and unchanged limits.
Native retains original assembly for stable before/after calls; its observed
clone and BPF form execute identical finite writer histories on private objects.

**Result.** Unsplit rejects at instruction 39 after 202 processed instructions.
Step/group admit independently at **1,771/1,838**, limit **1,000,000**.
**3,188 compiled comparisons** match 1,594 native histories, **124,124 ordered
reads**, final input bytes and writer-control state, zero errors. Each native
history also checks two calls of the original body. Histories cover absent,
appearing, disappearing and replaced chunks; changed bits; boundary PID
indices; 0/1/17 odd reads; 0/1/7 validation retries; 32-bit counter wrap; NULL
lists and invalid PIDs. The original stable result changes in 1,188 histories.
A permanently odd counter stays pending for 64 entries, preserving the result
sentinel. Original WK admission gain remains **zero**.

## Exact compiler shape for U

The `PRE_CUT` listing in compressed shape output names both edges:

| Phase | Cut after source condition | Saved source state | Resumption |
|---:|---|---|---|
| 1 | `trace_pid_list_is_set.bb.7` → `.bb.2`, when the validation counter differs from the sampled even counter | Original list pointer; precomputed upper-slot address; second-level index and low-bit index; generic exit values; phase | Read a fresh sequence counter. Once even, reload the upper pointer, lower pointer and selected bit. Missing either pointer assigns false again; never reuse the previous attempt's true result. |
| 2 | `.bb.3` → `.bb.3`, when a repeated counter read is still odd | List pointer and precomputed indices; latest sequence and predecessor PHI stores; phase | Execute the retained compiler barrier then read the sequence again. No lookup pointer or bit read occurs until an even value is observed. |

The first sequence read at `.bb.2` precedes the inner polling header. Entering
the poll the first time is not a back edge: an attempt with one odd read takes
no inner cut. The extracted source histories reproduce **4,238 outer** and
**31,232 inner** taken back edges, exactly matching the single-step phases.
Counter validation and predecessor stores finish before the pending return.
The outer resumption preserves computed addresses/indices but resamples both
lookup levels. Completion publishes the Boolean only after an equal validation
counter. NULL-list or PID ≥ 2^30 exits precede every source read.

The unchanged generic record uses 160 bytes and fourteen saved source cells:

| Word | Saved source value in `PRE_CUT` |
|---:|---|
| 0 / 1 | Entry list pointer / full 32-bit PID argument. |
| 4 / 5 | Entry/resumption phase / completed result; result stays sentinel while pending. |
| 6 / 7 | Captured list pointer `capture.v1` / PID `capture.v4`. |
| 8 / 9 / 10 | Upper-slot address `.bb.1.v5` / second index `.bb.1.v6` / low-bit index `.bb.1.v7`. |
| 11 / 12 | Initial sequence `.bb.2.v2` / repeated sequence `.bb.3.v3`. |
| 13 / 14 | Current upper chunk `.bb.4.v3` / lower chunk `.bb.5.v3`. |
| 15 | Current bit result `.bb.6.v12`. |
| 16 / 19 | Even-sequence PHI `.bb.4.v0` and its cross-block reload. |
| 17 / 18 | Tentative result PHI `.bb.7.v0` / source return PHI `.bb.8.v0`. |

Phase 0 enters once, phases 1/2 resume the named headers, and phase 3 is done.
Status is pending 0, complete 1, invalid/null record 2. The sixteen-call wrapper
stops on completion and otherwise returns pending; it imposes no source retry
cap. Done and invalid-phase entries preserve every byte. This records the
existing representation for compiler integration without refining it.

[Short analysis](analysis.md), [measurements](measurements.csv),
[edges](boundaries.csv), [native histories](native-histories.csv),
[comparisons](cases.csv), [permanent-odd control](permanent-odd.csv),
[attempts](attempts.csv), [WK selection](priority.csv).
Compressed raw: `results/proto-trace-pid-20261013-{preflight,01,02}/`;
`-02/` is complete. The initial C fixture build failure occurs before KVM.

Image SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`
is the existing dirty diagnostic image, distinct from WK's current L1 image.
Private checked reads leave live object typing, writer synchronization,
lifetime and same-context compiled re-entry open. No native registration,
product/kernel change, original admission gain or whole-image run.

```sh
python3 experiments/proto/archive/loops/trace-pid-verified-steps/run.py --out results/<fresh-run> --source results/proto-trace-pid-20261013-preflight/leaf.bc.gz
python3 experiments/proto/archive/loops/trace-pid-verified-steps/extract.py --raw results/<fresh-run>
```

Omit `--source` to extract this function with the available WK linker;
`--linker` can select its path. C++ transforms LLVM and controls libbpf;
Python orchestrates KVM and extracts measurements.
