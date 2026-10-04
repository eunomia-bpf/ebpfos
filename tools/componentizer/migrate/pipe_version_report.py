#!/usr/bin/env python3
"""Generate the connected pipe-array migration report from measured guest records."""

import argparse
import json
from pathlib import Path
import re

from version_report import one


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    versions = json.loads((args.run / "versions.json").read_text())
    log = (args.run / "guest.log").read_text()
    kernel = one(r"Linux version ([^\s]+)", log)
    bpf_compiler = (args.run / "bpf-compiler.txt").read_text().splitlines()[0]
    fixture_compiler = (args.run / "fixture-compiler.txt").read_text().splitlines()[0]
    stage = one(r"^G_PIPE_VERSION_STAGE from=(\w+) to=(\w+) length=(\d+) "
                r"owner=(\d+) child=(\d+) migrated=(\d+)", log)
    if stage[:2] != (versions["from"], versions["to"]):
        raise ValueError("guest migrated different BTF versions")
    if versions["old_type"] != versions["new_type"]:
        raise ValueError("trial changed object identity instead of its layout version")
    if re.findall(r"^G_PIPE_VERSION_GATE queued=(\d+) blocked=(\d+)", log,
                  re.MULTILINE) != [("1", "1"), ("1", "1")]:
        raise ValueError("file writer was not gated in both trials")
    publication = one(r"^G_PIPE_VERSION_PUBLISH old_epoch=(\d+) new_epoch=(\d+) "
                      r"rollback_epoch=(\d+)", log)
    if publication != ("1", "2", "3"):
        raise ValueError("publication did not advance through old, new and rollback epochs")
    for phase in ("PUBLISHED_OLD", "PROBE", "MUTATE", "DIRTY", "PUBLISHED_ROLLBACK"):
        actual, expected, epoch = one(
            rf"^G_PIPE_VERSION_{phase} retval=(\d+) expected=(\d+) epoch=(\d+)", log)
        wanted_epoch = "1" if phase == "PUBLISHED_OLD" else \
                       "3" if phase == "PUBLISHED_ROLLBACK" else "2"
        if actual != expected or epoch != wanted_epoch or \
                (phase.startswith("PUBLISHED_") and actual != stage[2]):
            raise ValueError(f"published accessor {phase.lower()} failed")
    normal = one(r"^G_PIPE_VERSION_ROLLBACK native_bytes=(\d+) candidate_discarded=(\d+)", log)
    fault = one(r"^G_PIPE_VERSION_FAULT_ROLLBACK native_bytes=(\d+) candidate_discarded=(\d+)", log)
    migrated, error = one(r"^G_PIPE_VERSION_FAULT migrated=(\d+) error=(\w+)", log)
    if normal != fault or normal != (str(int(stage[2]) + 1), "1") or \
            error != "EINVAL" or not 0 < int(migrated) < int(stage[5]):
        raise ValueError("native rollback or partial-migration failure differs")
    if any(one(pattern, log) != "0" for pattern in
           (r"^G_PIPE_VERSION_RC (\d+)", r"^G_PIPE_VERSION_FAULT_RC (\d+)",
            r"^G_GUEST_EXIT status=(\d+)")) or \
            (args.run / "qemu-exit-code.txt").read_text().strip() != "1":
        raise ValueError("guest did not complete successfully")
    added, offset, size = versions["added"][0]
    owner = versions["owner"]
    args.out.write_text(f"""# Versioned live pipe state trial

Generated from `{args.run}/versions.json` and `guest.log`.

The discovered `{versions['component']}` keeps its logical BTF name,
`{versions['old_type']}`, across the upgrade. The old layout hash is
`{versions['from']}`; the new layout hash is `{versions['to']}`.
The tool preserves the original type ID and references and adds `{added}`
at byte {offset} ({size} bytes). Sizes change from {versions['old_size']} to
{versions['new_size']} bytes; the generated migration copies {versions['copied']}
unchanged BTF fields and zeroes the added field. Its old hash is bound to
the pinned canonical component manifest before code emission.

The real four-vCPU KVM guest runs Linux `{kernel}` with G's existing arena
migration path. G gates both live pipe FDs and exports the connected graph
at quiesce. `gm_relayout_owned` migrates all **{stage[5]}** buffer entries,
repointing `{owner['type']}.{owner['field']}` at BTF byte offset {owner['offset']}.
The selected entry contains {stage[2]} copied bytes; owner and child arena
offsets are {stage[3]} and {stage[4]}.
BPF compiler: `{bpf_compiler}`.
Fixture compiler: `{fixture_compiler}`. The guest's stock verifier
admits the accessors and the caller through the existing L1 root-call kfunc.
Arena compat provides isolation, not verification of the migrated graph.
A concurrent pipe writer remains gated during migration and publication.

The caller keeps its loaded program while L1 publishes generated old-layout
accessors at epoch **{publication[0]}**, then the new-layout accessors at epoch
**{publication[1]}**. Root calls check the observed publication epoch and owner
reachability; they read the copied and added fields, mutate both, and read back
the mutation. Rollback publishes a fresh old-layout package over the preserved
original graph at epoch **{publication[2]}** and reads the original copied field.
Admission grants are single-use: the first attempt to reuse the old grant
failed with `EALREADY`; rollback therefore loads and seals a fresh package,
using separate maps. The earlier libbpf prototype mismatch was resolved by
generating the caller's complete kfunc types from this guest's BTF.

After package rollback, the fixture releases G and resumes native execution. The read
returns all **{normal[0]}** original bytes including the queued writer's byte.
On a fresh live pipe, an injected short target fails after **{migrated}**
migrated entries with `{error}` before candidate installation; native
rollback again returns **{fault[0]}** bytes. Both trial return codes and the
guest exit status are zero. Raw output is in `{args.run}`; large build
artifacts remain in `.build/m3-g-migrate/`.

Publication and rollback are measured for generated diagnostic state
accessors over the G-exported graph. The original pipe read/write provider
still has unresolved lock/wait/wake and lifetime effects; its methods are
not replaced by these accessors. External references are not all migrated,
and native page references remain borrowed. This step adds no compiled kernel
functions or composed BusyBox functions; the component census is unchanged.
""")


if __name__ == "__main__":
    main()
