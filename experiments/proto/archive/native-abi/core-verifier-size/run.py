#!/usr/bin/env python3
"""Ten selected functions; reuse the saved compiler, never run a whole batch."""
import argparse, csv, gzip, json, re, subprocess, sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file())
sys.path.insert(0, str(ROOT/'tools/eval/whole_image'))
import run as wk

NAMES = ['schedule', '__schedule', '__alloc_pages_noprof',
         '__alloc_frozen_pages_noprof', '__alloc_pages_slowpath',
         'kmem_cache_alloc_noprof', 'vsnprintf', 'format_decode', 'number', '__bitmap_equal']

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--compiler', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--boundaries', type=Path, required=True)
    p.add_argument('--inventory', type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    work = a.out/'work'; work.mkdir(exist_ok=True)
    for name in ['units','driver','loader']:
        (work/name).symlink_to((a.compiler/name).resolve())
    with gzip.open(a.inventory,'rt') as f:
        inventory = [r for r in csv.DictReader(f, delimiter='\t') if r['function'] in NAMES]
    ids = ','.join(r['id'] for r in inventory)
    rc, msg = wk.invoke([work/'units','--input',a.compiler/'prepared/linked.bc',
                         '--out',work,'--select',ids],a.out/'extraction.gz')
    if rc: raise RuntimeError(msg)
    rows = {}; reports = []
    for r in inventory:
        index = int(r['id']); source = work/f'{index}.bc'
        report = subprocess.check_output([a.boundaries,source],text=True)
        measured = list(csv.DictReader(report.splitlines(),delimiter='\t'))
        if [x['function'] for x in measured] != [r['function']]:
            raise RuntimeError('inventory does not match the prepared module')
        reports.extend(measured)
        folder = work/str(index); folder.mkdir()
        stage, msg, obj = wk.lower(a.compiler,source,folder,a.out/'compile'/str(index))
        row = dict(id=index,function=r['function'],compiled=bool(obj),compiler_stage=stage,
                   compiler_message=wk.message(msg),instructions=None,admitted=False,verification='not_compiled')
        if obj:
            row['instructions'] = wk.instruction_count(obj,r['function'])
            rc, msg = wk.invoke([work/'driver','--input',folder/'types.bc','--entry',r['function'],
                '--btf',wk.CANONICAL/'vmlinux.btf','--out',folder/'driver.bc'],a.out/'driver'/f'{index}.gz')
            if not rc:
                rc,msg=wk.invoke(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',folder/'driver.bc',
                                 '-o',folder/'load.o'],a.out/'driver'/f'{index}-codegen.gz')
            if not rc:
                wk.packed(a.out/'load-objects'/f'{index}.o.gz',(folder/'load.o').read_bytes())
                row['verification']='ready'
            else: row.update(verification='driver_failure',verifier_message=wk.message(msg))
        rows[index]=row
    ready=[i for i,r in rows.items() if r['verification']=='ready']
    (a.out/'kvm').mkdir()
    if ready: wk.verify_all(work,a.out,ready,rows,1,16)
    import tarfile
    for archive in (a.out/'kvm').glob('*.tar.gz'):
        with tarfile.open(archive,'r:gz') as f:
            for m in f:
                if m.name.endswith('.verifier'):
                    index=int(Path(m.name).stem); raw=f.extractfile(m).read().decode(errors='replace')
                    rows[index]['statistics']=re.findall(r'processed .*|max_states_per_insn.*|verification time .*',raw)
    wk.packed(a.out/'rows.json.gz',json.dumps(list(rows.values()),indent=2).encode())
    wk.packed(a.out/'boundaries.json.gz',json.dumps(reports,indent=2).encode())
    import shutil
    shutil.rmtree(work)
    print(json.dumps(list(rows.values()),indent=2))

if __name__ == '__main__': main()
