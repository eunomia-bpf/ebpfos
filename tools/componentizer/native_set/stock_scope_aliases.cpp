// SPDX-License-Identifier: GPL-2.0-only
// Exact source forwarding to an already registered stock scope kfunc. This
// generates compiler aliases, never registrations or pointer permissions.
#include "declarations.h"
#include "stock_kfuncs.h"
#include "../btf_image.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
namespace {
bool sourceMatches(DISubprogram *scope,const json::Object &fact) {
 if(!scope || !scope->getFile())return false;
 auto name=fact.getString("function"),digest=fact.getString("source_md5");
 auto line=fact.getInteger("line");auto checksum=scope->getFile()->getChecksum();
 return name && digest && line && scope->getName()==*name && scope->getLine()==*line &&
   checksum && checksum->Kind==DIFile::CSK_MD5 && checksum->Value==*digest;
}
}
int main(int argc,char **argv) {
 if(argc<7){errs()<<"usage: stock-scope-aliases NATIVE_IR IMAGE REGISTRY OUTPUT_JSON REPORT SOURCE_JSON...\n";return 2;}
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 3;}
 ebpfos::BTF image(argv[2]);if(!image.data)return 3;
 auto file=object::ObjectFile::createObjectFile(argv[2]);
 if(!file){logAllUnhandledErrors(file.takeError(),errs());return 3;}
 auto &object=*file->getBinary();
 if(!object.isELF() || !object.isLittleEndian() || object.getBytesInAddress()!=8)return 3;
 auto flags=ebpfos::native_set::registeredKfuncFlags(object);
 auto registry=ebpfos::native_set::read(argv[3],false);std::set<std::string> bound;
 for(auto &row:registry.directives)
  if(row.macro=="NATIVE_FUNCTION" || row.macro=="NATIVE_INLINE_FUNCTION" ||
     row.macro=="NATIVE_STATIC_CALL" || row.macro=="NATIVE_ALIAS")bound.insert(row.arguments[0]);
 using Key=std::tuple<std::string,std::string,int64_t>;
 std::map<Key,std::map<std::string,json::Object>> candidates;json::Array refused;
 for(int input=6;input<argc;++input) {
  auto bytes=MemoryBuffer::getFile(argv[input]);if(!bytes)return 3;
  auto parsed=json::parse((*bytes)->getBuffer());auto *facts=parsed?parsed->getAsArray():nullptr;if(!facts)return 3;
  for(auto &value:*facts) {
   auto *fact=value.getAsObject();auto *forward=fact?fact->getObject("forwarding_scope"):nullptr;
   auto name=fact?fact->getString("function"):std::nullopt;if(!forward || !name)continue;
   auto ids=image.find(BTF_KIND_FUNC,*name);if(ids.size()!=1 || !flags.count(ids[0]))continue;
   auto source=forward->getString("function"),digest=forward->getString("source_md5"),path=forward->getString("file");
   auto configured=forward->getString("configured_body_sha256");
   auto line=forward->getInteger("line");if(!source || !digest || !path || !line)return 3;
   if(!configured || configured->size()!=64 || configured->find_first_not_of("0123456789abcdef")!=StringRef::npos) {
    refused.push_back(json::Object{{"source_function",source->str()},{"reason","missing configured source body"}});continue;
   }
   auto *function=module->getFunction(*name);auto *type=image.type(image.type(ids[0])->type);
   std::string reason;
   if(!function || function->isDeclaration() || function->isInterposable() ||
      function->getCallingConv()!=CallingConv::C || function->isVarArg() ||
      function->arg_size() || !function->getReturnType()->isVoidTy() ||
      !type || !btf_is_func_proto(type) || type->type || btf_vlen(type))reason="stock physical scope signature differs";
   else if(!sourceMatches(function->getSubprogram(),*fact))reason="stock source definition differs";
   else if(bound.count(source->str()))reason="source already has a checked native binding";
   if(!reason.empty()) {
    refused.push_back(json::Object{{"stock_function",name->str()},{"source_function",source->str()},{"reason",reason}});continue;
   }
   candidates[{source->str(),digest->str(),*line}].emplace(name->str()+":"+configured->str(),json::Object{
    {"source_kind",forward->getString("kind").value_or("function").str()},
    {"source_function",source->str()},{"source_md5",digest->str()},{"source_line",*line},
    {"source_file",path->str()},{"source_body_sha256",configured->str()},{"stock_function",name->str()},{"stock_btf_id",ids[0]},
    {"stock_flags",flags.at(ids[0])}});
  }
 }
 json::Array aliases;
 for(auto &[key,targets]:candidates) {
  if(targets.size()!=1) {
   refused.push_back(json::Object{{"source_function",std::get<0>(key)},{"reason","ambiguous stock forwarding targets"}});continue;
  }
  aliases.push_back(std::move(targets.begin()->second));
 }
 auto write=[&](const char *path,json::Value value) {
  std::error_code ec;raw_fd_ostream output(path,ec);if(ec)return false;
  output<<value<<'\n';return !output.has_error();
 };
 unsigned count=aliases.size();
 if(!write(argv[4],json::Object{{"aliases",json::Array(aliases)}}) ||
    !write(argv[5],json::Object{{"scope_aliases",count},{"aliases",std::move(aliases)},{"unmodeled",std::move(refused)}}))return 4;
 outs()<<"stock_scope_aliases="<<count<<'\n';
}
