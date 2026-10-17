// SPDX-License-Identifier: GPL-2.0-only
// Build complete fixed native interfaces for configured printf va_list APIs.
#include "formatted_list_words.h"
#include "formatted_list_name.h"
#include "string_contract_types.h"
#include "declarations.h"
#include "inline_packet_body.h"
#include "../btf_image_types.h"
#include "../btf_object_layout.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <filesystem>
#include <fstream>
using namespace llvm;using namespace ebpfos::native_set;
static std::unique_ptr<Module> load(StringRef path,LLVMContext &context) {
 SMDiagnostic error;auto m=parseIRFile(path,error,context);if(!m){error.print("formatted-list",errs());exit(1);}return m;
}
static json::Value readJSON(StringRef path) {
 auto input=MemoryBuffer::getFile(path);if(!input)report_fatal_error("missing formatted-list input");
 auto value=json::parse((*input)->getBuffer());if(!value || !value->getAsArray())report_fatal_error("invalid formatted-list input");return std::move(*value);
}
int main(int argc,char **argv) {
 if(argc==4 && StringRef(argv[1])=="inventory") {
  auto formats=readJSON(argv[3]);std::map<std::string,unsigned> indices;
  for(auto &v:*formats.getAsArray()) {
   auto *o=v.getAsObject();auto *a=o?o->getArray("printf"):nullptr;
   if(a && a->size()==1)if(auto *p=(*a)[0].getAsObject();p && p->getInteger("first")==0 && p->getInteger("index"))
    indices[o->getString("function")->str()]=*p->getInteger("index");
  }
  json::Array rows;
  for(auto &file:std::filesystem::directory_iterator(argv[2]))if(file.path().extension()==".bc") {
   LLVMContext c;auto m=load(file.path().string(),c);
   for(Function &f:*m)for(Instruction &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i))
    if(auto *callee=call->getCalledFunction();callee && indices.count(callee->getName().str()) && call->arg_size()) {
     auto p=recoverFormattedListWords(*call,indices.at(callee->getName().str()),call->arg_size()-1);
     rows.push_back(json::Object{{"unit",file.path().filename().string()},{"caller",f.getName().str()},
       {"callee",callee->getName().str()},{"format_index",p.formatIndex},{"list_index",p.listIndex},
       {"profile",p.profile},{"saved_prefix",p.savedPrefix},{"format",p.format},{"words",unsigned(p.words.size())},{"reason",p.reason}});
    }
  }
  outs()<<json::Value(std::move(rows))<<'\n';return 0;
 }
 if(argc!=10){errs()<<"usage: formatted-list-entries NATIVE BTF DEF CLANG_FORMATS PROFILES OUTPUT FRAGMENT OUTPUT_BTF REPORT\n";return 2;}
 LLVMContext c;auto m=load(argv[1],c);ebpfos::ImageTypes image(argv[2],m->getDataLayout());auto list=read(argv[3]);
 auto annotations=readJSON(argv[4]);std::map<std::string,unsigned> configured;
 for(auto &v:*annotations.getAsArray())if(auto *o=v.getAsObject();o && o->getArray("printf") && o->getArray("printf")->size()==1)if(auto *a=(*o->getArray("printf"))[0].getAsObject();a && a->getInteger("first")==0 && a->getInteger("index"))configured[o->getString("function")->str()]=*a->getInteger("index");
 auto profiles=readJSON(argv[5]);std::set<std::tuple<std::string,unsigned,unsigned,std::string,std::string,std::string>> requests;
 for(auto &v:*profiles.getAsArray())if(auto *p=v.getAsObject();p && p->getString("reason")=="")
  requests.emplace(p->getString("callee")->str(),*p->getInteger("format_index"),*p->getInteger("list_index"),p->getString("profile")->str(),p->getString("format")->str(),p->getString("saved_prefix")->str());
 DIBuilder debug(*m,true);auto *word=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
 unsigned wordType=0;for(unsigned i=1;i<btf__type_cnt(image.image.data);++i){auto *t=image.image.type(i);if(btf_is_int(t) && t->size==8 && btf_int_bits(t)==64 && !btf_int_encoding(t) && !btf_int_offset(t) && image.image.name(i)=="unsigned long long"){wordType=i;break;}}
 if(!wordType){int id=btf__add_int(image.image.data,"unsigned long long",8,0);if(id<0)report_fatal_error("cannot append word type");wordType=id;}
 std::ofstream fragment(argv[7]);json::Array rows;
 for(auto &[original,fmt,va,profile,format,savedPrefix]:requests) {
  json::Object row{{"function",original},{"format",format},{"profile",profile}};std::string reason;
  auto *body=m->getFunction(original);auto *scope=body?body->getSubprogram():nullptr;
  auto sig=scope && scope->getType()?scope->getType()->getTypeArray():DITypeRefArray();
  auto ids=image.image.find(BTF_KIND_FUNC,original);auto *p=ids.size()==1?image.image.type(image.image.type(ids[0])->type):nullptr;
  auto registered=list.entries.find(original);unsigned count=body?body->arg_size():0;
  if(!body || body->isDeclaration() || body->isInterposable() || body->isVarArg() || body->getCallingConv()!=CallingConv::C || body->getAddressSpace() ||
      body->hasFnAttribute(Attribute::Naked) || body->hasFnAttribute(Attribute::NoReturn) || body->hasFnAttribute(Attribute::ReturnsTwice) ||
      !scope || !scope->getAnnotations().empty() || sig.size()!=count+1 || (!body->getReturnType()->isVoidTy() && !(body->getReturnType()->isIntegerTy() && body->getReturnType()->getIntegerBitWidth()<=64)))reason="missing ordinary complete native C body";
  else if(registered==list.entries.end() || !p || !btf_is_func_proto(p) || btf_vlen(p)!=count || fmt>=count || va>=count || fmt==va ||
      image.functionSignatureTags.count(ids[0]) || !kernelStringParameter(image.image,btf_params(p)[fmt].type))reason="missing ordinary native prototype";
  bool valid=reason.empty();
  if(valid) {
   valid=image.describesParameter(p->type,dyn_cast_or_null<DIType>(sig[0]));
   for(unsigned i=0;i<count;++i) {
    auto *physical=body->getArg(i)->getType();valid &= (physical->isIntegerTy() && physical->getIntegerBitWidth()<=64) || (physical->isPointerTy() && !physical->getPointerAddressSpace());
    valid &= objectParameterLayout(image,btf_params(p)[i].type,dyn_cast_or_null<DIType>(sig[i+1]));
    if(i!=fmt && i!=va && physical->isPointerTy()) {
     auto *pointer=image.image.type(image.image.strip(btf_params(p)[i].type,false));
     auto *object=pointer && btf_is_ptr(pointer)?image.image.type(image.image.strip(pointer->type,false)):nullptr;
     // Nominal records retain their original checked interface. Raw scalar,
     // byte and void buffers need a separate explicit span contract.
     valid &= object && (btf_is_struct(object) || btf_is_union(object));
    }
    for(Attribute a:body->getAttributes().getParamAttrs(i))if(a.isTypeAttribute() || a.isStringAttribute() || a.hasAttribute(Attribute::InReg) || a.hasAttribute(Attribute::Nest) || a.hasAttribute(Attribute::SwiftSelf) || a.hasAttribute(Attribute::SwiftError))valid=false;
    StringRef name=btf__name_by_offset(image.image.data,btf_params(p)[i].name_off);if(name.contains("__"))valid=false;
   }
   for(auto &contract:list.contracts)if(contract.arguments[0]==original)valid=false;
   for(Instruction &i:instructions(body))if(auto *d=dyn_cast<DbgVariableIntrinsic>(&i);d && d->getVariable()->getArg() && d->getVariable()->getScope()==scope && !d->getVariable()->getAnnotations().empty())valid=false;
   auto *pointer=image.image.type(image.image.strip(btf_params(p)[va].type,false));
   auto *record=pointer && btf_is_ptr(pointer)?image.image.type(image.image.strip(pointer->type,false)):nullptr;
   valid &= record && btf_is_struct(record) && record->size==24 && btf_vlen(record)==4 && image.image.name(image.image.strip(pointer->type,false))=="__va_list_tag";
   if(valid)for(unsigned i=0;i<4;++i){auto member=btf_members(record)[i];auto *t=image.image.type(image.image.strip(member.type,false));valid &= btf_member_bit_offset(record,i)==(i<2?i*32:(i-1)*64) && !btf_member_bitfield_size(record,i) && (i<2?btf_is_int(t) && t->size==4 && btf_int_bits(t)==32 && !btf_int_offset(t) && !btf_int_encoding(t):btf_is_ptr(t));}
   if(!valid)reason="native source layout or contracts differ";
  }
  if(reason.empty() && (!configured.count(original) || configured.at(original)!=fmt))reason="missing unique configured printf va_list contract";
  if(reason.empty() && (!variadicFormatMatches(format,profile) || profile.find_first_not_of("ws")!=std::string::npos))reason="unsupported typed format";
  unsigned resultType=p && btf_is_func_proto(p)?p->type:0;
  SmallVector<Type *,16> logical;SmallVector<Metadata *,16> descriptions;SmallVector<unsigned,16> nativeTypes;SmallVector<std::string,16> names;
  if(reason.empty()) {
   for(unsigned i=0;i<count;++i)if(i!=fmt && i!=va){logical.push_back(body->getArg(i)->getType());descriptions.push_back(sig[i+1]);nativeTypes.push_back(btf_params(p)[i].type);names.push_back(btf__name_by_offset(image.image.data,btf_params(p)[i].name_off));}
   for(unsigned i=0;i<profile.size();++i){bool string=profile[i]=='s';logical.push_back(string?static_cast<Type *>(PointerType::get(c,0)):Type::getInt64Ty(c));descriptions.push_back(string?sig[fmt+1]:word);nativeTypes.push_back(string?btf_params(p)[fmt].type:wordType);names.push_back("value"+std::to_string(i)+(string?"__str":""));}
  }
  auto order=formattedListOrder(logical);unsigned direct=logical.size()>5?4:logical.size();
  if(reason.empty() && (logical.size()>16 || order.size()!=logical.size()))reason="more than four pointer words or sixteen physical values";
  std::string symbol=formattedListName(original,fmt,va,profile,format,savedPrefix);
  if(reason.empty() && (symbol.size()>=512 || m->getNamedValue(symbol) || !image.image.find(BTF_KIND_FUNC,symbol).empty()))reason="existing or overlong native interface";
  if(!reason.empty()){row["reason"]=reason;row["status"]="refused";rows.push_back(std::move(row));continue;}
  SmallVector<Type *,5> physical;SmallVector<Metadata *,6> types{sig[0]};SmallVector<std::pair<std::string,unsigned>,5> parameters;
  for(unsigned i=0;i<direct;++i){unsigned j=order[i];physical.push_back(logical[j]);types.push_back(descriptions[j]);parameters.push_back({names[j],nativeTypes[j]});}
  unsigned tail=logical.size()-direct;
  if(tail) {
   int record=btf__add_struct(image.image.data,("ebpfos_fmt_tail_"+std::to_string(tail)).c_str(),tail*8);if(record<0)report_fatal_error("cannot append scalar tail");
   SmallVector<Metadata *,16> members;for(unsigned i=0;i<tail;++i){if(!logical[order[i+direct]]->isIntegerTy())report_fatal_error("non-scalar tail");std::string name="slot"+std::to_string(i);if(btf__add_field(image.image.data,name.c_str(),wordType,i*64,0)<0)report_fatal_error("cannot append scalar member");members.push_back(debug.createMemberType(scope->getScope(),name,scope->getFile(),0,64,64,i*64,DINode::FlagZero,word));}
   auto *description=debug.createStructType(scope->getScope(),"ebpfos_fmt_tail_"+std::to_string(tail),scope->getFile(),0,tail*64,64,DINode::FlagZero,nullptr,debug.getOrCreateArray(members));
   int pointer=btf__add_ptr(image.image.data,record);if(pointer<0)report_fatal_error("cannot append scalar tail pointer");
   physical.push_back(PointerType::get(c,0));types.push_back(debug.createPointerType(description,64));parameters.push_back({"tail",unsigned(pointer)});
  }
  auto *entry=Function::Create(FunctionType::get(body->getReturnType(),physical,false),GlobalValue::ExternalLinkage,symbol,*m);entry->setCallingConv(CallingConv::C);
  entry->setAttributes(AttributeList::get(c,body->getAttributes().getFnAttrs(),body->getAttributes().getRetAttrs(),{}));
  entry->removeFnAttr(Attribute::AllocSize);entry->removeFnAttr(Attribute::AlwaysInline);entry->addFnAttr(Attribute::NoInline);
  // Removed formals become local or immutable global storage. Their old
  // ArgMem summary and parameter indexes no longer describe this interface.
  // Keep the actual kernel target/no-FPU/no-red-zone attributes unchanged.
  entry->setMemoryEffects(MemoryEffects::unknown());
  auto *entryScope=debug.createFunction(scope->getScope(),symbol,symbol,scope->getFile(),scope->getLine(),debug.createSubroutineType(debug.getOrCreateTypeArray(types)),scope->getScopeLine(),DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);entryScope->replaceUnit(scope->getUnit());entry->setSubprogram(entryScope);
  IRBuilder<> b(BasicBlock::Create(c,"entry",entry));b.SetCurrentDebugLocation(DILocation::get(c,scope->getLine(),0,entryScope));
  SmallVector<Value *,16> values(logical.size(),nullptr);
  for(unsigned i=0;i<direct;++i)values[order[i]]=entry->getArg(i);
  for(unsigned i=0;i<tail;++i)values[order[direct+i]]=b.CreateTruncOrBitCast(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),entry->getArg(direct),i)),logical[order[direct+i]]);
  auto *formatPointer=b.CreateGlobalStringPtr(format,"ebpfos.literal.format");
  SmallVector<Value *,8> args;unsigned j=0;for(unsigned i=0;i<count;++i)args.push_back(i==fmt?formatPointer:i==va?nullptr:values[j++]);
  SmallVector<Value *,16> savedValues;
  for(char index:savedPrefix) {
   unsigned i=index-'0';if(i>=count || i==va || !args[i] || (!args[i]->getType()->isPointerTy() && !args[i]->getType()->isIntegerTy(64)))report_fatal_error("invalid saved fixed argument");savedValues.push_back(args[i]);
  }
  unsigned prefix=logical.size()-profile.size();for(unsigned i=0;i<profile.size();++i)savedValues.push_back(values[prefix+i]);
  SmallVector<Type *,16> slots;for(Value *value:savedValues)slots.push_back(value->getType());while(slots.size()<7)slots.push_back(b.getInt64Ty());
  auto *registers=StructType::get(c,ArrayRef<Type *>(slots).take_front(6));auto *overflowType=StructType::get(c,ArrayRef<Type *>(slots).drop_front(6));
  auto *saved=b.CreateAlloca(registers);saved->setAlignment(Align(8));
  auto *overflow=b.CreateAlloca(overflowType);overflow->setAlignment(Align(8));
  for(unsigned i=0;i<savedValues.size();++i)b.CreateStore(savedValues[i],i<6?b.CreateStructGEP(registers,saved,i):b.CreateStructGEP(overflowType,overflow,i-6));
  auto *listType=StructType::get(c,{b.getInt32Ty(),b.getInt32Ty(),b.getPtrTy(),b.getPtrTy()});auto *frame=b.CreateAlloca(listType);frame->setAlignment(Align(8));
  b.CreateStore(b.getInt32(savedPrefix.size()*8),b.CreateStructGEP(listType,frame,0));b.CreateStore(b.getInt32(48),b.CreateStructGEP(listType,frame,1));b.CreateStore(overflow,b.CreateStructGEP(listType,frame,2));b.CreateStore(saved,b.CreateStructGEP(listType,frame,3));args[va]=frame;
  auto *call=b.CreateCall(body,args);call->setCallingConv(CallingConv::C);call->setAttributes(body->getAttributes());if(body->getReturnType()->isVoidTy())b.CreateRetVoid();else b.CreateRet(call);
  auto inlined=inlinePacketBody(*call);if(!inlined.isSuccess())report_fatal_error("cannot inline actual formatted-list body");
  for(unsigned i=0;i<entry->arg_size();++i){entry->getArg(i)->setName(parameters[i].first);auto *variable=debug.createParameterVariable(entryScope,parameters[i].first,i+1,scope->getFile(),scope->getLine(),cast<DIType>(types[i+1]),true);debug.insertDbgValueIntrinsic(entry->getArg(i),variable,debug.createExpression(),DILocation::get(c,scope->getLine(),0,entryScope),&entry->getEntryBlock().front());}
  appendToCompilerUsed(*m,{entry});
  int proto=btf__add_func_proto(image.image.data,resultType);if(proto<0)report_fatal_error("cannot append list prototype");
  for(auto &[name,type]:parameters)if(btf__add_func_param(image.image.data,name.c_str(),type)<0)report_fatal_error("cannot append list formal");
  int function=btf__add_func(image.image.data,symbol.c_str(),BTF_FUNC_GLOBAL,proto);if(function<0 || btf__add_decl_tag(image.image.data,"bpf_kfunc",function,-1)<0)report_fatal_error("cannot append list interface");
  fragment<<"NATIVE_FUNCTION(\""<<symbol<<".source-list\", "<<symbol<<", "<<registered->second.arguments.back()<<")\n";
  row["status"]="exported";row["native"]=symbol;row["physical_arguments"]=entry->arg_size();row["scalar_tail"]=tail;rows.push_back(std::move(row));
 }
 debug.finalize();if(verifyModule(*m,&errs()))return 1;
 std::error_code error;raw_fd_ostream output(argv[6],error);if(error)return 1;WriteBitcodeToFile(*m,output);
 unsigned size=0;auto *data=btf__raw_data(image.image.data,&size);raw_fd_ostream btf(argv[8],error);if(error || !data)return 1;btf.write(static_cast<const char *>(data),size);
 raw_fd_ostream report(argv[9],error);if(error)return 1;report<<json::Value(std::move(rows))<<'\n';return 0;
}
