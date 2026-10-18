// SPDX-License-Identifier: GPL-2.0-only
// Read-only source effect query; no field read or phase is promoted.
#include "source_memory_effects.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MD5.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
struct IRHash final:raw_ostream {
 MD5 hash;
 void write_impl(const char *data,size_t bytes)override {hash.update(StringRef(data,bytes));}
 uint64_t current_pos()const override{return 0;}
 std::string result(Module &module){module.print(*this,nullptr);flush();MD5::MD5Result r;hash.final(r);SmallString<32> text;MD5::stringifyResult(r,text);return text.str().str();}
};
int main(int argc,char**argv){
 if(argc!=2)return 2;LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);if(!module){diagnostic.print(argv[0],errs());return 1;}
 IRHash initial;auto before=initial.result(*module);json::Array sites;
 unsigned functions=0,opaque=0,assemblyUnknown=0;
 for(Function &function:*module)if(!function.isDeclaration()){
  ++functions;unsigned index=0;
  for(Instruction &instruction:instructions(function)){
   if(auto *call=dyn_cast<CallBase>(&instruction)){
    bool unknown=ebpfos::sourceCallNeedsWriterProof(*call);opaque+=unknown;
    if(auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand())){
     assemblyUnknown+=unknown;
     sites.push_back(json::Object{{"function",function.getName().str()},{"instruction",index},
       {"writer_proof_required",unknown},{"assembly",assembly->getAsmString()},
       {"file",function.getSubprogram()?function.getSubprogram()->getFilename().str():""}});
    }
   }
   ++index;
  }
 }
 IRHash final;auto after=final.result(*module);if(before!=after)return 3;
 outs()<<json::Value(json::Object{{"functions",functions},{"opaque_call_obligations",opaque},
  {"assembly_writer_obligations",assemblyUnknown},{"source_unchanged",true},
  {"source_ir_md5",before},{"module_assembly_bytes",module->getModuleInlineAsm().size()},
  {"read_promotions",0},{"sites",std::move(sites)}})<<'\n';
}
