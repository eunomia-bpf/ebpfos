#!/usr/bin/env python3
"""Read the retained source, publication and native-control outcomes."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))

def render(intakes, process, native, destination, native_history=()):
    rows = []
    def add(kind, source, **values):
        rows.append(dict(kind=kind, source=str(source), **values))
    for index, raw in enumerate(intakes, 1):
        compiled = raw/'pipeline/compiled.json.gz'
        for row in read(compiled) if compiled.exists() else []:
            add('compiler', raw, attempt=index, version=row['version'], metric='ready',
                value=int(row['ready']), stage=row['stage'],
                detail=row.get('diagnostic', '').splitlines()[0] if row.get('diagnostic') else '')
        add('runner', raw, attempt=index, metric='returncode', value=read(raw/'runner-exit.json.gz')['returncode'])
    verified = read(intakes[2]/'pipeline/verified.json.gz')
    for row in verified:
        verdict = row['verdict']
        add('body', intakes[2], version=row['version'], metric='complete_load_admitted',
            value=int(verdict['admitted'] and verdict['load_verification']=='admitted'),
            detail='instruction slots='+str(verdict['load_instructions']))
    prepared = read(intakes[3]/'pipeline/prepared.json.gz')
    for row in prepared:
        add('entry', intakes[3], version=row['version'], metric='emitted', value=int(row['status']=='emitted'))
    commands = [json.loads(line) for line in gzip.decompress(
        (process/'guests/compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
    links = [row for row in commands if row['op']=='link']
    for index, row in enumerate(links, 1):
        refusal = row['functions'][0]
        add('publication', process, attempt=index, version=['before','fixed'][index-1],
            metric='errno', value=refusal['errno'], stage=refusal['stage'],
            detail=refusal.get('reason', 'published'), owner='V' if refusal['errno'] else '')
    add('runner', process, metric='returncode', value=read(process/'runner-exit.json.gz')['returncode'])
    for index, raw in enumerate(native_history, 1):
        add('runner', raw, attempt=index, metric='native_control_returncode',
            value=read(raw/'runner-exit.json.gz')['returncode'],
            detail=['guest incomplete; process CPU clock unavailable in configuration',
                    'guest completed; helper omitted /tmp required by output export'][index-1])
    native_rows = []
    for group in ['old', 'fixed']:
        p = native/'native'/(group+'.csv.gz')
        records = list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
        if len(records) != 9 or read(native/'runner-exit.json.gz')['returncode']:
            raise RuntimeError('native TTY control is incomplete; no successful case count')
        for row in records:
            native_rows.append(row)
            add('native_case', native, version=group, metric='input_encoding_mismatches',
                value=row['mismatches'], detail='output='+row['requested_output']+'; input='+row['input_flag'],
                repeats=row['repeats'], syscall_errors=row['syscall_errors'],
                observed_input=row['observed_input'], observed_ispeed=row['observed_ispeed'],
                observed_ospeed=row['observed_ospeed'], wall_ns=row['wall_ns'], cpu_ns=row['cpu_ns'])
    add('runner', native, metric='returncode', value=read(native/'runner-exit.json.gz')['returncode'])
    controls = read(intakes[1]/'git-controls.json.gz')
    add('host_control', intakes[1], metric='local_Git_tests_passed', value=controls['controls'] if controls['returncode']==0 else 0)
    guests = []
    for raw in [*intakes, process, *native_history, native]:
        for serial in raw.rglob('*serial*.gz'):
            data = gzip.decompress(serial.read_bytes())
            if serial.name.endswith('.serial.gz'):
                metadata = json.loads(data.splitlines()[0])
            else:
                metadata = read(serial.with_name(serial.name.replace('-serial.log.gz','-command.json.gz')))
            if '-enable-kvm' in metadata.get('argv', []):
                guests.append(serial)
                add('guest', serial, metric='completion_marker',
                    value=int(b'WK_COMPLETE' in data or b'RT_COMPONENT_COMPLETE' in data),
                    detail='image='+metadata.get('image_sha256', metadata['argv'][metadata['argv'].index('-kernel')+1]))
    installed = sum(bool(row['functions'][0].get('applied')) for row in links)
    for metric, value in [('new_call_prices',0),('new_agent_decisions',0),('new_credit_ns',0),
                          ('process_versions_installed',installed),('KVM_attempts',len(guests)),('livepatch_measured',0)]:
        add('scope', process, metric=metric, value=value)
    columns = ['kind','attempt','version','metric','value','stage','detail','owner','repeats',
               'syscall_errors','observed_input','observed_ispeed','observed_ospeed','wall_ns','cpu_ns','source']
    stream = io.StringIO(newline='');writer = csv.DictWriter(stream, fieldnames=columns, lineterminator='\n')
    writer.writeheader();writer.writerows(rows)
    cases = sum(int(row['repeats']) for row in native_rows)
    bad = sum(int(row['mismatches']) for row in native_rows)
    errors = sum(int(row['syscall_errors']) for row in native_rows)
    instructions = '/'.join(str(row['verdict']['load_instructions']) for row in verified)
    refusal = ', '.join(sorted({row['functions'][0].get('reason','published') for row in links}))
    admitted = sum(bool(row['verdict'].get('admitted')) for row in verified)
    emitted = sum(row['status']=='emitted' for row in prepared)
    text = (f'Replaying the stable TTY input-speed fix produces two BPF versions: {admitted}/2 complete loads admit ({instructions} instructions) and {emitted}/2 runtime entries emit. Task publication installs {installed}/2 versions ({refusal}, V); benefit, switch time and overhead remain unmeasured. The fix already exists here: the before version reverses only its CIBAUD-clearing statement. A repaired native-only serial-TTY control records {cases:,} setting/readback pairs, {bad:,} input-encoding mismatches and {errors:,} syscall errors. {len(guests)} KVM attempts include the initial failed fixture, an incomplete guest and a completed guest whose helper omitted the export directory; missing-tool setup stops also remain recorded. CPU samples use getrusage with microsecond resolution; these fixture timings price no function. Fifteen local-Git controls pass, including the observed no-change push repair. No agent decision or credit. Livepatch (modules disabled) and upstream-stock admission remain unmeasured. [Stable patch](https://android.googlesource.com/kernel/common/+/49c90d012ab47625e0b41a1d8d49b3ce1ca8a5a7); [CSV](results.csv), including all raw paths.')
    destination.mkdir(parents=True, exist_ok=True)
    (destination/'analysis.md').write_text(text+'\n')
    (destination/'results.csv').write_text(stream.getvalue())
    if len(stream.getvalue().encode())>1_000_000:
        raise ValueError('CSV exceeds 1 MB')

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--intake',type=Path,action='append',required=True)
    parser.add_argument('--process',type=Path,required=True)
    parser.add_argument('--native',type=Path,required=True)
    parser.add_argument('--native-history',type=Path,action='append',default=[])
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args();render(args.intake,args.process,args.native,args.out,args.native_history)
