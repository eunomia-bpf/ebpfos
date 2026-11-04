# Publishing every accessor after a field migration

**Question.** After migrating a record's fields, does replacing only its
writer or only its reader preserve the counter's behavior?

**Setup.** A 32-byte record swaps its counter and marker offsets. An admitted
compiled migration swaps the two words while retaining their logical values,
sum and call count. Separate scalar writer and reader exports access the
record. Sixteen trials cover each policy: no replacement, writer-only,
reader-only, or both accessors published before another call. Each trial
performs an original write/read, a write/read after the first publication,
then publishes any missing accessor and performs a following write/read.
Every call finishes before state or bindings change. Separate native C and
stock-JIT KVM Linux boots execute the same field operations.

**Result.** All 16 writer-only trials per guest finish with the expected
counter but return the marker through the intermediate reader. All 16
reader-only trials increment the marker and leave the final counter short
by the middle increment. Completing the missing binding does not reverse
these observations or writes. All 16 both-accessor controls preserve the
actual no-replacement counter history and helper returns.
Native and JIT match 192 enclosing calls / 384 helper calls each, 128 trial
rows and 896 stage rows across both boots. Each executes 48 migrations;
all 97 stock loads admit and all 96 compiled links attach and close.
Unexpected errors and recursion misses are zero.

**What it teaches.** Correct field transfer and verifier acceptance do not
make partial accessor publication safe. Every function interpreting the
changed layout belongs to the same publication. A correct final counter
alone can hide an earlier incorrect read.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [bindings](bindings.csv), [layouts](layouts.csv),
[admission](admission.csv), [attempts](attempts.csv) and
[existing lesson](../../../../../archive/lessons/shared-state-layout-versus-call-prototype.md).
Compressed raw: `results/proto-layout-user-publication-20261011-01/`.
The first build and both boots succeed. No product, image, kernel or verifier
change was made; neither guest loads a test module.

```sh
python3 experiments/proto/archive/native-abi/layout-user-publication/run.py --out results/NEW-RUN
python3 experiments/proto/archive/native-abi/layout-user-publication/extract.py --run results/NEW-RUN
```

C is fixture input, C++ controls libbpf's C API, and Python only builds,
runs and extracts. The existing image and committed KVM transport are reused;
canonical IR, BTF and images are never copied. The migration is an explicit
fixture operation, not generated from BTF. This ordered control implements
no general entry exclusion, type-user discovery or concurrent migration.
