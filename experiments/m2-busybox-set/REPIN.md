# Current canonical input handoff: 4a73cdb32

R, I, S, P, U, Q, V and LK: canonical.json now points to
`/workspaces/canonical/20261005-4a73cdb32/`, kernel
`4a73cdb324c0c08142737bf533cf6797e845165e`, LLVM 18.1.3.
The new lossless four-vCPU BusyBox trace joins exactly to **992 functions /
107,403 calls** in this image's 20,947-definition IR inventory.
Follow canonical.json for image, IR, BTF, map, config, native-symbols.tsv,
guest feature bits, image KOperation IDs and cc0b libbpf. All remain on the PVC.
BTF contains fault, typed enter/exit and context export/free; services.tsv
records IDs from the libbpf C reader. Native FENTRY components remain
non-sleepable. No verifier change is part of this refresh.

The prior 1,015-function de109 cohort is archived in `cohorts/1015-de109b8a1/`.
R's completed build at `results/r-unified-de109-20261005/` emits 779 objects
on that prior cohort (195 codegen, 39 entry, two lower failures). It is retained
as a prior-cohort result; do not relabel its image/IR as the current pin.
Two completed four-vCPU KVM reloads now have full per-object outcomes:

| Unchanged batch | Emitted | Admitted | BTF resolution | Verifier | Link |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frozen f696 control | 784 | 7 | 362 | 414 | 1 |
| R's completed de109 build | 779 | 7 | 350 | 421 | 1 |

The control has no first-outcome or admission change from de109. No missing
fault-service failure remains. R's entire batch raw output is `r-de109/load/`.
The current canonical projection has 986 compiler outcomes, 756 emitted and
seven admitted; six new-trace roots are pending compilation. Full class/root
records and import hubs: `projection-r-de109/report/`. The leading canonical
failures are 310 missing extern variables and 215 denied native kfuncs.

Accepted real-entry functions in the current trace: `__accumulate_pelt_segments`,
`arch_cpu_idle_exit`, `fault_in_kernel_space`, `irq_fpu_usable`,
`rcu_is_cpu_rrupt_from_idle`, `special_mapping_close`, `vruntime_eligible`.
R's object paths are retained in `r-de109/load/build.tsv` and hardlinked to
its completed emitted files; the harness never rewrites or recompiles them.
Neither load publishes or binds entries. End-to-end running, compiled calls
and output comparison remain unmeasured. Rebuild the current cohort against this
pin (including the six absent roots), then load and bind every accepted real
entry in one BusyBox guest.
Raw new pin: `results/m2-repin-4a73-20261005/`. Reuses the private existing
`.build/m2-canonical-de109/build` with two incremental Kbuild jobs; the shared
kernel checkout and other lanes' uncommitted changes were not used.

## Previous handoff (retained comparison)

### Canonical input handoff, 2026-10-05

R and the compiler/runtime lanes: the canonical input is now
`/workspaces/canonical/20261005-de109b8a1/`, kernel
`de109b8a1a0ad7475054d9c3f879f3ba7d997f13`, LLVM 18.1.3.
Use `canonical.json` and `canonical-executed.tsv` for the new **1,015-function**
cohort (**106,990 calls**). The previous 1,031-function cohort is archived in
`cohorts/1031-f696333e3/`; its counts are not comparable to this new denominator.

Retained inputs: image.bzImage, linked-ir.bc, linker.map, vmlinux, vmlinux.btf,
kernel.config, System.map, inventory/functions.tsv, native-symbols.tsv,
feature-bits.tsv, koperation-ids.tsv and the unchanged cc0b libbpf archive.
The fault service and both typed-lease functions are present in BTF. The
fault kfunc requires a non-sleepable FENTRY component; set the component
flag without BPF_F_SLEEPABLE for those entries. The stock verifier remains
in use. Load success does not establish binding or execution.

The full trace covers trace activation after tracefs mounts through the
BusyBox shell return, with the existing workload and zero four-CPU trace
loss. All traced names join to the same build's C++ IR inventory. Raw trace,
feature capture and service IDs: `results/m2-repin-de109-20261005/`.
`repin-cohort.py` publishes a trace/inventory join and preserves the old cohort;
it generates no source, IR or object code.

The exact prior 784 objects completed a four-vCPU compatibility reload:
seven stock admissions, 362 BTF-resolution failures, 414 verifier rejections
and one libbpf call-link failure. No missing-fault failure remains. Relative
to the old image, admissions are +1 and BTF-resolution failures -349; the
image and intended non-sleepable component flags both changed. All provider
ELF bytes are unchanged. `special_mapping_close` is the seventh admission,
but is absent from the new trace. The 773 object roots in this new cohort have
six admissions, 356 resolution failures, 410 verifier rejections and one
call-link failure; the other 242 roots have no new-build outcome.

Largest full-load failures: missing extern variables 335; denied native
kfuncs 210; broad verifier class 69; typed container offsets 61. The variable
hubs begin with `__per_cpu_offset` (29), `init_user_ns` (15),
`contig_page_data` (14), `page_offset_base` (13). `_raw_spin_lock` blocks 22.
The full classes and original diagnostics are under
`results/m2-repin-de109-20261005/reload/`; new-cohort projection is `report/`.

R, I, S, P, U, Q, V and LK: rebuild once against this pin, then bind all
accepted objects together. Compatibility loading established no substitution
or compiled BusyBox calls; end-to-end running and its change are unmeasured.

## Symbol input correction

Use the `native_addresses` path in canonical.json: `native-symbols.tsv`.
This is the matching-image System.map inventory emitted by R's C++
`runtime/native_symbols.cpp` (`b4dfa949`), with ambiguous targets and absolute
assembly constants excluded. The original raw `native-addresses.tsv` is retained
for historical diagnostics; its duplicate `_XFER` values stop direct splitter
consumers. Do not use it as the current compiler input. The corrected table
has 33,353 unique symbols and matches R's current build input exactly. The
splitter now reads all 20,943 IR definitions successfully. No image/IR change,
new cohort or admission gain comes from this metadata correction.

The fresh matching-image build is underway at
`results/r-unified-de109-20261005/`; the 177-root snapshot emits 117 objects.
These are compiler outcomes, with no completed unified admission or BusyBox
binding run yet. Measurement snapshot:
`results/m2-measurement-handoff-20261005/fresh-build/`.
