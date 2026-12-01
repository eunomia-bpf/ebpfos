"""Retain a completed producer and inspect its four objects without loading."""
import argparse
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[5]
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from tools.aot.elf import ELF


def save(path, value):
    path.write_text(json.dumps(value,indent=2)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--baseline-report', type=Path, default=BASE/'producer-2547')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    tree = Path('/workspaces/store/trees/edit-loop-native')
    raw = tree/'raw/io-end-origin-20261201'
    plan = json.loads(args.plan.read_text())
    entries = json.loads((raw/'entries.json').read_text())
    if args.dry_run:
        print(json.dumps(dict(entries=len(entries), objects_present=sum(Path(e['object']).is_file() for e in entries),
            out=str(args.out), new_guest=False, compilation=False)))
        return
    args.out.mkdir(parents=True, exist_ok=True)
    trial = Path('/workspaces/store/queue')/('job-'+str(plan['job']))/'trials'/plan['trial']
    copied = []
    def keep(path, name):
        data = path.read_bytes()
        destination = args.out/(name+'.gz')
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(gzip.compress(data))
        copied.append(dict(source=str(path),delivered=str(destination.relative_to(args.out)),
            bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    for name in ('receipt.json','worker.log','request.json'):
        keep(trial/name,name)
    for name in ('entries.json','plan.json','source.diff','producer/proposal.json',
                 'producer/frontend.log','producer/lower.log','producer/compiled/compilation.json',
                 'producer/prepared/entries.json','producer/prepared/functions.tsv'):
        keep(raw/name,name)
    log_slices = {}
    for name,offset in plan.get('previous_log_bytes',{}).items():
        data = (raw/name).read_bytes()[offset:]
        destination = args.out/(name+'.current.gz')
        destination.write_bytes(gzip.compress(data))
        log_slices[name] = dict(previous_bytes=offset,current_bytes=len(data),
            sha256=hashlib.sha256(data).hexdigest(),
            prior_prefix_matches_baseline=(raw/name).read_bytes()[:offset]==gzip.decompress(
                (args.baseline_report/(name+'.gz')).read_bytes()))
    frozen = json.loads(gzip.decompress((BASE.parent/'async-binding-20261201/results-2540-2541/native/image-btf.json.gz').read_bytes()))['types']
    rows, details = [], []
    for entry in entries:
        path = Path(entry['object']); elf = ELF(path,machine=None)
        label = entry['target']; prefix = 'objects/'+label+'/'
        for name in ('program.o','program.o.frames.tsv','codegen.json','codegen.log','package.json','package.log'):
            keep(path.parent/name,prefix+name)
        map_indexes = {i for i,s in enumerate(elf.sections) if s.name=='.maps'}
        maps = [elf.symbol_name(s) for i,s in enumerate(elf.symbols) if elf.symbol_sections[i] in map_indexes]
        helpers = []
        for section in elf.sections:
            if not section.header[2]&4:
                continue
            for offset in range(0,len(section.data)-7,8):
                code,regs,displacement,immediate = struct.unpack_from('<BBhi',section.data,offset)
                if code==0x85 and regs>>4==0:
                    helpers.append(dict(section=section.name,offset=offset,helper=immediate))
        command = [str(tree/'build/tools/bpf/bpftool/bpftool'),'-j','btf','dump','file',str(path),'format','raw']
        dumped = subprocess.run(command,capture_output=True)
        target = args.out/prefix
        (target/'btf.json.gz').write_bytes(gzip.compress(dumped.stdout))
        (target/'btf.stderr.gz').write_bytes(gzip.compress(dumped.stderr))
        types = {t['id']:t for t in json.loads(dumped.stdout)['types']}
        variable = next(t for t in types.values() if t.get('kind')=='VAR' and t.get('name')==maps[0])
        descriptor = types[variable['type_id']]
        description = {}
        for member in descriptor['members']:
            pointer = types[member['type_id']]; value = types[pointer['type_id']]
            description[member['name']] = value['nr_elems'] if value['kind']=='ARRAY' else dict(type_id=value['id'],name=value.get('name'),kind=value['kind'])
        side = types[next(m for m in descriptor['members'] if m['name']=='value')['type_id']]
        side = types[side['type_id']]
        original = next(m for m in side['members'] if m['name']=='original')
        original_type = types[types[original['type_id']]['type_id']]
        while original_type['kind'] in ('TYPEDEF','CONST','VOLATILE','RESTRICT'):
            original_type = types[original_type['type_id']]
        witness = next((m for m in side['members'] if m['name']=='original_layout'),None)
        array = types[witness['type_id']] if witness else {}
        element = types[array['type_id']] if array else {}
        while element.get('kind') in ('TYPEDEF','CONST','VOLATILE','RESTRICT'):
            element = types[element['type_id']]
        prior_path = args.baseline_report/prefix/'program.o.gz'
        prior = ELF(prior_path,machine=None)
        executable = {s.name:s.data for s in elf.sections if s.header[2]&4}
        prior_executable = {s.name:s.data for s in prior.sections if s.header[2]&4}
        def relocations(obj):
            return sorted((obj.sections[s.header[7]].name,row[0],row[1]&0xffffffff,
                obj.symbol_name(obj.symbols[row[1]>>32]),row[2] if len(row)>2 else 0)
                for i,s in enumerate(obj.sections) if s.header[1] in (4,9)
                and obj.sections[s.header[7]].header[2]&4 for row in obj.relocation_entries(i))
        row = dict(target=label,bytes=path.stat().st_size,machine=elf.header[2],maps=len(maps),
            map_name=';'.join(maps),lookup_helpers=sum(h['helper']==1 for h in helpers),
            insert_helpers=sum(h['helper']==2 for h in helpers),delete_helpers=sum(h['helper']==3 for h in helpers),
            btf_returncode=dumped.returncode,side_value_bytes=side['size'],
            original_kind=original_type['kind'],original_bytes=original_type.get('size'),
            layout_witness_elements=array.get('nr_elems'),
            layout_witness_element_matches_original=element.get('id')==original_type['id'],
            executable_bytes_equal_baseline=executable==prior_executable,
            executable_relocations_equal_baseline=relocations(elf)==relocations(prior))
        layouts = []
        for name in ('ptview_mm','ebpfos_task_rule'):
            original_records = [t for t in frozen if t.get('kind')=='STRUCT' and t.get('name')==name]
            actual_records = [t for t in types.values() if t.get('kind')=='STRUCT' and t.get('name')==name]
            def shape(t):
                return dict(size=t['size'],members=[(m['name'],m['bits_offset']) for m in t.get('members',[])])
            for record in actual_records:
                layouts.append(dict(name=name,actual=record,frozen=original_records,
                    top_level_size_offsets_match=any(shape(record)==shape(t) for t in original_records)))
        rows.append(row)
        details.append(dict(**row,helper_sites=helpers,map_descriptor=description,
            side_value_record=side,original_record=original_type,layout_witness=array,
            layout_witness_element=element,btf_command=command,
            private_layouts=layouts,
            undefined_symbols=[elf.symbol_name(s) for i,s in enumerate(elf.symbols)
                if elf.symbol_sections[i]==0 and elf.symbol_name(s)],
            executable_sha256={name:hashlib.sha256(data).hexdigest() for name,data in executable.items()},
            prior_object_sha256=hashlib.sha256(gzip.decompress(prior_path.read_bytes())).hexdigest()))
    with (args.out/'objects.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    save(args.out/'objects.json',details);save(args.out/'inputs.json',copied)
    worker=(trial/'worker.log').read_bytes()
    receipt=json.loads((trial/'receipt.json').read_text());state=receipt['task']['status']['Done']
    def ns(value):
        return int(datetime.fromisoformat(value[:19]).replace(tzinfo=timezone.utc).timestamp())*10**9+int(value[20:29])
    elapsed=ns(state['end'])-ns(state['start'])
    frontend=(raw/'producer/frontend.log').read_bytes()[plan.get('previous_log_bytes',{}).get('producer/frontend.log',0):]
    summary=dict(job=plan['job'],returncode=receipt['returncode'],start=state['start'],end=state['end'],
        elapsed_ns=elapsed,seconds=f'{elapsed//10**9}.{elapsed%10**9:09d}',entries=len(entries),
        C_frontend_commands=len(re.findall(rb'^cd .* -emit-llvm ',frontend,re.M)),
        log_slices=log_slices,worker_compilation={k:len(re.findall(rb'^\s*'+k.encode()+rb'\s+',worker,re.M)) for k in ('CC','LD','AR')},
        objects=rows,new_guest=False,image_build=False,tool_build=False,
        baseline_report=str(args.baseline_report),
        scope='One new component version via existing producer; emitted storage helpers and BTF only, not load, callback execution/context or retirement evidence')
    save(args.out/'summary.json',summary);print(json.dumps(summary))


if __name__=='__main__':
    main()
