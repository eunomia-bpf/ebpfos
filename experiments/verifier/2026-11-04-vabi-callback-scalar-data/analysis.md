# Scalar records in direct callback data protocols

## Question and generic repair

The last C replay left two first refusals: R2 must be referenced or trusted.
Both pass a scalar-only record to an own-body typed callback. The existing
producer's pointer-bearing-storage filter kept a byte-view input, although
the callback ABI requires a nominal record. The implementation backlog and
landed VERIFY/VPOINTER work were checked first; this remains callback data
contract derivation, not provider effects or a general pointer producer.

Remove that storage-shape filter and its recursive walk. Every exact complete
source record consumed by a checked callback now uses the same data protocol,
independently of its members' types. Existing exact source-record identity,
ordinary prototype, callback guard/mandatory/count proof, explicit roles,
qualifiers, source access and owner NULL-domain checks remain. An ordinary
byte buffer without this exact callback consumer retains its ABI.

Forwarding without an access remains nullable. Each ordinary caller must prove
the declared object or permitted literal NULL, and the callback still checks
its own NULL requirement. No LLVM optimizer assumption, runtime instruction,
target/effect grant, scalar-to-pointer capability, typed-store/field/lifetime
relaxation, function-specific rule, kernel rule or tier decision changed.

This is C direct scope only: own-body indirect calls and their checked
interfaces, with no callback-target traversal through deeper callee chains.
T is finished; V remains stopped.

## Setup and completed comparisons

Fresh paired production frontends share an immutable main 6ed5d38d5b SDK and
modified LLVM 18 backend. Baseline uses the pre-change header; candidate uses
the new producer. Preprocessed frontends and actual link commands are retained
under /workspaces/vabi-inputs/callback-scalar-data-2026-11-04.

Both arms use the retained count-protocol kernel associated with published
kernel 0b258056c, its BTF/config and recorded common working overlay. No kernel
change/link, fresh whole Native49 build, full make test or tools.eval measure
ran. The old Native49/load IR inputs remain fixed.

E9 ran before C310: 250 sample roots plus 25 extra records, 271 configured
loads per arm and four absent extras. Its inherited capability labels remain
plan labels, not full C delivery. C310 freshly emits and offers the same 212
original unsized-callback plus 98 original callx roots in each arm: 620
canonical load attempts. Config and CSVs link the retained recipes and raw
results/vabi-callback-scalar-data-2026-11-04 receipts.

## Results and next refusals

| Comparison | Before | After |
|---|---:|---:|
| C310 callback-data trust first refusals | 2 | 0 |
| C310 verified | 7/310 | 7/310 |
| C310 trusted | 268 | 268 |
| C310 pipeline_bug | 35 | 35 |
| C310 callx target refusals | 71 | 71 |
| C310 input-buffer refusals | 4 | 4 |
| C310 pointer-provenance first refusals | 55 | 57 |
| E9 sample verified | 3/250 | 3/250 |
| E9 sample trusted | 211 | 211 |
| E9 sample pipeline_bug | 36 | 36 |
| Focused compiled-call admissions | 17/51 | 21/51 |

**Newly verified canonical functions: 0. Lost verified functions: 0.** No
function moved to Native. Clearing a first diagnostic does not close all
callback protocols or later data-trust barriers.

Exactly two canonical objects change: serial8250_set_ldisc and
serial8250_set_termios. Each gains a trusted, nullable exact data record at
argument 1; each next fails **Possibly NULL pointer passed to trusted arg1**
and remains trusted. The const third input in the latter remains untrusted;
this step does not claim its later requirements are discharged.

All 310 executable-section sets are identical; 308 whole objects are
identical. E9's 275 emission records retain byte-identical objects and all
sample barrier counts are unchanged.

## Focused validation and trials

The existing host harness passes **113 controls**, with instructions,
contracts and idempotence preserved. It checks the same exact-record,
guard/mandatory/count and negative role/prototype cases for scalar-only
storage too; no pytest item was added.

The existing required-callback KVM test passes **102 loads**, 51 per arm.
Four new focused admissions cover guarded and count-checked scalar data and
their callback-NULL zero-count callers. The final fixture uses the original
scalar raw-spinlock subrecord of the trusted current task and paired
production codegens throughout. Scalar addresses, nonzero NULL callbacks,
wrong prototypes, explicit untrusted/read-only roles and nullable forwarding
remain negative. All 51 executable-section sets are identical.

Eight accepted zero-count controls execute 256 inputs each: **2048 results
zero**, no execution errors and no Native callback invoked. In particular,
no Native spin-lock callback executes. These are load/execution controls,
not canonical gains, complete target publication or Native effect proofs.
The final KVM run passes in 18.16 seconds.

Retained failed trials are separate from that result. A duplicate generated
record first stopped C compilation. An allocation fixture then hit the
modified backend's unsupported llvm.bpf.btf.type.id intrinsic. A split stock
caller initially contained an unused eight-argument definition unsupported
by that backend. After excluding it, the linked allocation trial offered
102 loads but both arms rejected its local type ID as non-struct before the
new callback checks. No linker/allocator/type-ID fix is claimed. The final
fixture removes all allocation, stock-caller and static-linker dependencies;
no production compiler or verifier behavior was relaxed to pass these trials.

A signed-count diagnostic found no additional C candidate beyond the
already handled UART case. No signed-count or kernel repair was made.

## Resources, cleanup and limits

Memory was checked before guests; available memory stayed above the 12 GB
preflight threshold. Only one own guest ran at a time and no whole-kernel
job ran. All jobs finished before final cleanup.

No superseded unreferenced own scratch existed at turn start. The finished
diagnostic scratch reclaimed 3522560 allocated bytes. Exact-byte hardlink
deduplication preserved named inputs while reclaiming 345948160 allocated
bytes across 952 paths. Deleting final replay scratch reclaimed 27607040
allocated bytes. **Total this turn: 377077760 allocated bytes reclaimed.**
No peer scratch or named historical input was removed. Retained VABI inputs
use 11908894720 allocated bytes by du, below 15 GB. Recipes and raw receipts
remain; no own scratch or replay job remains.

The repair composes checked nominal data protocols across scalar and
pointer-bearing records. Remaining C work must derive the next direct
callback protocols from actual source and BTF obligations, including the
observed NULL-data domains. This result does not establish non-NULL fields,
target closure, general object lifetime, provider effects or whole-image
verified coverage.
