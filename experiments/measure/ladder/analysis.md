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
The existing source splitter writes complete inventory rows with C source
paths. Its empty unit-output selection suppresses unused bitcode files,
without selecting which inventory rows appear. LLVM dwarfdump and the
measurement command join those rows to each configured native ELF.

[supplied-inputs.json](supplied-inputs.json) instead reads IMAGE's native ELF,
kernel configuration and linked IR directly from
`/workspaces/rung1-inputs/01-minimal`. It stores measurement metadata under
`/workspaces/measure-inputs/supplied-rungs/01-minimal` and never enters Kbuild.
IMAGE records source base `ea90a38f04a0c4ba64b53e93e6501d4cf06a4474` with local
changes. The actual guest identifies Linux 7.1.8, clang/LLD 18.1.3, built
October 30 at 06:26:27 UTC. A real KVM guest uses four CPUs, 2 GiB RAM, BusyBox,
virtio console and a read-only virtio block input. Its stdout and stderr are
compared with IMAGE's retained native control.

| Check or input | Result |
|---|---|
| Minimal preparation inventory and native ELF denominator | Ready |
| Network preparation inventory and native ELF denominator | Ready |
| Filesystem preparation inventory and native ELF denominator | Ready |
| Isolation preparation inventory and native ELF denominator | Ready |
| BPF preparation inventory and native ELF denominator | Ready |
| Full-configuration native image | Building; denominator not yet ready |
| Supplied IMAGE minimal inventory and native ELF denominator | Ready, using its own ELF |
| Supplied native BusyBox and virtio KVM comparison | Pass |
| Focused input, resume and command/CLI unit controls | Pass |
| Retained v9 native/AOT comparison through shared image-workloads CLI, followed by final-ELF tier reader | Pass |
| Serialized full make test | Failed during shared native_epoch tool setup; retry requested after its header repair |

[runs.csv](runs.csv) retains verdicts, timings and raw output locations.
Native preparation records and definition tables remain beside their input
ELFs. Raw supplied-native execution is in
`results/measure-supplied-native-kvm-20261030/`; source-reader refresh output
is in `results/measure-development/source-inventory-refresh.log`.
The full test failure is retained in
`results/measure-development/make-test-current.log`: the shared tool called
`nativeEntryLandingPadBytes` without its current declaration during setup.
Its subsequent retry has a separate log and durable exit record under
`results/measure-development/make-test-inputs-retry*`.

The input reader now accepts supplied native configuration and ELF paths.
Changing the requested inventory path refreshes that rung's metadata. A
resumed stage reuses only its recorded command; an observed change from the
batch inventory to the C-source inventory reruns the requested reader and
preserves the earlier output and exit receipt. Interrupted output is retained
as well. Boot comparison uses the shared `tools.eval image-workloads` command,
following the removal of the old boot-module entry point. Measurement still
reads placement from the final ELF itself.

The plain `python3 -m tools.eval measure` command now selects this ladder,
instead of the superseded broad-image build recipe. Explicit `--config`
still consumes a supplied image recipe. The default-command regression uses
one pending rung and one supplied rung and confirms that the supplied rung
uses its own ELF and report directory. The real default invocation currently
prints `awaiting_inputs` for missing measurement recipes; it starts no compiler
or guest and makes no coverage claim for those rungs.

Limits: the shared boot base already enables BPF, so the isolation and BPF
preparations currently resolve to identical configurations. These preparations
are not reported as distinct completed measurements. IMAGE's supplied minimal
configuration also differs from the preparation configuration; its own native
ELF supplies its denominator. Non-LTO C startup code remains in that ELF
denominator, and missing compiler receipts remain unknown. No completed AOT
image or compiler receipt set has yet been supplied for the matching minimal
rung. The native-only control establishes no AOT execution, verifier admission,
live replacement or coverage. The retained v9 pair is a command control, not a
current ladder result. Full-suite success is not claimed.

Conclusion: native input intake and source-aware inventory preparation work
through the existing command. The other configuration builds can progress
independently of AOT compilation. The matching minimal measurement recipe is
ready at [rungs/01-minimal/config.json](../rungs/01-minimal/config.json).
M1 remains open for the full-configuration inventory and real paired AOT
measurements. No compiler, verifier, JIT, link or runtime mechanism is changed.
