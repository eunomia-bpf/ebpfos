"""Load one A object alone, with and without DWARF, to find why the guest
kernel saw a program without BTF (check_pseudo_btf_id NULL btf in the tree's
first A run). Usage: python3 -m experiments.edit-loop... see main()."""
import gzip
import json
import shutil
import subprocess
import sys
from pathlib import Path

TREE = Path(sys.argv[1])
OBJECT = sys.argv[2]            # plan object label, e.g. object-1183.o
OUT = Path(sys.argv[3])
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

inputs = TREE/'inputs'
files = json.loads((inputs/'prepared/export/files.json').read_text())
plan = Path(files['image.tsv']).read_text().splitlines()
line = next(l for l in plan if l.startswith(OBJECT+'\t')).split('\t')
unit = Path(files[OBJECT]).parent
shutil.rmtree(OUT, ignore_errors=True)
OUT.mkdir(parents=True)

import runtime.link.pipeline as pipeline
from tools.aot.prepare_image_inputs import prepare_entry

real_emit = pipeline.emit
results = {}
for variant in ('stripped', 'dwarf'):
    work = OUT/variant
    shutil.copytree(unit, work/unit.name, symlinks=True)
    obj = work/unit.name/'program.o'
    if variant == 'dwarf':
        def emit(*args, **kwargs):
            kwargs['strip_debug'] = False
            return real_emit(*args, **kwargs)
        pipeline.emit = emit
        entry = prepare_entry(dict(object=str(obj)), {}, codegen=TREE/'compiler/bpf-codegen')
        pipeline.emit = real_emit
    else:
        entry = dict(object=str(obj))
        if (work/unit.name/'constants.o').is_file():
            entry['constant_pool'] = str(work/unit.name/'constants.o')
    image = work/'image.tsv'
    image.write_text('\t'.join(['object-0.o', *line[1:4], 'frames-0.tsv', *line[5:]])+'\n')
    local = {'object-0.o': str(obj), 'frames-0.tsv': files[line[4]], 'image.tsv': str(image)}
    if 'field-authority.tsv' in files:
        local['field-authority.tsv'] = files['field-authority.tsv']
    (work/'files.json').write_text(json.dumps(local, indent=2)+'\n')
    command = [sys.executable, '-m', 'tools.aot.export', '--files', str(work/'files.json'),
               '--driver', str(inputs/'exporter/image_export'), '--kernel-image', str(inputs/'native.bzImage'),
               '--run', str(work/'run'), '--output', str(work/'out'), '--native', str(inputs/'native.o'),
               '--objtool', str(TREE/'build/tools/objtool/objtool'), '--config', str(TREE/'kernel.config'),
               '--source-config', str(TREE/'kernel.config'), '--memory-mib', '2048', '--timeout-seconds', '300']
    if entry.get('constant_pool'):
        (work/'pools.json').write_text(json.dumps({'entry-0': entry['constant_pool']})+'\n')
        command += ['--constant-pools', str(work/'pools.json')]
    sections = subprocess.check_output(['readelf', '-S', '-W', str(obj)], text=True)
    rc = subprocess.run(command, cwd=ROOT, stdout=open(work/'export.log', 'w'), stderr=subprocess.STDOUT).returncode
    raw = work/'run/run'
    stderr = gzip.decompress((raw/'export.stderr.gz').read_bytes()).decode(errors='replace')[-3000:] \
        if (raw/'export.stderr.gz').is_file() else ''
    loads = gzip.decompress((raw/'objects/loads.csv.gz').read_bytes()).decode()[:600] \
        if (raw/'objects/loads.csv.gz').is_file() else ''
    results[variant] = dict(rc=rc, has_btf='.BTF ' in sections, has_dwarf='.debug_info' in sections,
                            libbpf_stderr=stderr, loads=loads)
(OUT/'result.json').write_text(json.dumps(results, indent=2)+'\n')
print(json.dumps({k: {n: (v if n != 'libbpf_stderr' else v[-400:]) for n, v in r.items()} for k, r in results.items()}, indent=1))
