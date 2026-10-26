#!/usr/bin/env python3
"""Build ordinary native kfunc registration for emitted C field interfaces."""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[3]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['units','build','source','pahole','work','raw']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();work=a.work.resolve();raw=a.raw.resolve()
    if work.is_relative_to('/workspaces'):p.error('compiler scratch must be on node disk')
    work.mkdir(parents=True,exist_ok=True);raw.mkdir(parents=True,exist_ok=True)
    units=sorted(a.units.resolve().glob('*-native.bc'))
    if not units:raise ValueError('no generated C native interfaces')
    def run(label,argv):
        q=subprocess.run(list(map(str,argv)),capture_output=True)
        (raw/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=q.args,returncode=q.returncode,
            stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace'))).encode(),mtime=0))
        print(label,q.returncode,flush=True);q.check_returncode()
    # Names encode the owner field, physical register ABI and native target
    # attributes. Repeated entries implement that same interface, so ordinary
    # LLVM linking keeps one definition. No callback target list is involved.
    run('native-link',['llvm-link-18',units[0],*['--override='+str(unit)for unit in units[1:]],'-o',work/'native.bc'])
    entries=set()
    for unit in units:entries.update(Path(str(unit)+'.def').read_text().splitlines())
    (work/'scope-fields.def').write_text('\n'.join(sorted(entries))+'\n')
    shutil.copyfile(ROOT/'tools/componentizer/scope/field_registry.c',work/'registry.c')
    (work/'Makefile').write_text('obj-m += scope_fields.o\nscope_fields-y := registry.o dispatch.o\n')
    run('native-object',['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',work/'native.bc','-o',work/'dispatch.o'])
    run('module',['make','-s','-C',a.source.resolve(),'O='+str(a.build.resolve()),'LLVM=-18',
        'PAHOLE='+str(a.pahole.resolve()),'M='+str(work),'modules'])
    for name in ['scope_fields.ko','scope-fields.def','native.bc']:
        (raw/(name+'.gz')).write_bytes(gzip.compress((work/name).read_bytes(),mtime=0))
    summary=dict(native_units=len(units),declared_interfaces=len(entries),registered_interfaces=None,module_built=True,
        module_loaded=False,whole_image_admission_gain_measured=False)
    (raw/'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode(),mtime=0))
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
