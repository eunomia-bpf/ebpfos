#!/usr/bin/env python3
"""Join a completed canonical/compiler replay and saved KVM cases; reports only."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from canonical import selection
from closure_evidence import graph, join
from time_arithmetic_state_review import review


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',type=Path,required=True)
    a=p.parse_args();raw=a.raw;producer=raw/'u-recorded'
    manifest,_=selection()
    identities=json.loads((producer/'identities.json').read_text())
    for key in ['ir','btf','config']:
        if identities[manifest[key]]!=manifest[key+'_sha256']:
            raise ValueError('recorded source differs from canonical '+key)
    comparisons=json.loads((raw/'replay-comparison.json').read_text())
    pairs={'canonical-source':('source.bc','recorded-source.bc'),
           'btf-types':('types.h','recorded-types.h'),
           'write-records':('writes.tsv','u-recorded/writes.tsv'),
           'driver':('driver.bc','recorded-driver.bc'),
           'final-ir':('final.bc','recorded-final.bc'),
           'bpf-object':('closure.o','recorded-closure.o')}
    for label,(fresh,recorded) in pairs.items():
        if (raw/fresh).read_bytes()!=(raw/recorded).read_bytes() or \
           comparisons[label]!={'byte_identical':True,'sha256':digest(raw/fresh)}:
            raise ValueError('inlining source/compiler replay differs: '+label)
    source=(raw/'source-graph.log').read_text();final=(raw/'final-graph.log').read_text()
    if source!=(producer/'source-closure.log').read_text() or \
       final!=(producer/'final-closure.log').read_text() or \
       (raw/'inline-membership.log').read_bytes()!=(producer/'inlined-bodies.log').read_bytes():
        raise ValueError('replayed body graph/scopes differ from recorded compilation')
    loaded=raw/'canonical-load'
    if (loaded/'closure.o').read_bytes()!=(raw/'closure.o').read_bytes():
        raise ValueError('stock-admitted object differs from replay')
    load=json.loads((loaded/'canonical.json').read_text())
    if load['image_sha256']!=manifest['image_sha256'] or \
       any(s not in (loaded/'load-kvm.log').read_text() for s in
           ['M2_CPUS=4','LOAD_COMPLETE','M2_LOAD_RC=0']):
        raise ValueError('canonical four-vCPU stock load did not complete')
    native=(producer/'native-kvm.log').read_text();bpf=(producer/'bpf-kvm.log').read_text()
    numeric=review(native,bpf)
    summary=json.loads((producer/'summary.json').read_text())
    summary['fixture_case_groups']=['safe-add','signed-nanoseconds']
    inline=list(csv.DictReader((raw/'inline-membership.log').read_text().splitlines(),delimiter='\t'))
    result=join(source,final,json.loads((loaded/'verified-bodies.json').read_text()),
                native,bpf,summary,inline,('U_WRITE_CPUS=4','U_WRITE_RC=0'),
                replayed_source=graph(source)[0])
    for row in result:
        row.update({'source_evidence':'results/u-timespec-arithmetic-closures-20261007.tar.gz',
            'producer_revision':'0e10a5b3','object_sha256':digest(raw/'closure.o'),
            'canonical_admission_evidence':str(raw)+'.tar.gz',
            'canonical_admission_member':raw.name+'/canonical-load',
            'source_replay':comparisons,'numeric_state_review':numeric,
            'root_accounting':'Original source roots ordinarily inlined into their verified fixture owner after canonical-source and exact compiler/object replay. Instruction scopes alone are insufficient.',
            'execution_verifier':{'kernel_commit':'e5604910b9cd2999d749654d202118fa727c1c83',
                'image_sha256':'171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca',
                'verifier_source_sha256':identities['/workspaces/repository/kernel/kernel/bpf/verifier.c']}})
    (raw/'joined-selection.json').write_text(json.dumps(result,indent=2)+'\n')
    (raw/'numeric-review.json').write_text(json.dumps(numeric,indent=2)+'\n')
    print(json.dumps({'selected_source_functions':result[0]['admitted_source_functions'],
                      'paired_cases':numeric['paired_cases']}))


if __name__=='__main__':main()
