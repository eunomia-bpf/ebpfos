"""Retire citation-checked copies; restore PV backups by rename and scratch by copy."""
from datetime import datetime, timezone
import json
import os
import shutil
from pathlib import Path

from tools.jobs import HOME, client, task_request

ROOT = Path('/workspaces')
BACKUP = ROOT / '.agent-state/claude/version-removed-20261105'
CANDIDATES = [
    'repro-inputs/queued-input-retention/compiler',
    *('.agent-state/' + name for name in (
        'toolchain-archive.fx7Ijf', 'toolchain-clean.IoIJTS',
        'toolchain-cli.5vr7ws', 'toolchain-comparison.HxF4ay')),
    *('.agent-state/toolchain/' + key for key in '''
000e311b489e694f 00dd49bbf7aca492 0db516fcd994fee0 12ad28e1ecbac09a
1787e307cbcca267 1a61ba6c8002e85e 1f1bd7dc41edaf85 3140b3ebdbcc9455
361ea2be40ad8a2b 4a8f995ac8a6481e 4cb7e5568a4a37be 6ece72575066b055
7293a0519f4e2049 74d9a2de041e62fa 7a1aac8ac8fc9672 8623d87057728ded
8f3183880fd0669e 968625254bd0314a a7cd09abcd71e367 a8e92ffbc15425c8
aadc8caf4527cc69 afd179e127667197 b40dab757bcf84c2 c25460303831287b
e439923ca3fc4272 ef238371d50fb810 fe03220cdda7f2d3
'''.split()),
]

CANDIDATES += ['store/toolchain/' + key for key in '''
5eae077944262c787e5c42264f08444cf80791c1d82fd65fb5677ace4422c4dc
b7e7d65597f0b2875204c32d6a5f9e4f99eb9a682ba3d2b28b3666d2f1740b2c
26385e81ea99fff9a2364abb4242f040579a597b986b7ea1422ae9a52d13af17
fd2a692b86d6b8af9508984467fd602f01a052c31944760958291b6345287fc5
'''.split()]
SCRATCH_NAMES = '''
compiler-source-0rm8aec9 compiler-source-0z1bdicy compiler-source-18yq467v compiler-source-1r0e0er3
compiler-source-1w0_1mlc compiler-source-1zhwr2m3 compiler-source-24ozuujn compiler-source-258kwn2s
compiler-source-2k6vbqqs compiler-source-3bv5zwok compiler-source-3efxsc8x compiler-source-3yqldjgs
compiler-source-4cfzou3j compiler-source-4ew860vi compiler-source-4fymx6yf compiler-source-4r0ny120
compiler-source-4swe0jhg compiler-source-56wq8fk0 compiler-source-5bsp2zwk compiler-source-5zj6x6qp
compiler-source-69877lsq compiler-source-6mnlzw1b compiler-source-6tjdusml compiler-source-78oijse5
compiler-source-7sx6cnil compiler-source-8b51kucq compiler-source-8bivpxps compiler-source-8ygw07o3
compiler-source-94nbtvt1 compiler-source-989ad2qv compiler-source-9rllqjld compiler-source-_k74ds_n
compiler-source-b17cn1k2 compiler-source-bsguzrc8 compiler-source-c6xmq7x2 compiler-source-cdpv8wcj
compiler-source-chvpmu12 compiler-source-coosm2ck compiler-source-cq8tzql9 compiler-source-dukykjqn
compiler-source-e42vqmae compiler-source-e9qyl17l compiler-source-e9y9w76p compiler-source-f7yri0qn
compiler-source-fgfmqckm compiler-source-fhfhb75r compiler-source-gjk0c484 compiler-source-h4utptue
compiler-source-h67e7srs compiler-source-hnebe927 compiler-source-iit02ok0 compiler-source-im30i69a
compiler-source-j0lbj7im compiler-source-j524vm5h compiler-source-jwky21a6 compiler-source-k_pa9yur
compiler-source-ki3iww8q compiler-source-kk__5emz compiler-source-l09rwdqz compiler-source-lakla01e
compiler-source-lbxex1bd compiler-source-lh1_yg2m compiler-source-lilzcq23 compiler-source-lt0xolv8
compiler-source-mdhfdc8d compiler-source-mtapi8v_ compiler-source-o1ycseew compiler-source-ofsi17rg
compiler-source-oq2_lzx8 compiler-source-oztgznpr compiler-source-p6m4esq_ compiler-source-pjju4lsb
compiler-source-q4f_fd1n compiler-source-r0b3jbnt compiler-source-r9_nf_ia compiler-source-rjsvsxbo
compiler-source-rkjkc34e compiler-source-slx4c856 compiler-source-t85fd1wa compiler-source-te_9gpun
compiler-source-trv1t64r compiler-source-tsg_wgqk compiler-source-tyc4pn4t compiler-source-uch2v0a0
compiler-source-vb45y6jz compiler-source-vm5niuyu compiler-source-w7fk5mmn compiler-source-w_p9ggdj
compiler-source-weokzgmn compiler-source-wp1n4bw2 compiler-source-wtfs3cst compiler-source-wyixvxla
compiler-source-xsoo4yul compiler-source-xzxjhbbu compiler-source-y4tniccb compiler-source-y9e72_2n
compiler-source-yr6lyl0n compiler-source-z6tun5go compiler-source-zmmy24b_ compiler-source-zscdn0eg
'''.split()


def main():
    # Only live use is rechecked here; the kept-receipt citation audit is in VTOOLS.md.
    uses = []
    for process in Path('/proc').iterdir():
        if not process.name.isdigit() or int(process.name) == os.getpid():
            continue
        try:
            uses.append((process / 'cmdline').read_bytes())
            uses.append((process / 'maps').read_bytes())
            for link in [process / 'cwd', process / 'exe', *(process / 'fd').iterdir()]:
                try:
                    uses.append(os.fsencode(link.readlink()))
                except OSError:
                    pass
        except OSError:
            continue
    for task in json.loads(client(HOME, 'status', '--json'))['tasks'].values():
        if 'Done' not in task['status']:
            uses.append(json.dumps(task).encode())
            request = task_request(task)
            if request.is_file():
                uses.append(request.read_bytes())
    BACKUP.mkdir(parents=True, exist_ok=True)
    receipt = BACKUP / 'VTOOLS-retirement.jsonl'
    with receipt.open('a') as log:
        targets = [(ROOT / name, BACKUP / name) for name in CANDIDATES]
        targets += [(Path('/var/tmp') / name, BACKUP / 'var/tmp' / name) for name in SCRATCH_NAMES]
        for source, target in targets:
            status = 'already-archived' if target.exists() and not source.exists() else 'missing'
            if source.exists():
                # Workspace copies use atomic rename; node scratch needs a complete copy first.
                if source.is_symlink():
                    status = 'preserved-root-symlink'
                elif target.exists():
                    status = 'preserved-backup-exists'
                elif any(os.fsencode(str(source)) in use for use in uses):
                    status = 'preserved-live'
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if source.parent == Path('/var/tmp'):
                        shutil.copytree(source, target, symlinks=True)
                        shutil.rmtree(source)
                        status = 'archived-copy'
                    else:
                        os.rename(source, target)
                        status = 'archived'
            row = dict(source=str(source), backup=str(target), status=status,
                       observed_utc=datetime.now(timezone.utc).isoformat())
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)


if __name__ == '__main__':
    main()