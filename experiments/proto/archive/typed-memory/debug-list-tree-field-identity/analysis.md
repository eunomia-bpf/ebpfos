# Source-field identity after equal-layout record merging

## Question and completed result

Can retained source debug types identify the list/tree field being written
when LLVM's record spelling names a different, equal-layout source record?
The completed host compiler diagnostic examines **208 direct stores in 20
selected functions**. It finds **170 target-field candidates, one field outside
the target set and 37 unavailable identities**. There are no conflicting
matched identities in this selection; this does not establish that conflicts
are impossible elsewhere.

| Earlier writer classification | Selected stores | Target-field candidates | Outside target set | Unavailable |
|---|---:|---:|---:|---:|
| LLVM layout only | 192 | 155 | 1 | 36 |
| Original BTF argument/global paths | 16 | 15 | 0 | 1 |
| Total | 208 | 170 | 1 | 37 |

The [208-row extract](sites.csv), [per-function coverage](coverage.csv) and
[489 source-value observations](claims.csv) retain each result. The selection
is intentionally focused and is not an estimate of whole-image recovery.
These are compiler identity candidates, not new non-null facts, source write
permissions or stock admissions. No kernel execution is claimed.

## Inputs and smallest setup

The [previous census](../../../../../archive/experiments/proto/archive/typed-memory/list-tree-writer-phases/analysis.md) keeps LLVM layout
matches separate from BTF-identified fields after a real hlist/list mismatch.
Its raw `results/proto-list-tree-writer-phases-20261010/writers.tsv.gz` supplies
the [selected input rows](input-sites.csv). Seven functions cover the known
mismatch, source sorting and tree updates; the remaining thirteen include
functions with many layout-only candidates and small link/unlink examples.
[functions.txt](functions.txt) lists all twenty. Bulk writes, initializers and
other functions are outside this prototype.

The diagnostic is C++ using LLVM 18 and libbpf's C BTF API. Original inputs are
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc` and `vmlinux.btf`, read
in place. The final reader decodes the linked module once, then analyzes only
the selected functions. It does not compile or load the image, modify IR/BTF,
run a guest, or change a product file. `compiler.gz` records the actual Clang
version, and `build.gz` records the complete build command and exit.

For each store, the analyzer walks constant GEP offsets and pointer bitcasts,
retaining intermediate operands. It considers a pointer `dbg.value` only when
its expression is empty, its instruction dominates the store, and its source
function and inline instance occur in the store's active inline chain. Source
typedefs and qualifiers are unwrapped. Struct members provide the field path;
record name/size, every member's name/offset/width and named pointee/pointer
depth are compared with the original BTF record. All BTF records with the same
name must agree. Unions, bitfields, array paths, unknown layouts, dynamic GEP
offsets and invented roots through loads, PHIs or integer addresses are not
resolved by this walker. A directly retained source pointer value can still
name a layout even if its machine address was formed through integer math;
that supplies no right to dereference it.

Multiple matched field identities would remain a conflict. A match outside
`list_head`, `hlist_node`, `hlist_head` and `rb_node` is recorded separately.
Debug metadata remains optional compiler information: these observations do
not prove that an operand's source type alone identifies the particular
authorized object, store effect or live pointer value.

## What changed in the identified fields

Six layout-only `list_head.prev` candidates recover as **`hlist_node.pprev`**:
`__add_hash_entry` instruction 30, `__vector_schedule_cleanup` instruction 43,
and `arch_uprobe_optimize` instructions 328, 332, 391 and 394. The source member
is a pointer to a pointer to `hlist_node`, rather than a pointer to `list_head`.
The known instruction 43 retains a dominating source value `first` in the
actual `hlist_add_head` inline frame. Its source is Linux list.h line 1075.
The separate `inspect.gz` retains original instructions and debug descriptions.

One more `list_head.prev` candidate, `___d_drop` instruction 108, instead names
**`hlist_bl_node.pprev`**, source scope `__hlist_bl_del`, list_bl.h line 128.
It belongs outside the four-record census. Source header comparison with the
canonical kernel revision confirms the two headers used for these examples
are unchanged. Counting every equal-layout candidate as a list/tree writer
would therefore both assign wrong fields and include another record family.

The other 164 target-field candidates agree with the old record/member names.
Agreement does not validate the original layout-only shortcut; the seven
different identities demonstrate why its guesses must stay separate.

## Remaining gaps and consequence for U

Among the 37 unavailable stores, 19 encounter source values in other inline
frames, six encounter non-dominating descriptions, four encounter a source
type/path without an exact member match, and fourteen have none of those
observations on the followed pointer path. These categories overlap and are
diagnostic reasons, not independent failure counts. The analyzer encounters
114 unsupported debug descriptions across the selected function bodies;
none is an eligible expression on an unavailable store's followed path.

Tree update code accounts for many misses: `rb_insert_color` and `rb_erase`
each leave six selected stores unavailable. The `bpf_lru_pop_free` miss at
instruction 542 reaches a `bpf_lru_node` description whose embedded layout is
not resolved by this restricted struct walker. Source-aware value flow,
unions and pointer-cell attribution remain separate compiler work.

The missing BTF control is `list_sort` instruction 17: the old BTF pointer-chain
walker identifies its `list_head.next` write, but the debug-only walker finds
no eligible description on its address path. Debug recovery therefore cannot
replace the existing BTF argument/global and typed pointer-load paths.

These results support investigating retained source field descriptions plus
value flow for the 155 selected layout-only target candidates. They do not
provide an all-writer invariant, construction-phase proof, live-reference
proof or checked annotation. The previous native sorting/poison observations
still apply. Workstream U owns any product rule and its proof obligations.

## Attempts, raw evidence and verification

All raw for this prototype is under
**`results/proto-debug-list-tree-field-identity-20261010/`**, untracked and
compressed. The root name records the October 10 start; the completed final
diagnostic and publication are October 11.

[attempts.csv](attempts.csv) retains all four attempts. The first was explicitly
stopped with SIGTERM after 271.230 seconds, leaving 139 complete rows and one
truncated row. Its original target-only classifier left the hlist_bl example
unavailable. The second has no recovered exit record and no remaining process;
103 complete rows and one truncated row remain. Its termination cause is
unknown. The third was explicitly stopped after 156.133 seconds with 103
complete rows and one truncated row. Partial outputs are not complete runs.
[first](first-partial.csv), [second](second-partial.csv) and
[third](third-partial.csv) extracts preserve only complete rows, while the
original truncated bytes remain in their corresponding raw subdirectories.

The final unchanged field query completes with exit zero in 16.868 seconds,
producing all 208 rows. Its child-process cumulative peak is 1,381,236 KiB.
[host.csv](host.csv) labels all times as host diagnostics; its memory column
is the driver's cumulative child high-water mark, not a separate memory
measurement for every step. `analyze.gz`, `sites.tsv.gz` and `claims.tsv.gz`
retain the completed command/output and full tables. `inspect.gz` retains the
counterexample inspection. `first/`, `second/`, `third/` retain older commands,
sources and partial output; `sources/` records the final compiled sources.

The first interpretation blamed lazy metadata decoding. The observed reporting
code instead created a fresh metadata slot tracker for each printed operand.
The final diagnostic shares LLVM's `ModuleSlotTracker` over the unchanged
module. LLVM's own header documents sharing the metadata incorporation cost;
`slot-tracker-api.gz` retains that local LLVM 18 excerpt. This is evidence about
diagnostic setup, not a kernel performance benchmark or a controlled speedup
ratio. All 103 completed third-attempt field verdicts match the final run;
first-attempt differences are limited to the newly separated hlist_bl case.

Verification compares all 208 completed keys and original fields/locations
with the selected input and byte-checks the two main CSV conversions against
the compressed raw tables. `checks.json.gz` retains those results. The nine
adjacent CSVs total **209,812 bytes**, below 1 MB. No raw is deleted before this
analysis, extracts and lessons are committed and pushed. Compressed evidence
remains after publication; only redundant archived scratch may be retired.
