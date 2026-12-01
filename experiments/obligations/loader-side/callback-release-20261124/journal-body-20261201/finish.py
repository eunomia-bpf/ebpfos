"""Retain terminal job logs and bounded application/layout supplements for 2542."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import tarfile

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[4]
OUT = BASE/'results-2542'
APPS = ROOT/'experiments/final-real-applications/component-within-boot-20261123/ext4-native-2542'


def save(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n')


def main():
    jobs = []
    for number, trial in [(2542, '1796094019197739630'), (2543, '1796096097529256239')]:
        folder = Path('/workspaces/store/queue')/('job-'+str(number))/'trials'/trial
        receipt = json.loads((folder/'receipt.json').read_text())
        raw = (folder/'worker.log').read_bytes()
        state = receipt['task']['status']['Done']
        jobs.append(dict(job=number, trial=trial, returncode=receipt['returncode'],
            start=state['start'], end=state['end'], worker_sha256=hashlib.sha256(raw).hexdigest(),
            compilation={k:len(re.findall(rb'^\s*'+k.encode()+rb'\s+',raw,re.M)) for k in ('CC','LD','AR')}))
        (OUT/('worker-'+str(number)+'.log.gz')).write_bytes(gzip.compress(raw))
        save(OUT/('receipt-'+str(number)+'.json'), receipt)
    save(OUT/'job-results.json', jobs)
    builds, statuses = [], {}
    with tarfile.open(APPS/'native-guest-output.tar.gz', 'r|gz') as archive:
        for member in archive:
            name = member.name.removeprefix('./')
            if re.fullmatch(r'build-metrics-\d+\.json', name):
                raw = archive.extractfile(member).read()
                row = json.loads(raw)
                builds.append(dict(file=name, returncode=row['returncode'],
                    elf_returncode=row['elf_returncode'], validation_returncode=row['validation_returncode']))
                (APPS/('native-'+name+'.gz')).write_bytes(gzip.compress(raw))
            elif name in ('segment-build-loop.rc','segment-pg-check.rc','segment-pg-check.txt'):
                raw = archive.extractfile(member).read()
                statuses[name] = raw.decode(errors='replace')
                (APPS/('native-'+name+'.gz')).write_bytes(gzip.compress(raw))
    findings = []
    pattern = re.compile(r'^\s*(?:\[\s*[0-9.]+\]\s*)?'
                         r'(?:BUG:|Oops:|Kernel panic - not syncing|Out of memory: Killed process|'
                         r'oom-kill:|WARNING: CPU:|\S+ invoked oom-killer:)')
    with gzip.open(APPS/'native-guest-serial.log.gz','rt',errors='replace') as stream:
        for number, line in enumerate(stream,1):
            if pattern.match(line):
                findings.append(dict(line=number, text=line.rstrip()))
    save(OUT/'console-findings.json', dict(pattern=pattern.pattern, findings=findings,
        scope='Matching console lines only; not exhaustive absence of all kernel errors'))
    repair = json.loads(gzip.decompress((OUT/'sources/live-repair-btf.json.gz').read_bytes()))
    layout = json.loads((BASE/'primary-2542/journal-body-layout.json').read_text())
    work = [t for t in repair['types'] if t.get('kind')=='STRUCT' and t.get('name')=='work_struct']
    work_checks = [dict(record=t, expected_func_offset=layout['work_function_offset'],
        agrees=next(m['bits_offset'] for m in t['members'] if m['name']=='func') ==
               layout['work_function_offset']*8) for t in work]
    save(OUT/'work-argument-layout.json', work_checks)
    summary = dict(builds=builds, build_count=len(builds),
        build_errors=sum(r['returncode']!=0 for r in builds),
        elf_errors=sum(r['elf_returncode']!=0 for r in builds),
        validation_errors=sum(r['validation_returncode']!=0 for r in builds),
        statuses=statuses, console_findings=len(findings),
        work_layout_records=len(work_checks), work_layout_disagreements=sum(not r['agrees'] for r in work_checks),
        new_guest=False, compilation=dict(CC=0,LD=0,AR=0))
    save(OUT/'application-supplement.json', summary)
    print(json.dumps({k:v for k,v in summary.items() if k!='builds'}))


if __name__=='__main__':
    main()
