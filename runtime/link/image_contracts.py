"""Run shared compiler contract passes before component entry packaging.

All source and BTF transformations belong to the C++ compiler. This module
only supplies paths, keeps commands and collects its per-function scope records.
"""
import json
import os
from pathlib import Path
import subprocess


def prepare_component(source, out, index, recipe, *, environment=None):
    source, out = Path(source), Path(out)
    env = {**os.environ, **(environment or {})}
    for ordinal, command in enumerate(recipe['commands']):
        target = out/f'component-{index}.contracts-{ordinal}.bc'
        command = [str(arg).replace('{input}', str(source)).replace('{output}', str(target))
                   for arg in command]
        (out/f'component-{index}.contracts-{ordinal}.json').write_text(json.dumps(command)+'\n')
        with (out/f'component-{index}.contracts-{ordinal}.log').open('wb') as log:
            subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        source = target
    command = [recipe['scope_tool'], '--component-records', recipe['image_btf'], str(source)]
    (out/f'component-{index}.scopes-command.json').write_text(json.dumps(command)+'\n')
    with (out/f'component-{index}.scopes.jsonl').open('w') as log, \
         (out/f'component-{index}.scopes-command.log').open('wb') as errors:
        subprocess.run(command, env=env, stdout=log, stderr=errors, check=True)
    records = [json.loads(line) for line in (out/f'component-{index}.scopes.jsonl').read_text().splitlines()]
    return source, {record['function']: record for record in records}
