# Source NULL checks and checked nullable pointer calls

The largest published U group contains **29 reference/trust failures**.
This step changes one object, `dput`, and adds **zero admissions to the
unchanged WK cohort**. Its byte-buffer caller cannot satisfy the new typed
interface. With a valid NULL test caller, the unchanged original `dput` gains
**one independently checked body and one complete load**. This supplemental
diagnostic is not an actual caller closure or BusyBox gain.
[All 58 paired group verdicts, contracts, probe results and differential
records](data.csv) distinguish those measurements. WK's next containing
acceptance remains pending.

## Compiler rule

The existing native-pointer requirement now retains the source's NULL case.
Every executable use of the formal must be a NULL comparison or unchanged
forwarding to a checked consumer. Every non-null consumer must be dominated
by the non-null edge of the source check. The compiler emits
`arg:trusted` plus `arg:nullable` and carries that checked interface through
ordinary direct forwarders. It inserts no source guard and infers no field
lifetime, reference transfer or all-caller trust fact. Every caller must
supply a matching trusted pointer or NULL; existing address-space and modeled
lifetime restrictions remain.

Function-level `context_acquire:` and `context_release:` source annotations
remain on the unchanged native declarations and calls. They do not change
the pointer parameter type requirement. Unknown signature annotations,
parameter annotations and qualified/optional native pointers remain excluded.
This change proves no synchronization state. The first candidate conflicted
on `swake_up_one`: one consumer takes the first embedded member, another
takes the enclosing object. Selecting only requirements matching the source
parameter description preserves its old enclosing contract; the verifier
still checks the embedded native argument. The final object is byte-identical
to the baseline. The host counterexample and 23 controls cover that case,
guard dominance, reloads, escaping pointers, explicit untrusted input,
optional interfaces, opaque records and transitive nullable forwarding.
Twenty existing object-argument controls also pass.

The execution fixture exposed SelectionDAG folding a pointer-or-NULL select
into a bitwise AND on the pointer. At the checked nullable call, the compiler
now preserves that selection with branches and a private pointer spill.
Defined conditions choose exactly the original value. Freezing the predicate
avoids introducing branch-on-poison undefined behavior; no pointer is frozen
or reconstructed. Volatile accesses to the private, unexposed stack slot
retain the branches through code generation. Stock verification checks the
spill, reload and selected pointer; this grants no type or lifetime to an
integer address. Original `dput` operands and source writes remain unchanged.

## L1 checker repair and execution

The first invalid-control harness unexpectedly loaded and executed a scalar
caller; the guest reported a native exception. That attempt establishes no
valid execution. All subsequent invalid controls are **load-only**. The
approved global argument checker lacked two checks: its nullable type set
could admit a nonzero scalar, and NULL acceptance did not retain scalar
precision, allowing another scalar arm to reuse the accepted state.
Kernel **215e4ffe8** rejects nonzero scalars for typed global pointer contracts
and invokes the verifier's existing precision tracking when accepting NULL.
The first scalar-only repair still admitted the mixed control during loading;
the final precision repair rejects it. The changes only add checks, retain
probe-only untrusted address interfaces, and change no budget or analysis.
The kernel commit was pushed before the parent gitlink.

Final clean KVM runs admit the valid fixture and original NULL-caller probe,
reject the before compiler and mixed invalid caller, and match
**2,048/2,048** records against separate native Linux: 1,024 NULL cases and
1,024 current-task cases. The native oracle uses `/proc/self/status` ownership
from Linux's original task-owner path, then applies the same scalar/null
combination. Both guests have root ownership; this bounded check does not
prove foreign-task ownership, credential changes, all source callers or
complete BusyBox execution. Existing original `task_dump_owner` remains the
declared native dependency. No new native entry or KOperation was added.

## Recorded inputs

Raw is compressed under `results/u-nullable-trusted-forwarders-20261014/`.
`fixed-scope/` holds 58 complete receipts on the final stricter image;
`probes-*`, `execution-native-*`, `execution-bpf-*`,
`scoped-object-hashes.json.gz` and `readback.json.gz` hold the final evidence.
[report.py](report.py) checks verdicts, object identities, authority equality,
the rejected load-only control and every differential record. All 29 paired
authority tables and the probe's tables agree. Twenty-eight group objects
are unchanged; `dput` gains the two generated declaration tags.

Final L1 image SHA256 is
`9a5bdef670915a238e4284f33e0b717718e256fce323dc42bc88257813f61d5f`;
BTF-bearing vmlinux is
`0223b59795eddb429b6861758da16b0b3412816cf0ddd1bc36346bfe126c5576`.
Separate native image is canonical
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
LLVM is 18.1.3. The compiler pair uses the previously frozen native-contract
pass, based on `bd50987d7`, plus this header change; no concurrent compiler
edits enter that pair. Group guests use four CPUs/4096 MiB and WK's loader;
execution/probe guests use four CPUs/1024 MiB. Verifier limits stay unchanged.
The new image replaces only the verifier object in the retained native
archive, using Linux's link/BTF/boot tools. Canonical IR, BTF and images are
reused in place. The baseline archive's retired verifier object is replaced,
not recovered by copying an image.

`initial-selection/`, `initial-pointer-selection/`,
`initial-nullable-checker/` and `initial-precision/` retain the failed type
selection, pointer code-generation stop, initial native exception and
load-only precision counterexample. Earlier group receipts are separate
from final `fixed-scope/` results. Failed verifier-header and system-pahole
attempts are retained; the final build uses the current matching verifier
headers and the pinned BTF tool. No failed attempt receives admission or
differential credit.

Both allocator closures remain blocked by nullable metadata arithmetic:
`pcpu_next_md_free_region` last matching standalone receipt is 63/60
processed; its real call inside `pcpu_chunk_refresh_hint` is 877432 processed.
This step does not rerun or repair them. **Safety annotations added 0;
production total 1.** Actual caller producers, field/callback lifetimes and
construction/linked/deleted phases remain open.
