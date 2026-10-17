# NULL checks at stored values and atomic memory uses

## Question

Do checks at two missing uses—a value stored into a non-NULL pointer field,
and a decoded atomic instruction's pointer operand—compose with the eight
previous scheduler check rules and admit more original bodies?

## Setup

Freeze the same827 originals,778 compiled units, `fab7fa73a` compiler,
LLVM18.1.3/BPFv4 and image `4523b5a21be1` as the
[286-body reference](../sched-record-word-checks/README.md).
Run all preceding rules before the new C++ [pass](check.cpp).
A field's existing BTF non-NULL obligation selects a stored-value check;
the instruction decoder selects an atomic operand. A nominal type grants
no pointer trust, lifetime, write permission or new operation.

Immediately before the original store/instruction, test its original pointer
against NULL. Failure uses integer−EFAULT where the existing diagnostic
interface permits an integer, otherwise the existing terminal operation.
The valid edge performs the unchanged source operation and resumes at the
next instruction. No state is saved or source work repeated. Deliberate
constant-NULL operations remain visible; no always-trapping replacement.
Neither failure policy establishes Linux cleanup or source completion.

Scan all778 units; reload only affected linked programs in matched KVM forms.
Keep real compiled providers, the same caller and identical pre-load field
permissions. Canonical IR/BTF/images stay in place. No whole-image batch.

## Result

**286/827 known admitted bodies, versus286 before and150 without
inserted NULL/backedge passes or prototype bounds rules. 0 gains,
0 losses.** The census remains partial: 337 rejected,
155 unexamined and49 uncompiled.

Two bodies pass their prior first failure, but neither admits:
`set_cpus_allowed_common` next rejects an untrusted/expired stored pointer;
`sched_put_rd` next rejects its callback's function-pointer type. Its new
NULL check supplies neither fact. The representative bodies grow57→60 and
18→22 ELF BPF slots respectively. No source operation is replaced by a trap.

The pass inserts42 guards in36 originals: one stored-value check and41
atomic operand checks. Five changed bodies were already admitted; this is
conservative guard placement, not42 previously missing facts or42 gains.
183 linked roots change. Both forms retain15 identical preparation failures;
168 per form receive336 fresh ordinary KVM load attempts in six groups.
Fifteen host controls pass. All36 source-operation audits preserve store
widths/volatility/alignment/field descriptions and decoded instruction
bytes/register constraints. Seventy-two writer diagnostics derive zero new
rows, and no additional permission is installed.

[All827 originals](functions.csv), [gains](gains.csv), [changed bodies](changed-bodies.csv),
[sites](sites.csv), [fresh loads](loads.csv), [actual BPF instructions](instructions.csv),
[short analysis and compiler handoff](analysis.md).

No new timing or source-body execution: this isolates an admission question.
Prior same-image NULL fixtures add0.3125ns/call; record-word comparisons span
−0.303 to+0.625ns with similar identical-code variation. They are separate
window averages, not prices for these36 full bodies. The earlier budget
fixture uses a different image. [All prior prices and limits of comparison](prior-check-costs.csv).

## What it teaches

A check must cover the value or operand the checker actually consumes.
Checking a store's destination does not check the pointer being stored;
a later NULL test does not protect an earlier atomic instruction.
NULL checks still cannot supply pointer origins, compatible types, lifetime
or source write authority. Keep advances and full admissions separate.

Every emitted program receives ordinary BPF checking, with checks and limits
unchanged. The image retains approved generic type rules and its historical
2048-function cap; tested objects stay below upstream256. No product/kernel/
verifier/JIT change, whole scheduler/native timing or real-entry activation.
Raw: `results/proto-sched-memory-use-null-checks-20261016-01/`.

```sh
python3 experiments/proto/archive/typed-memory/sched-memory-use-null-checks/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/typed-memory/sched-memory-use-null-checks/run.py --out results/<fresh> --stage shape
python3 experiments/proto/archive/typed-memory/sched-memory-use-null-checks/controls.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-memory-use-null-checks/audit.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-memory-use-null-checks/writers.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-memory-use-null-checks/run.py --out results/<fresh> --stage authority
python3 experiments/proto/archive/typed-memory/sched-memory-use-null-checks/run.py --out results/<fresh> --stage prepare --arm before
python3 experiments/proto/archive/typed-memory/sched-memory-use-null-checks/run.py --out results/<fresh> --stage prepare --arm after
python3 experiments/proto/archive/typed-memory/sched-memory-use-null-checks/run.py --out results/<fresh> --stage load --arm before
python3 experiments/proto/archive/typed-memory/sched-memory-use-null-checks/run.py --out results/<fresh> --stage load --arm after
python3 experiments/proto/archive/typed-memory/sched-memory-use-null-checks/report.py --raw results/<fresh>
```


After analysis and CSV push `be29f432d`, the completed raw tree was retired
(7,351 files; 1,069,051,904 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
