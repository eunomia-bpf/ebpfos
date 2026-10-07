#!/usr/bin/env python3
"""Join completed population/page selections and fresh stock loads; reports only."""
import argparse
import base64
import csv
import gzip
import hashlib
import json
from pathlib import Path
from canonical import selection
from closure_evidence import join
from population_state_review import review as population_review
from page_state_review import review as page_review


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw',type=Path,required=True)
    args=parser.parse_args();raw=args.raw;manifest,_=selection();results=[]
    for name in ['population','page']:
        p=raw/name;loaded=p/'canonical-load'
        if (loaded/'closure.o').read_bytes()!=(p/'closure.o').read_bytes():
            raise ValueError('fresh stock load used another object')
        load=json.loads((loaded/'canonical.json').read_text())
        if load['image_sha256']!=manifest['image_sha256'] or any(s not in
                (loaded/'load-kvm.log').read_text() for s in ['M2_CPUS=4','LOAD_COMPLETE','M2_LOAD_RC=0']):
            raise ValueError('canonical four-vCPU stock load did not complete')
        source=(p/'fresh-source-graph.tsv').read_text()
        final=(p/'fresh-final-graph.tsv').read_text()
        if name=='population':
            identities=json.loads((p/'identities.json').read_text())
            for key in ['ir','btf','config']:
                if identities[manifest[key]]!=manifest[key+'_sha256']:
                    raise ValueError('population source identity differs')
            if (p/'fresh-linked-source.bc').read_bytes()!=(p/'source.bc').read_bytes():
                raise ValueError('canonical population source/data replay differs')
            if source!=(p/'source-closure.log').read_text() or final!=(p/'final-closure.log').read_text():
                raise ValueError('population named body graphs differ')
            native=(p/'native-kvm.log').read_text();bpf=(p/'bpf-kvm.log').read_text()
            numeric=population_review(native,bpf)
            summary=json.loads((p/'summary.json').read_text())
            summary['tested_functions']=['pcpu_chunk_populated','pcpu_chunk_depopulated']
            summary['fixture_case_groups']=['populate-then-depopulate','depopulate-then-populate']
            markers=('U_WRITE_CPUS=4','U_WRITE_RC=0')
            replay=json.loads((p/'source-replay.json').read_text())
            evidence='results/u-population-closures-20261007.tar.gz';revision='ed23fec2'
            identity={'source_revision':'e5604910b','image_sha256':'171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca',
                      'verifier_source_sha256':identities['/workspaces/repository/kernel/kernel/bpf/verifier.c']}
        else:
            for n in ['driver.bc','lifted.bc','final.bc','closure.o','lift.json']:
                if (p/n).read_bytes()!=(p/('replayed-'+n)).read_bytes():
                    raise ValueError('recorded C++ assembly chain replay differs: '+n)
            # Select the source body's rows from the read-only C++ LLVM graph,
            # not from source/IR text. The fixture driver is not a kernel root.
            lines=source.splitlines();rows=list(csv.DictReader(lines,delimiter='\t'))
            source=lines[0]+'\n'+'\n'.join('\t'.join(row[k] for k in rows[0])
                for row in rows if row['caller']=='copy_page')+'\n'
            (p/'selected-source-graph.tsv').write_text(source)
            native=(p/'native-execution.log').read_text();bpf=(p/'bpf-execution.log').read_text()
            numeric=page_review(native,bpf)
            for arm in ['native','bpf']:
                log=(p/(arm+'-kvm.log')).read_text()
                if any(s not in log for s in ['ASM_CPUS=4','ASM_RC=0']):
                    raise ValueError('page-copy producer KVM did not complete')
                encoded=log.split('EXECUTION_BEGIN',1)[1].split('EXECUTION_END',1)[0]
                decoded=gzip.decompress(base64.b64decode(encoded)).decode()
                if decoded!=(p/(arm+'-execution.log')).read_text():
                    raise ValueError('reported page cases differ from actual KVM output')
            native+='\n'+(p/'native-kvm.log').read_text()
            bpf+='\n'+(p/'bpf-kvm.log').read_text()
            summary={'functions':['copy_page'],'compiled':1,'admitted':1,'running':1,
                     'external_source_dependencies':[],'differences':0,'cases':1024,
                     'fixture_case_groups':['page-seeds0-511','page-seeds512-1023'],
                     'scope':numeric['scope']}
            markers=('ASM_CPUS=4','ASM_RC=0');replay=json.loads((p/'replay-comparison.json').read_text())
            evidence='results/p-asm-page-20261007';revision='277c14c5'
            identity={'reported_identity':'7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC Sat Oct 3 23:25:12 UTC 2026',
                      'note':'Separate producer native/BPF four-vCPU KVM. Historical BPF execution image hash unrecorded; current file hash not substituted. Fresh exact-object admission uses saved canonical image.'}
        joined=join(source,final,json.loads((loaded/'verified-bodies.json').read_text()),
                    native,bpf,summary,markers=markers)
        for row in joined:
            row.update({'source_evidence':evidence,'producer_revision':revision,
                        'canonical_admission_evidence':str(raw)+'.tar.gz',
                        'canonical_admission_member':raw.name+'/'+name+'/canonical-load',
                        'object_sha256':digest(p/'closure.o'),'source_replay':replay,
                        'numeric_state_review':numeric,'execution_verifier':identity})
        (p/'numeric-review.json').write_text(json.dumps(numeric,indent=2)+'\n')
        results.extend(joined)
    (raw/'joined-selections.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps({'functions':sorted({n for r in results for n in r['admitted_source_functions']}),
                      'selections':len(results),'paired_cases':sum(r['paired_cases'] for r in results)}))


if __name__=='__main__':main()
