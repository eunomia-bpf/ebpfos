"""Resolve component imports with the existing checked LLVM linker.

This is component closure, not WK's independent own-body measurement. BPF joins
use completely admitted providers. Original-C joins recompile the whole graph;
both paths require a fresh complete load before entry preparation.
"""
import copy
import hashlib
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def admitted(row):
    verdict = row.get('verdict', {})
    return bool(row.get('ready') and verdict.get('admitted') and
                verdict.get('load_verification') == 'admitted')


def link_source_providers(wk, args, rows):
    """Retry refused graphs with actual C providers before BPF lowering.

    A callback-taking provider may compile only together with its real caller.
    These are source inputs, not admitted providers: the ordinary full compiler,
    field-authority extraction and complete load verifier still check each graph.
    One finite selected graph uses original sources and checked child joins,
    never another compilation retry's lowered IR.
    Admitted callers grow when a newly admitted provider can replace a native
    boundary. Failed growth keeps the admitted graph and records the attempted
    graph separately; refused callers keep their latest compiled diagnostic.
    """
    from runtime.source import compile_one, packed, verify
    providers = {}
    for row in rows:
        if row.get('source_provider') and not row.get('source_error'):
            providers.setdefault(row['function'], []).append(row)
    current = copy.copy(args)
    current.work = args.work / 'source-providers'
    current.out = args.out / 'source-providers'
    attempts = []
    candidates = []
    products = {}

    def compose(original, active=()):
        """Compose only this finite cut, checking leaves before their callers.

        Every join still uses the source/physical ABI comparer. In particular,
        do not pass an unchecked transitive module to LLVM's symbol coalescer.
        A cycle or failed child retains the earlier product and its diagnostic.
        """
        ident = original['id']
        if ident in active:
            attempts.append(dict(function=original['function'], stage='source-cycle',
                                 rc=1, cycle=[*active, ident]))
            return None
        if ident in products:
            return products[ident]
        work = current.work / 'join' / str(ident)
        out = current.out / 'join' / str(ident)
        work.mkdir(parents=True, exist_ok=True)
        out.mkdir(parents=True, exist_ok=True)
        unit = Path(original['source_provider'])
        command = ['llvm-nm-18', '--undefined-only', '--format=posix', str(unit)]
        result = subprocess.run(command, capture_output=True)
        packed(out / 'undefined.json.gz', dict(argv=command, rc=result.returncode,
            stdout=result.stdout.decode(errors='replace'), stderr=result.stderr.decode(errors='replace')))
        if result.returncode:
            attempts.append(dict(function=original['function'], stage='undefined', rc=result.returncode))
            products[ident] = None
            return None
        needed = sorted({line.split()[0] for line in result.stdout.decode().splitlines()
                         if line.split()} & (providers.keys() - {original['function']}))
        if not needed:
            products[ident] = (unit, [])
            return products[ident]
        dependencies = []
        transitive = set()
        for name in needed:
            for provider in providers[name]:
                product = compose(provider, (*active, ident))
                if product is None:
                    attempts.append(dict(function=original['function'], providers=needed,
                                         stage='source-dependency', rc=1, dependency=provider['id']))
                    products[ident] = None
                    return None
                dependencies.append(product[0])
                transitive.update(product[1])
        joined = work / 'component.bc'
        command = list(map(str, [args.runtime_tools / 'compiled-imports', '--source-closure', unit, joined,
                                *dependencies]))
        result = subprocess.run(command, capture_output=True,
            env=dict(os.environ, EBPFOS_TYPE_BTF=str(args.btf.resolve())))
        packed(out / 'source-imports.json.gz', dict(argv=command, rc=result.returncode,
            stdout=result.stdout.decode(errors='replace'), stderr=result.stderr.decode(errors='replace')))
        attempts.append(dict(function=original['function'], providers=needed,
                             stage='source-imports', rc=result.returncode))
        if result.returncode:
            products[ident] = None
            return None
        imports = sorted({line.split()[1] for line in result.stdout.decode().splitlines()
                          if line.startswith('compiled_import ')})
        products[ident] = (joined, sorted(set(imports) | transitive)) if imports else (unit, [])
        return products[ident]

    admitted_names = {row['function'] for row in rows if admitted(row)}
    for original in rows:
        if not original.get('source_provider') or original.get('source_error'):
            continue
        product = compose(original)
        if product is None or not product[1]:
            continue
        joined, imports = product
        if admitted(original) and not (set(imports) & admitted_names -
                                      set(original.get('component_imports', []))):
            continue
        row = copy.deepcopy(original)
        for key in ['verdict', 'terminal', 'object', 'fields', 'diagnostic', 'component_imports']:
            row.pop(key, None)
        row.update(source=str(joined), ready=False, source_component_imports=imports,
                   component_imports=imports)
        candidates.append(row)
    packed(current.out / 'attempts.json.gz', attempts)
    if not candidates:
        return rows
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        compiled = list(pool.map(lambda row: compile_one(wk, current, row), candidates))
    packed(current.out / 'compiled.json.gz', compiled)
    checked = verify(wk, current, compiled)
    packed(current.out / 'verified.json.gz', checked)
    prior = {row['id']: row for row in rows}
    updates = {row['id']: row for row in checked if row.get('ready') and
               (not admitted(prior[row['id']]) or admitted(row))}
    return [updates.get(row['id'], row) for row in rows]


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
