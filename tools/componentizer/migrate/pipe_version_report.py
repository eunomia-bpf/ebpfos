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
    stage = one(r"^G_PIPE_VERSION_STAGE from=(\w+) to=(\w+) length=(\d+) "
                r"owner=(\d+) child=(\d+) migrated=(\d+)", log)
    if stage[:2] != (versions["from"], versions["to"]):
        raise ValueError("guest migrated different BTF versions")
    if versions["old_type"] != versions["new_type"]:
        raise ValueError("trial changed object identity instead of its layout version")
    if re.findall(r"^G_PIPE_VERSION_GATE queued=(\d+) blocked=(\d+)", log,
                  re.MULTILINE) != [("1", "1"), ("1", "1")]:
        raise ValueError("file writer was not gated in both trials")
    for phase in ("PROBE", "MUTATE", "DIRTY"):
        actual, expected = one(rf"^G_PIPE_VERSION_{phase} retval=(\d+) expected=(\d+)", log)
        if actual != expected:
            raise ValueError(f"candidate {phase.lower()} failed")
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
offsets are {stage[3]} and {stage[4]}. Stock-verifier-admitted BPF checks owner
reachability, reads the copied and added fields, mutates both and reads back
the result. A concurrent pipe writer remains gated during migration.

Abort discards the dirty candidate and resumes native execution. The read
returns all **{normal[0]}** original bytes including the queued writer's byte.
On a fresh live pipe, an injected short target fails after **{migrated}**
migrated entries with `{error}` before candidate installation; native
rollback again returns **{fault[0]}** bytes. Both trial return codes and the
guest exit status are zero. Raw output is in `{args.run}`; large build
artifacts remain in `.build/m3-g-migrate/`.

This is connected state staging and rollback, not published provider
replacement. The generated pipe read/write provider still has unresolved
lock/wait/wake and lifetime effects. External references are not all migrated.
Arena compat provides isolation, not verification; only the diagnostic BPF
probe and mutation programs are admitted by the stock verifier here.
""")


if __name__ == "__main__":
    main()
