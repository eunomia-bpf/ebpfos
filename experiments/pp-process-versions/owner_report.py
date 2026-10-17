#!/usr/bin/env python3
"""Extract source-derived owner associations and their scoped KVM regression."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from file_report import read
from integrated_image_report import sections, types


def kinds(root,name):
    text=read(root,name)
    block=text.split('<METADATA_KIND_BLOCK',1)[1].split('</METADATA_KIND_BLOCK>',1)[0]
    return block.count('<KIND ')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['run','host-run','owner-run','out']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(Path(__file__).with_name('projection_report.py')),
                    '--run',str(a.run),'--host-run',str(a.host_run),'--out',str(a.out)],check=True)
    inputs=json.loads(read(a.run,'factory-inputs.json'));image=Path(inputs['image_run'])
    facts=json.loads(read(image,'projection.json'));discovery=dict(facts['discovery'])
    assert discovery['factory']=='create_policy_file' and discovery['allocation_function']=='__kmalloc_cache_noprof'
    assert discovery['allocation_bytes']==120 and discovery['publication_record']=='file'
    assert discovery['publication_member']=='private_data' and discovery['publication_byte_offset']==24
    assert not discovery['lifetime_proof']
    command=json.loads(read(image,'constructor-projection-build.log').splitlines()[0])['argv']
    assert '--owner-source' in command and '--factory' in command
    assert all(flag not in command for flag in ['--owner','--path','--member'])
    discovery.update(owner=facts['owner'],operations_member=facts['steps'][-1]['member'],
                     path='.'.join(s['member'] for s in facts['steps'] if s['operation']=='load pointer'),
                     explicit_owner_arguments=0,explicit_path_arguments=0,explicit_operations_member_arguments=0)
    original=Path(json.loads(read(image,'inputs.json'))['rt_image'])
    data=sections(original)['.BTF'][1]
    _,_,_,header,_,_,offset,size=struct.unpack_from('<HBBIIIII',data)
    strings=data[header+offset:header+offset+size]
    def name(raw):
        index=struct.unpack_from('<I',raw)[0]
        return strings[index:].split(b'\0',1)[0].decode()
    discovery['same_name_source_btf_records']=sum(kind==4 and name(raw)=='file' for kind,raw in types(data))
    assert discovery['same_name_source_btf_records']>1
    baseline=Path(inputs['baseline_image_run'])
    for field,file in [('projection_bitcode_matches_explicit','factory_projection.bc'),('constructor_object_matches_explicit','constructor.o')]:
        discovery[field]=int(gzip.decompress((baseline/(file+'.gz')).read_bytes())==gzip.decompress((image/(file+'.gz')).read_bytes()))
        assert discovery[field]
    old_name=json.loads(read(Path('results/pp-owner-discovery-20261016-07'),'discovered-final.json'))['discovery']['allocation_function']
    assert old_name!=discovery['allocation_function']
    old=Path('results/pp-owner-controls-20261016-01')
    old_extra=kinds(old,'valid-projection-bcanalyzer.log')-kinds(old,'explicit-bcanalyzer.log')
    new_extra=kinds(a.owner_run,'valid-projection-bcanalyzer.log')-kinds(a.owner_run,'explicit-bcanalyzer.log')
    assert (old_extra,new_extra)==(1,0)
    crash=json.loads(read(Path('results/pp-owner-discovery-20261016-01'),'discovery.log').splitlines()[0])
    assert crash['rc']==-11
    repairs=[dict(case='empty debug location',before_value='signal 11',after_value='0',unit='reader exit; real factory IR'),
             dict(case='allocator name matches source',before_value=0,after_value=1,unit='borrowed name replaced by owned string'),
             dict(case='extra serialized metadata kinds',before_value=old_extra,after_value=new_extra,unit='analysis module uses separate LLVMContext')]
    for name,rows in [('owner-discovery',[discovery]),('owner-reader-repairs',repairs)]:
        with (a.out/(name+'.csv')).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    shutil.copyfile(a.owner_run/'controls.csv',a.out/'owner-controls.csv')
    assert all(p.stat().st_size<=1000000 for p in a.out.glob('*.csv'))


if __name__=='__main__':main()
