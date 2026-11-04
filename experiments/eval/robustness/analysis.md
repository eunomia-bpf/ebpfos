# RQ4: faulty replacement versions

**All five faulty versions were refused at program load.** The healthy version
of the already-linked `is_mergeable_anon_vma` memory-management function stayed
active after every refusal. Each subsequent workload completed correctly and
made **256 observed calls** to that compiled version. There were zero errors
across two KVM guests. [Results](results.csv), [totals](summary.csv).

| Mistake in the replacement | Actual load refusal |
| --- | --- |
| Read element 4 of a four-element local array | Invalid stack read, offset 0, size 8 |
| Read through a pointer selected between the current task and NULL | Invalid memory access on the NULL path |
| Unconditional loop without an exit | Infinite loop detected |
| Store to `current_task->prio`, outside this function's write set | Field authority missing for a four-byte store at offset 108 |
| Return a pointer instead of the original boolean result | Compiled global functions must return void or a scalar |

The suite starts from the retained, prepared LLVM unit for the real function.
The C++ test generator inserts one mistake after normal lowering, so source
checks and optimization do not remove the deliberate error. Ordinary LLVM BPF
code generation produces each replacement. The wrong-return version changes
both the actual LLVM return type and its debug prototype. The unauthorized
store uses a genuine typed current-task pointer and the field offset obtained
from the running image's BTF. Every candidate receives the **unchanged original
write-authority table**. No verifier, runtime or authority rule is changed.
Production annotations added: **0**; new linked function names: **0**.

The controller uses the shared runtime loader and entry-switch manager. It
loads and installs the healthy version first, then attempts each faulty load.
After each refusal it checks the active version and the actual jump bytes at
the original kernel entry. All five retain version 1 and the identical compiled
target. The bad bodies never reach publication. At completion, the shared
manager restores the saved native entry bytes and the workload passes again.
This tests keeping the previous version after a load refusal; it does not
exercise rollback after publishing a bad version. [Entry bytes](entries.csv),
[runtime operations](journal.csv), [checks](checks.csv).

Each workload block runs 128 protection cycles on the middle page of a real
three-page anonymous mapping. It checks read-only and restored read/write
permissions through `/proc/self/maps`, plus the stored bytes in all three
pages. A separate native Linux guest runs the same seven workload blocks
without installing replacements. All corresponding results match: **3,584
successful `mprotect` calls, 3,584 permission checks and 5,376 byte checks**
across both guests. The five post-refusal blocks account for **1,280 observed
compiled calls**. The counter is an execution observation, not a timing
measurement. [Workload results](workload.csv).

The healthy version and two corrected controls all load: the array control
uses index 3, and the pointer control adds a NULL check. This distinguishes
the deliberate mistakes from a general inability to load changed versions.
[Positive controls](controls.csv). The existing linked-function evidence is
also retained in the [mprotect path experiment](../../../archive/experiments/eval/mprotect-path-cost-20261019/analysis.md).

Both guests run **L1 Linux 7.1.8 #6**, image `012ea508f1f5`, with four vCPUs
and 2 GiB RAM. LLVM is **18.1.3**, faulty replacements use **BPFv4**, and the
shared manager/counter use BPFv3. The image retains the approved typed-store
and global-contract extensions, including the field-authority check exercised
here. Its inherited subprogram allowance is 2,048 (upstream 256); the verifier
instruction budget remains 1,000,000. These are scoped L1 results, not an
unmodified-upstream-kernel result or a general safety proof.

Raw logs, verifier messages, guest transcripts, exact input objects and source
dependencies: `results/u-robustness-20261019/`. `inputs.zip` retains the selected
healthy unit and seven generated variants; images and full canonical IR/BTF
are borrowed. `run.py` builds and executes the suite; `method.json.gz` records
its exact arguments. Regenerate the tables without another guest using:

```sh
python3 experiments/eval/robustness/report.py \
  --raw results/u-robustness-20261019 --out experiments/eval/robustness
```
