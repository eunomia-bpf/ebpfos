"""Preparation text accompanies refusals without becoming candidate authority."""
import subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

class CatalogPreparationDetails(unittest.TestCase):
 def test_actual_json_helper_preserves_refusal_and_ignores_emitted_rows(self):
  with tempfile.TemporaryDirectory()as temporary:
   work=Path(temporary);source=work/'details.cpp';binary=work/'details'
   source.write_text(r'''
#include <memory>
#include <cerrno>
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include "runtime/link/host/command_catalog.h"
int main(){
 llvm::json::Object row{{"status","native"},{"stage","emit"},{"reason","emit: native_register_limit"},{"object","unverified.o"}};
 llvm::json::Object out{{"reason","not_verified_current_image"},{"errno",-ENOENT},{"applied",false}};
 rt_catalog_preparation_details(out,&row);
 if(out.getString("preparation_reason")!="emit: native_register_limit"||out.getString("preparation_stage")!="emit")return 1;
 if(out.getString("reason")!="not_verified_current_image"||out.getInteger("errno")!=-ENOENT||out.getBoolean("applied")!=false||out.get("object"))return 2;
 row["status"]="emitted";llvm::json::Object ready;rt_catalog_preparation_details(ready,&row);if(!ready.empty())return 3;
 rt_catalog_preparation_details(ready,nullptr);return ready.empty()?0:4;
}
''')
   flags=subprocess.check_output(['llvm-config-18','--ldflags','--system-libs','--libs','support'],text=True).split()
   p=subprocess.run(['clang++-18','-std=c++17','-O2','-I'+str(ROOT),'-I/usr/lib/llvm-18/include',str(source),*flags,'-o',str(binary)],capture_output=True,text=True)
   self.assertEqual(p.returncode,0,p.stderr);p=subprocess.run([str(binary)],capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr)

if __name__=='__main__':unittest.main()
