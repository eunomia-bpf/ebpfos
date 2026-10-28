from tests.compiler.run_case import helper_command
#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run the real address inference through the retained image encoder."""
import argparse,gzip,importlib.util,json,subprocess,sys
from pathlib import Path

def main():
 p=argparse.ArgumentParser(__doc__)
 for name in ['tool','encoder','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);commands=[];here=Path(__file__).resolve().parent
 spec=importlib.util.spec_from_file_location('relink',here/'relink_registered_image.py');relink=importlib.util.module_from_spec(spec);spec.loader.exec_module(relink)
 def run(label,args,expected=0):
  args=list(map(str,args));q=subprocess.run(helper_command(args),capture_output=True,text=True);commands.append(dict(label=label,argv=args,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));assert q.returncode==expected,(label,q.returncode,q.stderr)
 run('source-use-controls',[sys.executable,here/'test_user_contracts.py','--tool',a.tool,'--out',a.out/'controls'])
 source=a.out/'controls/source.bc';image=a.out/'controls/image.o';registry=a.out/'controls/set.def'
 results=[]
 def encode(label,seed,body,contracts=True,expected=0):
  wrapper=a.out/(label+'.py');target=a.out/(label+'.btf');destination=a.out/(label+'-contracts')
  wrapper.write_text(relink.storage_encoder_wrapper(a.encoder.resolve(),btf_source=seed.resolve(),native_contracts=(a.tool,body,registry,destination)if contracts else None))
  run(label,[sys.executable,'-P',wrapper,'--btf_encode_detached='+str(target)],expected)
  results.append(dict(case=label,rc=expected,host_only=True));return target,destination
 baseline,_=encode('without-body',image,source,False)
 actual,destination=encode('with-body',image,source)
 report=json.loads(Path(str(destination)+'.json').read_text());assert report['inferred']==4
 repeat,destination=encode('repeat',actual,source);assert repeat.read_bytes()==actual.read_bytes();assert json.loads(Path(str(destination)+'.json').read_text())['inferred']==0
 bad=a.out/'invalid-native.ll';bad.write_text('invalid native IR\n');failed,_=encode('invalid-body',image,bad,expected=3);assert failed.read_bytes()==baseline.read_bytes()
 (a.out/'summary.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(dict(host_controls=18,image_pipeline_controls=len(results),inferred=4,repeat_inferred=0,failed_stage_does_not_replace=True)))
