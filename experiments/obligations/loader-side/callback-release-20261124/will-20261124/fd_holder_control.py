"""Native guest control for the existing program-FD holder, without replacement."""
import ctypes as C
import json
import os
from pathlib import Path
import subprocess
import sys

import segment_control

ROOT = Path('/output')
RECORD = ROOT/'held-version.json'
BPFT = '/usr/local/bin/bpftool'


def programs():
    return json.loads(subprocess.check_output([BPFT, '-j', 'prog', 'show']))


def main():
    if '--child' in sys.argv:
        library = C.CDLL('/libcomponent.so', use_errno=True)
        library.bpf_prog_get_fd_by_id.argtypes = [C.c_uint32]
        library.bpf_prog_get_fd_by_id.restype = C.c_int
        owner = os.getppid()
        (ROOT/'original-owner.json').write_text(json.dumps(dict(loader_pid=owner, child_pid=os.getpid())))
        opened, _ = segment_control.retain_version(library, programs(), owner,
                                                   'frozen-map-create/load-only-control', RECORD)
        for fd in opened.values():
            os.close(fd)
        return 0
    with (ROOT/'loader.stdout').open('w') as stdout, (ROOT/'loader.stderr').open('w') as stderr:
        loaded = subprocess.run(['/usr/local/bin/image-link', '--result', '/output/loader.json',
            '/program/image.tsv', '--', '/usr/bin/python3.12', '/fd_holder_control.py', '--child'],
            stdout=stdout, stderr=stderr)
    observed = programs()
    result = dict(loader_returncode=loaded.returncode, programs=observed,
                  publication_scope='empty entry set; original frozen table-only program; no replacement',
                  qualifying_2472_events=0, image_compilation=dict(CC=0,LD=0,AR=0))
    if RECORD.exists():
        held = json.loads(RECORD.read_text())
        owner = json.loads((ROOT/'original-owner.json').read_text())
        rows = []
        for ref in held['held_program_refs']:
            fdinfo = Path('/proc')/str(ref['holder_pid'])/'fdinfo'/str(ref['fd'])
            text = fdinfo.read_text() if fdinfo.exists() else ''
            matches = [row for row in observed if row['id']==ref['program_id']]
            rows.append(dict(**ref, post_loader_fdinfo=text,
                post_loader_fdinfo_program_id=next((int(line.split(':',1)[1]) for line in text.splitlines()
                    if line.startswith('prog_id:')),None),
                post_loader_program=matches[0] if matches else None,
                holder_still_named=any(p['pid']==ref['holder_pid'] for row in matches for p in row.get('pids',[]))))
        holder = Path('/proc')/str(held['holder_pid'])
        actual_fds = sorted(int(path.name) for path in (holder/'fd').iterdir() if int(path.name)>2)
        result.update(original_owner=owner, original_loader_exited=not (Path('/proc')/str(owner['loader_pid'])).exists(),
                      original_child_exited=not (Path('/proc')/str(owner['child_pid'])).exists(),
                      holder_alive=holder.exists(), expected_fds=sorted(ref['fd'] for ref in rows),
                      actual_nonstdio_fds=actual_fds, held_references=rows, retained=held)
    result['passed'] = bool(loaded.returncode==0 and result.get('original_loader_exited') and result.get('original_child_exited')
        and result.get('holder_alive') and result.get('held_references')
        and result.get('actual_nonstdio_fds')==result.get('expected_fds')
        and all(row['holder_still_named'] and row['program_id']==row['post_loader_fdinfo_program_id']
                for row in result['held_references']))
    (ROOT/'fd-holder-result.json').write_text(json.dumps(result, indent=2)+'\n')
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
