#!/usr/bin/env python3
"""Compare authority tables on untouched saved load objects in real KVM."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

CODE = Path(__file__).resolve().parent
sys.path[:0] = [str(CODE), str(CODE.parents[2])]
import run as runner
from scope_fields import FieldTables
from verdict_protocol import VerdictProtocols
from tools.kvm_guest import guest


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'work', 'raw']:
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    config = json.loads(a.config.read_text())
    work, raw = a.work.resolve(), a.raw.resolve()
    if work.is_relative_to('/workspaces'):
        p.error('scratch belongs on node disk')
    work.mkdir(parents=True, exist_ok=True); raw.mkdir(parents=True, exist_ok=True)
    source = Path(config['source']).resolve()
    runner.KERNEL_BUILD = Path(config['kernel_build']).resolve()
    identity = json.load(gzip.open(source/'identity.json.gz', 'rt'))
    if runner.digest(runner.image_btf()) != identity['input']['vmlinux.btf']:
        raise ValueError('saved authority requires its matching image BTF')
    if runner.digest(runner.image_binary()) != identity['input']['image.bzImage']:
        raise ValueError('saved load comparison requires its original kernel image')
    outcomes = {r['function']: r for r in map(json.loads,
        gzip.open(source/'compilation-only.jsonl.gz', 'rt'))}
    projections = {}
    for variant in ['before', 'after']:
        folder = work/('authority-' + variant); folder.mkdir(exist_ok=True)
        (folder/'link').symlink_to(source/'link', target_is_directory=True)
        (folder/'field-authority.tsv.gz').symlink_to(Path(config[variant]).resolve())
        projections[variant] = FieldTables(folder), VerdictProtocols(folder, {})
    files = {'loader': Path(config['loader']).resolve()}
    entries, preparation, launch = [], [], ''
    for name in config['functions']:
        row = outcomes.get(name)
        obj = source/'load-objects'/(str(row['id']) + '.o.gz') if row else None
        if not row or not row['compiled'] or not obj.is_file():
            preparation.append(dict(function=name, id=row['id'] if row else None,
                original_load_object_available=False, reason='no saved complete load object'))
            continue
        data = gzip.decompress(obj.read_bytes())
        preparation.append(dict(function=name, id=row['id'],
            original_load_object_available=True, saved_ELF_sha256=hashlib.sha256(data).hexdigest()))
        old_permissions = None
        for variant in ['before', 'after']:
            table, protocols = projections[variant]
            fields = table.compact(row['id'], data, protocols)
            if fields is None:
                raise ValueError('cannot preserve original bound permissions: ' + name)
            permissions = set(fields.splitlines()[1:])
            if variant == 'before':
                old_permissions = permissions
            elif config.get('authority_change', 'withdrawal') == 'extension':
                if not old_permissions <= permissions:
                    raise ValueError('extension comparison withdraws authority: ' + name)
            elif not permissions <= old_permissions:
                raise ValueError('withdrawal comparison adds authority: ' + name)
            n = len(entries)
            obj_path, field_path = work/(str(n)+'.o'), work/(str(n)+'.fields')
            obj_path.write_bytes(data); field_path.write_bytes(fields)
            files[obj_path.name] = obj_path; files[field_path.name] = field_path
            (raw/(str(n)+'-fields.tsv.gz')).write_bytes(gzip.compress(fields))
            (raw/(str(n)+'-load.o.gz')).write_bytes(gzip.compress(data))
            entries.append(dict(index=n, source_id=row['id'], function=name,
                variant=variant, ELF_equal_saved=True, bound_rows=len(permissions),
                removed_bound_rows=len(old_permissions-permissions),
                added_bound_rows=len(permissions-old_permissions)))
            launch += (f'/loader /{n}.o /output/{n} /{n}.fields > /output/{n}.libbpf 2>&1\n'
                       f'echo $? > /output/{n}.loader-rc\n')
    save(raw/'preparation.json', preparation); save(raw/'entries.json', entries)
    if not entries:
        save(raw/'loads.json', []); return
    memory = subprocess.check_output(['free', '-g'], text=True)
    (raw/'guest-memory.txt').write_text(memory)
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('insufficient available memory; KVM not started')
    guest(work, raw, runner.image_binary(), files, launch+'echo 0 > /output/launch.rc\n',
          'authority', timeout_seconds=600, retire_staging=True)
    rows = []
    for entry in entries:
        prefix = raw/'authority'/str(entry['index'])
        read = lambda suffix: gzip.decompress(Path(str(prefix)+suffix+'.gz').read_bytes())
        if read('.loader-rc').strip() != b'0':
            raise RuntimeError('incomplete loader: ' + str(prefix))
        row = dict(entry, id=entry['index'], compiled=True)
        runner.apply_verdict(row, json.loads(read('.json')),
            read('.verifier').decode(), read('.libbpf').decode())
        rows.append(row)
    save(raw/'loads.json', rows)
    print(json.dumps(dict(selected_functions=len(preparation),
        available_functions=len(entries)//2, verifier_attempts=sum(r['stock_verifier_attempted'] for r in rows),
        loads=len(rows), new_KVM_runs=1)))


if __name__ == '__main__':
    main()
