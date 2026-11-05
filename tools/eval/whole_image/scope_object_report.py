"""Compare complete per-function compiler output; infer no verifier gain."""
from tools.aot.elf import ELF
import argparse
import csv
import gzip
import json
from pathlib import Path
import struct

from scope_codegen import sections
from tools.common import thread_map


def code_sections(data):
    image = ELF(data, relocatable=False, machine=None, load_symbols=False)
    return {s.name: data[s.header[4]:s.header[4]+s.header[5]]
            for s in image.sections if s.header[2]&4}


def _legacy_code_sections(data):
    offset=struct.unpack_from('<Q',data,40)[0]
    stride,count,names=struct.unpack_from('<HHH',data,58)
    headers=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*stride)for i in range(count)]
    strings=headers[names];strings=data[strings[4]:strings[4]+strings[5]]
    return {strings[h[0]:strings.index(b'\0',h[0])].decode():data[h[4]:h[4]+h[5]]
            for h in headers if h[2]&4}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['config','raw','report']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--objects',action='append',default=[],metavar='OPTION=DIRECTORY')
    p.add_argument('--jobs',type=int,default=2)
    a=p.parse_args();config=json.loads(a.config.read_text());source=Path(config['source_run'])
    with gzip.open(source/'compilation-only.jsonl.gz','rt')as stream:
        baseline={r['function']:r for line in stream if(r:=json.loads(line))}
    with gzip.open(source/'source-names.gz','rt')as stream:
        originals={line.split('\t',1)[0]for line in stream if'\t'in line}
    folders={o:Path(path)for item in a.objects for o,path in [item.split('=',1)]}
    with gzip.open(config['frozen_names'],'rt')as stream:frozen=json.load(stream)
    summary=[];frozen_summary=[];a.raw.mkdir(parents=True,exist_ok=True);a.report.mkdir(parents=True,exist_ok=True)
    for option in sorted(set(folders)|set(config.get('unchanged_options',[]))):
        pairs={}
        if option in folders:
            with Path(config['comparisons'][option]).open()as stream:pairs={r['function']:r for r in csv.DictReader(stream)}
        def compare(row):
            name=row['function'];index=str(row['id']);pair=pairs.get(name)
            after=pair[option+'_compiled']=='True'if pair else row['compiled']
            record=dict(id=index,function=name,original=name in originals,before_compiled=row['compiled'],
                compiled=after,ELF_equal='',instructions_equal='',changed_sections='')
            if not row['compiled']or not after:return record
            before=gzip.decompress((source/'objects'/(index+'.o.gz')).read_bytes())
            actual=gzip.decompress((folders[option]/(index+'.o.gz')).read_bytes())if pair else before
            record['ELF_equal']=before==actual
            record['instructions_equal']=before==actual or code_sections(before)==code_sections(actual)
            if before!=actual:
                old,new=sections(before),sections(actual)
                record['changed_sections']=';'.join(sorted(k for k in old.keys()|new.keys()if old.get(k)!=new.get(k)))
            return record
        with thread_map(compare, baseline.values(), jobs=a.jobs) as mapped_results:rows=list(mapped_results)
        with gzip.open(a.raw/(option+'-objects.jsonl.gz'),'wt')as stream:
            for row in rows:stream.write(json.dumps(row,sort_keys=True)+'\n')
        by_name={r['function']:r for r in rows}
        for label,names in frozen.items():
            cohort=[by_name[name]for name in names]
            frozen_summary.append(dict(option=option,list=label,names=len(names),
                before_compiled=sum(r['before_compiled']for r in cohort),
                compiled=sum(r['compiled']for r in cohort),
                gains=sum(not r['before_compiled']and r['compiled']for r in cohort),
                losses=sum(r['before_compiled']and not r['compiled']for r in cohort),
                new_KVM_runs=0,verifier_binding_comparison=False))
        for scope,cohort in [('originals',[r for r in rows if r['original']]),('helpers',[r for r in rows if not r['original']])]:
            common=[r for r in cohort if r['before_compiled']and r['compiled']]
            summary.append(dict(option=option,scope=scope,functions=len(cohort),
                before_compiled=sum(r['before_compiled']for r in cohort),compiled=sum(r['compiled']for r in cohort),
                common_compiled=len(common),ELF_equal=sum(r['ELF_equal']is True for r in common),
                instructions_equal=sum(r['instructions_equal']is True for r in common),
                instructions_changed=sum(r['instructions_equal']is False for r in common),
                BTF_changed=sum('.BTF'in r['changed_sections'].split(';')for r in common),
                new_KVM_runs=0,admission_gain_measured=False))
    with(a.report/'objects.csv').open('w')as stream:
        w=csv.DictWriter(stream,list(summary[0]),lineterminator='\n');w.writeheader();w.writerows(summary)
    with(a.report/'frozen.csv').open('w')as stream:
        w=csv.DictWriter(stream,list(frozen_summary[0]),lineterminator='\n');w.writeheader();w.writerows(frozen_summary)
    print(json.dumps(summary),flush=True)
