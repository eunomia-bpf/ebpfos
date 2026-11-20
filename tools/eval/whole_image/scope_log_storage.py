"""Check cold-loader record storage, without loading an eBPF program."""
import argparse
import gzip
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
from tools.common import write_csv_stream, read_packed_json


def packed_record(index,rows):
    stream=io.BytesIO()
    with tarfile.open(fileobj=stream,mode='w:gz')as archive:
        for kind,data in rows.items():
            member=tarfile.TarInfo(f'{index}.{kind}');member.size=len(data);archive.addfile(member,io.BytesIO(data))
    return stream.getvalue()


def check_retry_records(path,size):
    found=[]
    with tarfile.open(path,'r:gz')as outer:
        for member in outer:
            if not member.isfile()or not member.name.endswith('.records.tar.gz'):continue
            index=int(Path(member.name).name.removesuffix('.records.tar.gz'))
            data=outer.extractfile(member).read()
            with gzip.GzipFile(fileobj=io.BytesIO(data))as stream,tarfile.open(fileobj=stream,mode='r|')as inner:
                for entry in inner:
                    if entry.name!=f'{index}.log-8388608.verifier.gz':continue
                    raw=gzip.decompress(inner.extractfile(entry).read())
                    found.append(dict(index=index,bytes=len(raw),
                        bytes_equal=len(raw)==size and not raw.strip(b'\0')))
    return found


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['raw','work','report','image','frozen','source']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();raw=a.raw.resolve();work=a.work.resolve();report=a.report.resolve()
    for path in [raw,work,report]:path.mkdir(parents=True,exist_ok=True)
    with gzip.open(a.source/'compilation-only.jsonl.gz','rt')as stream:
        inventory={r['function']:int(r['id'])for line in stream if(r:=json.loads(line))}
    frozen=[]
    for label,names in read_packed_json(a.frozen).items():
        expected={inventory[name]:dict(json=json.dumps(dict(transport_only=True,function=name)).encode(),
            verifier=b'Not a verifier record\x00\xff'+name.encode(),libbpf=b'Transport fixture only')for name in names}
        path=raw/(label+'-transport.tar.gz')
        with tarfile.open(path,'w:gz')as archive:
            for index,rows in expected.items():
                data=packed_record(index,rows);member=tarfile.TarInfo(f'{index}.records.tar.gz');member.size=len(data)
                archive.addfile(member,io.BytesIO(data))
        actual=dict(load_records(path))
        equal=sum(actual.get(index)==rows for index,rows in expected.items())
        frozen.append(dict(list=label,names=len(names),transport_rows_equal=equal,
            losses=sum(index not in actual for index in expected),
            changed_rows=sum(index in actual and actual[index]!=rows for index,rows in expected.items()),
            extra_rows=sum(index not in expected for index in actual),
            fixture='synthetic metadata named by the real frozen list; no verifier results',new_verifier_runs=0,new_binding_replay=False))
    with(report/'frozen.csv').open('w')as stream:
        write_csv_stream(stream, frozen, ['list','names','transport_rows_equal','losses',
            'changed_rows','extra_rows','fixture','new_verifier_runs','new_binding_replay'])
    count=48;size=64*1024*1024
    loader=work/'loader';loader.write_text('#!/bin/busybox sh\n'
        '/bin/busybox dd if=/dev/zero of="$2.log-8388608.verifier" bs=1048576 count=64 2>/dev/null || exit 1\n'
        '/bin/busybox echo \'{"transport_only":true}\' > "$2.log-8388608.json"\n'
        '/bin/busybox sleep 5\n'
        '/bin/busybox dd if=/dev/zero bs=1048576 count=64 1>&2 2>/dev/null || exit 1\n'
        '/bin/busybox dd if=/dev/zero of="$2.verifier" bs=1048576 count=64 2>/dev/null || exit 1\n'
        '/bin/busybox echo \'{"transport_only":true,"payload_bytes":67108864}\' > "$2.json"\n')
    one=work/'one';one.write_text(ONE.replace('packed_records=${2:-0}','packed_records=1').replace('/output','/output/records'))
    ids=work/'ids';ids.write_text('\n'.join(map(str,range(count)))+'\n')
    launch='''/bin/busybox mkdir /output/records
/bin/busybox mount -t tmpfs -o size=384m tmpfs /output/records || exit 1
/bin/busybox xargs -P 4 -n 1 /one < /ids
/bin/busybox echo "$?" > /output/stress.rc
/bin/busybox du -sk /output/records > /output/storage-kib
'''
    guest(work/'guest',raw/'kvm',a.image.resolve(),dict(loader=loader,one=one,ids=ids),launch,
        'record-storage',memory_mib=4096,timeout_seconds=1800,retire_staging=True)
    output=raw/'kvm/record-storage'
    writer_returncode=int(gzip.decompress((output/'stress.rc.gz').read_bytes()))
    observed=[]
    for index,rows in load_records(raw/'kvm/record-storage-output.tar.gz'):
        verifier,stderr=rows.get('verifier'),rows.get('libbpf')
        observed.append(dict(index=index,
            transport_only=json.loads(rows['json']).get('transport_only') if 'json' in rows else None,
            primary_log_bytes=len(verifier) if verifier is not None else None,
            stderr_bytes=len(stderr) if stderr is not None else None,
            primary_bytes_equal=verifier is not None and len(verifier)==size and not verifier.strip(b'\0'),
            stderr_bytes_equal=stderr is not None and len(stderr)==size and not stderr.strip(b'\0')))
    retries=check_retry_records(raw/'kvm/record-storage-output.tar.gz',size)
    seen={row['index'] for row in observed};retry_seen={row['index'] for row in retries}
    allocated_kib=int(gzip.decompress((output/'storage-kib.gz').read_bytes()).split()[0])
    primary_bytes=sum(row['primary_log_bytes'] or 0 for row in observed)
    stderr_bytes=sum(row['stderr_bytes'] or 0 for row in observed)
    retry_bytes=sum(row['bytes'] for row in retries)
    summary=dict(synthetic_records_requested=count,synthetic_records=len(seen),writer_returncode=writer_returncode,
        missing_records=len(set(range(count))-seen),extra_records=len(seen-set(range(count))),
        repeated_records=len(observed)-len(seen),missing_retry_records=len(seen-retry_seen),
        extra_retry_records=len(retry_seen-seen),
        uncompressed_log_bytes=primary_bytes+retry_bytes+stderr_bytes,
        primary_log_bytes=primary_bytes,retry_log_bytes=retry_bytes,stderr_bytes=stderr_bytes,
        log_filesystem_limit_bytes=384*1024*1024,allocated_log_kib=allocated_kib,
        all_payload_bytes_equal=bool(observed) and seen==set(range(count)) and retry_seen==seen
            and all(row['primary_bytes_equal'] and row['stderr_bytes_equal'] and row['transport_only'] for row in observed)
            and all(row['bytes_equal'] for row in retries),
        BPF_programs_loaded=0,eBPF_components_executed=0,
        whole_image_gain_measured=False)
    for name,rows,fields in [('records',observed,['index','transport_only','primary_log_bytes',
            'stderr_bytes','primary_bytes_equal','stderr_bytes_equal']),
            ('retry-records',retries,['index','bytes','bytes_equal'])]:
        with (report/(name+'.csv')).open('w') as stream:
            write_csv_stream(stream,rows,fields)
    (raw/'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()))
    with(report/'results.csv').open('w')as stream:
        write_csv_stream(stream, [summary], list(summary))
    print(json.dumps(summary),flush=True)
