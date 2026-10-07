"""Join recorded source/final graphs, verified body records and KVM outcomes.

This is report accounting. It neither generates code nor certifies a lowering.
"""
import argparse
from collections import defaultdict
import csv
import io
import json
from pathlib import Path
import tarfile
from canonical import selection


def graph(text):
    rows=list(csv.DictReader(io.StringIO(text),delimiter='\t'))
    definitions={r['caller'] for r in rows if r['kind']=='definition'}
    edges=defaultdict(set)
    for r in rows:
        if r['kind']=='direct': edges[r['caller']].add(r['callee'])
        elif r['kind'] not in ('definition','inline_assembly'):
            raise ValueError('unresolved/unsupported closure graph row: '+str(r))
    if any(c not in definitions for cs in edges.values() for c in cs):
        raise ValueError('graph has an external source dependency')
    return definitions,edges


def reachable(edges,root):
    seen=set(); work=[root]
    while work:
        name=work.pop()
        if name in seen: continue
        seen.add(name); work.extend(edges[name])
    return seen


def cases(text):
    result={}
    for line in text.splitlines():
        if line.startswith('CASE '):
            _,function,seed,value=line.split()
            key=(int(function),int(seed))
            if key in result: raise ValueError('duplicate native/BPF case '+str(key))
            result[key]=int(value)
    return result


def join(source_graph,final_graph,verified_bodies,native_log,bpf_log,summary):
    source,source_edges=graph(source_graph)
    final,final_edges=graph(final_graph)
    roots=set(summary['functions'])
    if not roots or not roots<=source:
        raise ValueError('measured roots absent from source graph')
    if any(summary[key]!=len(roots) for key in ['compiled','admitted','running']):
        raise ValueError('incomplete source selection')
    if summary['external_source_dependencies'] or summary['differences']:
        raise ValueError('external dependency or differential failure')
    for log in [native_log,bpf_log]:
        if 'V_CPUS=4' not in log or 'V_CLOSURE_RC=0' not in log:
            raise ValueError('four-vCPU KVM test did not complete')
    native,bpf=cases(native_log),cases(bpf_log)
    if len(native)!=summary['cases'] or native!=bpf:
        raise ValueError('missing/different paired KVM cases')
    accepted=[]
    for entry,verified in verified_bodies.items():
        if entry not in final: raise ValueError('verified entry absent from final graph')
        members=reachable(final_edges,entry)
        present=source & members & set(verified)
        if present!=source or not members<=set(verified):
            raise ValueError('source body absent from verified program (probe-only or omitted dependency)')
        if any(not reachable(source_edges,n)<=present for n in present):
            raise ValueError('source closure omitted')
        accepted.append({'compiled_source_functions':sorted(present),
            'admitted_source_functions':sorted(present),
            'external_native_dependencies':[], 'unresolved_indirect_calls':0,
            'entry':entry,'verified_program_functions':sorted(verified),
            'scope':'Caller-checked private fixtures; no claim of general MM lifetime or admission in other caller contexts.',
            'paired_cases':len(native),'differences':0})
    if not accepted: raise ValueError('no verified program recorded')
    return accepted


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--canonical-load',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args(); manifest,_=selection()
    selected=['source-closure.tsv','final-closure.tsv','summary.json','native-kvm.log',
              'bpf-kvm.log','input-identities.json','closure.o','test-image-source.json']
    with tarfile.open(args.archive) as archive:
        prefix=next(m.name.rsplit('/',1)[0]+'/' for m in archive.getmembers()
                    if m.name.count('/')==1 and m.name.endswith('/summary.json'))
        inputs={name:archive.extractfile(prefix+name).read() for name in selected}
    identities=json.loads(inputs['input-identities.json'])
    for key in ['ir','vmlinux','image','config']:
        if identities[manifest[key]]!=manifest[key+'_sha256']:
            raise ValueError('source evidence does not match canonical '+key)
    load_manifest=json.loads((args.canonical_load/'canonical.json').read_text())
    if load_manifest['cohort']!=manifest['cohort'] or load_manifest['image_sha256']!=manifest['image_sha256']:
        raise ValueError('admission evidence uses another image')
    if inputs['closure.o']!=(args.canonical_load/'closure.o').read_bytes():
        raise ValueError('loaded object differs from paired source test')
    load_log=(args.canonical_load/'load-kvm.log').read_text()
    if 'M2_CPUS=4' not in load_log or 'M2_LOAD_RC=0' not in load_log or 'LOAD_COMPLETE' not in load_log:
        raise ValueError('matching-image admission did not finish')
    results=join(inputs['source-closure.tsv'].decode(),inputs['final-closure.tsv'].decode(),
                 json.loads((args.canonical_load/'verified-bodies.json').read_text()),
                 inputs['native-kvm.log'].decode(),inputs['bpf-kvm.log'].decode(),
                 json.loads(inputs['summary.json']))
    for result in results:
        result.update({'source_evidence':str(args.archive),
            'canonical_admission_evidence':'results/'+args.canonical_load.name+'.tar.gz',
            'execution_verifier':json.loads(inputs['test-image-source.json'])})
    output={'canonical_cohort':manifest['cohort'],'execution_form':'component_closure','results':results}
    args.out.write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps({'source_functions':sorted({n for r in results for n in r['admitted_source_functions']}),
                      'paired_cases':json.loads(inputs['summary.json'])['cases']}))


if __name__=='__main__': main()
