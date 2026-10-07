# Ops-table closure test

**Stock KVM admission succeeds; 5,120 separate native/eBPF cases match with
zero differences.** This synthetic source closure adds zero configured-image
admissions. No pipe subsystem closure or live component switch is claimed.

The source defines `struct operations.run`, two compatible `long (long)`
methods, immutable tables for either method and NULL, a mutable table and a
stack initializer. The caller preserves its source NULL guard and multiplies
the method result by three. A source helper passes either method or NULL to
a private callback constructor, which stores it in the mutable table before
calling it. A second source export passes the same choices through two
private helpers to another callback call. Discovery includes those global
initializers, the helper store and Clang's full-width pointer-to-integer
stack store. Its closed set is exactly both methods plus NULL; a different
record with the same prototype remains separate.

The C++ pass encodes stored function values and compiles the method call as
a switch with direct calls to both methods. It encodes three private callback
parameters, including the constructor and forwarding helper, with all their
actual producer arguments. The field registry records its
prototype, target code, store writers, initializer objects, readers and
dispatch code. The eBPF
driver, caller, dispatch and targets are extracted with product
`whole_kernel/split --closure`. LLVM internalization and dead-code elimination
retain referenced source data. The existing component-subprogram pass marks
helpers private in BTF so the stock verifier checks them in caller context.
No function body is supplied by extraction or by a native call import.

Both loaded programs report these thirteen executable bodies through kernel
function information: `ops_driver`, `get_operations`,
`get_mutable_operations`, `stack_ops_caller`, `ops_caller`,
`store_callback`, `callback_caller`, `callback_relay`, `callback_invoke`,
`__ebpfos_dispatch_0`, `__ebpfos_dispatch_1`, `target_add` and `target_xor`.
JIT length is 740 bytes.
Both verifier logs report 220 processed instructions, unchanged 1,000,000
limit, maximum states per instruction 1, total states 25 and peak states 25.
The selector and every target belong to the same admitted closure.

Native Linux runs the original C fixture in a separate four-vCPU KVM guest.
Another guest runs the compiled eBPF driver through `BPF_PROG_TEST_RUN`.
For each integer -256 through 255, ten cases exercise immutable add, xor
and NULL; source-stored add, xor and NULL; stack-initialized xor; and
forwarded callback arguments selecting add, xor and NULL. All
four observation words (input, caller result and both method results) match.
Report arithmetic independently checks those results. Ordinary source stores
selecting the two already-compiled methods execute in one admitted program;
they are not live publication of a new component or target.

LLVM/Clang is 18.1.3. Execution guests identify as Linux `7.1.8+ #9`, built
2026-10-07 01:15:52 UTC; fresh admission of the exact object in the saved
canonical image identifies as Linux `7.1.8 #10`, built 2026-10-06 18:08:32 UTC.
`images.json` retains image paths and hashes. Source and driver IR have
different target triples/data layouts; link warnings are preserved. This
fixture's pointers and longs are 64 bits and its method slot is eight bytes.
The run does not establish general source/BPF layout compatibility. Libbpf's
skipped `.eh_frame` diagnostics are retained as well.

Earlier raw failures remain under `results/`: `sc-ops-kvm-20261007` exposed
missing mutable source data after function-only extraction;
`sc-ops-kvm-data-20261007` rejected unnamed dispatch BTF parameters;
`sc-ops-kvm-parameters-20261007` had no loadable program after extraction
lost the entry section; `sc-ops-kvm-entry-20261007` rejected a pointer-returning
helper described as a global BTF function. The final path retains source
data and entry sections, emits named dispatch parameters and uses the
existing private helper compilation rule. Stock verifier semantics and
budgets are unchanged.

Canonical fields remain open because alias/span effects, unknown callback
values and registration effects are unresolved. The typed registry supplies
compiler publication dependencies. A compiled runtime that admits and
republishes affected code together, drains old calls, preserves object/view
ownership and rolls back is not implemented or tested here. Stable entry
identities across live versions and retirement of saved callable values
remain obligations of that runtime.

Reproduce:

```sh
python3 experiments/sc-static-calls/run-ops.py \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --out results/sc-source-effects-kvm-20261007
```

Raw: `results/sc-source-effects-kvm-20261007/`: build commands, compiler logs,
product closure units, BPF object, separate native oracle, three KVM serial
logs, typed publication dependencies, two verifier logs and summary. Compiler controls and canonical discovery:
`results/sc-source-effects-20261007/`. The earlier seven-case run remains
under `results/sc-ops-kvm-publication-20261007/` (3,584 matches, eight bodies,
151 verifier instructions).
[Discovery](INDIRECT.md), [M2 measurement](INDIRECT-MEASUREMENT.md),
[compiler argument](../../docs/idioms/function-pointer-calls.md).
