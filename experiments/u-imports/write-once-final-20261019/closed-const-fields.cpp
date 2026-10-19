// Diagnostic census of private source-const fields. No read fact or transformation.
// Paired with the earlier mutable-field census; phase/replacement closures stay open.
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Operator.h"
#include "llvm/Analysis/ConstantFolding.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <map>
#include <set>
using namespace llvm;
struct Span {uint64_t offset,bytes;};
int main(int argc,char**argv){
 if(argc!=2)return 2;LLVMContext c;SMDiagnostic d;auto m=parseIRFile(argv[1],d,c);if(!m){d.print(argv[0],errs());return 1;}auto&dl=m->getDataLayout();json::Array facts,objects;std::map<std::string,unsigned>excluded;unsigned candidates=0,closed=0;
 for(auto&g:m->globals()){
  if(!g.isConstant()||!g.hasLocalLinkage()||!g.hasDefinitiveInitializer()||g.isThreadLocal()||g.getAddressSpace()||!g.getValueType()->isSized())continue;++candidates;
  auto bytes=dl.getTypeAllocSize(g.getValueType());if(bytes.isScalable())continue;
  SmallVector<std::pair<Value*,uint64_t>,32>pending{{&g,0}};std::set<std::pair<Value*,uint64_t>>seen;std::vector<Span>writes;std::map<LoadInst*,uint64_t>loads;std::string open;
  while(!pending.empty()&&open.empty()){
   auto [v,offset]=pending.pop_back_val();if(!seen.emplace(v,offset).second)continue;
   if(seen.size()>4096){open="analysis_limit";break;}
   for(User*u:v->users()){
    if(auto*l=dyn_cast<LoadInst>(u);l&&l->getPointerOperand()==v){loads.emplace(l,offset);continue;}
    Value*ptr=nullptr;Type*ty=nullptr;
    if(auto*s=dyn_cast<StoreInst>(u);s&&s->getPointerOperand()==v&&s->getValueOperand()!=v){ptr=s->getPointerOperand();ty=s->getValueOperand()->getType();}
    if(auto*a=dyn_cast<AtomicRMWInst>(u);a&&a->getPointerOperand()==v&&a->getValOperand()!=v){ptr=v;ty=a->getValOperand()->getType();}
    if(auto*a=dyn_cast<AtomicCmpXchgInst>(u);a&&a->getPointerOperand()==v&&a->getNewValOperand()!=v&&a->getCompareOperand()!=v){ptr=v;ty=a->getNewValOperand()->getType();}
    if(ptr){auto size=dl.getTypeStoreSize(ty);if(size.isScalable()){open="scalable_write";break;}writes.push_back({offset,size.getFixedValue()});continue;}
    if(auto*gep=dyn_cast<GEPOperator>(u);gep&&gep->getPointerOperand()==v){APInt delta(64,0);bool exact=offset!=UINT64_MAX&&gep->accumulateConstantOffset(dl,delta);uint64_t at=exact?offset+delta.getZExtValue():UINT64_MAX;if(exact&&at>bytes.getFixedValue()){open="out_of_allocation_address";break;}pending.emplace_back(cast<Value>(u),at);continue;}
    if(auto*b=dyn_cast<BitCastOperator>(u)){pending.emplace_back(cast<Value>(u),offset);continue;}
    if(isa<DbgInfoIntrinsic>(u)||isa<ICmpInst>(u))continue;
    if(auto*call=dyn_cast<CallBase>(u)){
     auto*callee=call->getCalledFunction();
     if(callee&&!callee->isDeclaration()&&!callee->isIntrinsic()&&!callee->isInterposable()&&!callee->hasAvailableExternallyLinkage()&&!call->hasOperandBundles()&&call->getCalledOperand()!=v){
      bool passed=false,unsupported=false;
      for(unsigned a=0;a<call->arg_size();++a)if(call->getArgOperand(a)==v){
       if(a>=callee->arg_size()){unsupported=true;break;}
       pending.emplace_back(callee->getArg(a),offset);passed=true;
      }
      if(passed&&!unsupported)continue;
     }
    }
    open=isa<CallBase>(u)?"call_address_effect":isa<Constant>(u)?"constant_escape":"other_address_effect";break;
   }
  }
  if(!open.empty()){++excluded[open];continue;}++closed;
  if(writes.empty()&&!loads.empty()){json::Array readers;for(auto&[load,off]:loads)readers.push_back(json::Object{{"function",load->getFunction()->getName().str()},{"ordinary",!load->isVolatile()&&!load->isAtomic()}});objects.push_back(json::Object{{"global",g.getName().str()},{"bytes",bytes.getFixedValue()},{"reads",std::move(readers)},{"record",isa<StructType>(g.getValueType())},{"array",isa<ArrayType>(g.getValueType())}});}
  for(auto&[load,off]:loads){
   if(load->isVolatile()||load->isAtomic()||!(load->getType()->isIntegerTy()||load->getType()->isPointerTy()))continue;auto size=dl.getTypeStoreSize(load->getType());if(size.isScalable()||off>bytes.getFixedValue()||size.getFixedValue()>bytes.getFixedValue()-off)continue;
   bool overlap=false;for(auto&w:writes)if(w.offset==UINT64_MAX||(w.offset<off+size.getFixedValue()&&off<w.offset+w.bytes))overlap=true;if(overlap)continue;
   auto*value=ConstantFoldLoadFromConst(g.getInitializer(),load->getType(),APInt(64,off),dl);if(!value||isa<UndefValue>(value)||isa<PoisonValue>(value))continue;
   std::string text;raw_string_ostream out(text);value->print(out);out.flush();facts.push_back(json::Object{{"global",g.getName().str()},{"function",load->getFunction()->getName().str()},{"offset",off},{"bytes",size.getFixedValue()},{"initializer",text},{"other_writes",writes.size()},{"has_record",isa<StructType>(g.getValueType())},{"section",g.getSection().str()},{"read_promotion",false}});
  }
 }
 json::Object reasons;for(auto&[k,v]:excluded)reasons[k]=v;outs()<<json::Value(json::Object{{"closed_static_objects",std::move(objects)},{"private_const_candidates",candidates},{"complete_use_graphs",closed},{"excluded",std::move(reasons)},{"loads_without_overlapping_source_write",std::move(facts)},{"whole_image_source_functions",m->size()},{"module_assembly_bytes",m->getModuleInlineAsm().size()},{"replacement_closed",false},{"native_assembly_writers_closed",false},{"census_only",true},{"promoted_reads",0}})<<'\n';
}
