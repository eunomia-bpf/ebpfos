// SPDX-License-Identifier: GPL-2.0-only
// Refuse erased native text variants on a constant source body. A constant
// return alone is not a completion witness for mutable alternatives/jump sites.
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Object/ObjectFile.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Support/Endian.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=5)return 2;
 LLVMContext c;SMDiagnostic d;auto m=parseIRFile(argv[1],d,c);
 if(!m){d.print(argv[0],errs());return 1;}auto *f=m->getFunction(argv[3]);
 if(!f||f->isDeclaration())return 1;
 bool constant=true;const Constant *result=nullptr;
 for(auto &b:*f)for(auto &i:b){
  if(isa<DbgInfoIntrinsic>(i))continue;
  auto *r=dyn_cast<ReturnInst>(&i);
  if(!r){constant=false;continue;}
  auto *v=dyn_cast_or_null<Constant>(r->getReturnValue());
  if(r->getReturnValue()&&!v)constant=false;
  if(result&&result!=v)constant=false;result=v;
 }
 json::Array sites;std::string refusal;
 if(constant){
  auto binary=object::ObjectFile::createObjectFile(argv[2]);
  if(!binary){errs()<<toString(binary.takeError())<<'\n';return 1;}
  auto *elf=dyn_cast<object::ELFObjectFileBase>(binary->getBinary());
  if(!elf||elf->getEMachine()!=ELF::EM_X86_64)return 1;
  uint64_t address=0,size=0;unsigned found=0;
  for(auto symbol:elf->symbols()){
   auto name=symbol.getName();if(!name){consumeError(name.takeError());continue;}
   if(*name!=argv[3])continue;
   auto addr=symbol.getAddress();if(!addr){consumeError(addr.takeError());continue;}
   auto extent=object::ELFSymbolRef(symbol).getSize();
   if(extent){address=*addr;size=extent;++found;}
  }
  if(found!=1)refusal="native constant source symbol is missing or ambiguous";
  else for(auto section:elf->sections()){
   auto name=section.getName();if(!name)return 1;
   unsigned stride=*name==".altinstructions"?14:*name=="__jump_table"?16:*name==".static_call_sites"?8:0;
   if(!stride)continue;
   auto data=section.getContents();if(!data)return 1;
   if(data->size()%stride)return 1;
   for(size_t n=0;n<data->size();n+=stride){
    int32_t relative=support::endian::read32le(data->data()+n);
    uint64_t site=section.getAddress()+n+relative;
    if(site<address||site-address>=size)continue;
    sites.push_back(json::Object{{"section",name->str()},
     {"offset",(int64_t)(site-address)},
     {"feature_flags",(int64_t)(stride==14?support::endian::read32le(data->data()+n+8):0)}});
   }
  }
  if(!sites.empty())refusal="constant_source_has_unresolved_native_text_variants";
 }
 std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 1;
 out<<json::Value(json::Object{{"function",argv[3]},{"constant_source",constant},
  {"accepted",refusal.empty()},{"refusal",refusal},{"sites",std::move(sites)}})<<'\n';
 if(!refusal.empty())errs()<<refusal<<'\n';
 return refusal.empty()?0:1;
}
