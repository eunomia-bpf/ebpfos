# Field reads through a retained old object

**Question.** Does an owning reference preserve a consistent view of an
object's fields when publication updates that object?

**Setup.** A caller acquires a reference before its entry permit. It reads
either one field before a diagnostic pause and the other afterward, or both
afterward. On another CPU, the manager closes entry, replaces the owning slot,
optionally updates both fields of the removed object, drops the removed owner,
replaces both helpers and reopens entry. Each complete old, updated and new
pair satisfies `left XOR right = 0x55aa55aa`. Sixteen trials cover each of the
four schedules in separate native Linux and stock-JIT KVM boots. Helpers
receive the individual scalar fields; they do not receive pointers.

**Result.** Per guest, all 16 callers reading across the update consume an
old left field and updated right field from the same retained old object.
That pair fails the relation, and both new helpers receive those values.
All 16 callers reading both fields afterward consume the fully updated old
pair. The 32 no-update controls consume the original pair; all 64 fresh calls
select the replacement pair. Native and JIT match all 128 calls / 256 helper
calls each and 896 stage rows across the two boots. All 129 stock loads pass;
final controller, local, object, timeout and recursion-miss errors are zero.

**What it teaches.** Ownership preserves lifetime, not a snapshot of fields.
The relation failure is the intended source behavior, not a compiler error.
Reading both fields afterward works in this forced schedule because the
writer has finished; it is not a general concurrent-read protocol.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [bindings](bindings.csv), [admission](admission.csv)
and [attempts](attempts.csv). Raw is compressed and retained under
`results/proto-entry-object-fields-20261011-02/`; the analysis also cites the
initial host build failure in `results/proto-entry-object-fields-20261011-01/`.
No product, kernel, image or verifier change was made.

```sh
python3 experiments/proto/archive/typed-memory/entry-object-fields/run.py --out results/NEW-RUN
python3 experiments/proto/archive/typed-memory/entry-object-fields/extract.py --run results/NEW-RUN
```

The runner reuses the existing image and retained header archive named in
`run.py`; `--headers` accepts another complete archive. It copies no canonical
IR, BTF or image. The input is C, the controller is C++ using libbpf's C API,
and Python only runs tools and extracts reports. This is a test carrier, not
the compiled replacement runtime. Next question: can closing and draining
permitted callers exclude field updates from callers that already hold a
reference before their permit?
