"""Failed cold preparation preserves real descriptor handoffs for retry."""
import os,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

class FailedOpen(unittest.TestCase):
 def test_actual_public_api_preserves_handoff_on_all_preparation_failures(self):
  sdk=ROOT/'.build/rt-distinct-components-image-20261018-01/source'
  libbpf=ROOT/'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a'
  if not(sdk/'tools/lib/bpf/bpf.h').exists()or not libbpf.exists():self.skipTest('restore the retained SDK/libbpf for this C API control')
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);manager=root/'wrong.o';bpf=root/'wrong.c'
   bpf.write_text('__attribute__((section("syscall"),used)) int empty(void *ctx){return 0;}\nchar _license[] __attribute__((section("license"),used))="GPL";\n')
   p=subprocess.run(['clang-18','-target','bpf','-O2','-g','-c',str(bpf),'-o',str(manager)],capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr)
   source=root/'control.c';binary=root/'control'
   source.write_text('#define _GNU_SOURCE\n#include <stdio.h>\n#include <string.h>\n#include "runtime/link/include/cooperative_views.h"\n#include "experiments/rt-live/sqlite-named/open_retry.h"\nint main(int argc,char **argv){return open_retry_controls(stdout,0,argv[1])?1:0;}\n')
   cmd=['clang-18','-O2','-I'+str(ROOT),'-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib'),str(source),str(libbpf),'-lelf','-lz','-lzstd','-o',str(binary)]
   p=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr)
   env=dict(os.environ,RT_WORKLOAD_VIEW_FDS='untouched',RT_WORKLOAD_VIEW_CHANNEL='also untouched')
   p=subprocess.run([str(binary),str(manager)],env=env,capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr+'\n'+p.stdout)
   self.assertEqual(len(p.stdout.splitlines()),17)

if __name__=='__main__':unittest.main()
