# G: exact named native integer storage

The complete original pointer-provenance class gives **137 -> 138 verified /
3471**, **3334 -> 3333 trusted**, and **0 -> 0 native**. Newly verified:
`valid_phys_addr_range`; lost verified: none. The target first-rejection count
is **pointer_provenance 2029 -> 2019**. Of ten roots clearing that class, one
verifies and nine expose successors: seven Native-call contracts, one field
authority and one memory bound. Both admission gain and target-class movement
are progress metrics; a zero admission gain does not require switching away
while the target count falls.

| Outcome / first rejection | Before | After |
| --- | ---: | ---: |
| Verified | 137 | 138 |
| Trusted | 3334 | 3333 |
| Native | 0 | 0 |
| pointer_provenance | 2029 | 2019 |
| native_call_contract | 408 | 415 |
| field_authority | 302 | 303 |
| memory_bounds | 52 | 53 |
| offset_bounds | 58 | 58 |

Other first-rejection counts are unchanged. These are controlled class results
on the retained Native49 image and preceding G/E compiler artifacts. They do
not update the passing whole-image share or NUMS's six numbers. The next turn
replays composed current main, following the maintainer's correction.

## Mechanism and safety

An unresolved compiler-generated address-only declaration could remain untyped
even when native BTF and ELF already describe its exact strong integer object.
The existing scalar linker-reference path recognized only zero-sized aliases
to another backing object. Extend that same path to a strong, sized named
allocation, preserving the existing closed, complete integer-read proof.

The new route requires one unique native VAR and one persistent DATASEC entry
whose section, offset and extent exactly match the real ELF allocation. The
ELF object must be strong, nonoverlapping under the existing identity rule and
satisfy the caller declaration's alignment. Native and LLVM scalar widths,
complete integer representation, constness and existing qualifier/contract
checks remain. Weak or ambiguous symbols, init/exit/per-CPU allocations,
pointer cells, Boolean encodings, partial views, unknown contracts, writes and
escaped addresses acquire no new role. Missing caller debug data does not
substitute for missing native C type or allocation evidence.

This rule applies to every qualifying declaration and binding point, without
function-name predicates or annotations. It creates no allocation, pointer
capability or write authority. Typed-store, field, lifetime and tier rules are
unchanged; rejection remains trusted. Every original instruction stays: all
**3471 BPF executable sections are byte-identical** across arms. No ordinary
call, wrapper, check or normalization operation is inserted.

The automatic source/native predicate scans all 3471 roots. It reaches 43
modules, all referencing the same native cell in this cohort; that observed
name is not a selector in product code. The other 3428 modules cannot enter
the changed path and retain their exact baseline objects. All 43 changed
modules pass source-body `llvm-diff-18`; all 43 before controls reproduce their
complete baseline BPF objects byte for byte.

## Execution and reproducibility

[whole-class-config.json](whole-class-config.json) records the before/after
SDKs, compilation receipt, original Native49 object, unchanged encoded-source
kernel and raw batches. Both SDKs share one captured implementation; the
before arm removes only this repair. Existing frozen census and codegen tools
package both arms. The before control is the completed enclosing-alignment
class replay, with exact root-object identity checked again here. Every after
root receives a fresh actual load in 55 batches of at most 64 roots, using a
2048 MiB KVM guest and VERIFY's original-priority verdict driver.

The focused paired real load moves **0 -> 1 verified / 1**. The host suite
passes **2 tests in 119.62 seconds**, including exact named reads, unchanged
bodies, writes, address escape, width/pointer mismatch, weak source/native
symbols, wrong native coordinates, unknown variable contracts, init storage
and overstated alignment. Existing test items are extended; no host test item
is added. The production storage plugin builds. [checks.json](checks.json)
retains commands and logs.

The replacement container's broad pytest bootstrap lacked Clang AST headers
for an unrelated tool and stopped before executing tests. The focused modules
build their own dependencies; `--noconftest` executes both host tests. No setup
failure counts as a test pass. An initial before snapshot included a concurrent
unrelated header edit; it was rejected and replaced with the common captured
SDK pair. Raw bitcode bytes and printed predecessor-comment ordering also
proved unsuitable as equivalence checks. The final controls use source-body
comparison and exact complete BPF-object equality. Rejected preparation
attempts remain separate from final compiled/load receipts.

A low-memory wait was killed with exit 137 before any whole-class guest began;
the Workspace container restarted. Persistent compiler profiles, focused
results and source inputs survived. After recovery, memory was available and
the final whole-class run completed all 55 batches. No restart, credential,
placement or runtime configuration change was performed by this workstream.


An extra isolated invocation of the committed `graph-cache` assertion's mode
returns 2: HEAD's test contains that assertion while HEAD's fixture has no such
mode. This predates this repair. The existing foreign working-tree removal of
that assertion was preserved and is excluded from this commit; the two focused
live-worktree tests above pass. This unrelated baseline control is recorded
separately, not counted as a passing check.

## Residuals and cleanup

[changed-modules.csv](changed-modules.csv) retains all 43 changed roots and
exact successors; [whole-class-transitions.csv](whole-class-transitions.csv)
accounts for all 3471. VERIFY's active work was checked; this step changes no
P/provider contract. Native-call successors remain VERIFY-owned. Remaining
G/E work follows observed target movement and complete chains, rather than a
zero-admission stop rule. Land this repair so mechanisms can compose, then
replay current main before selecting the next G/E repair.

Removed **12,939,264 allocated bytes** of owned superseded trial and diagnostic
outputs, after live-owner and current-input checks. Other workstreams' scratch is
untouched. Active owned guest scratch was observed at **29,413,376 bytes**,
below the new 15 GB limit. That directory is gone after normal runner cleanup;
per-guest automatic cleanup is not added to the manual reclaimed-byte total.
The retained current SDKs, source inputs and receipts remain. [cleanup.json](cleanup.json)
records the exact removal list and scratch observation. No `tools.eval measure`
or design-file edit is performed.
