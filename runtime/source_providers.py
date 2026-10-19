"""Resolve component imports with the existing checked LLVM linker.

This is component closure, not WK's independent own-body measurement. Every
provider has a complete admission on this run's image; every joined graph
returns through the ordinary load driver and verifier before entry preparation.
"""
import copy
import hashlib
import os
import subprocess
from pathlib import Path


def admitted(row):
    verdict = row.get('verdict', {})
    return bool(row.get('ready') and verdict.get('admitted') and
                verdict.get('load_verification') == 'admitted')


def link_verified_providers(wk, args, rows):
    from runtime.source import load_unit, packed, verify
    attempted = set()
    round_number = 0
    while True:
        providers = {row['function']: row for row in rows if admitted(row)}
        candidates = []
        round_number += 1
        work = args.work / 'providers' / str(round_number)
        out = args.out / 'providers' / str(round_number)
        for original in rows:
            if not original.get('ready'):
                continue
            row = copy.deepcopy(original)
            directory = work / 'compile' / str(row['id'])
            logs = out / 'compile' / str(row['id'])
            directory.mkdir(parents=True, exist_ok=True)
            logs.mkdir(parents=True, exist_ok=True)
            outputs = {}
            def command(label, argv):
                argv = list(map(str, argv))
                value = subprocess.run(argv, capture_output=True, env=dict(
                    os.environ, EBPFOS_TYPE_BTF=str(args.btf.resolve())))
                packed(logs / (label + '.json.gz'), dict(argv=argv,
                    rc=value.returncode, stdout=value.stdout.decode(errors='replace'),
                    stderr=value.stderr.decode(errors='replace')))
                if value.returncode:
                    row.update(ready=False, stage=label, diagnostic=(
                        value.stdout + value.stderr).decode(errors='replace'))
                    return False
                outputs[label] = value.stdout.decode()
                return True
            if not command('undefined', ['llvm-nm-18', '--undefined-only',
                                          '--format=posix', row['terminal']]):
                continue
            symbols = outputs['undefined']
            needed = sorted({line.split()[0] for line in symbols.splitlines()
                             if line.split()} & (providers.keys() - {row['function']}))
            if not needed:
                continue
            dependencies = [providers[name] for name in needed]
            fingerprint = (row['function'], hashlib.sha256(
                Path(row['terminal']).read_bytes()).hexdigest(), tuple(
                    (name, hashlib.sha256(Path(providers[name]['terminal']).read_bytes()).hexdigest())
                    for name in needed))
            if fingerprint in attempted:
                continue
            attempted.add(fingerprint)
            joined = directory / 'component.bc'
            if not command('compiled-imports', [args.runtime_tools / 'compiled-imports',
                '--replace-native', '--link', row['terminal'], joined,
                *[dependency['terminal'] for dependency in dependencies]]):
                packed(logs / 'refusal.json.gz', row)
                continue
            imports = {line.split()[1] for line in outputs['compiled-imports'].splitlines()
                       if line.startswith('compiled_import ')}
            if not imports:
                continue
            # Keep actual field owners, including those of previously linked
            # provider graphs. No owner is renamed to the caller, and no new
            # pointer/size contract is inferred by this orchestration.
            owners = set(row.get('component_imports', [])) | imports
            for dependency in dependencies:
                if dependency['function'] in imports:
                    owners.update(dependency.get('component_imports', []))
            row.update(ready=False, component_imports=sorted(owners))
            row = load_unit(args, row, Path(row['source']), joined, directory, logs,
                            command, [row['fields'], *[d['fields'] for d in dependencies
                                      if d['function'] in imports]])
            if row['ready']:
                candidates.append(row)
            else:
                packed(logs / 'refusal.json.gz', row)
        if not candidates:
            break
        current = copy.copy(args)
        current.work = work
        current.out = out
        current.work.mkdir(parents=True, exist_ok=True)
        current.out.mkdir(parents=True, exist_ok=True)
        checked = verify(wk, current, candidates)
        packed(out / 'verified.json.gz', checked)
        # A successful ABI join can expose a later verifier stop. Report that
        # actual graph, rather than leaving its old native-call refusal as the
        # apparent current blocker. An admitted caller still retains its old
        # version when a speculative joined graph fails.
        previous = {row['function'] for row in rows if admitted(row)}
        updates = {row['function']: row for row in checked
                   if admitted(row) or row['function'] not in previous}
        rows = [updates.get(row['function'], row) for row in rows]
        if not any(admitted(row) for row in checked):
            break
    return rows
