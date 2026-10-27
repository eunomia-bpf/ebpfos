"""Recover inliner input modules from retained successful optimizer commands."""
import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path
import shlex

from runtime.link.link_units import read


def record_inputs(records, logs, selected):
    selected = {Path(path).resolve() for path in selected}
    modules = defaultdict(set)
    for log in logs:
        data = Path(log).read_bytes()
        if str(log).endswith('.gz'):
            data = gzip.decompress(data)
        try:
            execution = json.loads(data.split(b'\n', 1)[0])
        except (ValueError, UnicodeDecodeError):
            continue
        if not isinstance(execution, dict):
            continue
        command = execution.get('argv', [])
        if execution.get('rc') != 0 or not command:
            continue
        pairs = []
        if Path(command[0]).name.startswith('opt-'):
            outputs = [word.split('=', 1)[1] for word in command
                       if word.startswith('-pass-remarks-output=')]
            inputs = [word for index, word in enumerate(command[1:], 1)
                      if not word.startswith('-') and Path(word).suffix in ('.bc', '.ll')
                      and command[index-1] != '-o']
            if len(outputs) == 1 and len(inputs) == 1:
                pairs.append((outputs[0], inputs[0]))
        elif (Path(command[0]).name.startswith('clang') and '-v' in command
              and '-###' not in command and '-save-temps=obj' in command):
            # A successful verbose driver records the jobs it actually ran.
            # Its saved preoptimization bitcode is the input of the IR-to-asm
            # job; the C preprocessing job is not an optimizer input.
            for line in data.split(b'\n')[1:]:
                try:
                    job = shlex.split(line.decode())
                except (ValueError, UnicodeDecodeError):
                    continue
                if (not job or not Path(job[0]).name.startswith('clang') or
                        '-cc1' not in job or '-x' not in job or
                        job[job.index('-x')+1:job.index('-x')+2] != ['ir'] or
                        not any(flag in job for flag in ['-S', '-emit-obj']) or
                        '-opt-record-file' not in job or Path(job[-1]).suffix not in ('.bc', '.ll')):
                    continue
                index = job.index('-opt-record-file')
                if index+1 < len(job):
                    pairs.append((job[index+1], job[-1]))
        for output, source in pairs:
            record, module = Path(output), Path(source)
            # Old records without their execution directory cannot establish
            # an absolute input. Keep the conservative ordinary reader path.
            if not record.is_absolute() or not module.is_absolute():
                continue
            if record.resolve() not in selected or not record.is_file() or not module.is_file():
                continue
            modules[record.read_bytes()].add(str(module.resolve()))
    # Metadata-only image links copy records and change their filenames.
    # Match complete bytes. If two compiler outputs are indistinguishable,
    # retain both inputs; the C++ reader must keep ambiguous declarations.
    return [dict(record=str(Path(record).resolve()), input=module)
            for record in records
            for module in sorted(modules[Path(record).read_bytes()])]


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-context', type=Path, required=True)
    parser.add_argument('--record-directory', type=Path, required=True)
    parser.add_argument('--log-directory', type=Path, action='append', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(arguments)
    records = sorted(args.record_directory.rglob('*.yaml'))
    logs = sorted({path for directory in args.log_directory
                   for path in directory.rglob('*.log.gz')})
    context = read(args.source_context)
    rows = record_inputs(records, logs, context['inlining_records'])
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/'inputs.json').write_text(json.dumps(rows, indent=2)+'\n')
    summary = dict(records=len(records), associated_records=len({r['record'] for r in rows}),
                   input_modules=len({r['input'] for r in rows}), associations=len(rows))
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
