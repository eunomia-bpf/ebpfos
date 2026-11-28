"""Adapt retained Bazel actions to the existing component and native OverlayFS."""
import argparse,importlib,json,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
scan=importlib.import_module('experiments.usecases.component-composition.alternate').scan
commit='623fcce634'
def old(path):return subprocess.check_output(['git','show',commit+':'+path],cwd=ROOT).decode()
def replace(source,adapter):
 edits=[]
 for name,b,e in scan(adapter):
  matches=[x for x in scan(source)if x[0]==name]
  if len(matches)!=1:raise ValueError((name,len(matches)))
  _,start,end=matches[0];edits.append((start,end,adapter[b:e]))
 for start,end,value in sorted(edits,reverse=True):source=source[:start]+value+source[end:]
 return source
header=old('runner/include/namei_ext_harness.h').replace('#include <bpf/libbpf.h>','struct bpf_object;')
(a.out/'namei_ext_harness.h').write_text(header)
lib=old('runner/src/namei_ext_harness.c').replace('#include <bpf/bpf.h>','')
lib=replace(lib,(HERE/'component-adapter.c').read_text())
lib=lib.replace('int namei_ext_path_join(', '#include "component-api.h"\n\nint namei_ext_path_join(',1)
(a.out/'harness.c').write_text(lib);shutil.copy2(HERE/'component-api.h',a.out/'component-api.h')
source=old('experiments/build_action_sandboxing/namei_ext_build_action_rq2.c')
source=replace(source,(HERE/'overlay-adapter.c').read_text())
source=source.replace('"namei_ext"','"ebpfos"').replace('strcmp(condition, "sandboxfs")','strcmp(condition, "overlay")')
# Both conditions have no userspace filesystem daemon. Retained legacy fields
# are explicitly N/A, rather than attributing zero measured daemon resources.
_,b,e=next(x for x in scan(source)if x[0]=='emit_sample')
f=source[b:e]
import re
f=re.sub(r'(sandboxfs_[a-z_]+\\":)%llu',r'\1null',f)
f=f[:f.index('\n\t\tafter->user_ticks')]+'\n\t\texpected_hash_a, expected_hash_b,\n\t\tobserved_hash_a, observed_hash_b);\n\tfflush(out);\n}'
source=source[:b]+f+source[e:]
(a.out/'actions.c').write_text(source)
cmd=['cc','-O2','-I',str(a.out),'-o',str(a.out/'actions'),str(a.out/'actions.c'),str(a.out/'harness.c')]
(a.out/'compile.json').write_text(json.dumps(dict(argv=cmd,source_commit=commit,component_api_functions=[x[0]for x in scan((HERE/'component-adapter.c').read_text())],native_api_functions=[x[0]for x in scan((HERE/'overlay-adapter.c').read_text())],bazel_command_and_genrule_unchanged=True,native_baseline='declared-file hardlink manifest + OverlayFS + per-action mount namespace',legacy_daemon_fields='null/not_applicable',legacy_attachment='image-link owns actual publication and restore'),indent=2)+'\n')
subprocess.run(cmd,check=True)
