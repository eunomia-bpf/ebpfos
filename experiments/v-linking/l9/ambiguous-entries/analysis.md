# Keep ambiguous Native entries in their configured holders

Question: can automatically derived holders replace distinct Native entries
with the same spelling, while preserving the configured body of each
header-defined static function?

Setup: the live Core lookup requires a unique physical function address for a
name. A stock ftrace entry alone does not make a repeated static spelling a
unique target. The shared reader now derives that ambiguity from all resident
Native function addresses and keeps those bodies private to their holders.
It retains their actual physical entry records. Compiler, verifier and JIT
decisions are unchanged.

The real input exposed a related join error. Header statics can share a
file/line/declaration identity while belonging to different compilation units.
The old join assigned each represented IR function the other unit's physical
definition as well, creating private-member cycles and pulling foreign bodies
into each holder. The existing reader now uses the IR definition's configured
unit to separate represented physical definitions. It keeps true inline copies
and records for missing-unit intake; it does not manufacture a body or discard
an unresolved owner. Each holder remains independent.

Focused host controls use real linked Native functions and LLVM modules. The
previous reader fails the ambiguity assertion. An intermediate reader that
handled ambiguity but not header instances fails the independent-member
assertion. The final reader passes both, plus existing private-convention,
module-holder and configured-caller intake controls. No reserved entry or NOP
padding is added.

The KVM input extends the existing storage fixture. Its separate units retain
same-named local callbacks and same-named local tables. Their original callbacks
return the same Native result; replacement bodies use different configured
constants. Native code is built with Ubuntu Clang/LLD 18.1.3 and the existing
single LINK build. The unchanged retained Linux 7.1.8 #61 guest and matching
loader convention are reused. These are matched prepared inputs, not a
clean-current-HEAD kernel build.

The read-only discovery ELF omits only the module marker symbol, to exercise
physical-name ambiguity independently of the already supported module-local
rule. Guest module code is not stripped or patched by that diagnostic. This
is a Core-style discovery input, not a Core-private execution claim.

The existing compiler pipeline discovers the holders and compiles their actual
Source bodies with the modified upstream LLVM BPF backend. The normal verifier
accepts the callbacks. The existing image transaction publishes the derived
fields through default per-view mappings, with no object-owner adoption or
standalone ambiguous text target. Calls through the original table locations
produce distinct configured results, 337 and 3337; rollback restores 37 in
each location. The guest also releases the module successfully.

| Focused control | Result | Raw evidence |
|---|---|---|
| Previous reader on repeated physical names | Fails holder assertion | `results/autobind-l9/ambiguous-entries/before-unit.log` |
| Ambiguity-only reader on shared header instances | Fails independent-member assertion | Same run's `before-unit-header.log` |
| Final reader, private entries and configured intake | Pass | `unit-final.log` |
| Automatic holder image in KVM | Verified eBPF; configured results remain distinct | `kvm/ambiguous_holders/run/controller.stdout.gz` |
| Native baseline, rollback and module release | Pass | Same guest's check and release files |
| Existing manual storage controller path | Pass | `regular-kvm.log` |

Earlier guest attempts used the old manual probe: a complete component object
required unrelated map preparation, and its scalar replacement used a different
named Native contract from the private callbacks. Those attempts fail before
publication and remain under `wrong-probe-kvm/` and `wrong-context-kvm/`.
The new fixture variant exercises the compiler-derived private contexts through
the existing automatic image arm. The original manual storage arm retains its
checks and passes separately. The controller now prints actual storage results
so equal constants cannot hide a configured-unit mix-up.

Limits: the ambiguity rule follows the current resident-entry classification.
Known represented local header definitions are separated; missing-unit and
inline records retain the existing intake semantics. Core-style discovery is
host tested, while the execution control is a module. This is not a general
Native ABI or code-escape proof. It does not solve queued-operation inheritance,
mutable holders, complete retirement or full subsystem/container acceptance.
The staged-Native escape investigation remains open; no retirement change is
included. No coverage or performance measurement, full suite or whole-kernel
instruction-parity claim is made. Complete L9 remains open; L5 follows it.

Conclusion: ambiguous Native names no longer create standalone targets that
cannot identify a physical body. Their configured Source instances remain in
their own holders, with distinct verified KVM execution and rollback through
the existing mapping mechanism.
