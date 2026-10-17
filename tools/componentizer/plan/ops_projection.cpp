// SPDX-License-Identifier: GPL-2.0-only
// Compile an owner's declared BTF field path to a read-only LLVM projection.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/CommandLine.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/raw_ostream.h>
#include <set>
#include "ops_publication.h"
using namespace llvm;
static cl::opt<std::string> input("input",cl::Required), sourceName("function");
static cl::opt<std::string> tableName("table"), btfPath("btf",cl::Required), ownerBtf("owner-btf",cl::Required);
static cl::opt<std::string> path("path"), ownerName("owner"), memberName("member");
static cl::opt<std::string> ownerInput("owner-source"), factoryName("factory");
static cl::opt<std::string> name("name",cl::Required), output("out",cl::Required), report("report",cl::Required);
static cl::opt<unsigned> argument("argument",cl::init(0));
static DICompositeType *record(DIType *type) {
 while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)){
  if(derived->getTag()!=dwarf::DW_TAG_typedef&&derived->getTag()!=dwarf::DW_TAG_const_type)return nullptr;
  type=derived->getBaseType();
 }
 auto *result=dyn_cast_or_null<DICompositeType>(type);
 return result&&result->getTag()==dwarf::DW_TAG_structure_type?result:nullptr;
}
static DIDerivedType *sourcePointer(DIType *type) {
 while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)){
  if(derived->getTag()==dwarf::DW_TAG_pointer_type)return derived;
  if(derived->getTag()!=dwarf::DW_TAG_typedef&&derived->getTag()!=dwarf::DW_TAG_const_type)return nullptr;
  type=derived->getBaseType();
 }return nullptr;
}
static unsigned uniqueRecord(btf *types,StringRef name) {
 unsigned found=0;
 for(unsigned id=1;id<btf__type_cnt(types);++id){auto *t=btf__type_by_id(types,id);
  if(!btf_is_struct(t)||name!=btf__name_by_offset(types,t->name_off))continue;
  if(found)return 0;found=id;
 }return found;
}
static unsigned resolve(btf *types,unsigned id) {
 std::set<unsigned> seen;
 while(id&&seen.insert(id).second){auto *t=btf__type_by_id(types,id);if(!t)return 0;
  if(btf_is_typedef(t)||btf_is_const(t)){id=t->type;continue;}
  // Volatile accesses and type tags carry contracts this lowering does not
  // implement. Never silently erase them to obtain an ordinary pointer load.
  if(btf_is_volatile(t)||btf_is_restrict(t)||btf_is_type_tag(t))return 0;
  return id;
 }return 0;
}
struct Field {unsigned type,offset;};
static bool field(btf *types,unsigned id,StringRef name,Field &out) {
 auto *t=btf__type_by_id(types,id);if(!t||!btf_is_struct(t))return false;
 unsigned matches=0;
 for(unsigned i=0;i<btf_vlen(t);++i)if(name==btf__name_by_offset(types,btf_members(t)[i].name_off)){
  unsigned bits=btf_member_bit_offset(t,i);
  if(bits%8||btf_member_bitfield_size(t,i))return false;
  out={btf_members(t)[i].type,bits/8};++matches;
 }return matches==1;
}
#include "ops_owner_path.h"
int main(int argc,char **argv) {
 cl::ParseCommandLineOptions(argc,argv);LLVMContext context;SMDiagnostic diagnostic;
 auto fail=[](const Twine &message){errs()<<"ops-projection: "<<message<<'\n';return 1;};
 auto source=parseIRFile(input,diagnostic,context);if(!source){diagnostic.print(argv[0],errs());return 1;}
 ops_publication::Choice publication;std::string publicationError;
 if(!ops_publication::select(*source,sourceName,tableName,publication,publicationError))return fail(publicationError);
 auto *root=publication.root;auto *table=publication.table;
 if(!root||root->isDeclaration()||argument>=root->arg_size()||!root->getArg(argument)->getType()->isPointerTy()||
    root->isVarArg()||!table||!table->isConstant()||!isa<StructType>(table->getValueType()))return fail("missing source interface");
 auto *scope=root->getSubprogram();SmallVector<DIGlobalVariableExpression *,2> globals;table->getDebugInfo(globals);
 if(!scope||scope->getType()->getTypeArray().size()<=argument+1||globals.size()!=1)return fail("source declarations are required");
 auto *rootPointer=sourcePointer(dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[argument+1]));
 auto *rootRecord=rootPointer?record(rootPointer->getBaseType()):nullptr;
 auto *tableRecord=record(globals[0]->getVariable()->getType());
 if(!rootRecord||!tableRecord||rootRecord->getName().empty()||tableRecord->getName().empty())return fail("named source records are required");
 btf *types=btf__parse(btfPath.c_str(),nullptr),*owners=btf__parse(ownerBtf.c_str(),nullptr);
 if(libbpf_get_error(types)||libbpf_get_error(owners))return fail("cannot read BTF");
 struct Guard {btf *a,*b;~Guard(){btf__free(a);btf__free(b);}} guard{types,owners};
 unsigned pointer=source->getDataLayout().getPointerSize();
 if(pointer!=btf__pointer_size(types)||pointer!=btf__pointer_size(owners))return fail("pointer ABI differs");
 std::string rootName=rootRecord->getName().str();
 json::Object discovery;
 if(!ownerInput.empty()){
  if(factoryName.empty()||!path.empty()||!ownerName.empty()||!memberName.empty())return fail("owner-source requires a factory and replaces path/owner/member");
  // Analysis-only inputs must not intern their metadata kinds in the output
  // context. Even an unused kind changes the bitcode writer's kind table.
  LLVMContext allocationContext;
  auto allocation=parseIRFile(ownerInput,diagnostic,allocationContext);if(!allocation){diagnostic.print(argv[0],errs());return 1;}
  owner_path::Choice choice;std::string error;
  if(!owner_path::discover(*allocation,*root,argument,rootRecord,tableRecord,types,owners,factoryName,choice,error))return fail(error);
  path=choice.path;ownerName=choice.owner;memberName=choice.member;discovery=std::move(choice.evidence);
 }else if(path.empty()||ownerName.empty()||memberName.empty()||!factoryName.empty())return fail("supply path/owner/member, or owner-source and factory");
 unsigned current=uniqueRecord(types,rootName),owner=uniqueRecord(owners,ownerName.getValue());
 if(!current||!owner)return fail("missing or ambiguous root/owner record");
 if(btf__type_by_id(types,current)->size*8ULL!=rootRecord->getSizeInBits())return fail("source root layout size differs");
 SmallVector<StringRef,8> members;StringRef(path).split(members,'.',-1,true);
 if(members.empty()||llvm::any_of(members,[](StringRef member){return member.empty();}))return fail("empty pointer path member");
 struct Step {std::string record,member;unsigned offset;};SmallVector<Step,8> steps;
 unsigned pointee=0;
 for(unsigned i=0;i<members.size();++i){
  auto *container=btf__type_by_id(types,current);Field f;
  if(!field(types,current,members[i],f))return fail("missing, ambiguous or bitfield path member");
  unsigned resolved=resolve(types,f.type);auto *t=btf__type_by_id(types,resolved);
  if(!resolved||!t||!btf_is_ptr(t)||f.offset>container->size||pointer>container->size-f.offset)
   return fail("path member is not a complete ordinary pointer");
  DIDerivedType *declared=nullptr;
  for(auto *element:rootRecord->getElements())if(auto *candidate=dyn_cast<DIDerivedType>(element))
   if(candidate->getTag()==dwarf::DW_TAG_member&&candidate->getName()==members[i]){
    if(declared)return fail("ambiguous source path member");declared=candidate;
   }
  auto *sourcePtr=declared?sourcePointer(declared->getBaseType()):nullptr;
  if(!sourcePtr||declared->isBitField()||declared->getOffsetInBits()!=f.offset*8ULL)
   return fail("source path member layout differs from BTF");
  steps.push_back({btf__name_by_offset(types,container->name_off),members[i].str(),f.offset});
  pointee=t->type?resolve(types,t->type):0;
  if(t->type&&!pointee)return fail("pointee has an unsupported contract");
  auto *sourcePointee=sourcePtr->getBaseType();
  if(!pointee&&sourcePointee)return fail("source path pointee differs from BTF void pointer");
  if(pointee){auto *next=btf__type_by_id(types,pointee);auto *declaredRecord=record(sourcePointee);
   if(!next||!btf_is_struct(next)||!declaredRecord||declaredRecord->getName()!=btf__name_by_offset(types,next->name_off))
    return fail("source path pointee differs from BTF");
  }
  if(i+1<members.size()){
   auto *next=btf__type_by_id(types,pointee);
   if(!pointee||!next||!btf_is_struct(next))return fail("interior path does not reach a record");
   rootRecord=record(sourcePtr->getBaseType());
   if(!rootRecord||rootRecord->getName()!=btf__name_by_offset(types,next->name_off))return fail("source path pointee differs from BTF");
   current=pointee;
  }
 }
 auto *ownerType=btf__type_by_id(owners,owner);
 if(pointee){auto *t=btf__type_by_id(types,pointee);
  if(!btf_is_struct(t)||ownerName!=btf__name_by_offset(types,t->name_off)||t->size!=ownerType->size)
   return fail("typed path does not reach the declared owner");
 }
 Field target;if(!field(owners,owner,memberName,target))return fail("missing or bitfield owner member");
 unsigned targetId=resolve(owners,target.type);auto *targetType=btf__type_by_id(owners,targetId);
 if(!targetId||!targetType||!btf_is_struct(targetType)||tableRecord->getName()!=btf__name_by_offset(owners,targetType->name_off)||
    tableRecord->getSizeInBits()!=targetType->size*8ULL||source->getDataLayout().getTypeAllocSize(table->getValueType())!=targetType->size)
  return fail("owner member differs from the source operations record");
 if(target.offset>ownerType->size||targetType->size>ownerType->size-target.offset)return fail("owner member exceeds its allocation");
 auto module=std::make_unique<Module>("btf-owner-projection",context);
 module->setDataLayout(source->getDataLayout());module->setTargetTriple(source->getTargetTriple());
 SmallVector<Type *,8> parameters;for(auto &arg:root->args()){
  if(!arg.getType()->isPointerTy()||arg.getType()->getPointerAddressSpace())return fail("only native pointer parameters are supported");parameters.push_back(arg.getType());
 }
 auto *fn=Function::Create(FunctionType::get(PointerType::getUnqual(context),parameters,false),GlobalValue::ExternalLinkage,name,*module);
 fn->setMemoryEffects(MemoryEffects::readOnly());fn->addFnAttr(Attribute::NoUnwind);fn->addFnAttr(Attribute::WillReturn);
 DIBuilder debug(*module);auto *file=debug.createFile("BTF-owner-path","eBPFOS");
 auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"eBPFOS BTF field-path compiler",true,"",0);
 auto *targetDI=debug.createStructType(unit,tableRecord->getName(),file,1,targetType->size*8ULL,0,DINode::FlagZero,nullptr,debug.getOrCreateArray({}));
 SmallVector<Metadata *,8> signature{debug.createPointerType(targetDI,pointer*8)};
 for(unsigned i=0;i<parameters.size();++i)signature.push_back(debug.createPointerType(nullptr,pointer*8));
 auto *sp=debug.createFunction(unit,name,name,file,1,debug.createSubroutineType(debug.getOrCreateTypeArray(signature)),1,DINode::FlagZero,DISubprogram::SPFlagDefinition);
 fn->setSubprogram(sp);IRBuilder<> builder(BasicBlock::Create(context,"entry",fn));
 builder.SetCurrentDebugLocation(DILocation::get(context,1,1,sp));Value *base=fn->getArg(argument);
 json::Array facts;
 for(auto &step:steps){
  auto *address=builder.CreateInBoundsGEP(builder.getInt8Ty(),base,builder.getInt64(step.offset));
  auto *load=builder.CreateLoad(PointerType::getUnqual(context),address);load->setAlignment(Align(1));base=load;
  facts.push_back(json::Object{{"record",step.record},{"member",step.member},{"byte_offset",step.offset},{"operation","load pointer"}});
 }
 // Model just the selected field and its containing extent, using the actual
 // source LLVM table type for the returned GEP. Unrelated owner bytes stay opaque.
 auto *layout=StructType::get(context,{ArrayType::get(builder.getInt8Ty(),target.offset),table->getValueType(),
  ArrayType::get(builder.getInt8Ty(),ownerType->size-target.offset-targetType->size)},true);
 auto *result=builder.CreateStructGEP(layout,base,1);builder.CreateRet(result);
 facts.push_back(json::Object{{"record",ownerName.getValue()},{"member",memberName.getValue()},
  {"byte_offset",target.offset},{"operation","record address"}});
 debug.finalize();module->addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
 if(verifyModule(*module,&errs()))return fail("generated projection is invalid");
 std::error_code error;raw_fd_ostream bitcode(output,error);if(error)return fail(error.message());
 WriteBitcodeToFile(*module,bitcode);bitcode.close();if(bitcode.has_error())return fail("bitcode write failed");
 raw_fd_ostream data(report,error);if(error)return fail(error.message());
 json::Object resultFacts{{"function",name.getValue()},{"root",rootName},
  {"argument",argument.getValue()},{"owner",ownerName.getValue()},{"owner_bytes",ownerType->size},
  {"target",tableRecord->getName()},{"target_bytes",targetType->size},{"void_owner_bridge",pointee==0},{"steps",std::move(facts)}};
 if(!ownerInput.empty())resultFacts["discovery"]=std::move(discovery);
 data<<formatv("{0:2}\n",json::Value(std::move(resultFacts)));
 data.close();return data.has_error()?fail("report write failed"):0;
}
