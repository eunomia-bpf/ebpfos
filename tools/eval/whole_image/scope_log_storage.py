#!/usr/bin/env python3
"""Check cold-loader record storage, without loading an eBPF program."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile

CODE=Path(__file__).resolve().parent
sys.path.insert(0,str(CODE));sys.path.insert(0,str(CODE.parents[2]))
from retention import load_records
from scope_fields import ONE
from tools.kvm_guest import guest


def packed_record(index,rows):
    stream=io.BytesIO()
    with tarfile.open(fileobj=stream,mode='w:gz')as archive:
        for kind,data in rows.items():
            member=tarfile.TarInfo(f'{index}.{kind}');member.size=len(data);archive.addfile(member,io.BytesIO(data))
    return stream.getvalue()


def check_retry_records(path,size):
    expected=hashlib.sha256()
    for _ in range(size//(1<<20)):expected.update(bytes(1<<20))
    found=set()
    with tarfile.open(path,'r:gz')as outer:
        for member in outer:
            if not member.isfile()or not member.name.endswith('.records.tar.gz'):continue
            index=int(Path(member.name).name.removesuffix('.records.tar.gz'))
            data=outer.extractfile(member).read()
            with gzip.GzipFile(fileobj=io.BytesIO(data))as stream,tarfile.open(fileobj=stream,mode='r|')as inner:
                for entry in inner:
                    if entry.name!=f'{index}.log-8388608.verifier.gz':continue
                    raw=gzip.decompress(inner.extractfile(entry).read())
                    if len(raw)!=size or hashlib.sha256(raw).digest()!=expected.digest():raise ValueError('retry log bytes changed')
                    found.add(index)
    return found


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['raw','work','report','image','frozen','source']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();raw=a.raw.resolve();work=a.work.resolve();report=a.report.resolve()
    if work.is_relative_to('/workspaces'):p.error('scratch belongs on node disk')
    for path in [raw,work,report]:path.mkdir(parents=True,exist_ok=True)
    with gzip.open(a.source/'compilation-only.jsonl.gz','rt')as stream:
        inventory={r['function']:int(r['id'])for line in stream if(r:=json.loads(line))}
    frozen=[]
    for label,names in json.load(gzip.open(a.frozen,'rt')).items():
        expected={inventory[name]:dict(json=json.dumps(dict(transport_only=True,function=name)).encode(),
            verifier=b'Not a verifier record\x00\xff'+name.encode(),libbpf=b'Transport fixture only')for name in names}
        path=raw/(label+'-transport.tar.gz')
        with tarfile.open(path,'w:gz')as archive:
            for index,rows in expected.items():
                data=packed_record(index,rows);member=tarfile.TarInfo(f'{index}.records.tar.gz');member.size=len(data)
                archive.addfile(member,io.BytesIO(data))
        actual=dict(load_records(path))
        if actual!=expected:raise ValueError('frozen transport rows changed')
        frozen.append(dict(list=label,names=len(names),transport_rows_equal=len(actual),losses=0,
            fixture='synthetic metadata named by the real frozen list; no verifier results',new_verifier_runs=0,new_binding_replay=False))
    with(report/'frozen.csv').open('w')as stream:
        writer=csv.DictWriter(stream,list(frozen[0]),lineterminator='\n');writer.writeheader();writer.writerows(frozen)
    count=48;size=64*1024*1024
    loader=work/'loader';loader.write_text('#!/bin/busybox sh\n'
        '/bin/busybox dd if=/dev/zero of="$2.log-8388608.verifier" bs=1048576 count=64 2>/dev/null || exit 1\n'
        '/bin/busybox echo \'{"transport_only":true}\' > "$2.log-8388608.json"\n'
        '/bin/busybox sleep 5\n'
        '/bin/busybox dd if=/dev/zero bs=1048576 count=64 1>&2 2>/dev/null || exit 1\n'
        '/bin/busybox dd if=/dev/zero of="$2.verifier" bs=1048576 count=64 2>/dev/null || exit 1\n'
        '/bin/busybox echo \'{"transport_only":true,"payload_bytes":67108864}\' > "$2.json"\n')
    one=work/'one';one.write_text(ONE.replace('/output','/output/records'))
    ids=work/'ids';ids.write_text('\n'.join(map(str,range(count)))+'\n')
    launch='''/bin/busybox mkdir /output/records
/bin/busybox mount -t tmpfs -o size=384m tmpfs /output/records || exit 1
export EBPFOS_PACK_RECORDS=1
/bin/busybox xargs -P 4 -n 1 /one < /ids
/bin/busybox echo "$?" > /output/stress.rc
/bin/busybox du -sk /output/records > /output/storage-kib
'''
    guest(work/'guest',raw/'kvm',a.image.resolve(),dict(loader=loader,one=one,ids=ids),launch,
        'record-storage',memory_mib=4096,timeout_seconds=1800,retire_staging=True)
    output=raw/'kvm/record-storage'
    if int(gzip.decompress((output/'stress.rc.gz').read_bytes())):raise RuntimeError('synthetic writer failed')
    zero=hashlib.sha256()
    for _ in range(64):zero.update(bytes(1024*1024))
    expected_hash=zero.hexdigest();seen=set()
    for index,rows in load_records(raw/'kvm/record-storage-output.tar.gz'):
        if not json.loads(rows['json']).get('transport_only'):raise ValueError('unexpected fixture payload')
        if len(rows['verifier'])!=size or hashlib.sha256(rows['verifier']).hexdigest()!=expected_hash:
            raise ValueError('synthetic bytes changed')
        if len(rows['libbpf'])!=size or hashlib.sha256(rows['libbpf']).hexdigest()!=expected_hash:raise ValueError('stderr bytes changed')
        seen.add(index)
    if seen!=set(range(count)):raise ValueError('synthetic output records missing')
    if check_retry_records(raw/'kvm/record-storage-output.tar.gz',size)!=seen:raise ValueError('retry logs missing')
    allocated_kib=int(gzip.decompress((output/'storage-kib.gz').read_bytes()).split()[0])
    summary=dict(synthetic_records=count,uncompressed_log_bytes=count*size*3,primary_log_bytes=count*size,retry_log_bytes=count*size,stderr_bytes=count*size,log_filesystem_limit_bytes=384*1024*1024,
        allocated_log_kib=allocated_kib,all_payload_bytes_equal=True,BPF_programs_loaded=0,eBPF_components_executed=0,
        whole_image_gain_measured=False)
    (raw/'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()))
    with(report/'results.csv').open('w')as stream:
        writer=csv.DictWriter(stream,list(summary),lineterminator='\n');writer.writeheader();writer.writerow(summary)
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
