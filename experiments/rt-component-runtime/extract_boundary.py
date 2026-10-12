#!/usr/bin/env python3
"""Extract actual entry records and Linux state; timings are test drain timings."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import re
import statistics


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args();run=args.run;out=args.out
    def read(path):return gzip.decompress((run/path).read_bytes()).decode()
    native=read(Path('native/cases.csv.gz'));compiled=read(Path('compiled/cases.csv.gz'))
    assert native==compiled
    verdict=next(csv.DictReader(io.StringIO(read(Path('compiled/verdict.csv.gz')))))
    assert verdict==next(csv.DictReader(io.StringIO(read(Path('native/verdict.csv.gz')))))
    assert verdict==dict(trials='8',snapshots='117',source_calls='48',failures='0')
    cases=list(csv.DictReader(io.StringIO(compiled)));assert len(cases)==117
    rows=[]
    def add(label,phase,metric,subject,value,unit,raw):
        rows.append(dict(run=label,phase=phase,metric=metric,subject=subject,value=value,unit=unit,raw=str(raw)))
    for metric,value in verdict.items():add(run.name,'differential',metric,'records_and_linux_state',value,'count',run/'compiled/verdict.csv.gz')
    add(run.name,'differential','differences','complete_snapshots',0,'count',run/'compiled/cases.csv.gz')
    for path in sorted((run/'compiled').glob('*-verifier.log.gz')):
        text=gzip.decompress(path.read_bytes()).decode();match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert match
        for metric,value in zip(('processed_instructions','instruction_budget'),match.groups()):
            add(run.name,'verifier',metric,path.name.removesuffix('-verifier.log.gz'),value,'instructions',path)
    export=next(csv.DictReader(io.StringIO(read(Path('compiled/export.csv.gz')))))
    for metric,value in export.items():add(run.name,'loaded_code',metric,'minmax_running_min',value,'count',run/'compiled/export.csv.gz')
    timings=[]
    for mode in ('native','compiled'):
        values=list(csv.DictReader(io.StringIO(read(Path(mode+'/timings.csv.gz')))))
        assert len(values)==8
        for row in values:timings.append(dict(mode=mode,**row))
        ns=[int(row['release_join_scan_ns']) for row in values]
        for metric,value in zip(('min','median','max'),(min(ns),statistics.median(ns),max(ns))):
            add(run.name,'test_drain_timing',metric,mode,value,'ns',run/mode/'timings.csv.gz')
    prefix=run.name.rsplit('-',1)[0]
    for number,outcome,kvm in [(1,'typed_import_refused_raw_fixture',0),(2,'typed_import_refused_lowered_fixture',0),
                               (3,'controller_struct_tag_build_failure',0),(4,'baseline_with_output_alias_defect',2),
                               (5,'scalar_incarnation_pass',2),(6,'scalar_public_results_pass',2)]:
        prior=run.parent/f'{prefix}-{number:02d}'
        if not prior.exists():continue
        add(prior.name,'attempt','outcome','boundary_producer',outcome,'',prior)
        add(prior.name,'attempt','kvm_guests','separate_native_and_compiled',kvm,'guests',prior)
    alias=run.parent/f'{prefix}-04'/'alias-probe.csv.gz'
    if alias.exists():
        record=next(csv.DictReader(io.StringIO(gzip.decompress(alias.read_bytes()).decode())))
        for metric,value in record.items():add(alias.parent.name,'host_counterexample',metric,'output_alias',value,'',alias)
    context=json.loads(read(Path('context.json.gz')))
    add(run.name,'context','image_sha256','l1',context['image_sha256'],'sha256',run/'context.json.gz')
    out.mkdir(exist_ok=True)
    for name,fields,data in [('boundary.csv',('run','phase','metric','subject','value','unit','raw'),rows),
                             ('boundary-timings.csv',('mode','trial','release_join_scan_ns'),timings)]:
        with (out/name).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(data)
    (out/'boundary-cases.csv').write_text(compiled)
    for name in ('boundary.csv','boundary-timings.csv','boundary-cases.csv'):assert (out/name).stat().st_size<=1000000
    print(len(cases),'matched snapshots;',len(rows),'key rows')


if __name__=='__main__':main()
