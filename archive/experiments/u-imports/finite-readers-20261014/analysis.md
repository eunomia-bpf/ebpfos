# Finite source loops through ordinary reader calls

| Group | Size | Newly admitted bodies | Newly admitted complete loads |
|---|---:|---:|---:|
| Largest U greedy_80 infinite-loop group | 71 | **7** | **4** |
| Remaining admission regressions | 3 | **1** | **0** |
| Previously admitted hash controls | 2 | 0; both retained | 0; both retained |

The four new complete loads are `saved_cmdlines_next`, `strrchr`,
`t_next.7629` and `t_next.8193`. `__find_event_file`, `property_entry_get`
and `trace_array_find` also pass their named body checks, then reject in
`strcmp`. The last unchecked U regression body, `trace_probe_match_command_args`,
now passes its named check and also reaches `strcmp`. These are scoped gains;
WK's next containing run and BusyBox-path counts remain pending.

Raw: `results/u-finite-readers-20261014/`. The [2,340-row extract](data.csv)
includes the complete 76-function paired comparison, named checks of every
changed object, 2,048 differential records and host controls. Original kernel
entries are loaded only, never executed here.

## Compiler rule and proof

The existing finite-state loop rule requires a source progress promise,
nonsynchronization, deterministic ordinary reads and a complete count of
carried values and fixed writable cells. Repeating this complete state with
unchanged initialized memory would violate source progress. Its existing stock
numeric iterators cover that complete state space. No iteration allowance or
early source return is introduced.

Address lowering can outline a load into a real independently checked reader.
Such a helper need not carry LLVM's `nosync` or memory-analysis attributes.
`ordinaryCheckedReadCall` therefore checks the actual definition and call ABI:
one ordinary non-atomic integer load, optional zero extension and return;
no opaque effect, capture or additional instruction. It retains the existing
checked reader contract. Volatile reads, declarations, altered bodies,
convergent calls, operand bundles, variadic interfaces and mismatched prototypes
refuse. The helper supplies no synchronization or observable effect. The source
caller's progress and nonsynchronization requirements remain necessary.

Both periodic single-counter loops and the more general finite-state rule use
this one reader check. The latter otherwise retains its existing fixed-write,
address, initialization and source-effect restrictions. The inline iterator
lowering also accepts an original address-space-zero pointer return. It does
not move or encode that result: the source's exit branches and return values
remain in place, including NULL. Other address spaces and aggregate result
shapes retain their previous refusal. Ordinary pointer type, extent,
nullability, ownership and lifetime checks remain independent. No field or
argument acquires a non-null fact from this loop proof.

## Scope and execution

Both compiler arms come from one committed source archive, recorded in
`source-head.gz`, with only three header changes in the candidate. The 71-function
group retains the `184705Z` prepared source, real direct callees and its frozen
other compiler stages. The five additional roots use their `221458Z` frozen
source and other stages. No canonical IR, BTF or image is copied. All 76 roots
compile in both arms; exactly eight objects change and all 76 field-authority
tables remain byte-identical. All three preceding complete group admissions
and the two hash controls are retained.

The group run provides 151 terminal load receipts. The initial
`pcpu_chunk_refresh_hint` baseline attempt times out after 60 seconds; no
verdict is invented for it. Its object and authority bytes exactly equal the
candidate, whose completed receipt records the nullable-pointer rejection.
That exact receipt supplies the unchanged-artifact comparison. Every changed
object has new paired KVM receipts and separate verbose named-body readback.
The compiler recipe uses LLVM 18.1.3 and the same L1 KVM image,
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`,
four CPUs and 1 GiB. Verifier limits are unchanged.

The representative C scan carries two counters, reads through the actual
outlined reader and returns either a table pointer or NULL. Its caller checks
NULL before reading the returned pointer. The fixture build explicitly enables
Clang's finite-loop source promise; the production rule only consumes promises
already present in source IR. Both arms consume the same outlined source.
Before reaches 1,000,001 processed instructions and rejects loading; it executes
zero cases. After completes all 2,048 records, preserving the complete result,
prefix effect and adjacent words, matching separately booted native Linux,
image `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
The initial pointer-only fixture also matched but is retained separately under
`initial-pointer-fixture/`; the final comparison includes source NULL returns.

Twelve finite-reader/pointer-return controls, ten periodic-reader controls,
33 finite-memory controls, six sequential-loop controls and the existing
callback suite pass. The controls include missing progress/nonsynchronization,
volatile or atomic reads, altered helpers, opaque effects, declarations,
convergence and a nonzero-address-space result. Source archives, commands and
raw guest output remain compressed.

## Remaining stops

Both allocator closures still require a proven non-null metadata pointer.
The real `pcpu_next_md_free_region` callee in `pcpu_chunk_refresh_hint` rejects
nullable pointer arithmetic after **877,432** processed instructions. The
standalone scan's last matching recorded rejection remains nullable
`md_blocks` arithmetic at 63/60; no new standalone scan admission is claimed.
The loop change does not establish construction, publication or all-writer
field facts.

The other remaining regression closures still reject loops in
`btf_type_skip_modifiers` and `strcmp`; trace-command comparison now gets past
the instruction-work rejection and also stops in `strcmp`. Missing source
bounds and memory contracts remain honest failures. No new KOperation, kernel
rule, verifier budget or annotation is added. Annotations added: **0**; U total:
**1**. U ran no whole-image batch.
