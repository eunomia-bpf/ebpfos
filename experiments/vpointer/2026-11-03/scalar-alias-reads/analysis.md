# Source-less scalar linker alias reads

Question: can a linker name lacking a C debug declaration read its exact native
integer allocation without claiming a pointee, a source declaration or write
permission?

The existing scalar-alias resolver already proves that a strong, zero-extent
ELF alias names the sole matching allocated object at exactly its base. It
checks width, alignment, section lifetime, TLS/per-CPU exclusions, constness,
BTF VAR identity and variable contracts. The new read profile additionally
requires a complete native integer word and a closed LLVM address-use graph
containing only full-width, fixed-offset integer reads. Pointer-valued backing
storage, pointer loads, partial reads, writes, escapes and atomic accesses do
not qualify. Native type contracts and Boolean encodings remain excluded.

The binder uses the real native storage description and retains an explicitly
empty source witness. It never turns that generated description into evidence
of an original C declaration. Existing persistent-allocation, physical-layout,
field-authority and typed-store checks remain. No function name is recognized
and no function receives an annotation. No instruction or ordinary-path check
is inserted. Alias resolution changes a symbol spelling to its proved identical
native allocation address.

## Setup and result

Both arms use the same 47 fixed roots from the passing Native49/AOT51 pointer
class, the same prepared source, kernel, native object and codegen. Their C++
SDK and libbpf archive are captured; only the owned alias read-profile repair
is overlaid in the after SDK. Package with the retained census helper and use
shared constant-pool preparation plus the original-verdict exporter. Both real
KVM batches completed with 2048 MiB guests.

| Outcome | Before | After |
| --- | ---: | ---: |
| verified | 14 | 15 |
| trusted | 33 | 32 |
| native | 0 | 0 |
| pointer_provenance | 29 | 28 |
| field_authority | 2 | 2 |
| return_abi | 2 | 2 |

`jiffies_read` moves from `R1 invalid mem access 'scalar'` at instruction 2 to
verified. The other 46 outcomes are unchanged; there is no newly verified loss.
All 47 exported executable sections are byte-identical between arms. The new
verified function has no successor rejection. The remaining class members keep
their recorded causes in `results.csv`; other workstreams retain their classes.

## Validation and limits

All nine existing relocation unit cases pass. The extended existing case checks
fresh and retained source-less aliases, volatile reads, wrong pointer kinds,
partial reads, writes, escapes, atomic refusal, unchanged LLVM operations and
idempotence. Raw atomic-load IR is not independently passed to llc: its ordinary
memory lowering belongs to the compilation pipeline. The before SDK fails the
new positive source-less alias control; the matched after SDK passes all of
that control's positive and negative cases.

The first pytest invocation attempted unrelated global bootstrap tools and
stopped during migration-tool compilation. The focused invocation cuts off that
unneeded root conftest while running the actual nine tests. An earlier fixture
attempt reached LLVM's unsupported raw atomic-load codegen; the final control
checks refusal and unchanged atomic IR instead. Neither failed setup is counted
as a source-function verifier rejection. Raw logs are retained alongside the
successful receipts.

This selected replay isolates one newly verified C function. It is not a result
for all 3,471 members and does not update NUMS. The separate complete-class replay
uses the same original function identities, with per-root compiler checkpoints.
The shared container's automatic OOM restart interrupted that preparation; 189
completed checkpoints and all source inputs survived. The interrupted processes
receive no native classification or verifier verdict.
