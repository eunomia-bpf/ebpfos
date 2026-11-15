"""Install the operator-selected, unmodified kprog tool from GitHub archives.

Each immediate source directory is an archive of the tree object selected by
the pinned commit. This avoids transferring the upstream historical results
directory (over seven GB), without changing any tool source. Root-level files
come from the same commit's raw HTTPS endpoint. Nothing builds in this prefix.
"""
import argparse
import copy
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from dataclasses import asdict
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import urllib.request


REPOSITORY = 'eunomia-bpf/bpf-benchmark'
COMMIT = '1c76020b9c6a12b4fd6a5e4fa75ef23ebf34d722'
API = 'https://api.github.com/repos/' + REPOSITORY
RAW = 'https://raw.githubusercontent.com/' + REPOSITORY + '/' + COMMIT
PREFIX = Path('/workspaces/store/tools') / ('kprog-' + COMMIT)


def read_json(url):
    with urllib.request.urlopen(url) as response:
        return json.load(response)


def sources():
    commit = read_json(API + '/git/commits/' + COMMIT)
    root = read_json(API + '/git/trees/' + commit['tree']['sha'])['tree']
    kprog = next(item for item in root if item['path'] == 'kprog')
    entries = read_json(API + '/git/trees/' + kprog['sha'])['tree']
    result = []
    for entry in entries:
        if entry['path'] == 'results':
            continue  # Upstream measurements are not dependencies of this tool.
        relative = 'kprog/' + entry['path']
        archive = entry['type'] == 'tree'
        url = ('https://codeload.github.com/' + REPOSITORY + '/tar.gz/' + entry['sha']
               if archive else RAW + '/' + relative)
        result.append(dict(path=relative, archive=archive, url=url))
    result.append(dict(path='LICENSE', archive=False, url=RAW + '/LICENSE'))
    # The simulator includes this public interface from its sibling directory.
    interface = 'kinsn/module/include/native_lab_input.h'
    result.append(dict(path=interface, archive=False, url=RAW + '/' + interface))
    # The unmodified encoder reads helper declarations even for MOV. Follow
    # the upstream gitlink rather than substituting this kernel's headers.
    vendor = next(item for item in root if item['path'] == 'vendor')
    dependencies = read_json(API + '/git/trees/' + vendor['sha'])['tree']
    libbpf = next(item for item in dependencies if item['path'] == 'libbpf')
    result.append(dict(path='vendor/libbpf', archive=True,
                       url='https://codeload.github.com/libbpf/libbpf/tar.gz/' + libbpf['sha']))
    return result


def encoder_module():
    path = PREFIX/'kprog/x86/micro-prog/generate_micro_sim_proofs.py'
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location('kprog_encoder', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def operation_inputs(tree, ranking, output, *, jobs, family=None):
    """Prepare a whole observed family for the unmodified kprog encoder.

    Translation is an intermediate result. No row claims verifier acceptance
    or ISA refinement, and no compiled unit or canonical package is written.
    """
    from tools.aot.elf import ELF
    from tools.aot.link import write_tiers
    from tools.aot.native_sequence import native_records
    encoder = encoder_module()
    inventory = json.loads((ranking/'inline-mc.json').read_text())
    ranks = list(csv.DictReader((ranking/'family-ranking.csv').open()))
    family = family or ranks[0]['family']
    selected = next(set(row['function_names']) for row in inventory['families']
                    if row['opcode'] == family)
    rows = [row for row in json.loads((tree/'units/compilation.json').read_text())
            if row['stage'] == 'compiled' and row['function'] in selected]
    output.mkdir(parents=True, exist_ok=True)

    def inspect(row):
        folder = output/str(row['id'])
        folder.mkdir(exist_ok=True)
        record_rows = []
        program = ELF(row['object'], machine=247, load_symbols=False)
        for offset, header, payload in native_records(program):
            native = folder/(str(offset)+'.o')
            native.write_bytes(payload)
            command = ['objdump', '-dr', '-j', '.text', '--insn-width=16', '-Mintel', str(native)]
            decoded = subprocess.run(command, capture_output=True, text=True)
            (folder/(str(offset)+'.asm')).write_text(decoded.stdout+decoded.stderr)
            instructions = encoder.parse_asm_text(decoded.stdout) if decoded.returncode == 0 else []
            emitted, errors = [], []
            if decoded.returncode or not instructions:
                errors.append('native disassembly unavailable')
            for instruction in instructions:
                try:
                    encoded = encoder.encode(instruction, {})
                    emitted.append(dict(instruction=asdict(instruction), encoded=asdict(encoded),
                                        statement=encoder.direct_step_statement(encoded)))
                except (ValueError, KeyError, NotImplementedError) as error:
                    errors.append(str(error))
            (folder/(str(offset)+'.json')).write_text(json.dumps(dict(
                command=command, instructions=emitted, errors=errors), indent=2)+'\n')
            record_rows.append(dict(id=row['id'], function=row['function'], offset=offset,
                                    object=row['object'], read_mask=header[11], write_mask=header[12],
                                    status='translation_unavailable' if errors else 'translated',
                                    reason='; '.join(errors), label='trusted'))
        return dict(id=row['id'], function=row['function'], family=family,
                    records=len(record_rows), translated=sum(r['status']=='translated' for r in record_rows),
                    label='trusted', reason=('kprog refinement and verifier load pending' if record_rows else
                                            'no native-sequence record in retained compiled unit')), record_rows

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(inspect, rows))
    definitions = [row for row, _ in results]
    records = [row for _, rows in results for row in rows]
    write_tiers(output/'definitions.csv', definitions,
                fieldnames=['id','function','family','records','translated','label','reason'])
    write_tiers(output/'records.csv', records,
                fieldnames=['id','function','offset','object','read_mask','write_mask','status','reason','label'])
    receipt = dict(family=family, definitions=len(definitions), records=len(records),
                   translations=dict(Counter(row['status'] for row in records)),
                   compiler_results=str(tree/'units/compilation.json'), kprog_commit=COMMIT,
                   scope='unmodified kprog translation of actual Source native records; no refinement or load verdict')
    (output/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(receipt), flush=True)


def install_one(entry, archives):
    target = PREFIX / entry['path']
    target.parent.mkdir(parents=True, exist_ok=True)
    if not entry['archive']:
        if not target.exists():
            with urllib.request.urlopen(entry['url']) as response, target.open('wb') as output:
                shutil.copyfileobj(response, output)
            target.chmod(0o444)
        return entry['path']
    archive_path = archives / (target.name + '.tar.gz')
    if not archive_path.exists():
        with urllib.request.urlopen(entry['url']) as response, archive_path.open('wb') as output:
            shutil.copyfileobj(response, output)
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path) as archive:
        def selected(member, destination):
            relative = Path(member.name).parts[1:]
            if not relative:
                return None
            member = copy.copy(member)
            member.name = str(Path(*relative))
            if (target / member.name).exists():
                return None
            return tarfile.data_filter(member, destination)
        archive.extractall(target, filter=selected)
    for path in target.rglob('*'):
        if path.is_file() and not path.is_symlink():
            path.chmod(0o555 if path.stat().st_mode & 0o111 else 0o444)
    return entry['path']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archives', type=Path,
                        help='retained download archives in the tree raw directory')
    parser.add_argument('--build-linker', action='store_true')
    parser.add_argument('--tree', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--operation-inputs', type=Path, help='ranked compiled Source report')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--family')
    parser.add_argument('--jobs', type=int, default=os.cpu_count() or 1)
    args = parser.parse_args()
    if args.operation_inputs:
        operation_inputs(args.tree, args.operation_inputs, args.output,
                         jobs=args.jobs, family=args.family)
        return
    if args.build_linker:
        if args.tree is None:
            parser.error('--build-linker requires --tree')
        manifest = PREFIX/'kprog/x86/native_lab/native_link/Cargo.toml'
        command = ['/usr/bin/cargo-1.85', 'build', '--manifest-path', str(manifest),
                   '--locked', '--release', '--jobs', str(os.cpu_count() or 1),
                   '--target-dir', str(args.tree/'build/tools/kprog')]
        print(json.dumps(dict(commit=COMMIT, command=command)), flush=True)
        if not args.dry_run:
            environment = dict(os.environ)
            environment.update(CARGO_HOME='/var/tmp/kops-cargo', RUSTC='/usr/bin/rustc-1.85')
            subprocess.run(command, env=environment, check=True)
        return
    if args.archives is None:
        parser.error('installation requires --archives')
    entries = sources()
    if args.dry_run:
        print(json.dumps(dict(commit=COMMIT, prefix=str(PREFIX), sources=entries), indent=2))
        return
    args.archives.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as workers:
        installed = list(workers.map(lambda entry: install_one(entry, args.archives), entries))
    print(json.dumps(dict(commit=COMMIT, prefix=str(PREFIX), installed=installed), indent=2))


if __name__ == '__main__':
    main()
