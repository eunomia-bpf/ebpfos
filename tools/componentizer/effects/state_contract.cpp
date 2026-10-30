// SPDX-License-Identifier: GPL-2.0-only
// Derive scalar shared-state summaries from original source IR and native BTF.
// This is a link contract checker, not an executable-code safety verifier.
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/ADT/StringExtras.h>
#include <llvm/BinaryFormat/Dwarf.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/MDBuilder.h>
#include <llvm/IR/ConstantRange.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/CommandLine.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/KnownBits.h>
#include <llvm/Support/MemoryBuffer.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/raw_ostream.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <algorithm>
#include <map>
#include <set>
#include <sstream>
using namespace llvm;
static cl::opt<std::string> Input("input",cl::Required), BTF("btf",cl::Required),
 Spec("spec",cl::Required), Output("output",cl::Required);
static cl::opt<bool> JSONOutput("json-output",cl::desc("Emit a runtime admission description"));
static cl::opt<std::string> SourceObligations("source-obligations",cl::init(""),
 cl::desc("Use the image source join's writer set and resource protocol"));
static std::string str(const json::Object &o,StringRef key) {
 auto s=o.getString(key);if(!s)report_fatal_error("missing string "+key);return s->str();
}
static uint64_t number(const json::Object &o,StringRef key) {
 auto s=o.getString(key);uint64_t n;
 if(!s || s->getAsInteger(10,n))report_fatal_error("invalid unsigned decimal "+key);return n;
}
static std::string quote(StringRef s) {std::string out;raw_string_ostream os(out);os<<json::Value(s);return out;}
static const btf_type *resolved(const btf *b,unsigned id) {
 int n=btf__resolve_type(b,id);if(n<=0)report_fatal_error("unresolved BTF type");
 return btf__type_by_id(b,n);
}
static std::string typeName(const btf *b,unsigned id) {
 auto *t=btf__type_by_id(b,id);
 while(t && (btf_is_mod(t) || btf_is_typedef(t))) {id=t->type;t=btf__type_by_id(b,id);}
 if(!id)return "void";
 if(!t)report_fatal_error("missing BTF pointer target");
 return std::to_string(btf_kind(t))+":"+btf__name_by_offset(b,t->name_off);
}
static std::string layout(const btf *b,unsigned id) {
 auto *t=btf__type_by_id(b,id);if(!t)return "void";
 unsigned kind=btf_kind(t);
 if(kind==BTF_KIND_TYPEDEF || kind==BTF_KIND_CONST || kind==BTF_KIND_VOLATILE || kind==BTF_KIND_RESTRICT)
  return layout(b,t->type);
 if(kind==BTF_KIND_TYPE_TAG)return "tag("+std::string(btf__name_by_offset(b,t->name_off))+","+layout(b,t->type)+")";
 std::string s=std::to_string(kind)+":"+btf__name_by_offset(b,t->name_off);
 if(kind==BTF_KIND_PTR)return s+"->"+(t->type?typeName(b,t->type):"void");
 if(kind==BTF_KIND_ARRAY) {auto *a=btf_array(t);return s+"["+std::to_string(a->nelems)+"]"+layout(b,a->type);}
 if(kind==BTF_KIND_INT)return s+":"+std::to_string(t->size)+":"+std::to_string(*reinterpret_cast<const uint32_t *>(t+1));
 if(kind==BTF_KIND_STRUCT || kind==BTF_KIND_UNION) {
  s+=":"+std::to_string(t->size)+"{";
  for(unsigned i=0;i<btf_vlen(t);i++) {auto &m=btf_members(t)[i];
   s+=std::string(btf__name_by_offset(b,m.name_off))+"@"+std::to_string(btf_member_bit_offset(t,i))+":"+
      std::to_string(btf_member_bitfield_size(t,i))+"="+layout(b,m.type)+";";
  }return s+"}";
 }
 if(kind==BTF_KIND_ENUM || kind==BTF_KIND_ENUM64) {
  s+=":"+std::to_string(t->size)+":"+std::to_string(btf_kflag(t));
  for(unsigned i=0;i<btf_vlen(t);i++) {
   if(kind==BTF_KIND_ENUM) {auto &v=btf_enum(t)[i];s+=":"+std::string(btf__name_by_offset(b,v.name_off))+"="+std::to_string(v.val);}
   else {auto &v=btf_enum64(t)[i];s+=":"+std::string(btf__name_by_offset(b,v.name_off))+"="+
    std::to_string((uint64_t(v.val_hi32)<<32)|v.val_lo32);}
  }return s;
 }
 report_fatal_error("unsupported by-value BTF layout");
}
struct Field {std::string name,meaning;uint64_t lo,hi,min=UINT64_MAX,max=0;unsigned offset,bits;bool writes=false;};
static bool loadRange(LoadInst &load,uint64_t lo,uint64_t hi) {
 unsigned bits=load.getType()->getIntegerBitWidth();APInt a(bits,lo),b(bits,hi+1);
 if(auto *original=load.getMetadata(LLVMContext::MD_range)) {
  // Never erase an assumption the original compiler already used. Subtract
  // every allowed source interval; a conservative residual must be empty.
  ConstantRange remaining=a==b?ConstantRange::getFull(bits):ConstantRange(a,b);
  if(original->getNumOperands()%2)return false;
  for(unsigned i=0;i<original->getNumOperands();i+=2) {
   auto *start=mdconst::dyn_extract<ConstantInt>(original->getOperand(i));
   auto *end=mdconst::dyn_extract<ConstantInt>(original->getOperand(i+1));
   if(!start || !end || start->getBitWidth()!=bits || end->getBitWidth()!=bits ||
      start->getValue()==end->getValue())return false;
   remaining=remaining.difference(ConstantRange(start->getValue(),end->getValue()));
  }
  if(!remaining.isEmptySet()) {
   errs()<<"input invariant or table result weakens a source range assumption\n";return false;
  }
 }
 if(a!=b)load.setMetadata(LLVMContext::MD_range,MDBuilder(load.getContext()).createRange(a,b));
 return true;
}
// An immutable scalar table is private read-only data, not another shared
// writer. Prove its index from the declared input field range, then derive
// its result range from every initializer. No executable guard is emitted.
static bool constantTable(LoadInst &load,const DataLayout &dl) {
 auto *gep=dyn_cast<GEPOperator>(load.getPointerOperand());
 auto *global=gep?dyn_cast<GlobalVariable>(gep->getPointerOperand()):nullptr;
 auto *array=global?dyn_cast<ArrayType>(global->getValueType()):nullptr;
 if(!array || !global->isConstant() || !global->hasInitializer() ||
    gep->getSourceElementType()!=array || gep->getNumIndices()!=2 ||
    load.getType()!=array->getElementType() || !load.getType()->isIntegerTy() ||
    load.getType()->getIntegerBitWidth()>64)return false;
 auto index=gep->idx_begin();auto *zero=dyn_cast<ConstantInt>(index->get());
 if(!zero || !zero->isZero())return false;++index;
 if(!index->get()->getType()->isIntegerTy() || index->get()->getType()->getIntegerBitWidth()>64)return false;
 if(computeKnownBits(index->get(),dl,0,nullptr,&load).getMaxValue().getZExtValue()>=array->getNumElements()) {
  errs()<<"input invariant does not bound constant-table index\n";return false;
 }
 uint64_t lo=UINT64_MAX,hi=0;
 for(uint64_t i=0;i<array->getNumElements();i++) {
  auto *v=dyn_cast_or_null<ConstantInt>(global->getInitializer()->getAggregateElement(unsigned(i)));
  if(!v)return false;uint64_t n=v->getZExtValue();lo=std::min(lo,n);hi=std::max(hi,n);
 }
 if(!array->getNumElements())return false;
 return loadRange(load,lo,hi);
}
static bool identifier(StringRef s) {
 if(s.empty() || isDigit(s.front()))return false;
 return llvm::all_of(s,[](char c){return isAlnum(c)||c=='_';});
}
int main(int argc,char **argv) {
 cl::ParseCommandLineOptions(argc,argv);
 LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(Input,diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 2;}
 auto buffer=MemoryBuffer::getFile(Spec);if(!buffer){errs()<<"missing spec\n";return 2;}
 auto value=json::parse((*buffer)->getBuffer());if(!value){errs()<<toString(value.takeError());return 2;}
 auto *spec=value->getAsObject();if(!spec)return 2;
 std::string symbol=str(*spec,"symbol"),object=str(*spec,"object"),record=str(*spec,"record"),protocol;
 if(SourceObligations.empty())protocol=str(*spec,"protocol");
 else {
  auto source=MemoryBuffer::getFile(SourceObligations);if(!source){errs()<<"missing source obligations\n";return 2;}
  auto parsed=json::parse((*source)->getBuffer());
  if(!parsed){errs()<<toString(parsed.takeError());return 2;}
  auto *document=parsed->getAsObject();auto *types=document?document->getArray("types"):nullptr;
  if(!types){errs()<<"missing source type users\n";return 2;}
  const json::Object *derived=nullptr;
  for(auto &value:*types)if(auto *type=value.getAsObject();type && type->getString("name")==record) {
   auto *candidate=type->getObject("derived_protocol");
   if(!candidate || !candidate->getBoolean("complete").value_or(false) ||
      !candidate->getBoolean("memory_users_complete").value_or(false)) {
    errs()<<"unresolved source resource or lifetime protocol\n";return 1;
   }
   if(derived && json::Value(json::Object(*derived))!=json::Value(json::Object(*candidate))) {
    errs()<<"ambiguous source type protocol\n";return 1;
   }
   derived=candidate;
  }
  if(!derived){errs()<<"missing derived source protocol\n";return 1;}
  protocol=str(*derived,"protocol");
  auto *functions=derived->getArray("functions");if(!functions || functions->empty())return 1;
  // The source image, rather than a per-type owner list, supplies every
  // discovered user. Caller resource/control footprints are in protocol.
  (*spec)["functions"]=json::Array(*functions);
 }
 if(!identifier(symbol))return 2;
 auto *b=btf__parse(BTF.c_str(),nullptr);if(!b){errs()<<"cannot parse BTF\n";return 2;}
 int id=btf__find_by_name_kind(b,record.c_str(),BTF_KIND_STRUCT);
 if(id<=0){errs()<<"missing BTF record\n";return 2;}auto *type=btf__type_by_id(b,id);
 std::vector<Field> fields;auto *decls=spec->getArray("fields");auto *functions=spec->getArray("functions");
 if(!decls || !functions || functions->empty())return 2;
 for(auto &item:*decls) {
  auto *d=item.getAsObject();if(!d)return 2;Field f;
  f.name=str(*d,"name");f.meaning=str(*d,"meaning");f.lo=number(*d,"minimum");f.hi=number(*d,"maximum");
  bool found=false;
  for(unsigned i=0;i<btf_vlen(type);i++) {auto &m=btf_members(type)[i];
   if(f.name!=btf__name_by_offset(b,m.name_off))continue;
   auto *mt=resolved(b,m.type);
   if(btf_kind(mt)!=BTF_KIND_INT || btf_int_encoding(mt)&BTF_INT_SIGNED || btf_member_bitfield_size(type,i) ||
      btf_member_bit_offset(type,i)%8 || mt->size>8 || !mt->size) {
    errs()<<"field requires unsigned non-bitfield scalar: "<<f.name<<'\n';return 1;
   }
   if((btf_int_encoding(mt)&BTF_INT_BOOL) && f.hi>1) {
    errs()<<"accepted interval exceeds BTF boolean representation\n";return 1;
   }
   f.offset=btf_member_bit_offset(type,i)/8;f.bits=mt->size*8;found=true;break;
  }
  if(!found){errs()<<"missing BTF field: "<<f.name<<'\n';return 1;}
  if(f.lo>f.hi || (f.bits<64 && f.hi>=(uint64_t(1)<<f.bits)))return 2;
  for(auto &g:fields)if(g.name==f.name || (f.offset<g.offset+g.bits/8 && g.offset<f.offset+f.bits/8))return 2;
  fields.push_back(f);
 }
 std::sort(fields.begin(),fields.end(),[](const Field &a,const Field &b){return a.offset<b.offset;});
 std::set<std::string> seen;
 std::set<Function *> selected;
 std::vector<Function *> bodies;
 for(auto &item:*functions) {
  auto name=item.getAsString();if(!name || !seen.insert(name->str()).second)return 2;
  bool found=false;
  for(auto &function:*module) {
   auto *source=function.getSubprogram();
   // Source names can describe several private bodies after LLVM linking
   // or specialization. Check all emitted copies; a renamed writer cannot
   // disappear from the source-derived shared-state contract.
   bool matches=function.getName()==*name || (!SourceObligations.empty() && source &&
       (source->getName()==*name || source->getLinkageName()==*name));
   if(!matches)continue;
   found=true;
   if(selected.insert(&function).second)bodies.push_back(&function);
  }
  if(!found)return 1;
 }
 for(auto *function:bodies) {
  auto name=function->getName();
  if(!function || function->isDeclaration() || function->arg_empty() || function->isVarArg() ||
     !function->getArg(0)->getType()->isPointerTy() || function->getArg(0)->hasStructRetAttr())return 1;
  // Match source argument identity and complete allocation size to native BTF.
  auto *sub=function->getSubprogram();auto types=sub?sub->getType()->getTypeArray():DITypeRefArray();
  auto *pointer=types.size()>1?dyn_cast_or_null<DIDerivedType>(types[1]):nullptr;
  auto *debug=pointer?dyn_cast_or_null<DICompositeType>(pointer->getBaseType()):nullptr;
  if(types.size()!=function->arg_size()+1 || !debug || debug->getName()!=record ||
     debug->getSizeInBits()!=type->size*8ULL) {
   errs()<<"source/BTF argument layout differs: "<<name<<'\n';return 1;
  }
  // These are analysis-only assumptions from the entry contract. Every
  // store is subsequently checked, making the range inductive between reads.
  for(auto &block:*function)for(auto &instruction:block)if(auto *load=dyn_cast<LoadInst>(&instruction)) {
   int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,module->getDataLayout());
   if(base==function->getArg(0) && offset>=0 && load->getType()->isIntegerTy())
    for(auto &f:fields)if(f.offset==uint64_t(offset) && f.bits==load->getType()->getIntegerBitWidth())
     if(!loadRange(*load,f.lo,f.hi))return 1;
  }
  for(auto &block:*function)for(auto &instruction:block) {
   if(isa<DbgInfoIntrinsic>(instruction))continue;
   if(isa<CallBase>(instruction)) {errs()<<"call needs a separate state contract\n";return 1;}
   Value *address=nullptr,*stored=nullptr;Type *scalar=nullptr;
   if(auto *load=dyn_cast<LoadInst>(&instruction)) {
    if(load->isVolatile() || load->isAtomic())return 1;
    if(constantTable(*load,module->getDataLayout()))continue;
    address=load->getPointerOperand();scalar=load->getType();
   } else if(auto *store=dyn_cast<StoreInst>(&instruction)) {
    if(store->isVolatile() || store->isAtomic())return 1;
    address=store->getPointerOperand();stored=store->getValueOperand();scalar=stored->getType();
   } else if(instruction.mayReadOrWriteMemory() || instruction.mayHaveSideEffects()) {
    if(isa<ReturnInst>(instruction) || isa<BranchInst>(instruction) || isa<SwitchInst>(instruction))continue;
    errs()<<"uncovered effect in "<<name<<": "<<instruction<<'\n';return 1;
   } else continue;
   int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(address,offset,module->getDataLayout());
   if(base!=function->getArg(0) || !scalar->isIntegerTy() || offset<0)return 1;
   Field *match=nullptr;
   for(auto &f:fields)if(f.offset==uint64_t(offset) && f.bits==scalar->getIntegerBitWidth())match=&f;
   if(!match){errs()<<"undeclared field access in "<<name<<'\n';return 1;}
   // Compare the accessed source member's name/offset/type, rather than trusting
   // equal whole-record sizes to imply the same layout.
   bool agrees=false;
   for(auto *node:debug->getElements())if(auto *member=dyn_cast<DIDerivedType>(node))
    if(member->getTag()==dwarf::DW_TAG_member && member->getName()==match->name &&
       member->getOffsetInBits()==match->offset*8ULL && member->getSizeInBits()==match->bits)agrees=true;
   if(!agrees){errs()<<"source/BTF member differs\n";return 1;}
   if(stored) {
    auto bits=computeKnownBits(stored,module->getDataLayout(),0,nullptr,&instruction);
    match->min=std::min(match->min,bits.getMinValue().getZExtValue());
    match->max=std::max(match->max,bits.getMaxValue().getZExtValue());match->writes=true;
   }
  }
 }
 std::error_code error;raw_fd_ostream out(Output,error);if(error)return 2;
 if(JSONOutput) {
  json::Array members;
  for(auto &f:fields)members.push_back(json::Object{{"name",f.name},{"meaning",f.meaning},
    {"offset",f.offset},{"bits",f.bits},{"accept_min",std::to_string(f.lo)},
    {"accept_max",std::to_string(f.hi)},{"write_min",std::to_string(f.writes?f.min:0)},
    {"write_max",std::to_string(f.max)},{"writes",f.writes}});
  out<<json::Value(json::Object{{"object",object},{"layout",layout(b,id)},
    {"protocol",protocol},{"fields",std::move(members)}})<<'\n';
  btf__free(b);return 0;
 }
 out<<"/* Derived from complete source bodies and native BTF; declarations are assumptions. */\n#include \"state_contract.h\"\n";
 out<<"static const struct rt_state_field "<<symbol<<"_fields[] = {\n";
 for(auto &f:fields)out<<" {"<<quote(f.name)<<","<<quote(f.meaning)<<","<<f.offset<<","<<f.bits<<",UINT64_C("<<f.lo<<"),UINT64_C("<<f.hi
  <<"),UINT64_C("<<(f.writes?f.min:0)<<"),UINT64_C("<<f.max<<"),"<<unsigned(f.writes)<<"},\n";
 out<<"};\nstatic const struct rt_state_contract "<<symbol<<" = {"<<quote(object)<<","<<quote(layout(b,id))<<","<<quote(protocol)
  <<","<<symbol<<"_fields,"<<fields.size()<<"};\n";
 btf__free(b);return 0;
}
