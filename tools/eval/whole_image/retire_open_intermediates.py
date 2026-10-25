"""Remove completed, superseded open-census units after their data is pushed."""
from pathlib import Path
import csv, gzip, io, json, subprocess, sys, tarfile, time

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(Path(__file__).parent))
sys.path.insert(0,str(ROOT/'experiments/eval/named-file-costs'))
from retire import remove
from object_closure import published_rows
from runtime.measure.measurement import table
from publication import locked, submit_locked
from open_image_watch import published_run


def main():
    name=sys.argv[1]
    raw=ROOT/'results'/name
    out=ROOT/'experiments/wk-whole-kernel/open-image'/name
    while published_run(raw).resolve()==raw.resolve():
        assert '--watch' in sys.argv,'preserve the active RT-offer source'
        time.sleep(30)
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
    if '--retire-raw'in sys.argv:
        # Keep two newest full-run corpora. This mode is for an older completed
        # corpus, never the current prefix or its immediately preceding epoch.
        epochs=sorted((ROOT/'results').glob('wk-open-image-*'),key=lambda p:p.name,reverse=True)
        assert raw not in epochs[:2],'keep the two newest full-run raw corpora'
        rows,publication=published_rows(raw)
        extracts=[r for p in sorted(out.glob('batch-*.csv'))for r in csv.DictReader(p.open())]
        keyed={r['function']:r for r in extracts}
        assert len(rows)==len(keyed)==terminal['completed']==20965
        for row in rows:
            r=keyed[row['function']]
            assert int(r['compiled'])==int(row['compiled'])
            assert r['own_body_verdict']==row['own_body_verdict']
            assert r['load_rc']==(''if row.get('rc')is None else str(row['rc']))
        current=epochs[0];audit=current/('retired-'+raw.name);audit.mkdir(exist_ok=True)
        # Compact terminal identity only; original IR/images are never copied.
        (audit/'result.json.gz').write_bytes((raw/'result.json.gz').read_bytes())
        record=remove(raw,'older completed full raw;analysis/key CSVs pushed;20965 verdict extracts replayed')
        table(out,'raw-retirement',[record])
        table(out,'raw-retirement-readback',[dict(functions_checked=len(rows),pushed_analysis_and_CSVs=len(checked),compiled=terminal['compiled'],own_body_admitted=terminal['own_body_admitted'],complete_load_admitted=terminal['complete_load_admitted'],new_compiler_calls=0,new_KVM_calls=0,canonical_assets_copied=0)])
        (audit/'receipt.json.gz').write_bytes(gzip.compress(json.dumps(dict(record=record,pushed_tables=len(checked),functions_checked=len(rows))).encode(),mtime=0))
        analysis=out/'analysis.md'
        analysis.write_text(analysis.read_text()+'\nThe older full raw corpus was retired after exact pushed analysis/CSV readback and per-name compiled/own/load verdict comparison for all20,965 originals. [Retirement](raw-retirement.csv) removes '+str(record['allocated_regular_file_path_bytes'])+' allocated regular-file path bytes;no active process reads it. The two newer full corpora remain. Compact removal receipt: `'+str(audit.relative_to(ROOT))+'/`;[key-data replay](raw-retirement-readback.csv) makes no new compiler/KVM claim. Raw receipts cited above are now retired;committed analyses and extracts remain.\n')
        with locked(ROOT)as phase:
            status=ROOT/'experiments/wk-whole-kernel/STATUS.md'
            status.write_text(status.read_text().replace('Two latest compressed full corpora retained;', 'Older full raw '+raw.name+' retired'+str(record['allocated_regular_file_path_bytes'])+' allocated path bytes after pushed extracts;two latest compressed full corpora retained;'))
            submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in [analysis,out/'raw-retirement.csv',out/'raw-retirement-readback.csv',status,Path(__file__)]],note='WK removed older pushed full raw '+raw.name+': '+str(record['allocated_regular_file_path_bytes'])+' allocated regular-file path bytes;all20965 compiled/own/load rows matched committed extracts before removal. Two latest full corpora andactive canonical/scoped inputs retained;0compiler/KVM calls.')
        print(json.dumps(record),flush=True);return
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
