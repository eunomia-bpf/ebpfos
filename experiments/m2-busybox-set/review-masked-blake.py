#!/usr/bin/env python3
"""Join replayed source bodies and completed stock KVM selections; reports only."""
import argparse
import base64
import csv
import gzip
import hashlib
import json
from pathlib import Path
from canonical import selection
from closure_evidence import join
from masked_blake_state_review import review_masked,review_blake


def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw',type=Path,required=True)
    a=parser.parse_args();raw=a.raw;manifest,_=selection();results=[]
    for name in ['masked','blake']:
        p=raw/name;loaded=p/'canonical-load'
        if (loaded/'closure.o').read_bytes()!=(p/'closure.o').read_bytes() or any(
                s not in (loaded/'load-kvm.log').read_text() for s in ['M2_CPUS=4','M2_LOAD_RC=0','LOAD_COMPLETE']):
            raise ValueError('exact-object canonical KVM load did not complete')
        if json.loads((loaded/'canonical.json').read_text())['image_sha256']!=manifest['image_sha256']:
            raise ValueError('stock admission image differs')
        comparisons=json.loads((p/'replay-comparison.json').read_text())
        for n,row in comparisons.items():
            if (p/n).read_bytes()!=(p/('replayed-'+n)).read_bytes() or row!={'byte_identical':True,'sha256':digest(p/n)}:
                raise ValueError('source/compiler replay differs: '+n)
        source=(raw/(name+'-source-graph.log')).read_text()
        final=(raw/(name+'-final-graph.log')).read_text()
        if name=='masked':
            ids=json.loads((p/'identities.json').read_text())
            for key in ['ir','btf','config']:
                if ids[manifest[key]]!=manifest[key+'_sha256']:raise ValueError('source identity differs')
            if source!=(p/'source-closure.log').read_text() or final!=(p/'final-closure.log').read_text():
                raise ValueError('source/final body graph differs')
            native=(p/'native-kvm.log').read_text();bpf=(p/'bpf-kvm.log').read_text()
            numeric=review_masked(native,bpf);summary=json.loads((p/'summary.json').read_text())
            summary['tested_functions']=['alps_decode_pinnacle','alps_decode_rushmore']
            summary['fixture_case_groups']=['pinnacle-then-rushmore','rushmore-then-pinnacle']
            markers=('U_WRITE_CPUS=4','U_WRITE_RC=0')
            evidence='results/u-masked-write-closures-20261007.tar.gz';revision='f2c8628b'
            identity={'source_revision':'e5604910b','image_sha256':'171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca',
                      'verifier_source_sha256':ids['/workspaces/repository/kernel/kernel/bpf/verifier.c']}
        else:
            lines=source.splitlines();rows=list(csv.DictReader(lines,delimiter='\t'))
            source=lines[0]+'\n'+'\n'.join('\t'.join(row[k] for k in rows[0])
                for row in rows if row['caller']=='blake2s_compress_ssse3')+'\n'
            (p/'selected-source-graph.tsv').write_text(source)
            logs={}
            for arm in ['native','bpf']:
                kvm=(p/(arm+'-kvm.log')).read_text();output=(p/(arm+'-execution.log')).read_text()
                if any(s not in kvm for s in ['ASM_CPUS=4','ASM_RC=0']):raise ValueError('producer guest did not complete')
                encoded=kvm.split('EXECUTION_BEGIN',1)[1].split('EXECUTION_END',1)[0]
                if gzip.decompress(base64.b64decode(encoded)).decode()!=output:raise ValueError('reported cases differ from actual KVM')
                logs[arm]=output+'\n'+kvm
            oracle=Path(__file__).resolve().parents[1]/'p-asm-files/blake_review.py'
            if oracle.read_bytes()!=(raw/'frozen-producers/7459a75e/experiments/p-asm-files/blake_review.py').read_bytes():
                raise ValueError('bounded integer review differs from recorded oracle')
            native=logs['native'];bpf=logs['bpf'];numeric=review_blake(native,bpf)
            summary={'functions':['blake2s_compress_ssse3'],'compiled':1,'admitted':1,'running':1,
                     'external_source_dependencies':[],'cases':1024,'differences':0,
                     'fixture_case_groups':['blake-seeds0-511','blake-seeds512-1023'],'scope':numeric['scope']}
            markers=('ASM_CPUS=4','ASM_RC=0');evidence='results/p-asm-blake-counted-20261007';revision='7459a75e'
            identity={'reported_identity':'7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC Sat Oct 3 23:25:12 UTC 2026',
                      'note':'Historical BPF execution image hash unrecorded; current hash not substituted. Fresh exact-object stock admission uses saved canonical image.'}
        joined=join(source,final,json.loads((loaded/'verified-bodies.json').read_text()),native,bpf,summary,markers=markers)
        for row in joined:
            row.update({'source_evidence':evidence,'producer_revision':revision,'object_sha256':digest(p/'closure.o'),
                        'canonical_admission_evidence':str(raw)+'.tar.gz','canonical_admission_member':raw.name+'/'+name+'/canonical-load',
                        'source_replay':comparisons,'numeric_state_review':numeric,'execution_verifier':identity})
        (p/'numeric-review.json').write_text(json.dumps(numeric,indent=2)+'\n');results.extend(joined)
    (raw/'joined-selections.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps({'functions':sorted({n for r in results for n in r['admitted_source_functions']}),
                      'selections':len(results),'paired_cases':sum(r['paired_cases'] for r in results)}))


if __name__=='__main__':main()
