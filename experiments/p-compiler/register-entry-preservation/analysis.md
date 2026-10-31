# Original register entries survive C-view projection

## Question

Can the shared assembly lifter retain an original register-entry body while
projecting identities and constants from its C-callable view?

## Setup

The existing batch and standalone MC lifters use modified upstream LLVM
18.1.3. The shared `asm_register_results.h` now creates the callable view
before projection. The original name retains the unprojected signature, body,
input/output register names and existing native-entry attribute. Both lifters
use this same implementation. The existing AOT packager recognizes that
attribute; its legacy handling of older inputs remains available. No forwarding
call, runtime check or separate compiler pipeline is added.

The focused batch fixture includes an unchanged RSP result and its input,
sectioned calls and an actually changed register result. The standalone
fixture retains its full fixed-register results. The existing AOT KVM fixture
now uses the production batch pass, then the existing source compiler,
packager, upstream JIT exporter and original-object linker. Its original
assembly accepts the byte count in RCX and returns it in RCX; the C view's
proved zero result becomes void. The buffers and original assembly entry are
exercised through the same native C/assembly oracle and translated caller.
The finite inputs cover lengths 0 through 31 and compare all destination
bytes against the initialized source and untouched tail.

The prepared guest is SECTION's Linux 7.1.8 #280, built October 31 at
09:07:23 UTC, `/workspaces/SECTION-inputs/native.bzImage`. Both export and
execution run under real KVM with 2048 MiB. The prepared source profile is
`/workspaces/UNITS-inputs/compiler`; BPF emission uses
`/workspaces/asm-inputs/build/bpf-codegen`. The current assembly tools were
built from the shared checkout and pinned under the lane's sole
`/workspaces/asm-inputs/build/register-entry`. The profile, guest and backend
are retained prepared inputs, not a clean current-HEAD build.

## Results

| Control | Result | Raw evidence |
|---|---|---|
| Retained old batch plugin with the full-entry assertion | Expected failure: original `plain_helper` has lost its stack result/input | `results/asm/register-entry-preservation-original-body-before.log` |
| Current batch binding/projection controls | Pass; native entry retains full results and fixed-register names; C view retains projection and caller binding | `results/asm/register-entry-preservation-unit-final.log`, `results/asm/register-entry-preservation-original-body-unit.log` |
| Current standalone lifter controls | Pass, including full register entry and separate C caller | `results/asm/register-entry-preservation-lifter-controls.log` |
| Existing AOT packaging/idempotence control | Pass | `results/asm/register-entry-preservation-package-unit.log` |
| Matching KVM export and original register-entry negative control | C caller and C view export as trusted; original entry retains upstream JIT errno 95 | `results/asm/register-entry-preservation-kvm-checked/register-entry/export/run/objects/objects.csv.gz` |
| Actual linked native/JIT comparison in KVM | Both executables return success and print matching output | `results/asm/register-entry-preservation-kvm-checked/register-entry/execution/run/` |

The first KVM attempt selected the older detached AOTALL exporter, whose
output schema lacks `jit_error` and which returns failure for the expected
original-entry refusal. Its guest output is retained in
`results/asm/register-entry-preservation-kvm/`. Using the existing SECTION
exporter correctly retains that JIT decision without failing the export run;
`register-entry-preservation-kvm-final.log` records that successful retry.
The final checked run also executes the explicit full-entry/projected-view
IR assertions. Initial host runs found assertions naming the old C-callable
symbols; the assertions now name the views and additionally check the original
entry. Those intermediate logs are retained, not presented as final passes.

## Limits

Original register-entry **emission remains open**. The JIT's existing refusal
is unchanged and the original assembly entry stays native in place. This run
does not execute a translated original register entry. Input/output register
names describe operand locations; they do not establish complete clobber,
flags, frame or caller-context obligations. Existing source-context
preconditions remain required. Later physical ABI transformations still need
to preserve or restore that original convention before JIT entry emission.
This is no general native-entry proof, configured-image boot, whole-image
measurement, performance result or verification gain. No kernel source or
image was rebuilt. No unit or guest test item was added.

## Conclusion

The source pipeline now keeps the original unprojected entry before producing
its C-callable view. Both lifter entry points share that rule, and the finite
KVM comparison preserves the existing compiled-call behavior and genuine JIT
refusal. The next step is upstream JIT support for the retained original
register convention, with its complete machine-state obligations.

After the source change and this report/extract were pushed in `2ceb0948a2`,
the superseded `register-entry/kvm` and `register-entry/kvm-final` test staging
was retired. The checked fixture inputs, current pinned tools, negative-control
plugin reference and every raw result remain retained. Receipt:
`results/asm/register-entry-preservation-staging-retirement.json`.
