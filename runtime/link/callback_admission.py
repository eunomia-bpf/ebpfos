"""Measure direct and root-scoped checked admission at a real object binding."""
import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from runtime.link.pipeline import ROOT
from runtime.link.source_module import compile_callbacks


def summarize(directory, mode, function):
    sys.path.insert(0, str(ROOT/'tools/eval/whole_image'))
    from verifier_diagnostics import verifier_failure, classify
    from subprograms import SUCCESS, source_name
    logs = sorted((directory/'object-link').glob('verifier-*.log.gz'))
    session = directory/'object-link/object-session.jsonl.gz'
    commands = [json.loads(line) for line in gzip.decompress(session.read_bytes()).decode().splitlines()]
    prepared = next(row for row in commands if row['op'] == 'prepare')
    transcript = '\n'.join(gzip.decompress(path.read_bytes()).decode() for path in logs)
    controller = gzip.decompress((directory/'object-link/controller.log.gz').read_bytes()).decode()
    rejected = bool(re.search(r'prog.*(?:BPF program load failed|failed to load|BPF_PROG_LOAD)', controller, re.I))
    if prepared['errno'] and prepared['reason'] == 'replacement_load_refused':
        message, instruction = verifier_failure(transcript or controller)
    else:
        message, instruction = (prepared['reason'], None) if prepared['errno'] else ('', None)
    global_verified = any(source_name(match[2]) == function for match in SUCCESS.finditer(transcript))
    statistics = re.search(r'processed (\d+) insns \(limit (\d+)\)', transcript)
    return dict(mode=mode, function=function,
                verification='verifier_failure' if rejected else 'admitted' if global_verified else 'object_binding',
                stock_verifier_attempted=int(rejected or global_verified or statistics is not None),
                global_verified=int(global_verified), published=prepared['kernel_publications'],
                errno=prepared['errno'], message=message, instruction=instruction,
                processed_instructions=int(statistics[1]) if statistics else '',
                instruction_limit=int(statistics[2]) if statistics else '',
                failure_class=classify(message) if message else '',
                source_allowed=int(prepared['reason'] == 'replacement_load_refused' or bool(prepared['kernel_publications'])),
                raw=str(directory.relative_to(ROOT) if directory.is_relative_to(ROOT) else directory))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'driver', 'btf', 'null-pass', 'kop-pass', 'sdk', 'libbpf', 'image', 'work', 'out', 'report']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--effects-reader',type=Path,help='retained shared U reader for proposal and binding checks')
    parser.add_argument('--native-entry-contracts',action='store_true',help='use the shared complete-layout check and live typed file input')
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    temporary = work/'tmp'; temporary.mkdir(exist_ok=True)
    os.environ['TMPDIR'] = str(temporary)
    os.environ['EBPFOS_EFFECTS_CACHE'] = str(work/'effects-cache')
    for name in ['driver', 'btf', 'null_pass', 'kop_pass', 'image']+(['effects_reader'] if args.effects_reader else []):
        source = getattr(args, name).resolve()
        if source.suffix == '.gz':
            restored = work/name
            restored.write_bytes(gzip.decompress(source.read_bytes())); restored.chmod(0o755)
            setattr(args, name, restored)
        if name in ['null_pass', 'kop_pass']:
            (out/(name+'.so.gz')).write_bytes(gzip.compress(getattr(args, name).read_bytes()))
    function = config['function']
    # Reuse the compiler's pass-name validation and changed-root scope.
    from runtime.link.source_checks import checked_stages, needs_checked_retry
    scope = checked_stages([], 'checked', function)[0][2].removesuffix(',verify')
    def run(label, argv, cwd=None, required=True):
        argv = list(map(str, argv))
        result = subprocess.run(argv, cwd=cwd, capture_output=True,
            env=dict(os.environ, EBPFOS_TYPE_BTF=str(args.btf.resolve())))
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv, rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
        if required: result.check_returncode()
        return result.stdout
    inputs = {}
    for name in ['original', 'candidate']:
        source = Path(config[name]).resolve()
        contents = gzip.decompress(source.read_bytes()) if source.suffix == '.gz' else source.read_bytes()
        inputs[name] = work/(name+'.bc'); inputs[name].write_bytes(contents)
        (out/(name+'.bc.gz')).write_bytes(gzip.compress(contents))
    identities = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in inputs.items()}
    for name in ['driver', 'btf', 'null_pass', 'kop_pass', 'image']+(['effects_reader'] if args.effects_reader else []):
        identities[name] = hashlib.sha256(getattr(args, name).read_bytes()).hexdigest()
    (out/'inputs.json.gz').write_bytes(gzip.compress(json.dumps(identities).encode()))
    (out/'config.json.gz').write_bytes(gzip.compress(args.config.read_bytes()))
    (out/'runtime-callback_admission.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    (out/'runtime-source_module.py.gz').write_bytes(gzip.compress((ROOT/'runtime/link/source_module.py').read_bytes()))
    rows = []
    for mode in ['direct', 'checked']:
        stage = work/mode; stage.mkdir(exist_ok=True)
        raw = out/mode; raw.mkdir(exist_ok=True)
        source = inputs['candidate']
        if mode == 'checked':
            source = stage/'candidate.bc'
            run('checked-guards', ['opt-18', '-load-pass-plugin', args.kop_pass.resolve(),
                '-load-pass-plugin', args.null_pass.resolve(),
                '-passes=ebpfos-koperation-bindings,'+scope+',ebpfos-checked-null-uses,verify', inputs['candidate'], '-o', source])
            (raw/'candidate.checked.bc.gz').write_bytes(gzip.compress(source.read_bytes()))
        try:
            objects = compile_callbacks(effects=[source], root=function, driver=args.driver.resolve(),
                btf=args.btf.resolve(), work=stage, out=raw,
                **(dict(entry_section='iter/task_file',native_file_input=True,native_entry_contracts=True)
                   if args.native_entry_contracts else {}),
                run=lambda label, argv, cwd=None: run(mode+'-'+label, argv, cwd))
        except subprocess.CalledProcessError as error:
            message=error.stderr.decode(errors='replace').strip()
            receipt=dict(mode=mode,function=function,verification='compiler_failure',stock_verifier_attempted=0,
                global_verified=0,published=0,errno='',message=message,instruction='',processed_instructions='',
                instruction_limit='',failure_class='entry_generation'if'--native-entry-contracts'in error.cmd else'compile',
                source_allowed='',raw=str(raw),compiler_returncode=error.returncode,kvm_runs=0,
                native_entry_contracts=int(args.native_entry_contracts))
            (raw/'compiler-failure.json.gz').write_bytes(gzip.compress(json.dumps(dict(receipt,argv=list(map(str,error.cmd)))).encode()))
            rows.append(receipt);break
        plan = stage/'plan.json'
        plan.write_text(json.dumps(dict(commands=[dict(op='baseline', function=function, source=str(inputs['original'])),
            dict(op='prepare', name='candidate', bindings=[dict(function=function, source_function=function,
                 source=str(inputs['candidate']), **objects[0])])]), indent=2)+'\n')
        run(mode+'-object-link', [sys.executable, ROOT/'tools/rt.py', 'object-link', '--mode', 'verified-comparison',
            '--plan', plan, '--sdk', args.sdk.resolve(), '--libbpf', args.libbpf.resolve(), '--image', args.image.resolve(),
            '--work', stage/'link', '--out', raw]+(['--effects-reader',args.effects_reader.resolve()] if args.effects_reader else []), required=False)
        rows.append(summarize(raw, mode, function))
        rows[-1].update(kvm_runs=1,native_entry_contracts=int(args.native_entry_contracts))
        # No fallback compilation unless the direct arm actually reached and
        # failed stock verification. Binding-only failures need no guards.
        if mode == 'direct' and not needs_checked_retry(dict(ready=True, verdict=rows[-1])): break
    args.report.mkdir(parents=True, exist_ok=True)
    with (args.report/'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for row in rows for k in row)), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    outcomes = '; '.join(row['mode']+': '+(row['message'] or 'published') for row in rows)
    (args.report/'analysis.md').write_text(f'File-object admission of the source-contained {function} policy uses retained source IR and the shared compiler. {outcomes}. '
        f'{sum(row["kvm_runs"] for row in rows)} KVM boots; {sum(row["published"] for row in rows)} publications. Checks apply only to the changed function; no workload, protected admission or guard-fault rollback follows from refused compilation or loads. '
        f'Raw `{args.out}`; [CSV](results.csv).\n')
    print(json.dumps(rows))


if __name__ == '__main__': main()
