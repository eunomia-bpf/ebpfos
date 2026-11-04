# BusyBox loop group: separate source loops

The same **71-function U infinite-loop group** now gains **one additional
named body and complete load**, `thermal_thresholds_handle`. Its original
body and three real read helpers pass independent global checks. The baseline
rejects an infinite loop at instruction58 after120 processed instructions;
the candidate fully loads after12239, with the same1,000,000-instruction limit.
Together with [the preceding read-only rule](../busybox-loop-group-20261014/analysis.md),
these steps gain four bodies and three complete loads. Containing WK acceptance
and BusyBox closure counts remain pending.

`finite_memory_loop_iterators.h` now plans several separate natural loops
before inserting any iterator calls. Each unbounded loop needs its own complete
state proof, source progress promise and nonsynchronization guarantee. Planning
first preserves those source facts before generated calls change the function's
memory attributes. After each lowering, the compiler recomputes dominance and
loop information using the saved source header. It initializes and destroys
each loop's private stock numeric iterators on that loop's actual entries and
exits. Source instructions, cross-loop values and outside cleanup remain.

Nested loops remain unsupported by this shape. An unproved unbounded loop
withholds the function transformation; existing constant-bound loops retain
their previous rule. At most24 iterator words are selected across the function,
so this allocation uses at most192 bytes. This is a stack selection limit:
an unsupported function keeps its complete source, with no execution cap or
early completion. A single periodic read-only loop keeps its prior form.
No native entry, KOperation, memory contract or manual annotation is added;
U's total remains one.

All71 roots compile in both arms. Exactly **one object changes**; all71
field-authority tables remain byte-identical. One grouped check validates all71
pairs against the previous candidate. For the70 unchanged pairs, both object
and authority bytes match the preceding KVM evidence, under the same image and
loader. Those exact receipts are reused. The changed pair receives two fresh
KVM loads, retaining all its real direct bodies. Group body admissions increase
from five to six, and complete loads from two to three. No whole-image batch or
original entry execution occurs.

**Six host selection controls pass:** separate loops with live values crossing
between them, missing nonsynchronization, a missing later progress promise,
a later volatile loop, excessive iterator storage, and nested loops. Refusals
retain byte-identical source IR. The33 existing source controls and existing
callback suite also pass. The frozen include tree is used for the new C++
controls, matching the measured plugin.

A representative source fixture has two separate loops, each with two carried
integer states and an odd byte recurrence. The second runs in the opposite
direction; both sums are checked independently using the modular inverse.
The baseline reaches1000001 processed instructions and rejects before any
execution. The candidate completes **2048 records**, exactly matching a
separate native Linux KVM run, including inputs, result, prefix and neighboring
guards. This is a compiler-shape differential, not thermal hardware execution.

**Both allocator closures still reject nullable metadata-pointer arithmetic.**
Their objects and authority tables remain unchanged. The preceding completed
retry retains `pcpu_chunk_refresh_hint`'s named success, then its real scan's
failure at682 after877432 processed instructions. Standalone
`pcpu_next_md_free_region` still fails at63 after60. The loop rule grants no
field nullability or lifetime fact.

Raw: `results/u-sequential-loop-group-20261014/`; [data.csv](data.csv) retains
all71 paired states, exact reuse/new-load distinctions, six selection controls,
2048 complete differential records and identities, under1MB.
`selected-products.tar.gz` retains modules, objects and the isolated compiler
source. The preceding group retains the shared inputs and KVM receipts.
[run.py](run.py) records paired compilation, the entire-group comparison,
changed-pair loads, fixture and extraction. It uses the same frozen recipe,
LLVM18.1.3, L1 image `533673dfcfd0`, separate native image `b068d04e3e74`,
4 CPUs and1GiB; complete image hashes are in the preceding analysis.
Canonical IR, BTF and images are reused in place.

The preceding CSV and parser also now leave failure text empty for successful
loads. Previously, running the failure parser on a successful log produced
“no terminating verifier diagnostic” in two accepted rows. Their statuses,
receipts and admission counts are unchanged; this corrects report text only.
