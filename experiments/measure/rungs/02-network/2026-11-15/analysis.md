# Kernel measurement

Path: build. Stage: aot (candidate link, before the guest).

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the network fragment set (configs/busybox-minimal.config, configs/aot-minimal.config,
configs/aot-network.config), kernel 0c66f6c822, repository cf7b6f4d48; job 891, heavy 40 GiB, raw
`/workspaces/store/trees/edit-loop-native/raw/steps-configs-network-20261115` (config 12 s, boot 4,072 s,
failed in `make aot`, before the measure command ran). Workload `experiments/aot/a3d/rung2/config.json`.

Result: **failed in the export, not in the boot.**

| Measure | Definitions |
|---|---:|
| definitions | not counted (the measure command never ran) |
| compiled | not counted |
| running_ebpf_from_boot | none: the candidate never printed a kernel line |
| verified | 0 in the linked image |
| live_replaceable | not attempted |
| native | 534 (the link's own count) |

What the receipts say, and nothing else:

- Export: 26,851 loads over 18 batches, 26,850 `verified`, one `pipeline_bug` — `bpf_ebpfos_x86_wbnoinvd`,
  program `entry-1875`, `load_error=-524` (ENOTSUPP), reason text
  `trusted kernel tier: no resident native target; no entry binding`, from
  `kernel/kernel/bpf/verifier.c:25611`. Guest serial:
  `results/kvm-fast-export-20261115/010823-2369215/console.log.gz`, `AOT load complete object-0_34643.o rc=-524`.
- Because one load failed, `tools/aot/export.py:56` raised `RuntimeError('image_export reported failed loads;
  exported objects kept')`; `inputs/export/receipt.json` is `status: failed`, and
  `inputs/export/bound-manifest.json` holds all 35,315 entries as `tier: trusted`, `class: unrecorded`. Every
  tier of the 26,850 good loads is gone from the manifest, not only the failing function's.
- Link: `{"verified": 0, "trusted": 35364, "native": 534, "replaced_sections": 35322, "mode": "jit"}`.
  `image_tiers` on the candidate `aot.vmlinux` (43,504 rows): 42,289 trusted, 1,215 native, 0 verified.
- Candidate: `aot.bzImage` 5,248,000 B, `aot.vmlinux` 143,443,520 B, `candidate boot` `passed: false,
  complete_mark: false, failure_marks: []`, serial 293 B: `SeaBIOS … Booting from ROM..` and nothing after it.
  `scripts/extract-vmlinux` reads the container (37,035,896 B out), so the bzImage is not corrupt; the guest
  reached the kernel and printed nothing.
- `install` never ran, so `inputs/aot.bzImage` stayed the isolation image and the base was not replaced.

Limit: this run says the network image has no verified function and does not boot to a console. It does not
say which of the two came first; the export's lost tiers are sufficient by themselves to produce `verified: 0`,
so the boot's silence is recorded, not explained.

Next: keep the 26,850 verified verdicts when one load fails (`tools/aot/export.py`, a relax, not a check),
then rebuild the network configuration in a 00:00-08:00 UTC window and take `boot live` in the same job.
## Recorded configuration

The configuration cited by this report is retained in [config.json.gz](config.json.gz), from `experiments/aot/a3d/rung2/config.json` at the report publication revision `f8a9dffe4741467dda74ed68202d67fd3b1462a5`. The JSON contents are unchanged. This packaging step retains the documented input parameters and adds no build, guest run or measurement.
