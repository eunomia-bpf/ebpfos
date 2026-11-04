# Closing an entry gate between its read and permit acquisition

**Question.** Does a compiled entry reject a caller that read an open gate
before closure but has not yet acquired its permit? What if the gate reopens
before that compare/exchange runs?

**Setup.** A C++ BPF entry reads the atomic closed-bit/count word, initializes
four checked local words, then pauses before the permit compare/exchange.
Another CPU leaves the gate unchanged, closes and holds it, or closes it,
attaches two new compiled helpers and reopens it. Sixteen trials cover each
schedule in a real four-CPU KVM guest. A separate native Linux boot runs the
same entry protocol with static-call helper selection. All objects remain
loaded during a trial.

**Result.** Keeping the gate closed rejects all 16 waiting attempts, with no
helper execution or state change. Closing and reopening restores the earlier
comparison value: all 16 waiting attempts acquire a permit and execute both
new helpers. All 16 unchanged-open controls execute both original helpers.
Every following fresh entry succeeds with the current helper versions.
Per guest, 96 attempts give 80 completed calls / 160 helper calls and 16
expected compare/exchange rejections. Native and compiled cases match, with
zero local, count, gate or timeout errors. All 97 loads pass unchanged budgets;
the compiled base reports zero recursion misses.

**What it teaches.** The compare/exchange protects the current closed interval.
Reopening resets this gate word; it does not preserve a record of closure or
bind an earlier read to an old version. The admitted waiting caller uses the
new helpers here. This does not establish safety for version-specific state
or references acquired before the permit.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [bindings](bindings.csv), [admission](admission.csv),
[attempts](attempts.csv) and [lesson](../../../../../archive/lessons/gate-reopen-restores-comparison.md).
Raw: `results/proto-entry-close-race-20261011-01/`, compressed. The first build
and both KVM boots succeeded. No product, image or kernel code changes.

```sh
python3 experiments/proto/archive/runtime/entry-close-race/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/entry-close-race/extract.py --run results/NEW-RUN
```

The runner reuses the existing image and retained header archive named in
`run.py` (`--headers` selects another complete archive). It copies no canonical
IR/BTF or image. The gate still adds per-entry accounting; no zero-cost
switching or general retirement claim follows.
Next question: reading version-specific state before versus after acquiring
the permit when closure and reopening intervene.
