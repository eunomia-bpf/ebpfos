"""Export Native 2542 and join its actual worker journal to retained inventories."""
import argparse
import csv
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[5]
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def read_json(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == '.gz' else data)


def save(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n')


def table(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, default=Path('/workspaces/store/trees/edit-loop-native'))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--application-out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    config = read_json(BASE/'export-config.json')
    run = config['arms'][0]['run']
    raw = args.tree/'raw/driver-upgrade'/run
    if args.dry_run:
        print(json.dumps(dict(source_run=run, archive_present=(raw/'guest-output.tar.gz').is_file(),
            witness_rows=len(read_json(raw/'witness.json')), out=str(args.out),
            application_out=str(args.application_out), new_guest=False, compilation=False)))
        return
    args.out.mkdir(parents=True, exist_ok=True)
    args.application_out.mkdir(parents=True, exist_ok=True)
    report = load_module('component_result_report', ROOT/'experiments/measure/paper-host-analyses-20261122/report.py')
    exported = report.component_application_results(args.application_out, args.tree, BASE/'export-config.json')
    save(args.application_out/'summary.json', exported)
    # The original queue-boundary reader supplies independently retained
    # event lines and raw-work/printed-token associations, not guessed addresses.
    reader = load_module('journal_queue_report', BASE.parent/'object-lifetimes-20261130/journal-read.py')
    old_argv = sys.argv
    try:
        sys.argv = [str(reader.__file__), '--serial', str(raw/'guest-serial.log.gz'),
                    '--out', str(args.out/'queue-events')]
        reader.main()
    finally:
        sys.argv = old_argv
    source = args.out/'sources'
    source.mkdir(exist_ok=True)
    prefix = './capture/raw/native/'+run+'/1-1/'
    wanted = {'./segment-controller.json': 'controller.json'}
    for moment in ('before', 'live', 'rollback'):
        wanted[prefix+moment+'/programs.json'] = moment+'-programs.json'
        wanted[prefix+moment+'/jit/6-btf.json'] = moment+'-repair-btf.json'
    captured, archive_inputs = {}, []
    with tarfile.open(raw/'guest-output.tar.gz', 'r|gz') as archive:
        for member in archive:
            if member.name not in wanted:
                continue
            data = archive.extractfile(member).read()
            name = wanted[member.name]
            captured[name] = json.loads(data)
            (source/(name+'.gz')).write_bytes(gzip.compress(data))
            archive_inputs.append(dict(member=member.name, bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest(), delivered='sources/'+name+'.gz'))
    save(args.out/'archive-inputs.json', archive_inputs)
    witness = read_json(raw/'witness.json')[0]
    journal = witness['journal']
    layout = witness['journal_layout']['offsets']
    repair = captured['live-repair-btf.json']['types']
    frozen_path = BASE.parent/'async-binding-20261201/results-2540-2541/native/image-btf.json.gz'
    frozen_bytes = gzip.decompress(frozen_path.read_bytes())
    frozen = json.loads(frozen_bytes)['types']
    checks, selected = [], []
    for field, offset in layout.items():
        name, member = field.split('.', 1)
        types = [t for t in repair if t.get('kind') == 'STRUCT' and t.get('name') == name
                 and any(m['name'] == member for m in t.get('members', []))]
        basis = 'same-boot repair BTF'
        if not types:
            types = [t for t in frozen if t.get('kind') == 'STRUCT' and t.get('name') == name
                     and any(m['name'] == member for m in t.get('members', []))]
            basis = 'retained frozen Native vmlinux BTF; full record absent from repair BTF'
        for t in types:
            actual = next(m['bits_offset'] for m in t['members'] if m['name'] == member)
            checks.append(dict(field=field, capture_offset=offset, btf_bits_offset=actual,
                agrees=actual == offset*8, type_id=t['id'], source=basis))
            if not any(s['type_id'] == t['id'] and s['source'] == basis for s in selected):
                selected.append(dict(type_id=t['id'], source=basis, record=t))
    table(args.out/'layout-checks.csv', checks)
    save(args.out/'selected-layouts.json', selected)
    save(args.out/'frozen-btf-input.json', dict(path=str(frozen_path), bytes=len(frozen_bytes),
        sha256=hashlib.sha256(frozen_bytes).hexdigest(), basis='Existing Native2540 full BTF observation',
        job2542_input_artifacts=read_json(raw/'inputs.json')['artifacts'][:4],
        limitation='Job input records preserve image size/mtime, not an independently hashed running guest ELF'))
    controller = captured['controller.json']
    text_ids = controller['resident_during_baseline']['function_program_ids']
    result = read_json(raw/'result.json.gz')
    loads = {}
    for transaction in result['transactions']:
        for function in transaction['receipt']['functions']:
            for copy in function.get('copies', []):
                load = copy.get('load') or {}
                if load.get('program_id'):
                    loads[load['program_id']] = load
    inventories = {moment: {p['id']: p for p in captured[moment+'-programs.json']}
                   for moment in ('before', 'live', 'rollback')}
    objects = {p['address']: p for p in journal['programs']}
    slots, decode_errors = [], []
    for array in journal['arrays']:
        data = b''.join(bytes.fromhex(c['hex']) for c in array['chunks'])
        decoded = [p[0] for p in struct.iter_unpack('<Q', data)]
        if decoded != array['slots']:
            decode_errors.append(array['name'])
        for index, pointer in enumerate(array['slots']):
            obj = objects.get(pointer, {})
            identity = obj.get('id')
            load = loads.get(identity, {})
            slots.append(dict(array=array['name'], slot=index, binding_index=index//2,
                generation_slot=index%2, pointer=hex(pointer), program_id=identity,
                target=load.get('target'), refcnt=obj.get('refcnt'), error=obj.get('error')))
    table(args.out/'program-slots.csv', slots)
    programs, aux_decode_errors = [], []
    for pointer, obj in objects.items():
        identity = obj.get('id')
        if 'aux_hex' in obj:
            aux_raw = bytes.fromhex(obj['aux_hex'])
            if (struct.unpack_from('<I', aux_raw, layout['bpf_prog_aux.id'])[0] != identity or
                struct.unpack_from('<q', aux_raw, layout['bpf_prog_aux.refcnt'])[0] != obj.get('refcnt')):
                aux_decode_errors.append(hex(pointer))
        load = loads.get(identity, {})
        programs.append(dict(pointer=hex(pointer), program_id=identity, refcnt=obj.get('refcnt'),
            target=load.get('target'), execution_tier=load.get('execution_tier'),
            published=(load.get('publication') or {}).get('published'),
            in_controller_text_ids=identity in text_ids,
            in_live_inventory=identity in inventories['live'],
            in_rollback_inventory=identity in inventories['rollback'],
            live_pids=json.dumps(inventories['live'].get(identity, {}).get('pids')),
            rollback_pids=json.dumps(inventories['rollback'].get(identity, {}).get('pids')),
            slots=sum(s['pointer'] == hex(pointer) for s in slots), error=obj.get('error')))
    table(args.out/'programs.csv', programs)
    array = journal['arrays'][0]['slots']
    even = [objects[p].get('id') for p in array[::2]]
    odd = [objects[p].get('id') for p in array[1::2]]
    files = read_json(args.tree/'raw/ext4-native-runtime-inputs-2470/files.json')
    image_plan = Path(files['image.tsv']).read_text()
    (source/'image.tsv').write_text(image_plan)
    table_targets = {r[2] for r in (line.split('\t') for line in image_plan.splitlines())
                     if len(r) > 6 and r[6] == 'table'}
    groups = []
    for kind in ('text', 'table'):
        for published in (True, False):
            group = [p for p in loads.values() if (p['target'] in table_targets) == (kind == 'table')
                     and bool((p.get('publication') or {}).get('published')) == published]
            groups.append(dict(plan_kind=kind, published=published, programs=len(group),
                observed_in_journal=sum(p['program_id'] in {r['program_id'] for r in programs} for p in group)))
    table(args.out/'publication-groups.csv', groups)
    headers = bytes.fromhex(journal['header_hex'])
    entry = next(t for t in repair if t.get('kind') == 'STRUCT' and t.get('name') == 'entry_set')
    offsets = {m['name']: m['bits_offset']//8 for m in entry['members']}
    additional = dict(tables_pointer=hex(struct.unpack_from('<Q', headers, offsets['tables'])[0]),
        table_count=struct.unpack_from('<I', headers, offsets['table_count'])[0],
        slot_count=struct.unpack_from('<I', headers, offsets['slot_count'])[0])
    boundaries = list(csv.DictReader((args.out/'queue-events/queue-journals.csv').open()))
    matched = [b for b in boundaries if int(b['raw_work'], 16) == journal['work']]
    save(args.out/'queue-entry-matches.json', matched)
    summary = dict(hardware_hit=witness['hardware_hit'], argument_matches=witness['journal_argument_matches_callback'],
        header=journal['header'], additional_header=additional, program_slots=len(slots),
        unique_programs=len(programs), null_slots=sum(s['pointer'] == '0x0' for s in slots),
        identical_pairs=sum(a == b for a, b in zip(array[::2], array[1::2])),
        even_ids_equal_controller_order=even == text_ids, odd_ids_equal_controller_order=odd == text_ids,
        program_ids_missing_from_transaction=sum(p['program_id'] not in loads for p in programs),
        program_ids_missing_from_live=sum(not p['in_live_inventory'] for p in programs),
        program_ids_missing_from_rollback=sum(not p['in_rollback_inventory'] for p in programs),
        refcnt_values=sorted({p['refcnt'] for p in programs}),
        raw_array_decode_disagreements=decode_errors, aux_decode_disagreements=aux_decode_errors,
        layout_checks=len(checks),
        layout_offset_disagreements=sum(not c['agrees'] for c in checks),
        layout_fields_missing=sorted(set(layout)-{c['field'] for c in checks}),
        queue_entry_matches=len(matched), publication_groups=groups,
        task_mm=hex(witness['journal_task_mm']), task_active_mm=hex(witness['journal_task_active_mm']),
        application_export=exported, new_guest=False, compilation=dict(CC=0, LD=0, AR=0),
        scope='One entry journal snapshot. Text programs, table-only roots and unloaded roots have separate denominators; no complete owner, request composition or reclamation proof.')
    save(args.out/'summary.json', summary)
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
