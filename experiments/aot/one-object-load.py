#!/usr/bin/env python3
"""Load one AOT object from a rung's image in one guest, and report what happened.

A focused dry run, not a measurement: one object, one guest, one receipt. It exists
because the 04-isolation live's aot arm failed every piece with
`bpf_object__probe_loading -EINVAL` on the 20:18 image, whose BTF carried 15 datasec
violations; after the link-only path gained the storage completer the image's BTF reads
0 violations, and this checks that a real guest agrees before a live is spent on it.

The three things worth knowing are fixed in advance:
  * `run/link.rc` is 0 -- the workload command's status, which the guest always writes;
  * the transaction receipt's `returncode` is 0;
  * `controller.stderr` holds no `probe_loading` error.

usage: one-object-load.py <tree> <object> <raw>
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.kvm_guest import guest  # noqa: E402

IMAGE_LINK = Path('/workspaces/.agent-state/toolchain/llvm-bpf/bin/image-link')


def image_tsv(entry):
    """One row in the columns the export batches use.

    Read off `inputs/export/<batch>/image.tsv`: object, target function, the
    function the entry replaces, tier, frames file. The object is first and the
    function third; `live_transaction.py:203` takes `fields[2]` as the name, so
    writing them the other way makes the loader look for a file named after the
    function (it failed with `No such file or directory (-2)`).
    """
    return '\t'.join([
        Path(entry['object']).name, entry['function'], entry['function'],
        entry.get('tier') or 'trusted', '',
    ]) + '\n'


def main(argv):
    tree, name, raw = Path(argv[1]), argv[2], Path(argv[3])
    raw.mkdir(parents=True, exist_ok=True)
    spec = json.loads((tree / 'inputs/measurement-live.json').read_text())['boot']
    # A name from the census, not from export/bound-manifest.json: that manifest labels
    # every admitted body `trusted` (it is written by the image-link path), and a trusted
    # body's object is native x86-64 text, which libbpf rejects as "not a valid eBPF
    # object file". inputs/prepared/ holds the BPF objects the plan names; the census's
    # accepted list names which of them the verifier admitted.
    census = json.loads((tree / 'raw/verified-census-04-isolation-20261120T215758Z/accepted.json')
                        .read_text())
    accepted = next(a for a in census if a['object'] == name)
    entry = {'function': accepted['program'], 'object': name,
             'tier': 'verified'}
    source = tree / 'inputs/prepared' / name

    # The guest sees /cand: the image whose BTF this exercises, the loader, and the
    # one object the row names, beside its manifest. The tsv's object column is a bare
    # filename resolved against the manifest's directory, so nothing else is staged.
    files = {
        'cand/vmlinux': tree / 'inputs/aot.vmlinux',
        'cand/image-link': IMAGE_LINK,
        'cand/' + name: source.resolve(),
    }
    tsv = image_tsv(entry)
    (raw / 'image.tsv').write_text(tsv)
    files['cand/image.tsv'] = raw / 'image.tsv'
    # image-link reads `IMAGE.tsv -- COMMAND`; the live's guest passes the
    # workload there, so a bare manifest is a usage error (exit 2).
    launch = ('mkdir -p /output\n'
              '/cand/image-link --result /output/transaction.json /cand/image.tsv '
              '-- /bin/busybox true '
              '> /output/link.out 2>/output/controller.stderr\n'
              'echo $? > /output/link.rc\n')

    guest(work=raw / 'work', out=raw, image=tree / 'inputs/aot.bzImage', files=files,
          launch=launch, label='one-object',
          memory_mib=spec['memory_mib'],
          extra_qemu_args=spec['extra_qemu_args'],
          timeout_seconds=spec['timeout_seconds'],
          staging_root=raw / 'work')
    # guest() archives the guest's /output as <label>-output.tar.gz; read the
    # receipts from there rather than from raw/, where only host-side files land.
    import tarfile
    receipts = {}
    archive = raw / ('one-object-output.tar.gz')
    if archive.is_file():
        with tarfile.open(archive) as bundle:
            for member in bundle.getmembers():
                if member.isfile():
                    handle = bundle.extractfile(member)
                    if handle is not None:
                        receipts[Path(member.name).name] = handle.read()
    def read(name, default=''):
        data = receipts.get(name)
        return data.decode('utf-8', 'replace') if data is not None else default

    rc = read('link.rc').strip()
    receipt = json.loads(read('transaction.json', '{}') or '{}')
    stderr = read('controller.stderr')
    verdict = {
        'object': entry['function'],
        'link_rc': rc,
        'receipt_returncode': receipt.get('returncode'),
        'probe_loading_error': 'probe_loading' in stderr,
        'btf_invalid_offset': 'Invalid offset' in stderr,
        'passed': rc == '0' and receipt.get('returncode') == 0 and 'probe_loading' not in stderr,
    }
    (raw / 'verdict.json').write_text(json.dumps(verdict, indent=2) + '\n')
    print(json.dumps(verdict, indent=2))
    return 0 if verdict['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))