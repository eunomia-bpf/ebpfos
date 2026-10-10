#!/usr/bin/env python3
"""Key reports from source-layout diagnostics and the separate native guest."""
import argparse,csv,gzip,re
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
OBLIGATIONS={
 ('list_head','next'):'Construction and exclusive sorting phases; poison has no live pointee. A blanket nonnull annotation conflicts with real stores.',
 ('list_head','prev'):'Construction, exclusive sorting and inactive/unlinked phases; nonzero poison has no live pointee. Every unresolved writer remains.',
 ('hlist_node','next'):'NULL is the live chain terminator; no universal nonnull fact.',
 ('hlist_node','pprev'):'NULL is the constructed/unhashed state; a linked-node phase would need checked insertion/removal obligations.',
 ('hlist_head','first'):'NULL is a live empty head; no universal nonnull fact.',
 ('rb_node','rb_left'):'NULL is a live absent child; no universal nonnull fact.',
 ('rb_node','rb_right'):'NULL is a live absent child; no universal nonnull fact.',
 ('rb_node','__rb_parent_color'):'Packed integer, not a BTF pointer; root parent and empty-node encoding require separate provenance obligations.',
}
def extract(out,dest):
    dest.mkdir(parents=True,exist_ok=True)
    def read(name):return gzip.decompress((out/name).read_bytes()).decode()
    def write(name,rows,fields=None):
        rows=list(rows);fields=fields or list(rows[0])
        with (dest/name).open('w') as f:
            w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
    rows=list(csv.DictReader(read('writers.tsv.gz').splitlines(),delimiter='\t'))
    identified=[r for r in rows if r['binding'] in {'btf_layout','bulk_btf_layout','initializer_layout'}]
    candidates=[r for r in rows if r['binding'] not in {'btf_layout','bulk_btf_layout','initializer_layout'}]
    counts=list(csv.DictReader(read('coverage.tsv.gz').splitlines(),delimiter='\t'))
    write('coverage.csv',counts)
    keys=['function','type','field','phase','value','binding']
    grouped=Counter(tuple(r[k] for k in keys) for r in identified)
    write('writers.csv',[dict(zip(keys,k),events=v) for k,v in sorted(grouped.items())])
    guessed=Counter(tuple(r[k] for k in keys) for r in candidates)
    write('layout-candidates.csv',[dict(zip(keys,k),events=v) for k,v in sorted(guessed.items())])
    phasekeys=keys[1:];phases=Counter(tuple(r[k] for k in phasekeys) for r in rows)
    write('phases.csv',[dict(zip(phasekeys,k),events=v) for k,v in sorted(phases.items())])
    write('source-sites.csv',[r for r in identified if r['phase']!='initializer' and (r['value'] in {'null','bulk_zero'} or r['phase'] in {'exclusive_sort','poison'})])
    summary=[]
    for (type,field),obligation in OBLIGATIONS.items():
        selected=[r for r in identified if (r['type'],r['field'])==(type,field)]
        summary.append(dict(type=type,field=field,btf_pointer=int(field!='__rb_parent_color'),events=len(selected),initializer_events=sum(r['phase']=='initializer' for r in selected),null_or_zero_events=sum(r['value'] in {'null','bulk_zero'} for r in selected),poison_events=sum(r['phase']=='poison' for r in selected),whole_image_nonnull_proven=0,obligation=obligation))
    write('fields.csv',summary)
    native=[]
    serial=read('kvm.serial.gz')
    for line in serial.splitlines():
        if line.startswith('DATA '):native.append(line[5:].strip())
    fields=['seed','population','type','phase','field','slots','null_slots','poison_slots','visits']
    native=list(csv.DictReader(native,fieldnames=fields));write('native.csv',native,fields)
    attempts=[]
    for name,output in [('kvm-first.serial.gz','native-first.csv'),('kvm.serial.gz','native.csv')]:
        if not (out/name).exists():continue
        text=read(name);events=list(csv.DictReader([s[5:].strip() for s in text.splitlines() if s.startswith('DATA ')],fieldnames=fields))
        if output!='native.csv':write(output,events,fields)
        assert 'PROBE_RC=0' in text and 'CHECK failures=0 cases=36' in text
        attempts.append(dict(raw=name,cases=36,observations=len(events),failures=0,next_null_sort_observations=sum(int(r['null_slots']) for r in events if r['field']=='observations_with_null'),prev_null_sort_observations=sum(int(r['null_slots']) for r in events if r['field']=='observations_with_null_prev') if any(r['field']=='observations_with_null_prev' for r in events) else 'unmeasured'))
    write('attempts.csv',attempts)
    assert 'PROBE_RC=0' in serial and 'CHECK failures=0 cases=36' in serial
    sizes={int(r['population']) for r in native};assert len(sizes)==12
    assert len({(r['seed'],r['population']) for r in native})==36
    for r in native:
        if r['type']=='list_head' and r['phase']=='linked':assert int(r['null_slots'])==int(r['poison_slots'])==0
        if r['type']=='list_head' and r['phase']=='unlinked_poison':assert r['poison_slots']==r['slots']
        if r['type']=='hlist_node' and r['phase']=='linked' and r['field']=='next':assert int(r['null_slots'])==(int(r['population'])>0)
    host=[]
    for name in ['census-before','census-v2','census-bulk','census']:
        if (out/(name+'.gz')).exists():
            text=read(name+'.gz');m=re.search(r'HOST_SECONDS ([0-9.]+) HOST_PEAK_KIB (\d+)',text)
            if m:host.append(dict(attempt=name,seconds=m[1],peak_kib=m[2]))
    write('host.csv',host)
    # Manual interpretation of this retained source/IR counterexample, not a
    # rule for inferring a field identity from a header function's name.
    write('layout-counterexample.csv',[dict(function='__vector_schedule_cleanup',instruction=43,source_scope='hlist_add_head',source_field='hlist_node.pprev',llvm_spelling='struct.list_head, element 1',source_file='kernel-src/include/linux/list.h',source_line=1075,evidence='layout-counterexample.gz; unchanged headers/linux/list.h')])
    data={r['kind']:int(r['count']) for r in counts}
    assert len(rows)==data['target_write_sites']+data['target_initializer_slots']+data.get('target_bulk_field_events',0)
    assert sum(grouped.values())+sum(guessed.values())==len(rows)
    total=sum(p.stat().st_size for p in dest.glob('*.csv'));assert total<=1000000,total
    print(f'{len(rows)} field events; {len(native)} native rows / 36 cases; {total} CSV bytes.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--csv-dir',type=Path,default=HERE);a=p.parse_args();extract(a.out,a.csv_dir)
