"""Replay recorded C++ source extraction against saved BTF; report only.

No source/IR text is parsed or generated here. The archived LLVM/libbpf C++
extractor produces the closure and fixture declarations for byte comparison.
"""
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
from canonical import digest

ROOT = Path(__file__).resolve().parents[2]


def compare_projection(recorded, rebuilt):
    results = {}
    for name in ('closure.bc', 'types.h', 'source-closure.tsv'):
        if recorded[name] != rebuilt[name]:
            raise ValueError('saved source BTF projection differs: '+name)
        results[name] = hashlib.sha256(rebuilt[name]).hexdigest()
    return results


def source_options(commands):
    """Keep the recorded selection, never replay writes to a producer's paths."""
    rows = [r['argv'] for r in commands if r['label'] == 'closure-and-types']
    if len(rows) != 1:
        raise ValueError('one recorded C++ closure-and-types command required')
    selection = []
    paths = set()
    args = iter(rows[0][1:])
    for arg in args:
        if arg in ('--root', '--type', '--enum'):
            selection.extend((arg, next(args)))
        elif arg in ('--retain-members', '--allow-root-inlining'):
            selection.append(arg)
        elif arg in ('--input', '--out', '--graph', '--btf', '--header'):
            next(args)
            paths.add(arg)
        else:
            raise ValueError('unsupported source extraction option: '+arg)
    if '--root' not in selection or paths != {'--input','--out','--graph','--btf','--header'}:
        raise ValueError('source roots and complete extraction paths required')
    return selection


def source_globals(commands):
    """Retain recorded source storage; never generate or invent its definition."""
    rows=[r['argv'] for r in commands if r['label']=='extract-source']
    if not rows:return []
    if len(rows)!=1:raise ValueError('one source extraction command required')
    return [word for word in rows[0][1:] if word.startswith('--glob=')]


def recheck(manifest, recorded, raw):
    raw = Path(raw); raw.mkdir(parents=True, exist_ok=True)
    for key in ('ir', 'btf'):
        if digest(Path(manifest[key])) != manifest[key+'_sha256']:
            raise ValueError('saved canonical '+key+' changed')
    recorded_commands = json.loads(recorded['commands.json'])
    options = source_options(recorded_commands)
    roots = [options[i+1] for i, word in enumerate(options) if word == '--root']
    source = raw/'closure_tool.cpp'; source.write_bytes(recorded['closure_tool.cpp'])
    flags = shlex.split(subprocess.check_output([
        'llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
        '--libs', 'core', 'irreader', 'bitwriter', 'transformutils', 'support'], text=True))
    commands = [
        ['clang++-18', '-O2', *flags, '-std=c++17', '-I', ROOT/'kernel/tools/lib',
         '-I', ROOT/'kernel/tools/include', source, manifest['libbpf_static'],
         '-lelf', '-lz', '-lzstd', '-o', raw/'closure-tool'],
        ['llvm-extract-18', '--recursive', *['--func='+name for name in roots],
         *source_globals(recorded_commands),
         manifest['ir'], '-o', raw/'extracted.bc'],
        [raw/'closure-tool', '--input', raw/'extracted.bc', *options,
         '--out', raw/'closure.bc', '--graph', raw/'source-closure.tsv',
         '--btf', manifest['btf'], '--header', raw/'types.h'],
    ]
    (raw/'commands.json').write_text(json.dumps(commands, default=str, indent=2)+'\n')
    for index, command in enumerate(commands):
        with (raw/f'command-{index}.log').open('w') as log:
            subprocess.run(list(map(str, command)), stdout=log, stderr=subprocess.STDOUT, check=True)
    rebuilt = {name:(raw/name).read_bytes() for name in ('closure.bc', 'types.h', 'source-closure.tsv')}
    hashes = compare_projection(recorded, rebuilt)
    result = {'source_ir_sha256':manifest['ir_sha256'], 'source_btf_sha256':manifest['btf_sha256'],
              'byte_identical_projections':hashes,
              'scope':'Only these selected source bodies and fixture declarations; the replaced ELF is not re-pinned.'}
    (raw/'comparison.json').write_text(json.dumps(result, indent=2)+'\n')
    return result
