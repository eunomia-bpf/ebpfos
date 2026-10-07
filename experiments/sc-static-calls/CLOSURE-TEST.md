# Static-call closure test

**Both target selections pass stock KVM admission; 1,024 native/eBPF cases
match, with zero differences.** This is a synthetic compiler fixture, adding
zero configured-image source admissions. The static-call measurement remains
73/21,462 for its frozen M2 admission snapshot.

The closure test was rebuilt and rerun after discovery began following typed
source field initializers and stores. Compiler controls also retain constants
from an optimized field-writing helper, distinguish another field with the
same function prototype and another explicit object, and refuse selection
from mutable field candidates. These field controls are host compiler tests;
the KVM execution below still uses the small two-target closure.

The source fixture defines a key initially bound to `target_add`, a source
update selecting `target_add` or `target_xor`, and `caller`, which calls the
static-call declaration and multiplies its result by three. Both targets have
the binding's BTF/LLVM prototype, `long (long)`. A second fixture key with a
parameter-supplied target tests refusal of incomplete target sets on the host;
it is outside the executed closure.

The C++ lowering produces the binding registry and a typed entry. The C++
selection pass selects each permitted target in turn, changing the registry's
selected target and direct call. Product `whole_kernel/split --closure`
retains both target bodies, including after selection; LLVM extraction then
removes unrelated fixture functions/data and compiler registry metadata from
that unit. No missing body is supplied by extraction. An eBPF driver calls
`caller` and both targets, ensuring every permitted target belongs to the same
admitted program. No native source implementation, native call import,
trampoline body, text patch or rewritten BPF object is used by that program.

For each selection the stock verifier's loaded function information contains
`static_call_driver`, `caller`, `target_add` and `target_xor`; the JIT length
is 179 bytes. Fresh admission of those exact objects in the canonical image
reports 27 analyzed instructions, unchanged 1,000,000 limit, maximum states
per instruction 1, total states 2 and peak states 2, for each selection.
These are verifier measurements of the fixture, not proof of arbitrary
kernel caller contexts.

The differential run uses separate four-vCPU KVM guests. Native Linux runs
the original fixture source and its C binding oracle support separately;
no eBPF is loaded there. The eBPF guest runs the translated closure through
`BPF_PROG_TEST_RUN` with a compiled eBPF test driver. Inputs are all integers
from -256 through 255 for each selection. All four observation words
(input, caller result, add result, xor result) match in every case. Independent
report arithmetic also checks both target results and the selected caller
result on every input.

Real image identities are retained in `images.json`, compiler version logs and the serial logs:
execution guests identify as Linux `7.1.8+ #9`, built 2026-10-07 01:15:52 UTC;
the canonical admission guest identifies as Linux `7.1.8 #10`, built
2026-10-06 18:08:32 UTC. LLVM/Clang is 18.1.3. The execution test bed is
`.build/u-endstate-kernel/arch/x86/boot/bzImage`; canonical admission uses
`/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`. The changed persistent
canonical `vmlinux` is not used. LLVM emits different source/driver target
triple and data-layout warnings when linking the x86 source IR to the BPF
driver IR; this scalar fixture does not exercise source pointer layouts.
Libbpf also reports skipping `.eh_frame` and its relocation section. Raw logs
preserve these diagnostics.

The binding registry is compiler IR. The test loader retires the first fixture
object after all synchronous calls return, then loads the separately compiled
second selection. **Live runtime rebinding is not implemented or tested.** The
missing code is the compiled runtime that admits a candidate, closes affected
caller/updater entries, drains old calls, publishes direct relocations,
serializes source updates and rolls back from the drained state. No concurrent
switch, per-process kernel view, effect-ledger rebind or runtime handover is
claimed. Building a native switch route would violate the repository design;
this pilot does not supply one.

Reproduce:

```sh
python3 experiments/sc-static-calls/run-closure.py \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --out results/sc-static-fields-kvm-20261007
```

Raw: `results/sc-static-fields-kvm-20261007/`: commands, compiler logs,
binding selections, product-extracted units, BPF objects, native oracle,
three serial logs, four raw verifier logs and summary.
Host field-flow controls: `results/sc-static-fields-20261007/controls/`.
[Discovery](DISCOVERY.md), [measurement](MEASUREMENT.md),
[compiler](../../tools/componentizer/static_calls/README.md).
