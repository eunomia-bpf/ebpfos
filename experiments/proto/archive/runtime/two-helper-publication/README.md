# A failed second helper publication

**Question.** If two replacement helpers pass verification, does a rejected
attachment of the second undo the first attachment? Can restoring the first
binding undo work a caller performed during that partial publication?

**Setup.** A small C++ caller invokes two global helpers. Each replacement
records its version and increments its own state counter. In a real four-CPU
KVM guest, stock `freplace` attaches candidate A, then rejects candidate B
because an original-version extension already occupies B. Both candidates
were admitted before either candidate attachment. Sixteen trials call during
this partial state; sixteen controls withhold entries until A is restored.
Each trial also checks a successful two-helper publication and final restoration.
A separate native Linux boot selects the same functional versions through
static calls; it does not simulate or measure the BPF attachment failure.

**Result.** All 32 second attachments return `-EBUSY`. All 16 permitted calls
use new A and old B. Restoring A makes subsequent calls use old A and old B,
but preserves the state increment from new A in every case. Controls that
withhold entries preserve both counters at zero through rollback. Both guests
execute 144 enclosing calls / 288 helper calls, with matching results and zero
local or count errors. The compiled base reports zero recursion misses.
All 97 BPF loads pass with unchanged budgets.

**What it teaches.** Verifying all candidates before publication does not make
separate binding changes a transaction. Restoring bindings changes future calls;
it does not reverse state changes already performed. A component switch needs
entry exclusion across its entire publication and recovery interval. This
withheld-entry control is a test schedule, not an implementation or proof of
that runtime protocol.

[Analysis](analysis.md), [summary CSV](summary.csv), [per-call CSV](cases.csv),
[attachment CSV](bindings.csv), [admission CSV](admission.csv),
[attempts CSV](attempts.csv) and [lesson](../../../../../archive/lessons/multi-export-publication-failure.md).
Raw: `results/proto-two-helper-publication-20261011-01/`, compressed.

```sh
python3 experiments/proto/archive/runtime/two-helper-publication/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/two-helper-publication/extract.py --run results/NEW-RUN
```

The runner reuses the existing test image and the retained small header archive
named in `run.py` (`--headers` can select another complete archive). It copies
neither canonical IR/BTF nor kernel images. No product or kernel code changes.
Next question: whether compiled entry exclusion can protect multiple exports
under concurrent callers, including publication failure and recovery.
