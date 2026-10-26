"""Compare a source scheduler version using original public per-CPU storage."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

from runtime.link.api import Session
from runtime.link.pipeline import ROOT
from runtime.link.source_module import compile_units
from tools.kvm_guest import guest


def report(raw):
    def read(path):
        return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()

    def table(path):
        return list(csv.DictReader(io.StringIO(read(path))))

    native = raw/'native/native'; output = raw/'session/object-link'
    if read(native/'fair.rc').strip() != '0':
        raise ValueError('native fair workload failed')
    reference = table(native/'fair.csv'); observations = []
    expected = [(str(nice), str(cpu)) for cpu in range(4) for nice in [-5, 0, 5]]
    if [(row['nice'], row['cpu']) for row in reference] != expected:
        raise ValueError('incomplete native CPU and priority observations')
    for actor in ['original', 'selected', 'restored']:
        rows = table(output/(actor+'.csv'))
        if len(rows) != 12:
            raise ValueError('incomplete fair observations: '+actor)
        for row, original in zip(rows, reference):
            if bool(int(row['target'])) != (actor == 'selected'):
                raise ValueError('fair entry target differs: '+actor)
            if any(row[key] != original[key] for key in row if key not in ['method', 'target', 'rq', 'entity', 'exec_start', 'sum_exec_runtime']):
                raise ValueError('native fair accounting differs: '+actor)
            for key, value in dict(calls='64', errors='0', accounting_valid='64', original_rq='1', order='1', tables_unchanged='1').items():
                if row[key] != value:
                    raise ValueError('fair source state differs: '+actor+'/'+key)
            observations.append(dict(actor=actor, **row))
    # Each CPU keeps its original runqueue through the switch and restore.
    for cpu in range(4):
        if len({r['rq'] for r in observations if int(r['cpu']) == cpu}) != 1:
            raise ValueError('runqueue allocation changed')
    if len({r['rq'] for r in observations}) != 4:
        raise ValueError('CPU runqueues were aliased')
    events = [json.loads(line) for line in read(output/'object-session.jsonl').splitlines()]
    refused = [e for e in events if e['op'] == 'prepare_global' and e['errno']]
    if [(e['name'], e['errno']) for e in refused] != [('wrong', -95), ('abi', -91)] or any(e['kernel_publications'] for e in refused):
        raise ValueError('owner or prototype refusal differs')
    statuses = [e for e in events if e['op'] == 'status']
    if [e['code_units_alive'] for e in statuses] != [1, 0] or [e['controller_journal_open'] for e in statuses] != [True, False]:
        raise ValueError('journal or module lifetime differs')
    extract = raw/'extract'; extract.mkdir(exist_ok=True)
    for name, rows in [('fair', observations), ('native', reference), ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], code_units_alive=e.get('code_units_alive', ''), controller_journal_open=e.get('controller_journal_open', '')) for e in events])]:
        with (extract/(name+'.csv')).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    return dict(operations=len(events), observations=len(observations), cpus=4, explicit_method_calls=sum(int(r['calls']) for r in observations),
                replacement_calls=sum(int(r['calls']) for r in observations if int(r['target'])), native_observations=len(reference),
                native_calls=sum(int(r['calls']) for r in reference), executed_native_bodies=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'binding-optimized-ir', 'binding-elf', 'effects-reader', 'module', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--interface', choices=['library', 'command'], default='library')
    a = parser.parse_args(); work = a.work.resolve(); out = a.out.resolve()
    source = a.source.resolve(); build = a.build.resolve()
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)

    def run(label, command, cwd=None):
        command = list(map(str, command)); q = subprocess.run(command, cwd=cwd, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command, rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode:
            raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2500:])
        return q.stdout

    for path in [Path(__file__), *(ROOT/'tests/scheduler-views').iterdir()]:
        if path.is_file():
            (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    client = work/'fair-workload'; lifetime = work/'priority-workload'
    for name, destination in [('fair', client), ('priority', lifetime)]:
        run(name+'-build', ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', '-D__EXPORTED_HEADERS__', '-static', ROOT/'tests/scheduler-views'/(name+'.c'), '-o', destination])
    root = 'update_curr_fair'
    version = json.loads((a.module.parent/'versions.json').read_text())['versions'][0]
    unit, = [u for u in version['translation_units'] if any(e['source'] == root for e in u['entries'])]
    _, effects = compile_units(build=build, recipe=Path(unit['recipe']), units=[('unchanged', Path(unit['source_file']).read_text())], work=work, out=out, run=run)
    targets = {e['source']: e['target'] for e in version['entries']}

    def binding(target=None):
        return [dict(function=root, replacement=target or targets[root], source=str(effects[0]), source_function=root)]

    s = Session().baseline(root, effects[0]).execute(['/bin/busybox', 'insmod', '/rt_sched_private.ko'])
    s.execute(['/fair-workload', 'original'], stdout='/output/original.csv')
    s.link('wrong', binding(), backend='native', module='rt_sched_private', shared_object='rt_sched_class', expect_errno=-95)
    s.link('abi', binding(targets['get_rr_interval_fair']), backend='native', module='rt_sched_private', shared_object='fair_sched_class', expect_errno=-91)
    s.link('fair', binding(), backend='native', module='rt_sched_private', shared_object='fair_sched_class').status('fair').select('fair')
    s.execute(['/fair-workload', targets[root]], stdout='/output/selected.csv').execute(['/priority-workload', 'pinned'])
    s.unlink('fair').execute(['/fair-workload', 'original'], stdout='/output/restored.csv').execute(['/priority-workload', 'unload']).status('fair', release_wait_ms=5000)
    configuration = dict(sdk=source, libbpf=build/'tools/bpf/resolve_btfids/libbpf/libbpf.a', image=a.image.resolve(), binding_ir=a.binding_ir.resolve(),
                         binding_optimized_ir=a.binding_optimized_ir.resolve(), binding_elf=a.binding_elf.resolve(), effects_reader=a.effects_reader.resolve(),
                         differential_effects=True, mode='native-comparison', memory_mib=2048, timeout_seconds=600,
                         file=['fair-workload='+str(client), 'priority-workload='+str(lifetime), 'rt_sched_private.ko='+str(a.module.resolve())])
    if a.interface == 'library':
        s.run(work=work/'session', out=out/'session', **configuration)
    else:
        plan = s.write(work/'plan.json')
        command = ['python3', '-B', ROOT/'tools/rt.py', 'session', '--plan', plan, '--work', work/'session', '--out', out/'session']
        for key, value in configuration.items():
            if key == 'file':
                for item in value: command += ['--file', item]
            elif value is True: command += ['--'+key.replace('_', '-')]
            else: command += ['--'+key.replace('_', '-'), str(value)]
        run('command', command)
    native = out/'native'; native.mkdir(exist_ok=True)
    guest(work/'native', native, a.image.resolve(), {'fair-workload': client},
          '/fair-workload original > /output/fair.csv 2> /output/fair.log\necho $? > /output/fair.rc\n',
          'native', memory_mib=512, timeout_seconds=120)
    result = report(out); (out/'report.json').write_text(json.dumps(result, indent=2)+'\n'); print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
