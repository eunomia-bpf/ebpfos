"""Decode Native2544's captured map values, retaining its incomplete rollback."""
import argparse
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[5]
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from tools.aot.elf import ELF


def read_json(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == '.gz' else raw)


def save(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n')


def table(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)


def timestamp_ns(text):
    return int(datetime.fromisoformat(text[:19]).replace(tzinfo=timezone.utc).timestamp())*10**9+int(text[20:29])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    raw = Path('/workspaces/store/trees/edit-loop-native/raw/driver-upgrade/20261201-ext4-native-operation-values')
    archive_path = raw/'guest-output.tar.gz'
    if args.dry_run:
        print(json.dumps(dict(archive_present=archive_path.is_file(), out=str(args.out),
                              new_guest=False, compilation=False)))
        return
    args.out.mkdir(parents=True, exist_ok=True)
    source = args.out/'sources'; source.mkdir(exist_ok=True)
    prefix = './capture/raw/native/20261201-ext4-native-operation-values/1-1/'
    content, inputs, builds = {}, [], []
    with tarfile.open(archive_path, 'r|gz') as archive:
        for member in archive:
            name = member.name
            keep = (name in ('./kernel.log','./controller.stderr','./segment-pg-check.rc',
                             './segment-pg-check.txt','./segment-build-loop.rc') or
                    name == prefix+'capture-index.csv' or name == prefix+'btf/vmlinux.gz' or
                    any(name == prefix+m+'/'+n for m in ('live','rollback') for n in
                        ('maps.json','programs.json','links.begin.json','links.end.json')) or
                    '/operations/' in name)
            if re.fullmatch(r'./build-metrics-\d+\.json', name):
                builds.append(json.load(archive.extractfile(member)))
            if not keep or not member.isfile():
                continue
            data = archive.extractfile(member).read(); content[name] = data
            relative = name.removeprefix('./')
            destination = source/relative; destination.parent.mkdir(parents=True, exist_ok=True)
            if not name.endswith('.gz'):
                destination = destination.with_name(destination.name+'.gz'); data_out = gzip.compress(data)
            else:
                data_out = data
            destination.write_bytes(data_out)
            inputs.append(dict(member=name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                               delivered=str(destination.relative_to(args.out))))
    save(args.out/'inputs.json', inputs)
    kernel = content['./kernel.log'].decode(errors='replace').splitlines()
    killed = [dict(line=i,text=line) for i,line in enumerate(kernel,1) if 'Out of memory: Killed process' in line]
    save(args.out/'kernel-findings.json', dict(oom_kills=killed,
        context=[dict(line=i,text=line) for i,line in enumerate(kernel,1)
                 if 'oom-kill:' in line or 'invoked oom-killer' in line],
        victim_argv_available=False, victim_role='not established from PID/comm alone'))
    running_btf = gzip.decompress(content[prefix+'btf/vmlinux.gz'])
    image = Path('/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux')
    elf = ELF(image,relocatable=False,load_data=False,load_symbols=False)
    section = next(s for s in elf.sections if s.name=='.BTF')
    with image.open('rb') as stream:
        stream.seek(section.header[4]); image_btf = stream.read(section.header[5])
    btf = read_json(BASE.parent/'async-binding-20261201/results-2540-2541/native/image-btf.json.gz')
    types = {t['id']:t for t in btf['types']}
    def resolve(identity):
        while types[identity]['kind'] in ('CONST','VOLATILE','RESTRICT','TYPEDEF','TYPE_TAG'):
            identity = types[identity]['type_id']
        return types[identity]
    result = read_json(raw/'result.json.gz'); loads = {}
    for transaction in result['transactions']:
        for function in transaction['receipt']['functions']:
            for copy in function.get('copies', []):
                load = copy.get('load') or {}
                if load.get('program_id'):
                    loads.setdefault((load['object'],load['program']),{})[load['program_id']] = load
    operations = Path('/workspaces/store/trees/edit-loop-native/raw/ext4-native-runtime-inputs-2470/operations.tsv').read_text()
    (source/'operations.tsv').write_text(operations)
    plan = [line.split('\t') for line in operations.splitlines()]
    indexes = list(csv.DictReader(content[prefix+'capture-index.csv'].decode().splitlines()))
    reads, methods, phase_rows = [], [], []
    for moment in ('live','rollback'):
        maps = json.loads(content[prefix+moment+'/maps.json'])
        operations_maps = [m for m in maps if m['type']=='operations']
        by_name = {}
        for m in operations_maps:
            variable = types[m['original_variable_btf_id']]
            by_name[variable['name']] = (m,resolve(variable['type_id']))
        payloads = {}
        for m in operations_maps:
            name = prefix+moment+'/operations/'+str(m['id'])+'.json'
            indexed = [r for r in indexes if r['file']==moment+'/operations/'+str(m['id'])+'.json']
            record = dict(moment=moment,map_id=m['id'],payload_present=name in content,
                indexed=len(indexed),returncode=int(indexed[0]['rc']) if len(indexed)==1 else None,
                value_bytes=None,expected_bytes=m['bytes_value'],error=None)
            if name in content:
                try:
                    payload = json.loads(content[name]); value = bytes(int(x,16) for x in payload['value'])
                    record['value_bytes'] = len(value)
                    if bytes(int(x,16) for x in payload['key']) != bytes(4):
                        raise ValueError('captured key differs from zero')
                    if len(value) != m['bytes_value']:
                        raise ValueError('captured value byte count differs from map metadata')
                    payloads[m['id']] = (value,payload.get('formatted',{}).get('value',{}))
                except Exception as failure:
                    record['error'] = repr(failure)
            reads.append(record)
        for fields in plan:
            obj,name,field,program = fields[:4]; matches = list(loads.get((obj,program),{}).values())
            m,record = by_name[name]
            member = next(r for r in record['members'] if r['name']==field)
            offset = member['bits_offset']//8
            value = formatted = None
            if m['id'] in payloads:
                data,decoded = payloads[m['id']]
                value = int.from_bytes(data[offset:offset+8],'little')
                formatted = decoded.get(field)
            loaded = matches[0]['program_id'] if len(matches)==1 else None
            methods.append(dict(moment=moment,table=name,map_id=m['id'],field=field,offset=offset,
                object=obj,program=program,load_matches=len(matches),loaded_program_id=loaded,
                actual_lookup_program_id=value,matches_loaded=(value==loaded) if value is not None and loaded is not None else None,
                formatted_program_id=formatted,formatted_agrees=(formatted==value) if formatted is not None and value is not None else None,
                status='observed' if value is not None else 'not_captured'))
        phase_rows.append(dict(moment=moment,operations_maps=len(operations_maps),
            index_rows=sum(r['moment']==moment for r in indexes),
            payloads=sum(r['moment']==moment and r['payload_present'] for r in reads),
            indexed_lookup_reads=sum(r['moment']==moment and r['indexed']==1 for r in reads),
            observed_methods=sum(r['moment']==moment and r['status']=='observed' for r in methods),
            mismatches=sum(r['moment']==moment and r['matches_loaded'] is False for r in methods)))
    table(args.out/'map-reads.csv',reads); table(args.out/'method-values.csv',methods); table(args.out/'phases.csv',phase_rows)
    trial = Path('/workspaces/store/queue/job-2544/trials/1796098033114781264')
    receipt = read_json(trial/'receipt.json'); state = receipt['task']['status']['Done']
    worker = (trial/'worker.log').read_bytes()
    (args.out/'worker.log.gz').write_bytes(gzip.compress(worker));save(args.out/'receipt.json',receipt)
    summary = dict(job=2544,returncode=receipt['returncode'],start=state['start'],end=state['end'],
        elapsed_seconds=(timestamp_ns(state['end'])-timestamp_ns(state['start']))/1e9,
        worker_compilation={k:len(re.findall(rb'^\s*'+k.encode()+rb'\s+',worker,re.M)) for k in ('CC','LD','AR')},
        phases=phase_rows,lookup_errors=[r for r in reads if r['error']],
        actual_method_matches=sum(r['matches_loaded'] is True for r in methods),
        actual_method_mismatches=sum(r['matches_loaded'] is False for r in methods),
        missing_methods=sum(r['status']=='not_captured' for r in methods),
        formatted_disagreements=sum(r['formatted_agrees'] is False for r in methods),
        ambiguous_loads=sum(r['load_matches']!=1 for r in methods),
        alloc_inode=[r for r in methods if r['program']=='ext4_alloc_inode'],oom_kills=killed,
        build_count=len(builds),build_errors=sum(b['returncode']!=0 for b in builds),
        elf_errors=sum(b['elf_returncode']!=0 for b in builds),validation_errors=sum(b['validation_returncode']!=0 for b in builds),
        running_btf_bytes=len(running_btf),running_btf_sha256=hashlib.sha256(running_btf).hexdigest(),
        running_btf_equals_native=running_btf==image_btf,new_guest=False,compilation=dict(CC=0,LD=0,AR=0),
        scope='Actual live method-ID values and incomplete rollback capture; OOM retained, not complete reference ownership or composition handoff proof')
    save(args.out/'summary.json',summary); print(json.dumps(summary))


if __name__=='__main__':
    main()
