#!/usr/bin/env python3
"""Replay one real unified unit; compare ELF code, not verifier admission."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'runtime'))
from unified_cohort import build_one


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('config', 'units', 'plugin', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--function', required=True)
    parser.add_argument('--reference-object', type=Path)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    # Accept a prepared post-fix recipe too: the control omits this one
    # standalone step, retaining every other producer invocation unchanged.
    config['steps'] = [step for step in config.get('steps', [])
                       if step['passes'] != 'ebpfos-component-subprograms,verify']
    with args.units.open() as stream:
        rows = [row for row in csv.DictReader(stream, delimiter='\t')
                if row['function'] == args.function]
    assert len(rows) == 1, 'one actual cached source unit'
    row = rows[0]
    original = Path(row['unit']).read_bytes()
    work, out = args.work.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    reports = {}
    for mode in ('baseline', 'finalized'):
        folder, result_dir = work / mode, out / mode
        (folder / 'objects').mkdir(parents=True, exist_ok=True)
        result_dir.mkdir(parents=True, exist_ok=True)
        recipe = json.loads(json.dumps(config))
        if mode == 'finalized':
            recipe['steps'].append({'stage': 'lower', 'plugins': [str(args.plugin.resolve())],
                                    'passes': 'ebpfos-component-subprograms,verify'})
        (result_dir / 'config.json').write_text(json.dumps(recipe, indent=2) + '\n')
        result = build_one(row, recipe, folder, result_dir)
        (result_dir / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        assert result['stage'] == 'built', result
        obj = Path(result['object'])
        command = ['llvm-readobj', '--elf-output-style=JSON', '--sections', '--symbols', str(obj)]
        elf = json.loads(subprocess.check_output(command, text=True))[0]
        functions = {entry['Symbol']['Name']['Name']: entry['Symbol']['Binding']['Name']
                     for entry in elf['Symbols'] if entry['Symbol']['Type']['Name'] == 'Function'}
        sections = {}
        for entry in elf['Sections']:
            section = entry['Section']
            if not any(flag['Name'] == 'SHF_EXECINSTR' for flag in section['Flags']['Flags']):
                continue
            dump = folder / ('dump-' + str(section['Index']))
            # Diagnostic section dump only; never reconstruct or edit the ELF.
            subprocess.run(['llvm-objcopy', '--dump-section', section['Name']['Name'] + '=' + str(dump),
                            str(obj)], check=True)
            sections[section['Name']['Name']] = hashlib.sha256(dump.read_bytes()).hexdigest()
            dump.unlink()
        reports[mode] = {'functions': functions, 'executable_sections_sha256': sections,
                         'elf_sha256': hashlib.sha256(obj.read_bytes()).hexdigest()}
        shutil.copy2(obj, out / (mode + '.o'))
    before, after = reports['baseline'], reports['finalized']
    assert before['executable_sections_sha256'] == after['executable_sections_sha256']
    added = set(after['functions']) - set(before['functions'])
    assert added and all(after['functions'][name] == 'Local' for name in added), added
    if args.reference_object:
        reports['reference_sha256'] = hashlib.sha256(args.reference_object.read_bytes()).hexdigest()
        assert reports['reference_sha256'] == before['elf_sha256'], 'baseline must reproduce the recorded object'
    assert Path(row['unit']).read_bytes() == original, 'cached source unchanged'
    reports['added_local_functions'] = sorted(added)
    reports['function'] = args.function
    reports['admitted'] = reports['running'] = None
    (out / 'binary-comparison.json').write_text(json.dumps(reports, indent=2) + '\n')
    (out / 'inventory.tsv').write_text('function\n' + args.function + '\n')
    print('LK_UNIFIED_SUBPROGRAMS_HOST_PASS ' + json.dumps({
        'function': args.function, 'added_local_functions': sorted(added),
        'executable_bytes_unchanged': True, 'cached_source_unchanged': True,
        'reference_reproduced': args.reference_object is not None,
        'admitted': None, 'running': None}), flush=True)


if __name__ == '__main__':
    main()
