"""Re-emit the same source candidates against an already verified L1 image."""
from pathlib import Path
import gzip
import hashlib
import json
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table,rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import submit
STATE=ROOT/'.build/wk-whole-kernel/group-search-agent-current.json'


def main():
    state=json.loads(STATE.read_text());assert state['rc']==1 and state['actual_KVM_boots']==1
    work,raw=Path(state['build']),Path(state['raw']);start=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
    assert not(raw/'failed-preflight-0').exists()
    failed=json.loads(gzip.decompress((raw/'preflight/counted-host.json.gz').read_bytes()))
    (raw/'preflight').rename(raw/'failed-preflight-0');(work/'preflight-runs').rename(work/'failed-preflight-0-runs')
    image=ROOT/'.build/p-native-permissions-20261019/integer-records/image-final'
    # These are the already-pushed P image's measured identities, not copies.
    assert image.joinpath('vmlinux').is_file() and image.joinpath('arch/x86/boot/bzImage').is_file()
    session=json.loads((HERE/'session.json').read_text());old_image=session['image'];session['image']=str(image/'arch/x86/boot/bzImage')
    template=json.loads(gzip.decompress((raw/'prepare-0.json.gz').read_bytes()).split(b'\n',1)[0])['argv']
    commands=[]
    for v in range(2):
        args=list(template)
        for flag,value in [('--image',image/'vmlinux'),('--manifest',work/f'manifest-{v}.json.gz'),
                           ('--units',work/('original'if v==0 else'proposal')),('--work',work/f'image-repair-entry-{v}'),('--out',raw/f'image-repair-entry-{v}')]:args[args.index(flag)+1]=str(value)
        begin=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW);p=subprocess.run(args,cwd=ROOT,capture_output=True)
        receipt=dict(argv=args,rc=p.returncode,elapsed_ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-begin,clock='CLOCK_MONOTONIC_RAW')
        (raw/f'image-repair-{v}.json.gz').write_bytes(gzip.compress(json.dumps(receipt).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
        commands.append(dict(variant=v,rc=p.returncode,elapsed_ns=receipt['elapsed_ns'],clock=receipt['clock']))
        table(HERE,'image-repair-commands',commands)
        assert p.returncode==0,p.stderr.decode()[-1500:]
        records=json.loads((work/f'image-repair-entry-{v}/functions.json').read_text());assert len(records)==1 and records[0]['status']=='emitted',records
        row=records[0];catalog=work/f'image-repair-catalog-v{v}.json'
        catalog.write_text(json.dumps([dict(row,object=f'/v{v}.o',fields=f'/v{v}.tsv')]))
        session['files'][f'catalog-v{v}.json']=str(catalog)
        session['files'][f'v{v}.o']=row['object'];session['files'][f'v{v}.tsv']=row['fields']
    measured=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-start
    state.update(preparation_ns=state['preparation_ns']+failed['elapsed_ns']+measured,
                 failed_KVM_boots=1,actual_KVM_boots=1,phase='both source candidates re-emitted against borrowed integer-record L1; fresh counted preflight pending',rc=0)
    state.pop('error',None);STATE.write_text(json.dumps(state))
    Path(session['files']['known-cost.ns']).write_text(str(state['preparation_ns']))
    (HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
    table(HERE,'image-repair',[dict(previous_boot_image=old_image,borrowed_boot_image=session['image'],
        failed_KVM_host_wall_ns=failed['elapsed_ns'],measured_repair_ns=measured,charged_preparation_ns=state['preparation_ns'],clock='CLOCK_MONOTONIC_RAW',
        source_btf='unchanged aa8331; actual source-to-new-image field/entry relocation rerun',new_source_variants=0,new_linked_names=0)])
    table(HERE,'inputs',[dict(name=n,path=p,bytes=Path(p).stat().st_size)for n,p in session['files'].items()])
    with(HERE/'analysis.md').open('a')as f:f.write('\nScoped image repair: both unchanged source candidates re-emitted with the same compiler recipe and actual field/BTF/entry relocation against P\'s borrowed integer-record L1 image (kernel7bd44b7b7,boot12fc9c6f362b). [Repair costs](image-repair.csv) include the whole failed KVM host invocation plus current repair. This is a different image cohort,not a causal compiler gain or stock-to-L1 comparison. No prior timing sample survives into the new cohort; the proposal and32-sample/512-future gates stay fixed. The source BTF stays aa8331; no canonical source/image is copied.\n')
    (raw/'image-repaired-session.json.gz').write_bytes(gzip.compress(json.dumps(session).encode(),mtime=0))
    submit(ROOT,[p for p in HERE.rglob('*')if p.is_file()and p.suffix in {'.py','.c','.json','.md','.csv'}],note='WK re-emits same two groups_search source candidates against already-verified P integer-record image; first failed KVM retained/whole wall charged; new cohort has0timing credit until fresh preflight. No new kernel build/budget/linked name.')
    print(json.dumps(state),flush=True)


if __name__=='__main__':main()
