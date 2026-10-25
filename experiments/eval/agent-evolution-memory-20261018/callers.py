"""Compose both real VMA callers with the retained original/policy providers."""
from datetime import datetime, timezone
from pathlib import Path
import gzip
import hashlib
import json
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from runtime.measure.measurement import table


def main():
    state = json.loads((ROOT/'.build/wk-whole-kernel/agent-evolution-memory-current.json').read_text())
    parent = Path(state['raw'])
    raw = parent/'caller-composition'
    raw.mkdir()  # preserve every real attempt
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    work = ROOT/'.build/wk-whole-kernel'/('wk-memory-callers-'+stamp)
    work.mkdir()
    out = HERE/'callers'
    out.mkdir(exist_ok=True)
    (out/'analysis.md').write_text(
        '# Real caller composition for the memory-policy loop\n\n'
        'Raw: `'+str(raw.relative_to(ROOT))+'/`. The two original VMA callers '
        'are compiled with the actual original and cap64 policy providers through '
        'the shared checked compiled-import interface. No placeholder, private '
        'linker, verifier change or canonical copy. Preparation is in progress; '
        'no new admission, link or per-process deployment is claimed.\n')
    (raw/'reader-source.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    commands = []
    with zipfile.ZipFile(parent/'derived-inputs.zip') as archive:
        for name in archive.namelist():
            if name.startswith(('runtime-tools/', 'runtime/')) or name == 'observer.o':
                target = work/name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(name))
                target.chmod(0o755)
        for variant, prefix in [('original', 'prepared-v0'), ('policy64', 'round2/prepared')]:
            provider = work/variant/'provider'
            provider.mkdir(parents=True)
            for name in ['component-final.bc', 'component.o', 'fields.tsv']:
                (provider/name).write_bytes(archive.read(prefix+'/12399/component/'+name))
            records = [dict(function='is_mergeable_anon_vma', status='compiled',
                            object=str(provider/'component.o'), fields=str(provider/'fields.tsv'))]
            (work/variant/'providers.json.gz').write_bytes(gzip.compress(json.dumps(records).encode(),mtime=0))
    current = ROOT/'results/wk-open-image-20261018T152115Z'
    rows = []
    for number, name in [(12391, 'can_vma_merge_left'), (12392, 'can_vma_merge_right')]:
        source = gzip.decompress((current/'units'/f'{number}.bc.gz').read_bytes())
        (work/f'{number}.bc').write_bytes(source)
        rows.append(dict(id=number, function=name, module='mm', status='retained',
                         ir_sha256=hashlib.sha256(source).hexdigest()))
    (work/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode(),mtime=0))
    previous = json.loads(gzip.decompress((parent/'prepare-v0.json.gz').read_bytes()).split(b'\n',1)[0])['argv']
    results = []
    for variant in ['original', 'policy64']:
        argv = list(previous)
        for flag, value in [('--manifest',work/'manifest.json.gz'),('--units',work),
                            ('--tools',work/'runtime-tools'),('--compiled-imports',work/'runtime-tools/compiled-imports'),
                            ('--register-entry',work/'runtime-tools/register-entry-tested'),
                            ('--work',work/variant/'prepared'),('--out',raw/variant)]:
            argv[argv.index(flag)+1] = str(value)
        argv += ['--provider-manifest',str(work/variant/'providers.json.gz')]
        begin = time.monotonic_ns()
        process = subprocess.run(argv, cwd=ROOT, capture_output=True)
        elapsed = time.monotonic_ns()-begin
        receipt = dict(variant=variant, argv=argv, rc=process.returncode, elapsed_ns=elapsed)
        (raw/(variant+'-command.json.gz')).write_bytes(gzip.compress(
            json.dumps(receipt).encode()+b'\n'+process.stdout+process.stderr,mtime=0))
        commands.append(dict(variant=variant,rc=process.returncode,elapsed_ns=elapsed,
                             source_roots=2,real_compiled_providers=1))
        path = work/variant/'prepared/functions.json'
        if path.exists():
            for item in json.loads(path.read_text()):
                results.append(dict(variant=variant,function=item['function'],
                                    status=item['status'],stage=item.get('stage','emitted'),
                                    reason=item.get('reason',''),
                                    diagnostic=json.dumps(item.get('diagnostic',{}),sort_keys=True),
                                    own_body_admission='not measured',closure_complete='not established',
                                    linked=0,source='original retained source with actual compiled provider'))
        else:
            raise RuntimeError('shared command failed before per-function report: '+str(raw))
    table(out,'preparation',results)
    table(out,'commands',commands)
    receipt = dict(raw=str(raw),build=str(work),compiler_revision='95c4f4e871d4d367fbe94ce23d12458c02292843',
                   KVM_calls=0,phase='prepared; actual KVM admission/link still required')
    (ROOT/'.build/wk-whole-kernel/memory-callers-current.json').write_text(json.dumps(receipt))
    (raw/'state.json.gz').write_bytes(gzip.compress(json.dumps(receipt).encode(),mtime=0))
    print(json.dumps(dict(**receipt,results=results)),flush=True)


if __name__ == '__main__':
    main()
