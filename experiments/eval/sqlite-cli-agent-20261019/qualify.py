"""Keep the missing-export refusal; qualify against an image exporting the call."""
from pathlib import Path
import gzip,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measurement import table

def main():
 state_path=ROOT/'.build/wk-whole-kernel/sqlite-cli-current.json';state=json.loads(state_path.read_text());raw=Path(state['raw']);work=Path(state['build'])
 assert not(raw/'original-aa8331-command.json.gz').exists(),'retain first actual attempt'
 old=json.loads(gzip.decompress((raw/'original/verified.json.gz').read_bytes()))[0]['verdict']
 assert old['own_body_verdict']=='not_checked' and old['verification']=='libbpf_failure'
 table(HERE,'source-qualification',[dict(image='fdc2a01f8a48',function='__x64_sys_mmap',compiled=1,own_admitted=0,complete_load=0,stage=old['stage'],cause=old['verifier_class'],detail=old['verifier_message'],new_links=0)])
 image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image');argv=list(state['argv'])
 for option,value in [('--btf',image/'vmlinux'),('--image',image/'arch/x86/boot/bzImage'),('--native-inline-ir',image/'kernel/ebpfos/native_inline.o'),('--native-set',image.parent/'selected-compiler-v2.def'),('--work',work/'original-aa8331'),('--out',raw/'original-aa8331')]:argv[argv.index(option)+1]=str(value)
 state['aa8331_argv']=argv;state['phase']='retained fdc2 unresolved export;current aa8331 qualification';state_path.write_text(json.dumps(state))
 begin=time.monotonic_ns();p=subprocess.run(argv,capture_output=True)
 (raw/'original-aa8331-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode,elapsed_ns=time.monotonic_ns()-begin)).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
 state.update(phase='aa8331 source returned;readback pending',aa8331_rc=p.returncode);state_path.write_text(json.dumps(state));print(json.dumps(state),flush=True)
 if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace')[-3000:])

if __name__=='__main__':main()
