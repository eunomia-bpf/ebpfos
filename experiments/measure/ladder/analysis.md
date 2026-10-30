# Native input preparation

Question: can the measurement command retain each configuration's C inventory
and ELF denominator before AOT execution is ready, and consume IMAGE's native
inputs without rebuilding its mechanism?

Setup: [config.json](config.json) uses the existing source-image builder with
one expanded build at `/workspaces/measure-inputs/build`. Configurations start
with tinyconfig and the retained BusyBox/AOT fragments, followed by cumulative
ladder fragments. The native source snapshot is
`/workspaces/aotinit-inputs/source`; it contains local changes and is not
reported as a clean kernel commit. The native build uses clang/LLD 18.
The existing source splitter writes inventory rows with C source paths for
definitions present in the supplied IR. Its empty unit-output selection
suppresses unused bitcode files, without selecting which inventory rows appear.
LLVM dwarfdump and the measurement command identify C definitions in each
configured native ELF independently of that source capture.

[supplied-inputs.json](supplied-inputs.json) instead reads IMAGE's native ELF,
kernel configuration and linked IR directly from
`/workspaces/rung1-inputs/01-minimal`. It stores measurement metadata under
`/workspaces/measure-inputs/supplied-rungs/01-minimal` and never enters Kbuild.
IMAGE records source base `ea90a38f04a0c4ba64b53e93e6501d4cf06a4474` with local
changes. The actual guest identifies Linux 7.1.8, clang/LLD 18.1.3, built
October 30 at 06:26:27 UTC. A real KVM guest uses four CPUs, 2 GiB RAM, BusyBox,
virtio console and a read-only virtio block input. Its stdout and stderr are
compared with IMAGE's retained native control.
The completed full-configuration native image also boots in KVM with the same
BusyBox, devices and read-only block input. Its workload stdout and stderr
match the supplied minimal native baseline. Actual kernel version, launch
command and output remain under `results/measure-full-native-kvm-20261030/`.

| Check or input | Result |
|---|---|
| Minimal native ELF definition inventory and denominator | Ready |
| Network native ELF definition inventory and denominator | Ready |
| Filesystem native ELF definition inventory and denominator | Ready |
| Isolation native ELF definition inventory and denominator | Ready |
| BPF native ELF definition inventory and denominator | Ready |
| Full-configuration native ELF definition inventory and denominator | Ready |
| Original-source IR from those native preparations | Incomplete: source inventory tables have headers only; handed to IMAGE |
| Supplied IMAGE minimal inventory and native ELF denominator | Ready, using its own ELF |
| Supplied native BusyBox and virtio KVM comparison | Pass |
| Completed full-configuration native BusyBox and virtio KVM comparison | Pass |
| Focused input, resume and command/CLI unit controls | Pass |
| Six summary metrics with native causes retained per definition | Pass in unit control |
| Retained v9 native/AOT comparison through shared image-workloads CLI, followed by final-ELF tier reader | Pass |
| Serialized full make test | Previous setup failure retained; retry interrupted by storage restart; fresh run pending |
| Focused measurement/CLI controls after environment recovery | Pass |

[runs.csv](runs.csv) retains verdicts, timings and raw output locations.
Native preparation records and definition tables remain beside their input
ELFs. Raw supplied-native execution is in
`results/measure-supplied-native-kvm-20261030/`; source-reader refresh output
is in `results/measure-development/source-inventory-refresh.log` and
`results/measure-development/source-inventory-final-refresh.log`. The final
refresh reuses completed native stages and replaces only the full-rung
inventory reader; it starts no native rebuild.
The full test failure is retained in
`results/measure-development/make-test-current.log`: the shared tool called
`nativeEntryLandingPadBytes` without its current declaration during setup.
Its subsequent retry was interrupted without an exit receipt when the
Workspace restarted after the operator-reported storage fault at 07:38 UTC.
The old processes are absent; that run supplies no completion verdict.
Its original output remains under
`results/measure-development/make-test-inputs-retry*`, with the interruption
record in `results/measure-development/workspace-restart-20261030.json`.

The first recovery test stopped immediately because the restarted Python
environment lacked pytest. Installing the declared `requirements-test.txt`
restores pytest and lit in the Python environment used by Make. The focused
measurement/CLI controls then pass. The fresh full run uses the existing
Makefile lock and writes `results/measure-development/make-test-post-restart-ready*`;
its verdict remains pending. Completed native builds and KVM controls are not
replayed, and no interrupted job is called a compiler or verifier rejection.

The input reader now accepts supplied native configuration and ELF paths.
Changing the requested inventory path refreshes that rung's metadata. A
resumed stage reuses only its recorded command; an observed change from the
batch inventory to the C-source inventory reruns the requested reader and
preserves the earlier output and exit receipt. Interrupted output is retained
as well. Boot comparison uses the shared `tools.eval image-workloads` command,
following the removal of the old boot-module entry point. Measurement still
reads placement from the final ELF itself.

The summary previously added native-cause subtotals beyond the specified six
metrics. It now reports exactly the six metrics from `docs/measurement.md`;
causes remain on the per-definition rows. This corrects the report without
changing a denominator, tier, cause classification or compiler decision.

The plain `python3 -m tools.eval measure` command now selects this ladder,
instead of the superseded broad-image build recipe. Explicit `--config`
still consumes a supplied image recipe. The default-command regression uses
one pending rung and one supplied rung and confirms that the supplied rung
uses its own ELF and report directory. The real default invocation currently
prints `awaiting_inputs` for missing measurement recipes; it starts no compiler
or guest and makes no coverage claim for those rungs.

Limits: all native builds and ELF inventories finished, but their retained
`linked-ir.bc` modules supply no C-body rows to the source inventory reader.
The native ELF denominators come from concrete C DWARF records. The earlier
claim that these preparations also supplied complete original-source
inventories was incorrect. Raw decoded modules and the observed empty-source
condition are retained in `results/measure-native-source-scope-20261030/` and
handed to IMAGE. This is a source-capture problem, not a compiler or verifier
rejection. No source-restoration or compiler coverage claim follows from these
inputs. IMAGE's separately supplied minimal IR does contain C source bodies
and remains usable; its source scope still excludes non-LTO startup code.

The shared boot base already enables BPF, so the isolation and BPF
preparations currently resolve to identical configurations. These preparations
are not reported as distinct completed measurements. IMAGE's supplied minimal
configuration also differs from the preparation configuration; its own native
ELF supplies its denominator. Non-LTO C startup code remains in that ELF
denominator, and missing compiler receipts remain unknown. No completed AOT
image or compiler receipt set has yet been supplied for the matching minimal
rung. The native-only control establishes no AOT execution, verifier admission,
live replacement or coverage. The retained v9 pair is a command control, not a
current ladder result. Full-suite success is not claimed.

Conclusion: native input intake and each recipe's native ELF inventory and
denominator are prepared through the existing command. Complete original-source
capture for the preparation builds remains an IMAGE issue. The matching
supplied minimal measurement recipe is
ready at [rungs/01-minimal/config.json](../rungs/01-minimal/config.json).
M1 remains open for complete source inputs and real paired AOT measurements.
No compiler, verifier, JIT, link or runtime mechanism is changed.
