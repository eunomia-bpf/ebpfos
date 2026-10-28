# F3: three running-system instances

The object-lifetime and distributed-trace extension is merged in
`e1d94289263684655ffb0d782755146275a6b21e`. The plugin instance constructs
creation under an old factory, a factory change, and creation with a different
layout. Its return theorem keeps both required newborn entries although neither
was present at capture; it preserves their layouts and direct-read results.
The general scoped certificate applies to arbitrary admitted read histories.
The logical field layout and ownership are checked; native C allocation,
initialization and compilation remain contracts.

The distributed instance now derives an exact live-to-fixed request trace,
including node, producing version and response labels, for finite and infinite
histories. The two native workers are separately compiled implementations;
selection occurs at deployment, without a per-message version guard. Retained
storage is read before new writes can hide its loss after worker replacement.

`make formal` passes. The final full `make test LIT_JOBS=8` passes with 1,566
host tests, five skips and 59 deselections; all 346 supported lit cases pass,
with 201 unsupported. The first attempt exposed a host ABI harness dependency
on newly added kernel aggregate-return helpers. The fix compiles the actual
kernel classifier and size resolver and translates libbpf's member indices
correctly; it does not replace safety behavior with a stub. Both attempts are
retained in `results/formal-objects-kernel-current/`.

The full current Lean project, the object host with different C field offsets,
and the distributed worker illustration all pass in a real KVM guest under
`results/formal-objects-instances-final/`. A separate kernel guest uses the
production component library and generated verified BPF operations tables.
Old and new objects keep their selected methods after factory return; a dup
keeps the new object alive after its original descriptor and version handle
close. Both versions remain callable after factory detach and handle release.
Final object close permits module removal. Raw observations, verifier logs and
exit statuses are in `results/formal-objects-kernel-current/`; build and launch
recipes are `object-host-config.json` and `object-kernel-config.json`.

That kernel case retains one object layout. The host case exercises two
layouts. Neither extends the scalar source/ISA certificate to the arithmetic
operations-table fixture or proves the native allocator, x86 JIT or Linux
ownership extraction. The source map names the new lifetime rules and these
concrete trust boundaries.

The instruction/source and scoped-entry bridge is merged on main in
`cd4d7e803f`. The previous blocked status was wrong: implementing that bridge
belongs to FORMAL. This item now has a checked instance in each requested
setting, with each instance's exact fragment and trust boundary stated.

The eBPFOS instance uses whole native-callable scalar leaves. The shared LLVM
effects tool reads a constant-return source definition and the complete ELF
function extent. It emits actual instruction fields and the source result;
Lean checks their correspondence. Scalar instruction histories preserve every
heap address and refine the source return. A constructive termination theorem
also gives the complete run. The entry bridge derives the selected body's
admissible scoped commands from instruction execution, then applies the
running-system theorem. It does not assume that body refinement as a premise.
Own/peer representation and effect certificates cover arbitrary accepted heaps,
not just the observed return values.

The two versions' source bodies and load anchors use ordinary Clang, llvm-link
and llc. The native entry link selects the named verified global subprogram;
its load anchor never runs on the patched Linux call path. The shared tool's
`scalar.py` command exports and proof-checks before deployment. The build recipe
is `scalar-build-config.json`; exact inputs remain under
`/workspaces/formal-inputs/scalar`. Generated Lean modules are included in the
movable project. Unsupported source effects/instructions obtain no certificate.

`make formal` passes, and the accepted current project builds with Lake in a
real KVM guest on the development kernel. Raw output is under
`results/formal-f3-scalar-proofs/`. A separate actual entry-link kernel run
loads and JITs four programs in the verified tier. It co-runs both versions in
separate cgroups, upgrades one scope, and returns it to retained old code.
The other scope remains at its selected generation; the native peer's results
remain unchanged. The programs report 56 JIT bytes each. The observed scoped
pairs are 63001/63002 versus 64001/64002, both new after upgrade, and the original
mixed pair after return. Raw verifier logs, observations and statuses are in
`results/formal-f3-scalar-callable/`; compiler identities are in `compiler.txt`.

The full `make test LIT_JOBS=8` passes: 1,558 host tests pass, five skip for
prepared inputs and 53 are outside the host selection. All 346 supported lit
cases pass; 201 remain unsupported. Raw output is retained with that KVM run.

Earlier failures remain visible. Lake segfaulted in the small entry-link kernel
before proof compilation, so proof checking uses the full development kernel;
actual BPF execution uses the entry-link kernel. Direct load anchors passed
the verifier but failed linking with EPROTOTYPE. The correction follows the
existing named-global-subprogram ABI rather than weakening its checks. These
failed raw runs are `results/formal-f3-scalar/` and
`results/formal-f3-scalar-execution/` and have CSV records.

The in-process plugin and distributed storage/message models, local contracts
and native examples were merged in `65682caa0b`. Their actual guest execution
and Lean build are retained under `results/formal-f3-checked/`. The plugin uses
direct private loads and identical shared stores with retained code through
return. The distributed example has separate TCP node and storage processes;
node replacement retains the storage service. Its checked model preserves
acknowledged keys and node request versions. No C/compiler bridge is claimed
for either native illustration, nor crash durability, consensus or partition
liveness for the distributed fragment.

The eBPFOS result is a verified-body fragment under explicit native platform
contracts: LLVM parsing/object extraction and the C frontend, the x86 JIT,
native kernel behavior, and cold ABI/boundary/publication/lifetime mechanisms.
It is not a formalization of every Linux instruction or arbitrary changed
body. The general source map names each rule's counterpart and remaining
obligations. Whole-kernel execution and arbitrary layout/weak-memory/compiler
proofs are not silently credited to this instance. These are stated scope
limits, not a reason to leave this lane's implementation undone.
