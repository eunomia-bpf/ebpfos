# Save values only when they survive a suspension

The generic C++ step compiler now keeps iteration-local values in SSA and
saves only values that a resumption could use before executing their
definitions. The priority bitmap and allocator records shrink, all six
selected implementations retain named KVM admission, and **5,120 completed
before/after results match separate native Linux**. Original-body admission
and BusyBox closure gains are **zero**; integration of the returning interface
and acceptance in a containing WK run remain open.

[Extract](live-loop-values-20261013.csv),
[runner](live-loop-values-20261013.py). Compressed raw:
`results/u-live-loop-values-20261013/`. No whole-image compilation/admission
batch, new KOperation, kernel change or annotation. Manual annotations remain
one, with zero added.

| Compiler-required record | Before | After |
|---|---:|---:|
| `_find_next_bit` | 56 bytes | 24 bytes |
| `find_next_clump8`, including its child | 96 bytes | 48 bytes |
| `pcpu_next_md_free_region` | 176 bytes | 64 bytes |
| `pcpu_chunk_refresh_hint`, including two children | 424 bytes | 168 bytes |
| `strnlen` | 72 bytes | 40 bytes |
| `strcmp` | 96 bytes | 48 bytes |

These are emitted record requirements, not measured kernel memory savings.
The execution fixtures keep their existing fixed-capacity storage.

## Compiler rule

The previous compiler demoted values that crossed basic blocks, even when
their definition executed before every use in the same finite traversal.
This invented persistent pointer cells and duplicated next values before
their header PHI stores. The new analysis temporarily adds an entry with
edges to the original entry and every resume header, computes dominance,
and removes that analysis entry. A PHI operand is used on its predecessor
edge. A value remains in SSA only when its definition dominates every use
in this graph. Header PHIs remain saved progress; other PHIs can remain SSA.
The analysis is recomputed after demotion can split edges or introduce loads.

Every path through the eventual dispatcher is represented in that analysis
graph. Keeping a value in SSA therefore cannot use an old value after
bypassing its definition. Values defined before a resumed inner loop or
captured before the outer loop still get their original typed storage.
Argument evaluation, memory reads, source conditions, PHI edge stores,
pending phases, completion and invalid-phase handling are unchanged. No
pointer is reconstructed by reloading a mutable source field. This grants no
pointee, lifetime, field nullability or write authority.

## Scoped KVM checks

The paired loads use identical prepared source units, compiler dependencies,
driver, authority tool, loader and fixture-free L1 image. The two compiler
snapshots differ only in `returning_loop_steps.h`. All twelve loads succeed
and explicitly name the selected body as safe. Real read helpers and the
allocator's update callee remain in the objects. Verifier limits are unchanged.

| Implementation | Slots before/after | Processed before/after |
|---|---:|---:|
| Bitmap child step | 143 / 139 | 177 / 285 |
| Bitmap caller step | 215 / 206 | 274 / 376 |
| Bitmap caller group | 342 / 333 | 401 / 503 |
| Allocator child step | 198 / 179 | 231 / 211 |
| Allocator caller step | 467 / 442 | 1,042 / 999 |
| Allocator caller group | 562 / 537 | 1,137 / 1,094 |

Less saved state does not guarantee less verifier work: keeping bitmap values
in SSA increases explored states, while allocator work decreases. No runtime
timing or general performance improvement is claimed. Both arms already
admitted as finite implementations; these are not newly admitted originals.

## Execution and controls

The actual `_find_next_bit` source body runs natively in a separate guest.
Before/after compiled groups each complete 512 inputs, giving 1,024 matches.
Inputs cover zero size, word boundaries, empty/full/sparse/alternating words,
partial tail words, starts at or beyond the size and the largest unsigned
start. Valid backing storage permits up to 524,288 bits, including scans of
8,192 words that require many physical entries. Each result also satisfies
an independent scalar bit-search model. All source bitmap words and guards
remain unchanged. Both arms retain 12,742 pending entries, 14,278 total
entries, 512 completed idempotence checks and 512 invalid-phase refusals.
The controller reports a failure if completion exceeds its test allowance;
that allowance is not emitted into Linux code or used as a source exit.

The original `strnlen` and `strcmp` controls each arm complete 2,048 inputs,
giving another 4,096 matches. Complete result/guard streams match the separate
native guest, with unchanged source bytes, alias choices and size limits.
Both arms retain 10,273 pending and 14,369 total entries, including 2,048
completed idempotence checks. These execution inputs use the existing private
memory/probe-read transport, not live kernel objects. No allocator original,
zone/ring entry, shared field or BusyBox replacement executes.

The new host control completes 1,500 cases with a mutable pointer source.
An iteration-local loaded pointer crosses branches and a non-header join
without entering the record. A pointer captured before the loop and a pointer
defined in an outer loop but used after inner-loop suspension both retain
typed persistent cells. Source pointer choices and mutations match, including
completion and invalid phases. Five existing suites also pass: 1,200 ordinary
loops, 800 nested calls, 2,400 cursors, 3,000 resumed NULL checks and 3,600
prefix-object cases. These 12,500 host comparisons are compiler diagnostics,
separate from KVM execution evidence.

Final source cleanup emits bit-identical measured bitmap and allocator
modules. The raw archive retains both compiler trees, selected inputs,
generated modules/objects, helper executors, complete host controls and guest
commands/serial/output/verifier logs. LLVM18.1.3, four CPUs and one GiB KVM;
candidate image `537ff7025036`, separate native image `b068d04e3e74`, reused
in place. Full hashes are in the CSV. No canonical IR, BTF or image is copied.

WK's sole active run froze its earlier compiler. Latest completed U clusters
remain 197 infinite-loop and 184 jump-limit failures; the two priority roots
each block 848 overlapping BusyBox paths. Ordinary callers still need the
returning ABI and retained argument/resource/context contract. Any remaining
captured pointer cells need typed storage checked by L1. This rule is a
compiler improvement to those finite implementations, not a claim that the
original dependency closures are resolved.
