# Frozen compiler build assets and matching source controls

## Question

Can the shared compiler snapshot retain its build assets, repair older incomplete caches and supply the published source repairs to the matching ladder inputs?

## Setup

The declared matching-rung compiler predates the published optional-native-import repair (`3026ec9cc9`) and original IRQ-source repair (`832db53688`). IMAGE rebuilds the existing shared compiler modules from committed source `75a1683bcb4655f59545630919b5336064022bdb`, using the existing snapshot and whole-image compiler builders. This builds compiler tools, not the configured kernel source population. MEASURE's active source pipeline is unchanged.

The snapshot helper originally filtered filenames by selected source extensions. It omitted the command registry, CMake inputs and upstream patches. The real frozen compiler command therefore stopped with `invalid choice: whole-kernel`, and the initial upstream backend build failed before code generation. These are host preparation failures, not compiler or verifier decisions about a kernel function. An existing completion marker also prevented repair of an incomplete snapshot.

The shared helper now retains every tracked tool asset. When a completed cache lacks inputs, it restores the missing files from the same committed source while preserving retained source patches. The focused unit runs the real compiler dispatcher for fresh and older incomplete snapshots and checks preservation of the existing patch.

The rebuilt producer uses the installed LLVM SDK and the pinned upstream LLVM BPF target, with the project's published patches. Exact versions, source revision, library and backend identity are in `config.json`. The AOT packaging helpers come from the same committed snapshot. Tested binaries and the build library are retained under `/workspaces/IMAGE-inputs/compiler-20261031`; the previous producer remains unchanged.

The existing source KVM tests use the saved matching native32 Linux 7.1.8 image, the production image exporter and the rebuilt compiler. The guest's retained source includes the dynamic native-callee storage repair and earlier recorded changes; it is not a clean pinned kernel tree. The optional-global and optional-function-address guards compile, pass through the actual upstream verifier/JIT and export, link into their native objects, and execute with matching native results. The IRQ fixture retains its original instructions and exports in its original init section.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Original frozen CLI and upstream target build | Host preparation fails because command metadata is absent | `results/rung1-minimal/current-source-snapshot-command-before.log`, `current-source-producer-build.log` |
| Snapshot units before repair | Fresh and completed-cache cases reproduce the missing-command failure | `results/rung1-minimal/source-snapshot-build-assets-before-unit.log` |
| Shared snapshot and selection units after repair | Pass, including retained source-patch preservation | `results/rung1-minimal/source-snapshot-focused-unit.log` |
| Shared compiler and AOT helper rebuild | Complete | `results/rung1-minimal/current-source-producer-fixed-build`, `current-source-aot-tools-build.log` |
| Optional native import guards in KVM | Actual source/JIT export, link and native/JIT execution pass | `results/rung1-minimal/source-snapshot-focused-kvm/weak-global`, `weak-function` |
| Original IRQ instructions in KVM | Actual source/JIT export passes and retains the init section | `results/rung1-minimal/source-snapshot-focused-kvm/native-irq-region` |
| Refreshed early PIC source and actual AOT boot | Shared compile/package/JIT export, normal Kbuild and both output streams pass | `results/rung1-minimal/refreshed-startup-aot-kvm` |

The refreshed producer also passes a real kernel startup control. Every
captured non-LTO early PIC source module is compiled, packaged and JIT-exported
through the existing shared tools on the matching native32 guest. The ordinary
Kbuild link installs those bodies alongside the earlier same-native32
dispatcher companions. Separate native/AOT boots match BusyBox and virtio
stdout and stderr. The image and BTF are frozen separately from the earlier
controls; the companion bodies retain their original producer. This extends
the focused validation to the first C entry, while the complete configured
source image remains pending.

## Limits

The KVM controls cover the observed source classes. Optional-function coverage is limited to its absent-address guard. The privileged IRQ fixture is emitted and exported but is not executed in userspace. Trusted-tier output has no verifier safety proof.

The supplied future rung recipes now name this frozen producer; older control receipts retain their original compiler. No completed source compilation or measurement result is reassigned. Complete source compilation and build-time verification remain with MEASURE. The complete matching rung 1 export, AOT link and native/AOT boot comparison are still pending; these focused controls do not finish the rung.

## Conclusion

The shared snapshot retains the compiler's build assets and can repair an older incomplete cache without replacing retained source. The resulting producer builds and passes focused source/JIT KVM controls. The supplied ladder inputs can use the already published repairs through the existing pipeline.
