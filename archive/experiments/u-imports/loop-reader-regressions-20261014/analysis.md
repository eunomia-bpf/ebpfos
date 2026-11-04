# Recover bitmap progress after read-address conversion

The **16-function U regression group gains ten complete KVM loads** from one
compiler rule. All ten bitmap scans recover. Five V control callers retain
admission. `parameqn` already admits with the preceding U compiler and gains
no credit here. The remaining five U losses still reject: `btf_ctx_arg_idx`,
`trace_probe_compare_arg_type` and `trace_probe_match_command_args` reach
8,193 jumps; `hash` and `htab_map_hash` process 1,000,001 instructions.

Raw: `results/u-loop-regressions-20261014/`. [2,103-row extract](data.csv)
includes every completed paired load, object/authority hashes, ten proof
controls and 2,048 separate-native comparisons. No whole-image batch ran.

The address ABI conversion introduced before callback lowering in
`e165f33f3` outlines ordinary loads into independently checked readers and
conservatively changes caller memory attributes to read/write. The old
periodic bound requires a read-only function and refuses every call; it
therefore misses the same ordinary reads after conversion. A controlled
`_find_next_bit` prefix comparison isolates this ordering: moving that
conversion after the bound retains its complete 64-bit period, while the
current ordering previously leaves the loop unchanged.

`periodic_read_loops.h` now checks the loop's effects directly. It requires
the original progress and nonsynchronization promises, one modular integer
state, and deterministic operations. A call qualifies only when its exact,
non-interposable body is an existing checked single-load reader, with no
volatile or atomic access. Opaque, convergent, bundled and incompatible
calls refuse. The enclosing function's conservative memory summary supplies
no determinism fact. Writes outside the loop do not alter its fixed inputs;
writes inside still refuse. The original complete period and source exits
are retained through existing stock synchronous callbacks. No pointer,
initialization, extent, lifetime, non-null or field-authority fact follows.

All 21 scoped roots retain their real callees; none has an unresolved edge.
They use WK `221458Z`'s matching prepared source, BTF and other frozen
compiler products. The before loop plugin is the previously verified
`29ab7fd5f` candidate; the after plugin changes only this header in its frozen
source tree. Exactly ten objects change. All 21 authority tables remain
byte-identical. LLVM is 18.1.3. Guests use four CPUs, 1 GiB and the unchanged
L1 verifier, image SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The original group loads verify bodies and never execute their entries.

The verbose group retains all ten successful candidate receipts. Several
baseline budget failures fill diagnostic buffers and time out during log
retries. A second complete paired group uses stock log level 4, recording
statistics and terminal errors without instruction traces: all 42 attempts
finish. This changes diagnostic output only. The CSV uses those completed
results; partial verbose attempts remain raw. The three guest chunks are
resource divisions of one selected group, not separate function probes.

The representative execution links original `_find_next_bit` and
`find_next_clump8` source with the existing bitmap fixture, applies the same
early address conversion, and retains all comparisons and outputs. Before
rejects an infinite loop at instruction 64 and executes zero cases. After
completes 2,048 cases, exactly matching a separate native Linux KVM guest,
image `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Checks include the returned bit and clump, original output word, prefix
effect and neighboring words. This bounded differential is not a whole-image
proof. The existing periodic host test retains 63 full-period matches and
six refusals; the new C++ test accepts direct/outlined ordinary reads and
refuses volatile/atomic reads, added stores/calls, convergence, and missing
progress or nonsynchronization.

Initial setup failures (missing libbpf include path, compilation starting
before the candidate plugin existed, fixture target/header and wchar flags,
and an omitted authority object in the compact loader link) are retained.
Corrected builds and completed receipts determine the results above.
Compiler commands and selected source snapshots are compressed with raw.

Containing WK acceptance remains pending. `pcpu_next_md_free_region` still
rejects nullable metadata arithmetic at 63/60 processed; the real callee in
`pcpu_chunk_refresh_hint` still rejects at 682/877,432. Neither allocator is
repaired by this read-only rule. Annotations added: zero; U total: one.
