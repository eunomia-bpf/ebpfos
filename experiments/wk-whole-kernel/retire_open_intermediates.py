"""Remove completed, superseded open-census units after their data is pushed."""
from pathlib import Path
import gzip, io, json, subprocess, sys, tarfile, time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(Path(__file__).parent))
sys.path.insert(0,str(ROOT/'experiments/eval/named-file-costs'))
from retire import remove
from object_closure import published_rows
from runtime.measurement import table
from publication import locked, submit_locked


def main():
    name=sys.argv[1]
    raw=ROOT/'results'/name
    out=ROOT/'experiments/wk-whole-kernel/open-image'/name
    current=json.loads((ROOT/'.build/wk-whole-kernel/open-image-current.json').read_text())
    while (ROOT/current['raw']).resolve()==raw.resolve():
        assert '--watch' in sys.argv,'preserve the active RT-offer source'
        time.sleep(30)
        current=json.loads((ROOT/'.build/wk-whole-kernel/open-image-current.json').read_text())
    terminal=json.loads(gzip.decompress((raw/'result.json.gz').read_bytes()))
    assert terminal['pending']==0
    wanted={str(p.relative_to(ROOT)):p for p in out.rglob('*')
            if p.is_file()and(p.name=='analysis.md' or p.suffix=='.csv')}
    # Read all published small evidence in one Git operation; no raw copies.
    data=subprocess.check_output(['git','archive','--format=tar','origin/main','--',str(out.relative_to(ROOT))],cwd=ROOT)
    checked=set()
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for member in archive:
            if member.isfile()and member.name in wanted:
                assert archive.extractfile(member).read()==wanted[member.name].read_bytes(),member.name
                checked.add(member.name)
    assert checked==set(wanted),'preserve raw until all analysis/key tables are pushed'
    records=[]
    for name in ['units','objects','load-objects']:
        record=remove(raw/name,'completed superseded census intermediate; compressed verdict/closure receipts retained')
        if record:
            records.append(record)
    rows, publication=published_rows(raw)
    assert len(rows)==terminal['completed']==20965
    counts=dict(originals=len(rows),compiled=sum(bool(r.get('compiled')) for r in rows),
                own_body_admitted=sum(r.get('own_body_verdict')=='admitted' for r in rows),
                complete_load_admitted=sum(r.get('admitted')and r.get('rc')==0 for r in rows))
    for field in ['compiled','own_body_admitted','complete_load_admitted']:
        assert counts[field]==terminal[field]
    table(out,'intermediate-retirement',records)
    table(out,'intermediate-retirement-readback',[dict(**counts,
        exact_pushed_analysis_and_CSVs=len(checked),new_compiler_calls=0,new_KVM_calls=0,
        lowered_units_absent=not(raw/'units').exists(),objects_absent=not(raw/'objects').exists())])
    removed=sum(r['allocated_regular_file_path_bytes'] for r in records)
    (raw/'intermediate-retirement.json.gz').write_bytes(gzip.compress(json.dumps(
        dict(records=records,checked=len(checked),counts_after_retirement=counts)).encode(),mtime=0))
    analysis=out/'analysis.md'
    analysis.write_text(analysis.read_text()+'\nAfter exact origin/main readback of '+str(len(checked))+
        ' analyses/key CSVs, [intermediate retirement](intermediate-retirement.csv) removes '+str(removed)+
        ' allocated regular-file path bytes of superseded lowered units/objects. No process holds these inputs. '
        'The current RT-offer source is retained. Compressed per-function verdicts, actual guest receipts and '
        'closure capsules remain; [post-removal counts](intermediate-retirement-readback.csv) reproduce all '
        '20,965 original verdict rows with zero compiler/KVM calls. Retired units are rebuildable from the pinned inputs.\n')
    with locked(ROOT) as phase:
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md'
        status.write_text(status.read_text().replace('Two full corpora/latest scoped inputs retained;',
            'Older full-run intermediates retired '+str(removed)+' allocated path bytes;two compressed verdict corpora retained;'))
        paths=[analysis,out/'intermediate-retirement.csv',out/'intermediate-retirement-readback.csv',status,Path(__file__)]
        submit_locked(ROOT,phase,[str(p.relative_to(ROOT)) for p in paths],
            note='Retired superseded WK full-run units/objects: '+str(removed)+
                 ' allocated regular-file path bytes after '+str(len(checked))+
                 ' exact pushed analysis/CSV readbacks. All20965 compressed verdict rows reproduce counts after removal; '
                 'current RT-offer source and actual guest/closure receipts retained.')
    print(json.dumps(dict(removed_path_bytes=removed,counts=counts,pushed_tables=len(checked))),flush=True)


if __name__=='__main__':
    main()
