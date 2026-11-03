// SPDX-License-Identifier: GPL-2.0-only
// Bind configured C storage geometry to its original LLVM allocations.
#include "../btf/btf_model.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
namespace {
std::string file(DIFile *value) {
 SmallString<256> path(value->getFilename());
 if(!sys::path::is_absolute(path)){path=value->getDirectory();sys::path::append(path,value->getFilename());}
 sys::path::remove_dots(path,true);return path.str().str();
}
int64_t integer(const json::Object &row,StringRef key) {
 auto value=row.getInteger(key);if(!value||*value<0)throw std::runtime_error("missing nonnegative geometry: "+key.str());return *value;
}
std::string string(const json::Object &row,StringRef key) {
 auto value=row.getString(key);if(!value)throw std::runtime_error("missing source identity: "+key.str());return value->str();
}
DIType *plain(DIType *type) {
 while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
  switch(derived->getTag()) {
   case dwarf::DW_TAG_typedef:case dwarf::DW_TAG_const_type:
   case dwarf::DW_TAG_volatile_type:case dwarf::DW_TAG_restrict_type:type=derived->getBaseType();continue;
   default:return type;
  }
 }return type;
}
// Match the AST geometry against the actual allocation's retained source type.
// In particular, an in-bounds stale offset is not a record identity.
bool matches(DIType *type,const json::Object &view,const json::Object &record) {
 auto *path=view.getArray("path"),*dimensions=view.getArray("dimensions");if(!path||!dimensions)return false;
 unsigned next=0,dimension=0;uint64_t offset=0;
 for(;;) {
  auto *node=dyn_cast_or_null<DICompositeType>(plain(type));if(!node)return false;
  if(node->getTag()==dwarf::DW_TAG_array_type) {
   auto *element=plain(node->getBaseType());if(!element)return false;
   std::vector<uint64_t> counts;uint64_t stride=element->getSizeInBits();
   for(auto *metadata:node->getElements()) {
    auto *range=dyn_cast<DISubrange>(metadata);if(!range)return false;
    auto *n=range->getCount().dyn_cast<ConstantInt *>();if(!n||n->getValue().isNegative()||!n->getZExtValue())return false;
    counts.push_back(n->getZExtValue());
   }
   std::vector<uint64_t> strides(counts.size());
   for(unsigned i=counts.size();i>0;--i){strides[i-1]=stride;if(__builtin_mul_overflow(stride,counts[i-1],&stride))return false;}
   for(unsigned i=0;i<counts.size();++i) {
    if(dimension>=dimensions->size())return false;
    auto *d=(*dimensions)[dimension++].getAsObject();
    if(!d||d->getInteger("count")!=counts[i]||d->getInteger("stride_bits")!=strides[i])return false;
   }
   type=element;continue;
  }
  if(node->getTag()!=dwarf::DW_TAG_structure_type&&node->getTag()!=dwarf::DW_TAG_union_type)return false;
  if(next==path->size())return dimension==dimensions->size()&&node->getFile()&&
    node->getName()==record.getString("name")&&node->getLine()==record.getInteger("line")&&
    file(node->getFile())==record.getString("debug_file")&&offset==view.getInteger("offset_bits")&&
    node->getSizeInBits()==uint64_t(integer(view,"bytes"))*8;
  DIDerivedType *member=nullptr;
  for(auto *value:node->getElements())if(auto *field=dyn_cast<DIDerivedType>(value))
   if(field->getTag()==dwarf::DW_TAG_member&&field->getName()==(*path)[next].getAsString()) {
    if(member)return false;member=field;
   }
  if(!member||member->isBitField())return false;
  ++next;offset+=member->getOffsetInBits();type=member->getBaseType();
 }
}
}
int main(int argc,char **argv)try {
 if(argc!=5){errs()<<"static-roots ORIGINAL.bc SOURCE.json OUTPUT.bc REPORT.json\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 2;}
 auto input=e2::readJson(argv[2]);auto *document=input.getAsObject();
 auto *flow=document?document->getObject("source_flow"):nullptr;
 if(!flow||flow->getInteger("schema")!=1)throw std::runtime_error("configured source flow required");
 const auto &layout=module->getDataLayout();
 if(layout.getPointerSize()!=8)throw std::runtime_error("static span ABI requires 64-bit pointers");
 auto *pointer=PointerType::getUnqual(context);auto *u64=Type::getInt64Ty(context);auto *u32=Type::getInt32Ty(context);
 auto *dimension=StructType::get(context,{u64,u64});
 auto *span=StructType::get(context,{pointer,u64,u64,u64,pointer,u32,u32});
 std::map<DIGlobalVariable *,std::set<std::string>> sourceUnits;
 if(auto *units=module->getNamedMetadata("llvm.dbg.cu"))for(auto *node:units->operands())
  if(auto *unit=dyn_cast<DICompileUnit>(node))if(unit->getFile())
   for(auto *expression:unit->getGlobalVariables())sourceUnits[expression->getVariable()].insert(file(unit->getFile()));
 std::map<std::string,unsigned> types;std::map<std::string,const json::Object *> sourceRecords,functions;json::Array records;
 for(auto &item:*flow->getArray("records")){auto &row=*item.getAsObject();auto id=string(row,"id");types.emplace(id,0);sourceRecords[id]=&row;}
 if(auto *rows=flow->getArray("functions"))for(auto &item:*rows){auto &row=*item.getAsObject();functions[string(row,"id")]=&row;}
 unsigned number=0;for(auto &[id,index]:types){index=number++;records.push_back(json::Object{{"id",id},{"index",index}});}
 SmallVector<Constant *,16> spans;json::Array populations,obligations;std::set<std::string> definitions;
 for(auto &item:*flow->getArray("storage")) {
  auto &storage=*item.getAsObject();if(!storage.getBoolean("definition").value_or(false))continue;
  if(storage.getString("duration")=="automatic")continue; // Drained source frames contain no live objects.
  std::string identity=string(storage,"debug_file")+":"+std::to_string(integer(storage,"line"))+":"+string(storage,"name")+
   ":"+storage.getString("function").value_or("").str()+"@"+storage.getString("translation_unit").value_or("").str();
  if(!definitions.insert(identity).second)continue;
  GlobalVariable *root=nullptr;DIType *rootType=nullptr;std::string failure;
  if(storage.getBoolean("thread_local").value_or(false))failure="thread_local_population";
  for(auto &global:module->globals()) {
   SmallVector<DIGlobalVariableExpression *,2> info;global.getDebugInfo(info);
   for(auto *entry:info) {
    auto *source=entry->getVariable();if(!source->getFile()||!source->isDefinition()||
      source->getName()!=storage.getString("name")||source->getLine()!=storage.getInteger("line")||
      file(source->getFile())!=storage.getString("debug_file"))continue;
    if(auto unit=storage.getString("translation_unit"))if(!sourceUnits[source].count(unit->str()))continue;
    // Different function statics can share spelling and even a source line.
    auto *scope=dyn_cast_or_null<DILocalScope>(source->getScope());
    auto *function=scope?scope->getSubprogram():nullptr;
    auto owner=storage.getString("function");
    if(bool(owner)!=bool(function))continue;
    if(owner) {
     auto found=functions.find(owner->str());
     if(found==functions.end())throw std::runtime_error("missing function-static source identity");
     auto &row=*found->second;
     if(!function->getFile()||function->getName()!=row.getString("name")||
        function->getLine()!=row.getInteger("line")||file(function->getFile())!=row.getString("debug_file"))continue;
    }
    if(entry->getExpression()->getNumElements())throw std::runtime_error("fragmented original static storage");
    if(root&&root!=&global)throw std::runtime_error("ambiguous original static storage: "+identity);
    root=&global;rootType=source->getType();
   }
  }
  if(!root)failure="missing_original_allocation";
  else if(root->isDeclaration()||root->isConstant()||root->isThreadLocal()||root->getAddressSpace())failure="non_mutable_static_allocation";
  else if(!root->getValueType()->isSized()||layout.getTypeAllocSize(root->getValueType()).isScalable()||
    storage.getInteger("bytes")!=layout.getTypeAllocSize(root->getValueType()).getFixedValue())failure="original_allocation_extent_differs";
  auto *views=storage.getArray("record_views");if(!views)throw std::runtime_error("source storage geometry required");
  for(auto &value:*views) {
   auto &view=*value.getAsObject();std::string reason=failure;
   auto type=types.find(string(view,"type"));if(type==types.end())throw std::runtime_error("unknown source record");
   auto *alternatives=view.getArray("union_alternatives"),*dimensions=view.getArray("dimensions");
   if(!alternatives||!dimensions)throw std::runtime_error("complete source geometry required");
   if(!alternatives->empty())reason="conditional_union_population";
   SmallVector<Constant *,4> shape;uint64_t count=1,tail=0;
   for(auto &d:*dimensions) {
    auto &dim=*d.getAsObject();auto n=dim.getInteger("count"),stride=dim.getInteger("stride_bits");
    if(!n||!stride||*n<=0||*stride<=0||*stride%8){reason="unknown_population_extent";break;}
    uint64_t add;
    if(__builtin_mul_overflow(count,uint64_t(*n),&count)||
       __builtin_mul_overflow(uint64_t(*n-1),uint64_t(*stride/8),&add)||__builtin_add_overflow(tail,add,&tail))
     throw std::runtime_error("population geometry overflow");
    shape.push_back(ConstantStruct::get(dimension,{ConstantInt::get(u64,*n),ConstantInt::get(u64,*stride/8)}));
   }
   uint64_t bits=integer(view,"offset_bits"),bytes=integer(view,"bytes"),extent=storage.getInteger("bytes").value_or(0),end;
   if(bits%8||!bytes||__builtin_add_overflow(bits/8,tail,&end)||end>extent||bytes>extent-end)reason="population_outside_allocation";
   if(!reason.empty()) {
    obligations.push_back(json::Object{{"storage",identity},{"type",type->first},{"reason",reason}});continue;
   }
   if(!matches(rootType,view,*sourceRecords.at(type->first)))throw std::runtime_error("source record geometry differs from original allocation: "+identity);
   Constant *sizes=ConstantPointerNull::get(pointer);
   if(!shape.empty()) {
    auto *array=ArrayType::get(dimension,shape.size());
    sizes=new GlobalVariable(*module,array,true,GlobalValue::PrivateLinkage,ConstantArray::get(array,shape),"__ebpfos_static_dimensions");
   }
   spans.push_back(ConstantStruct::get(span,{root,ConstantInt::get(u64,bits/8),ConstantInt::get(u64,bytes),
    ConstantInt::get(u64,extent),sizes,ConstantInt::get(u32,shape.size()),ConstantInt::get(u32,type->second)}));
   populations.push_back(json::Object{{"storage",identity},{"type",type->first},{"index",type->second},
    {"symbol",root->getName()},{"offset",bits/8},{"bytes",bytes},{"extent",extent},{"objects",count}});
  }
 }
 for(auto name:{"ebpfos_static_spans","ebpfos_static_span_count"})if(module->getNamedValue(name))
  throw std::runtime_error("static population output already exists");
 auto *array=ArrayType::get(span,spans.size());
 new GlobalVariable(*module,array,true,GlobalValue::ExternalLinkage,ConstantArray::get(array,spans),"ebpfos_static_spans");
 new GlobalVariable(*module,u32,true,GlobalValue::ExternalLinkage,ConstantInt::get(u32,spans.size()),"ebpfos_static_span_count");
 if(verifyModule(*module,&errs()))throw std::runtime_error("invalid static population module");
 std::error_code error;raw_fd_ostream out(argv[3],error);if(error)throw std::runtime_error(error.message());WriteBitcodeToFile(*module,out);
 e2::writeJson(argv[4],json::Object{{"records",std::move(records)},{"populations",std::move(populations)},
  {"obligations",std::move(obligations)},{"scope","original static allocation spans only; complete users, dynamic populations and stopped lifetime are epoch admission duties"}});
 return 0;
}catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
