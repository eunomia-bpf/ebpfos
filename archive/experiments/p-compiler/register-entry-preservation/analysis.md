# C-callable views keep the original assembly entry native

## Question

Can the production batch path project the C-callable register view while
leaving the original file-assembly entry native, without retaining a separate
unprojected IR copy?

## Setup

[Compilation](../../../../docs/design/compilation.md) explicitly keeps functions
written in assembly source files native. Inline assembly statements use the
existing native-byte transport. Original file-assembly register-entry emission
is therefore outside this compiler work item's scope.

`2ceb0948a2` introduced unprojected entry copies and input/output register
attributes before C-view projection. That source-preservation step passed its
focused controls, but it pursued the wrong target: the original assembly entry
was already retained natively by the real upstream JIT export decision. There
was no reproduced unsafe original-entry emission. The extra copies and unused
register-location attributes are now removed from both existing lifters. The
existing result/argument projection and AOT entry/view handling remain in use.
No forwarding call, runtime check, new gate or parallel compiler path is added.

The existing AOT KVM fixture now uses the production batch pass rather than
its earlier standalone-only setup. Its original assembly consumes and returns
a count in RCX. The C-callable view projects its proved zero result to void;
the existing packager keeps that C view distinct from the original entry.
The fixture uses the normal source compiler, packager, upstream JIT exporter,
original-object linker and paired native/translated executables. Finite inputs
cover lengths 0 through 31, checking every destination byte against the source
and untouched tail, returned values and direct calls to the native assembly.

The prepared guest is SECTION's Linux 7.1.8 #280, built October 31 at
09:07:23 UTC, `/workspaces/SECTION-inputs/native.bzImage`. Both export and
execution use real KVM with 2048 MiB. The retained source profile is
`/workspaces/UNITS-inputs/compiler`, and the BPF emitter is
`/workspaces/asm-inputs/build/bpf-codegen`, modified upstream LLVM 18.1.3.
Current batch and standalone tools are pinned under the workstream's sole
`/workspaces/asm-inputs/build/register-entry/native-boundary`. The tools use
current shared source; the guest, profile and backend are prepared inputs,
not a clean current-HEAD build. No kernel image or backend rebuild was needed.

## Results

| Control | Result | Raw evidence |
|---|---|---|
| Existing batch projection and caller-binding controls | Pass | `results/asm/register-entry-native-boundary-batch-unit.log` |
| Existing standalone MC-lifter controls | Pass | `results/asm/register-entry-native-boundary-lifter-unit.log` |
| Existing AOT entry/view packaging and idempotence control | Pass | `results/asm/register-entry-native-boundary-package-unit.log` |
| Production-batch KVM export | C caller and C view export as trusted; original register entry retains actual upstream JIT errno 95 | `results/asm/register-entry-native-boundary-kvm/register-entry/export/run/objects/objects.csv.gz` |
| Linked native/translated execution in KVM | Both executables succeed with matching output and full fixture memory | `results/asm/register-entry-native-boundary-kvm/register-entry/execution/run/` |

Historical source-preservation controls and actual KVM runs from `2ceb0948a2`
remain in the CSV and raw results. The earlier full-original-signature negative
assertion detects the expected C-view projection; it does not establish a
compiler failure under the assembly-file native boundary. Its former claim
was too broad. The original JIT refusal remained present in those runs too.
The first historical KVM attempt used an older detached AOTALL exporter that
returned failure for the expected JIT refusal; the retained SECTION exporter
records that decision correctly. All earlier failed and passing logs remain.

## Limits

This checks the finite RCX-register fixture and its compiled C callers. The
original assembly function is not translated or executed as a replacement.
Its existing JIT export refusal is unchanged. This is not a whole-image check
of all assembly-file functions, a configured-image boot, coverage measurement,
performance result or general verifier proof. The normal verifier's refusals
and trusted-tier outcomes remain in the actual export logs. No new unit or
guest item was added, and no design file was edited.

The superseded preservation binaries, baseline link and checked fixture
staging were retired after their report/extract had been pushed. Current
native-boundary tools and fixture inputs remain. Every raw result is retained;
retirement receipts are `results/asm/register-entry-preservation-staging-retirement.json`
and `results/asm/register-entry-native-boundary-retirement.json`.

## Conclusion

The production batch control passes without the extra unprojected IR copies.
The original register entry stays native, and the existing C view still
executes through the shared JIT/AOT path. The native assembly-file entry is no
longer a proposed JIT work item; further compiler rules must address actual
inline-assembly or other backend failure classes within the current design.
