"""Restore original raw M10 archives from local Git blobs and read their traces."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

JOBS = {'native':1372, 'aot':1374}
REVISION = '6972cc3325^'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', choices=JOBS, required=True)
    parser.add_argument('--repository', type=Path, default=Path.cwd())
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    repo = args.repository.resolve()
    original = repo / 'experiments/usecases/component-composition/high-frequency-20261123' / f'will-{args.image}-switch-{JOBS[args.image]}'
    transport = json.loads((original/'transport.json').read_text())
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1')
    parts = []
    for part in transport['parts']:
        path = (original/part['file']).relative_to(repo).as_posix()
        identity = subprocess.check_output(['git','-C',str(repo),'rev-parse',REVISION+':'+path],env=env,text=True).strip()
        size = int(subprocess.check_output(['git','-C',str(repo),'cat-file','-s',identity],env=env,text=True))
        parts.append(dict(path=path,git_blob=identity,bytes=size,recorded_bytes=part['bytes']))
    if args.dry_run:
        print(json.dumps(dict(image=args.image,original_job=JOBS[args.image],parts=parts,
                              archive_bytes=sum(p['bytes'] for p in parts),recorded_archive_bytes=transport['source_bytes'],
                              guest=False,compilation=False,out=str(args.out))))
        return
    args.out.mkdir(parents=True,exist_ok=True)
    archive = args.out/'original-run-output.tar.gz'
    with archive.open('xb') as output:
        for part in parts:
            process = subprocess.Popen(['git','-C',str(repo),'cat-file','blob',part['git_blob']],env=env,stdout=subprocess.PIPE)
            with process.stdout:
                shutil.copyfileobj(process.stdout,output,1024*1024)
            if process.wait():
                raise RuntimeError('local Git blob export failed: '+part['git_blob'])
    needed = ('witness.trace-parts.json','selected-probe.jsonl.gz','peer-probe.jsonl.gz')
    restored = []
    with tarfile.open(archive,'r|gz') as stream:
        for member in stream:
            name = member.name.removeprefix('./')
            if not member.isfile():continue
            if name not in needed and not (name.startswith('witness.cpu') and name.endswith('.trace.gz')) and not name.startswith('trace-stats/after/'):
                continue
            # Match the original guest-export wrapping: every retained member
            # receives one outer gzip layer, including already-gzipped traces.
            destination = args.out/'run'/(name+'.gz')
            destination.parent.mkdir(parents=True,exist_ok=True)
            digest = hashlib.sha256()
            with stream.extractfile(member) as incoming,gzip.open(destination,'wb',compresslevel=1) as output:
                for block in iter(lambda: incoming.read(1024*1024),b''):
                    digest.update(block);output.write(block)
            restored.append(dict(member=member.name,bytes=member.size,sha256=digest.hexdigest(),output=str(destination)))
    record = dict(image=args.image,original_job=JOBS[args.image],historical_revision=REVISION,
                  parts=parts,archive=str(archive),archive_bytes=archive.stat().st_size,
                  recorded_archive_bytes=transport['source_bytes'],restored=restored,
                  new_guest=False,compilation=dict(CC=0,LD=0,AR=0))
    (args.out/'restore.json').write_text(json.dumps(record,indent=2)+'\n')
    command = [sys.executable,'-m','verifier.tools.componentizer.effects.switch_records',
               '--input',str(args.out/'run/witness.trace-parts.json.gz'),
               '--input',str(args.out/'run/selected-probe.jsonl.gz.gz'),
               '--input',str(args.out/'run/peer-probe.jsonl.gz.gz'),
               '--trace-stats',str(args.out/'run/trace-stats/after'),
               '--expected-cpus','4','--out',str(args.out/'corrected-reader')]
    (args.out/'reader-command.json').write_text(json.dumps(command,indent=2)+'\n')
    subprocess.run(command+['--dry-run'],cwd=repo,check=True)
    subprocess.run(command,cwd=repo,check=True)


if __name__ == '__main__':
    main()
