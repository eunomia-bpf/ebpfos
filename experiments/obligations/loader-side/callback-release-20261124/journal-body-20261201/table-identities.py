"""Join retained operations-map identities to prepared method/load records."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[5]
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from runtime.measure.host_contention import loader_map_capture_jobs
from tools.aot.elf import ELF


def save(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n')


def table(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)


def read_json(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == '.gz' else data)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    apps = ROOT/'experiments/final-real-applications/component-within-boot-20261123/ext4-native-2542'
    archive_path = apps/'native-guest-output.tar.gz'
    package = Path('/workspaces/store/trees/edit-loop-native/raw/ext4-native-runtime-inputs-2470')
    if args.dry_run:
        print(json.dumps(dict(archive_present=archive_path.is_file(),
            operations_plan_present=(package/'operations.tsv').is_file(),
            out=str(args.out), new_guest=False, compilation=False)))
        return
    args.out.mkdir(parents=True, exist_ok=True)
    prefix = './capture/raw/native/20261201-ext4-native-journal-body/1-1/'
    wanted = {prefix+'btf/vmlinux.gz': 'running-vmlinux.btf.gz',
              prefix+'capture-index.csv': 'capture-index.csv'}
    for moment in ('live', 'rollback'):
        for name in ('maps.json', 'programs.json',
                     'links.begin.json', 'links.end.json'):
            wanted[prefix+moment+'/'+name] = moment+'-'+name
    members, content, provenance = set(), {}, []
    for_member = {}
    with tarfile.open(archive_path, 'r|gz') as archive:
        for member in archive:
            members.add(member.name)
            if member.name in wanted:
                data = archive.extractfile(member).read()
                name = wanted[member.name]
                content[name] = data
                (args.out/(name if name.endswith('.gz') else name+'.gz')).write_bytes(
                    data if name.endswith('.gz') else gzip.compress(data))
                provenance.append(dict(member=member.name, bytes=len(data), sha256=sha(data)))
                for_member[name] = member.name
    running_btf = gzip.decompress(content['running-vmlinux.btf.gz'])
    image = Path('/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux')
    elf = ELF(image, relocatable=False, load_data=False, load_symbols=False)
    section = next(s for s in elf.sections if s.name == '.BTF')
    with image.open('rb') as stream:
        stream.seek(section.header[4]); image_btf = stream.read(section.header[5])
    frozen = read_json(BASE.parent/'async-binding-20261201/results-2540-2541/native/image-btf.json.gz')
    types = {t['id']: t for t in frozen['types']}
    identity = dict(archive_member=for_member['running-vmlinux.btf.gz'],
        running_bytes=len(running_btf), running_sha256=sha(running_btf),
        image=str(image), section='.BTF', image_btf_bytes=len(image_btf),
        image_btf_sha256=sha(image_btf), bytes_identical=running_btf == image_btf,
        decoder_basis='Existing Native2540 bpftool JSON for this Native image',
        scope='Raw running-kernel BTF equality, not whole running ELF/body identity')
    save(args.out/'btf-identity.json', identity)
    def resolve(type_id):
        while types[type_id]['kind'] in ('TYPEDEF','CONST','VOLATILE','RESTRICT','TYPE_TAG'):
            type_id = types[type_id]['type_id']
        return types[type_id]
    controller = read_json(BASE/'results-2542/sources/controller.json.gz')
    selected_ids = controller['resident_during_baseline']['operations_map_ids']
    actual, phases, lookups, selection, links = {}, [], [], [], []
    for moment in ('live', 'rollback'):
        inventories = json.loads(content[moment+'-maps.json'])
        programs = json.loads(content[moment+'-programs.json'])
        for boundary in ('begin', 'end'):
            for link in json.loads(content[moment+'-links.'+boundary+'.json']):
                ids = link.get('operations_ids', [])
                if not set(ids) & set(selected_ids):
                    continue
                observed_programs = [m['prog_id'] for m in link.get('members', [])]
                links.append(dict(moment=moment, boundary=boundary, link_id=link['id'],
                    type=link['type'], detached=link.get('detached'),
                    operations_count=len(ids), operations_ids=json.dumps(ids),
                    operations_ids_equal_controller=ids == selected_ids,
                    member_count=len(observed_programs),
                    member_ids_equal_controller=observed_programs ==
                        controller['resident_during_baseline']['function_program_ids']))
        operations = [r for r in inventories if r.get('type') == 'operations']
        indexes = list(csv.DictReader(content['capture-index.csv'].decode().splitlines()))
        recorded = {r['file']:r for r in indexes}
        jobs = loader_map_capture_jobs('bpftool', programs, inventories)
        proposed = {int(j['argv'][5]):j for j in jobs if '/operations/' in '/'+j['name']}
        phase = dict(moment=moment, operations_maps=len(operations),
            selected_ids_equal=sorted(r['id'] for r in operations) == sorted(selected_ids),
            operations_in_program_map_ids=len({r['id'] for r in operations} &
                {i for p in programs for i in p.get('map_ids', [])}),
            proposed_operations_lookups=len(proposed), captured_operations_values=0,
            recorded_operations_read_attempts=0)
        for m in operations:
            var = types[m['original_variable_btf_id']]
            record = resolve(var['type_id'])
            payloads = [prefix+moment+'/maps/'+str(m['id'])+'.json',
                        prefix+moment+'/operations/'+str(m['id'])+'.json']
            requested = [moment+'/'+p for p in ('maps/'+str(m['id'])+'.json',
                                                'operations/'+str(m['id'])+'.json') if moment+'/'+p in recorded]
            present = [p for p in payloads if p in members]
            phase['captured_operations_values'] += bool(present)
            phase['recorded_operations_read_attempts'] += bool(requested)
            row = dict(moment=moment, map_id=m['id'], original_variable_btf_id=m['original_variable_btf_id'],
                table=var['name'], operations_type_id=m['operations_type_id'], resolved_var_type=record['id'],
                type_matches=record['id'] == m['operations_type_id'], bytes_value=m['bytes_value'],
                btf_struct_size=record['size'], size_matches=record['size'] == m['bytes_value'],
                selected_by_controller=m['id'] in selected_ids, payload_captured=bool(present),
                read_requested=bool(requested), pids=json.dumps(m.get('pids')))
            selection.append(row)
            if moment == 'live':
                actual[var['name']] = (m, record)
            lookups.append(dict(moment=moment, map_id=m['id'], table=var['name'],
                                job=proposed.get(m['id']), previously_requested=requested,
                                captured_members=present))
        phases.append(phase)
    table(args.out/'table-identities.csv', selection)
    if links:
        table(args.out/'link-references.csv', links)
    save(args.out/'phase-coverage.json', phases)
    save(args.out/'lookup-plan.json', lookups)
    result = read_json(apps/'native-tx-1-1.json.gz')
    loads = {}
    for f in result['functions']:
        for copy in f.get('copies', []):
            load = copy.get('load') or {}
            if load.get('program_id'):
                key = (load['object'], load['program'])
                loads.setdefault(key, {})[load['program_id']] = load
    plan_bytes = (package/'operations.tsv').read_bytes()
    (args.out/'operations.tsv').write_bytes(plan_bytes)
    methods, errors = [], []
    for ordinal, line in enumerate(plan_bytes.decode().splitlines(), 1):
        fields = line.split('\t')
        obj, name, field, program = fields[:4]
        matches = list(loads.get((obj, program), {}).values())
        map_record, record = actual.get(name, (None, None))
        member = next((m for m in record['members'] if m['name'] == field), None) if record else None
        if len(matches) != 1 or not map_record or not member:
            errors.append(dict(plan_row=ordinal, load_matches=len(matches), table_found=bool(map_record),
                               member_found=bool(member)))
        load = matches[0] if len(matches) == 1 else {}
        pointer = resolve(member['type_id']) if member else None
        callback = resolve(pointer['type_id']) if pointer and pointer['kind'] == 'PTR' else None
        methods.append(dict(plan_row=ordinal, table=name, map_id=map_record['id'] if map_record else None,
            field=field, field_bits_offset=member['bits_offset'] if member else None,
            member_is_function_pointer=bool(callback and callback['kind']=='FUNC_PROTO'),
            object=obj, program=program, load_program_id=load.get('program_id'),
            published=(load.get('publication') or {}).get('published'),
            expected_from_plan=True, observed_lookup_program_id=None, lookup_value_captured=False))
    table(args.out/'prepared-methods.csv', methods)
    controls = loader_map_capture_jobs('bpftool', [dict(map_ids=[7,9])],
                                      [dict(id=9,type='operations'),dict(id=10,type='operations')])
    assert len(controls) == 3
    assert [j['argv'][3] for j in controls] == ['dump','lookup','lookup']
    assert loader_map_capture_jobs('bpftool', [], []) == []
    save(args.out/'capture-controls.json', dict(synthetic=True, overlapping_operations_map=controls,
        empty_input=[], passed=True, scope='Command planning only; no bpftool or guest execution'))
    summary = dict(btf_identity=identity, phases=phases, table_rows=len(selection),
        unique_maps=len({r['map_id'] for r in selection}),
        type_mismatches=sum(not r['type_matches'] for r in selection),
        size_mismatches=sum(not r['size_matches'] for r in selection),
        link_snapshots=links,
        planned_methods=len(methods), distinct_load_program_ids=len({r['load_program_id'] for r in methods}),
        distinct_function_names=len({r['program'] for r in methods}),
        all_planned_methods_published=all(r['published'] for r in methods),
        non_function_pointer_members=sum(not r['member_is_function_pointer'] for r in methods),
        join_errors=errors, alloc_inode=[r for r in methods if r['program']=='ext4_alloc_inode'],
        captured_lookup_values=0, lookup_values_not_inferred=True,
        new_guest=False, compilation=dict(CC=0,LD=0,AR=0),
        scope='Actual map metadata/BTF identities joined to prepared methods and load receipts; not a runtime map payload or entry_set pointer-ownership dump')
    save(args.out/'inputs.json', provenance)
    save(args.out/'summary.json', summary)
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
