# A job's arguments are checked before it is submitted

Operations. A queued job that dies in under a second did not fail at its work: it
failed at its command line. Two workstreams lost a slot to this on 2026-11-13, in
different tools, each from an argument that looked plausible.

**CORE, `composed.py`, job 748.** The submission passed the pair *directory*:

```
--pair .../raw/components/pair-four-loopadd-20261113
```

`composed.py:140` reads it with `json.loads(args.pair.read_text())`, so a
directory raises `IsADirectoryError` before the guest starts. Receipt:
start `18:36:27.398`, end `18:36:27.721` — 0.3 s, `Failed: 1`. The identical
submission with `.../pair-four-loopadd-20261113/pair.json` ran.

**CORE, `kvm_guest.guest`, job 755.** The payload mapping was given script
*bytes* (`{'probe.sh': script.encode()}`) where the callee copies each entry
with `shutil.copyfile(source, target)` (`tools/kvm_guest/__init__.py:238`), so
the bytes were used as a path and the launch raised `FileNotFoundError: b'#!/bin/sh…'`.
The mapping is `name → host path`.

**KOPS, the opcode diagnostic, job 747.** The submission omitted the
`KOPS_RECORD_CENSUS` and `PREPARED` variables the tool reads, so it exited
before reading its inputs. No kernel or image was touched by that exit.

**KOPS, pool preparation, job 807 (2026-11-14).** A supplemental makefile
loaded through `MAKEFILES` used `$(IN)` in a prerequisite before tree.mk had
defined it. Make saw `/exporter/image_export`; the prerequisite must use the
already supplied `$(T)/inputs/exporter/image_export`. The dry-run printed this
failure, but a following `free -g` returned zero and hid its exit status in the
combined shell command. The job repeated Native/tools preparation before
stopping on that same missing prerequisite. Job 813 passed after the recipe
and its existing fixture's backend/input assumptions were repaired.

## What to do

- Read the tool's own argument handling for each path and variable the
  submission names, not the usage line alone: `--pair` taking a `.json` file
  rather than a directory is visible only at the `read_text()` call.
- A `--dry-run` flag, where the tool has one, is worth using. Where it does
  not, the cheap check is the same thing the tool will do: `read_text()` the
  file, `iterdir()` the directory, and inspect the explicit non-sensitive
  arguments the command expands. Keep the dry-run as a separate command whose
  own result is inspected before submission; a later successful command cannot
  establish that it passed. `bash -n` covers syntax, not arguments.
- Treat a sub-second failure as a submission defect and read `worker.log` in the
  trial directory. A real boot failure leaves a serial log; an argument failure
  leaves a traceback and no guest.

## An environment default silently changes the work (CONFIGS, 2026-11-14)

The same check applies to a default that comes from the tree's *current* state, not
from the job's own arguments. `tools/aot/tree.mk` computes

```
WORKLOAD ?= experiments/aot/a3d/rung$(... $(or $(TREE_RUNG),$(RUNG)))/config.json
```

so `WORKLOAD` falls back to the rung the *tree* recorded, and `TREE_RUNG` wins over
the `RUNG=` the job passes. A CONFIGS job submitted as `RUNG=02-network ... boot`
therefore boots the network image with the isolation configuration's workload, and
nothing in the job's own command line shows it. The dry-run does:
`make -n boot` printed `--workload experiments/aot/a3d/rung4/config.json` for
`RUNG=02-network`, which is how this was caught before the 00:00 UTC window was
spent. Pass `WORKLOAD=<the configuration's own rung config>` explicitly whenever the
job changes the configuration; the recipe is then the one the numbers belong to.

On November17, class readers912/913 declared8GiB jobs with6144MiB guests.
Both reached census_export but then slept for86/60minutes without a guest or
batch: their inherited RLIMIT_AS was8589934592bytes; guest_capacity subtracted
2GiB of host reserve and divided the remaining6144MiB by6656MiB per guest,
so its capacity stayed zero despite27GiB available on the host. Reader914 had
the same request. This is an impossible job-budget combination, not slow
verification or host memory pressure. Repair the queue request budget (12GiB
admits a guest), retaining the frozen guest size, load concurrency and CPU
budget. The sleeping processes and empty raw batch directories distinguish
this from an executing guest; do not report them as attempted loads.
