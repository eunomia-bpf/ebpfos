"""Compare upstream scheduler record declarations under the frozen image config.

This compiles only a host-side record probe. It builds no kernel or component.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import difflib
import json
from pathlib import Path
import re
import subprocess
import sys
import urllib.request
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.native_set.compile_original_unit import frontend_command, without_source_declaration_plugin


def declaration(text, name):
    match = re.search(r'\bstruct '+name+r'\s*\{', text)
    begin = match.start()
    depth, end = 1, match.end()
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return text[begin:text.index(';', end)+1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tree', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--release', default='v7.2')
    p.add_argument('--prepare-only', action='store_true')
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    paths = ['kernel/sched/fair.c', 'kernel/sched/sched.h', 'include/linux/sched.h']
    def fetch(path):
        url = 'https://raw.githubusercontent.com/gregkh/linux/'+a.release+'/'+path
        dest = a.out/(path.replace('/', '--'))
        data = urllib.request.urlopen(url, timeout=40).read()
        dest.write_bytes(data)
        return path, data.decode(), url
    sources = list(ThreadPoolExecutor(3).map(fetch, paths))
    upstream = {path:text for path,text,_ in sources}
    record = dict(release=a.release, kernel=subprocess.check_output(
        ['git','-C',str(ROOT/'kernel'),'rev-parse','HEAD'],text=True).strip(),
        sources=[dict(path=path,url=url,bytes=len(text.encode()),
            changed=text!=(ROOT/'kernel'/path).read_text()) for path,text,url in sources])
    original = (ROOT/'kernel/kernel/sched/sched.h').read_text()
    changed = upstream['kernel/sched/sched.h']
    names = ['dl_rq', 'rq', 'cfs_rq', 'sched_class']
    diff = ''.join(''.join(difflib.unified_diff(declaration(original,n).splitlines(True),
        declaration(changed,n).splitlines(True),fromfile='image/'+n,tofile=a.release+'/'+n)) for n in names)
    (a.out/'declarations.patch').write_text(diff)
    record['sched_entity_declaration_equal'] = declaration((ROOT/'kernel/include/linux/sched.h').read_text(),
        'sched_entity') == declaration(upstream['include/linux/sched.h'],'sched_entity')
    # Isolate the upstream rq and nested dl_rq declaration changes. Other
    # nested dependencies use frozen types; this is a counterexample to
    # unchanged layout, not a full release ABI comparison. The upstream
    # headers are retained above and never installed into the image.
    probe = '#include "sched.h"\n'
    for n in ['dl_rq','rq']:
        text = declaration(changed,n)
        for old in ['dl_rq','rq']:
            text = re.sub(r'\bstruct '+old+r'\b', 'struct release_'+old, text)
        probe += text+'\n'
    probe += 'struct release_rq release_rq_probe;\nstruct rq image_rq_probe;\n'
    source = a.out/'layout.c'
    source.write_text(probe)
    obj = a.out/'layout.o'
    argv = without_source_declaration_plugin(frontend_command(a.tree/'build',
        Path('kernel/sched/.fair.o.cmd'),obj,source=source))
    argv = [x for x in argv if x != '-emit-llvm' and not x.startswith('-fpass-plugin=')]
    record.update(command=argv,guest=False,image_build=False,component_build=False)
    (a.out/'preparation.json').write_text(json.dumps(record,indent=2)+'\n')
    if a.prepare_only:
        print(json.dumps(dict(guest=False,prepared=True)));return
    proc = subprocess.run(argv,cwd=a.tree/'build',capture_output=True,text=True)
    (a.out/'compile.log').write_text(proc.stdout+proc.stderr)
    proc.check_returncode()
    def dump(item):
        label,path,typ,fmt = item
        cmd = ['pahole', '-F', fmt, '-C', typ, str(path)]
        q = subprocess.run(cmd,capture_output=True,text=True)
        (a.out/(label+'.txt')).write_text(q.stdout)
        (a.out/(label+'.stderr')).write_text(q.stderr)
        return dict(label=label,returncode=q.returncode,command=cmd)
    tasks = [('image-'+n,a.tree/'inputs/native.vmlinux',n,'btf') for n in ['rq','dl_rq','cfs_rq','sched_entity','sched_class']]
    tasks += [('probe-'+n,obj,n,'dwarf') for n in ['rq','dl_rq','release_rq','release_dl_rq']]
    record['dumps'] = list(ThreadPoolExecutor().map(dump,tasks))
    (a.out/'result.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(dict(release=a.release,compile_rc=proc.returncode,dumps=record['dumps'])))

if __name__ == '__main__':
    main()
