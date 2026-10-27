// SPDX-License-Identifier: GPL-2.0-only
// Read scope records and compare the rest of serialized compiler units.
// This diagnostic emits no bitcode and establishes no verifier admission.
#include <llvm/IR/Constants.h>
#include <llvm/IR/Module.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include <llvm/Support/SHA256.h>
#include <llvm/ADT/StringExtras.h>
#include <llvm/Support/SourceMgr.h>
#include <fstream>
#include <zlib.h>
using namespace llvm;

static std::unique_ptr<Module> read(StringRef path, LLVMContext &context) {
  gzFile input=gzopen(path.str().c_str(),"rb");
  if(!input)report_fatal_error("cannot open record comparison input");
  std::string data;char buffer[65536];int size;
  while((size=gzread(input,buffer,sizeof(buffer)))>0)data.append(buffer,size);
  int status=gzclose(input);
  if(size<0 || status!=Z_OK)report_fatal_error("invalid record comparison input");
  SMDiagnostic error;
  auto module=parseIR(MemoryBuffer::getMemBufferCopy(data,path)->getMemBufferRef(),error,context);
  if(!module){error.print("scope-compare-records",errs());report_fatal_error("invalid IR");}
  return module;
}

static json::Value describe(const Metadata *metadata, unsigned depth=0) {
  if(!metadata)return nullptr;
  if(auto *text=dyn_cast<MDString>(metadata))return json::Object{{"string",text->getString()}};
  if(auto *value=dyn_cast<ConstantAsMetadata>(metadata)) {
    std::string text;raw_string_ostream output(text);
    value->getValue()->printAsOperand(output,true);
    return json::Object{{"constant",output.str()}};
  }
  if(auto *node=dyn_cast<MDNode>(metadata)) {
    if(depth>=32)report_fatal_error("scope record nesting exceeds diagnostic limit");
    json::Array values;
    for(auto &operand:node->operands())values.push_back(describe(operand.get(),depth+1));
    return values;
  }
  report_fatal_error("unsupported scope record operand");
}

static std::string remainder(Module &module) {
  for(auto &function:module)function.setMetadata("ebpfos.verifier.scope",nullptr);
  // The reader's input path is only the textual ModuleID comment. Preserve
  // source_filename, instructions, use-list order, attributes and other metadata.
  module.setModuleIdentifier("scope-record-comparison");
  std::string text;raw_string_ostream output(text);
  module.print(output,nullptr,true);output.flush();
  auto digest=SHA256::hash(ArrayRef<uint8_t>(reinterpret_cast<const uint8_t *>(text.data()),text.size()));
  return toHex(digest,true);
}

int main(int argc,char **argv) {
  if(argc!=3)return 2;
  if(StringRef(argv[1])=="--inventory") {
    LLVMContext context;auto module=read(argv[2],context);
    for(auto &function:*module)if(!function.isDeclaration()) {
      auto *record=function.getMetadata("ebpfos.verifier.scope");
      outs()<<json::Value(json::Object{{"function",function.getName()},
        {"record_present",record!=nullptr},{"record",describe(record)}})<<'\n';
    }
    return 0;
  }
  if(StringRef(argv[1])!="--compare")return 2;
  std::ifstream manifest(argv[2]);std::string line;
  while(std::getline(manifest,line)) {
    auto [id,rest]=StringRef(line).split('\t');auto [name,paths]=rest.split('\t');
    auto [beforePath,afterPath]=paths.split('\t');
    if(id.empty()||name.empty()||beforePath.empty()||afterPath.empty())return 3;
    LLVMContext beforeContext,afterContext;
    auto before=read(beforePath,beforeContext),after=read(afterPath,afterContext);
    auto *a=before->getFunction(name),*b=after->getFunction(name);
    if(!a||!b||a->isDeclaration()||b->isDeclaration())return 4;
    auto *oldRecord=a->getMetadata("ebpfos.verifier.scope"),*newRecord=b->getMetadata("ebpfos.verifier.scope");
    auto oldDescription=describe(oldRecord),newDescription=describe(newRecord);
    auto oldHash=remainder(*before),newHash=remainder(*after);
    outs()<<json::Value(json::Object{{"id",id},{"function",name},
      {"before_record_present",oldRecord!=nullptr},{"after_record_present",newRecord!=nullptr},
      {"before_record",std::move(oldDescription)},{"after_record",std::move(newDescription)},
      {"remaining_IR_SHA256_before",oldHash},{"remaining_IR_SHA256_after",newHash},
      {"remaining_IR_equal",oldHash==newHash}})<<'\n';outs().flush();
  }
  return manifest.eof()?0:5;
}
