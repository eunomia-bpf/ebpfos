# Singleton function-address fixups in rung 1

Question: can an entry which takes its own address be loaded and exported by the upstream JIT without replacing that address with a relative BPF instruction index?

## Setup

TEST/IMAGE's current rung-1 compile-to-load check consumes the UNITS compiler and shared cache. Its compilation and packaging stages succeeded. The retained #32 minimal-image export then failed after loading `do_restart_poll`: `objects.csv` records error 2 (`ENOENT`). Its translated instructions contain a `BPF_PSEUDO_FUNC` reference to the sole entry. The same failure appears in other completed export batches; no coverage or failure ranking was computed.

The existing AOT relocation control now supplies a raw socket program with complete static-function BTF, an explicit zero-byte trusted compiler frame and a self-address load. Normal verification retains its callback-cycle rejection. Its privileged source-trusted load runs the original return-7 body before and after export. The export must contain a `self_reference` absolute relocation with addend zero. No callback recursion executes.

The repaired image is Linux 7.1.8+ #47, kernel `49ad935fc3ee8dc89a59040159c9799c82024f3d`, at `/workspaces/VERIFIER-inputs/build/arch/x86/boot/bzImage`; its hash and declared Native encoder are in config.json. The sole retained build directory is reused. The unrelated linker-script draft already present in that build remains uncommitted.

The actual `do_restart_poll` object and frame input were copied unchanged from IMAGE's prepared UNITS products into `build/rung1-self-inputs/actual`. The current production `image_export` admits and exports those same bytes on #47. It creates no live link and never invokes that source body. This is a focused export diagnostic, not a substitution of #47 for the matching #32 full-rung cohort.

## Change

`bpf_jit_subprogs` previously returned early when there was only one subprogram outside the native-frame entry path. A sole entry can still contain `BPF_PSEUDO_FUNC`. The early return now checks for those operands; when present, the same stock subprogram splitter records the index, patches the final JIT address and retains the normal function metadata. No separate resolver, verifier permission or runtime adapter is added. Programs without such operands keep their existing path.

The existing exporter builder also links `runtime/link/entry_bpf.c` for `image_export`, supplying the shared operations-map API which its production loader now uses. The observed missing-symbol build log is retained. The existing AOT test follows the supplied kernel configuration: enabled return-thunk mitigation requires its relocation; disabled mitigation requires the actual RET/SLS tail. Its other relocation, literal-integer, live-result and refusal assertions remain.

## Results

| Check | Result | Evidence |
|---|---|---|
| Normal singleton verification | Callback-cycle rejection retained, -7 | Final self-reference-normal.log |
| Baseline #46 source-trusted load/export | Load succeeds; export ENOENT | before-frames raw guest |
| Focused host guards | Pass, 4.64 s | unit log |
| Existing configured AOT KVM control | Pass, 7.26 s | final-configured raw guest |
| Retained rung-1 source object on repaired image | Trusted load 0, normal rejection -13, export 0 | actual-source-final loads.csv/objects.csv |

Raw output is under `results/verifier-rung1-self/`; command/build/test logs use the same prefix at `results/`. Rejected fixture preparations are retained: libbpf refused a static ELF entry; a global BTF callback failed the stock static-callback rule; another raw preparation lacked the mandatory trusted frame metadata. None establishes the claimed baseline export defect. `before-frames` is the valid ENOENT reproducer. Intermediate post-fix runs exposed missing test configuration and an unconditional thunk assertion on a mitigation-disabled image; only `final-configured` is the complete passing test.

## Limits and conclusion

The JIT now resolves a sole entry's function address through its existing fixup path, and the retained rung-1 failing body exports in a focused real KVM run. Safety verification still rejects the unsupported callback cycle and the actual source body; the source-trusted tier retains its stated source/compiler premise. No verifier check is loosened.

The complete matching rung-1 export and native/AOT boot comparison remain unfinished. The original #32 image has not been rebuilt with this fix, and this experiment does not execute `do_restart_poll`, an exported AOT body or a complete rung AOT image. IMAGE/TEST must consume the repair in the matching rung-1 inputs before proceeding up the ladder. Unfinished pointer-record ABI and planner review work remains deferred to the operator's rung-load/boot priority.
