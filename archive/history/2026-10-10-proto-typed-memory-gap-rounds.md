# Typed-memory prototype — retained report

Archived on 2026-10-10. The current [report](../../experiments/proto/archive/typed-memory/typed-memory-gap/analysis.md) remains one page. The original technical content below is preserved verbatim; command paths retain their repository working-directory meaning.

## Original README

# Typed-pointer model gap: read and write controls

Question: does U's experimental typed-context and field-authority model admit
currently failing WK functions, and what checks remain?

Setup: reuse U's compiled wrappers and loader from `.build/u-typed-memory` in
a four-CPU real KVM guest using `.build/u-endstate-kernel/arch/x86/boot/bzImage`.
No verifier analysis or budget changes were made by this prototype. The image
has experimental program-type hooks for private diagnostic objects and a field
write table; **it is not the canonical stock image**. Rebuild its existing output
directory after finding a stale four-field context, then replay six cases over
three actual canonical source functions, a missing-authority case and five
small calibration cases. All tests here are load-only; no candidate program
was executed. Lane U owns the model and its decision.

| Actual source body | Candidate loads | WK baseline | Result |
|---|---:|---|---|
| `device_is_bound` | 2/2 | already admitted | typed chain reads load in caller context |
| `task_prio` | 3/3 | already admitted | current-task and group-leader reads load |
| `__bpf_lru_node_move_to_free` | 0/1 | rejected | first pointer store rejects |

**Zero newly admitted WK failures are demonstrated.** This is one currently
failing function plus two read controls, not an estimate over WK's whole image.
The wider admission count requested remains unmeasured.

All six ELF wrappers report program BTF `EINVAL`, followed by libbpf's
“BTF is optional, ignoring.” Reads are verified as static subprograms with the
context's typed pointers. Therefore the trusted/untrusted labels do not measure
different global argument contracts, and these loads cannot count as independent
named root admission. The writer reaches instruction 8, then reports
`memory control: writable function or pointer trust unavailable`. It has eight
field-table entries but no usable program BTF/function ownership information.
Its pointer-chain read also produces `untrusted_ptr_list_head()`.

The calibration controls supply small valid BTF directly:

| Store/control | Load result |
|---|---|
| declared `list_head.prev` pointer store | admitted |
| same store, no authority table | rejected: field missing |
| same store, permission for `next` instead | rejected: field missing |
| **scalar 7 stored into `list_head.prev`** | **admitted, never executed** |
| `current_task` per-CPU slot dereference | rejected: `invalid mem access 'scalar'` |

What it teaches: typed entry pointers and some chain reads are expressible with
the existing verifier machinery, but permission for a field is not a proof that
the stored value has the field's type. The experimental access hook admits the
wrong-value control; it lacks the stored-value/current-function context needed
for the complete authority model. This is a safety gap in the candidate, not a
reason to loosen stock semantics or a product admission improvement.

Raw final run: `results/proto-typed-memory-gap-sysfs-20261010/`, compressed
serial, `guest-output.tar.gz` including every calibration log, WK baseline,
rows, experimental sources and image SHA in `command.json.gz`. Earlier
`results/proto-typed-memory-gap-20261010/` contains the stale-image attempt and
compressed incremental build; `...-rebuilt-20261010/` lacks the sysfs mount needed
by the BTF calibration loader. The compiled image context changed from 32 to
56 bytes; list/LRU BTF IDs remained 43538 / 33335 / 33338. No images were copied.

```sh
python3 experiments/proto/archive/typed-memory/typed-memory-gap/run.py \
  --objects .build/u-typed-memory \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --out results/proto-typed-memory-gap-repeat
```

This reuses U's setup rather than implementing a competing memory model.
