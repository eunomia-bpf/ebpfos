"""Invoke the measured C++ argument rules without generating source code."""
import json
from pathlib import Path


def prepare_arguments(option, source, image_btf, tool, out, command):
    if option not in ('A', 'B'):
        raise ValueError('argument preparation requires A or B')
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    target = out/(option+'-source.bc')
    report = out/(option+'.jsonl')
    target.unlink(missing_ok=True)
    report.unlink(missing_ok=True)
    output = command('verifier-scope-'+option,
                     [tool, '--image', image_btf, source, option, target])
    records = [json.loads(line) for line in output.splitlines()]
    if not target.is_file():
        raise FileNotFoundError(target)
    report.write_text(output)
    return dict(source=target, report=report, options=[option], functions=len(records),
                changed_functions=sum(bool(r.get('changed_arguments')) for r in records),
                changed_arguments=sum(r.get('changed_arguments', 0) for r in records))
