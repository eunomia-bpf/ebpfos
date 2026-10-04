#!/usr/bin/env python3
"""Render the measured G version-stage and rollback result from guest output."""

import argparse
import json
from pathlib import Path
import re


def one(pattern, log):
    matches = re.findall(pattern, log, re.MULTILINE)
    if len(matches) != 1:
        raise ValueError(f"expected one guest record matching {pattern!r}")
    return matches[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    versions = json.loads((args.run / "versions.json").read_text())
    guest = (args.run / "guest.log").read_text()
    kernel = one(r"Linux version ([^\s]+)", guest)
    if (args.run / "qemu-exit-code.txt").read_text().strip() != "1":
        raise ValueError("QEMU did not exit through the guest success device")
    source = one(r"^G_VERSION_SOURCE field=(\w+) value=(\d+) epoch=(\d+)", guest)
    field, copied, epoch = source[0], int(source[1]), int(source[2])
    if not versions["observed"] or field != versions["observed"]["name"]:
        raise ValueError("guest observed a different copied BTF field")
    retval, expected = map(int, one(r"^G_VERSION_PROBE retval=(\d+) expected=(\d+)", guest))
    if retval != expected or expected != ((copied ^ epoch) & 0xffffffff):
        raise ValueError("BPF probe did not read the copied and added fields")
    queued, blocked = map(int, one(r"^G_VERSION_GATE queued=(\d+) blocked=(\d+)", guest))
    if queued != 1 or blocked != 1:
        raise ValueError("live file call was not held during migration")
    dirty_expected = ((copied + 1) ^ (epoch + 1)) & 0xffffffff
    for phase in ("MUTATE", "DIRTY"):
        actual, expected_after = map(int, one(
            rf"^G_VERSION_{phase} retval=(\d+) expected=(\d+)", guest))
        if actual != dirty_expected or expected_after != dirty_expected:
            raise ValueError(f"BPF {phase.lower()} did not preserve the candidate mutation")
    stage = one(r"^G_VERSION_STAGE old=([0-9a-f]+) new=([0-9a-f]+) "
                r"old_bytes=(\d+) new_bytes=(\d+) root=(\d+)", guest)
    if stage[0] != versions["from"] or stage[1] != versions["to"]:
        raise ValueError("guest staged different BTF versions")
    released, written = map(int, one(
        r"^G_VERSION_GATE released=(\d+) zero_write=(\d+)", guest))
    if released != 1 or written != versions["observed"]["size"]:
        raise ValueError("gated file call did not complete after rollback")
    count, discarded = map(int, one(r"^G_VERSION_ROLLBACK native_count=(\d+) "
                                    r"candidate_discarded=(\d+)", guest))
    if count != copied or discarded != 1 or \
            one(r"^G_VERSION_RC (\d+)", guest) != "0" or \
            one(r"^G_GUEST_EXIT status=(\d+)", guest) != "0":
        raise ValueError("guest did not complete native rollback")
    one(r"^G_QUIESCE_ORACLE_OK", guest)
    name, offset, size = versions["added"][0]
    args.out.write_text(f"""# Versioned live eventfd state trial

The generated BTF layout adds `{name}` at byte {offset} ({size} bytes) to
`eventfd_ctx_v2`. The old arena layout version is `{versions['from']}`;
the new version is `{versions['to']}`. The generated one-time migration copies
{versions['copied']} unchanged fields by BTF name/type/offset and zeroes the added
field; the trial then sets that field to {epoch} for the candidate probe.
Object sizes are {versions['old_size']} and {versions['new_size']} bytes.

`experiments/m3-components/run-version-kvm.sh` ran a real four-vCPU KVM guest
with Linux `{kernel}` and G's eventfd route gate. The live eventfd was quiesced and exported through
`G_EXPORT`; migration staged {stage[2]} -> {stage[3]} arena bytes at root {stage[4]}.
A concurrent write on the same FD stayed blocked behind the gate throughout
migration and candidate execution. It completed after the route resumed.
A program admitted by the stock verifier read both copied `{field}` = **{copied}**
and the added field = **{epoch}** from the staged arena. It returned their
32-bit XOR, **{retval}**. A second admitted BPF program incremented both staged
fields; a BPF read-back returned **{dirty_expected}**. The dirty candidate was
discarded, the route resumed native
execution, and a read returned the original eventfd count **{count}**. The guest exited
successfully through the debug-exit device. Raw:
`{args.run}/guest.log`, `versions.json`, and `qemu-exit-code.txt`.

This demonstrates a staged type-version upgrade and abort/rollback for one live
object. It does not publish a replacement eventfd provider or execute its
read/write methods; provider cutover remains a separate requirement. Arena
compat provides isolation, not verification. The BPF probe itself was admitted
by the stock verifier in the guest.
""")


if __name__ == "__main__":
    main()
