# A job's arguments are checked before it is submitted

Operations. A queued job that dies in under a second did not fail at its work: it
failed at its command line. Two lanes lost a slot to this on 2026-11-13, in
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
