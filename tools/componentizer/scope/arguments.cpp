// SPDX-License-Identifier: GPL-2.0-only
// Experimental argument contracts for the approved verifier scopes. This tool
// does not change the default compiler pipeline or insert executable checks.
#include "../btf/btf_object_layout.h"
#include "../idioms/image_nonnull_arguments.h"
#include "../idioms/writable_source_record_arguments.h"
#include "tiers.h"
#include "source_context.h"
#include "body_scope.h"
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/DebugInfo.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <fstream>
#include <zlib.h>
using namespace llvm;

static std::string unpack(const std::string &path) {
  gzFile file=gzopen(path.c_str(),"rb");
  if(!file)report_fatal_error("cannot read scope input");
  std::string data;char buffer[65536];int bytes;
  while((bytes=gzread(file,buffer,sizeof(buffer)))>0)data.append(buffer,bytes);
  int status=gzclose(file);
  if(bytes<0 || status!=Z_OK)report_fatal_error("invalid compressed scope input");
  return data;
}
static std::set<std::string> tags(DILocalVariable &variable) {
  std::set<std::string> result;
  if(auto *annotations=dyn_cast_or_null<MDNode>(variable.getRawAnnotations()))for(const auto &operand:annotations->operands()) {
    auto *tag=dyn_cast_or_null<MDTuple>(operand.get());
    auto *kind=tag && tag->getNumOperands()==2?dyn_cast<MDString>(tag->getOperand(0)):nullptr;
    auto *value=kind?dyn_cast<MDString>(tag->getOperand(1)):nullptr;
    if(!kind || !value || kind->getString()!="btf_decl_tag")result.insert("unsupported");
    else result.insert(value->getString().str());
  }
  return result;
}
// Observe only compiler-owned nominal object profiles. Explicit source tags,
// nullable or mixed profiles and erased physical interfaces remain distinct.
// These facts add known assumptions; they never complete a historical tier.
static json::Object argumentContracts(Function &function) {
  json::Object report{{"status","observed"},{"options",nullptr},{"arguments",json::Array()}};
  auto *scope=function.getSubprogram();
  if(!scope || !scope->getType()) {report["status"]="missing_debug_signature";return report;}
  auto signature=scope->getType()->getTypeArray();
  if(signature.size()!=function.arg_size()+1) {report["status"]="physical_signature_mismatch";return report;}
  std::set<std::string> options;json::Array arguments;
  for(auto &argument:function.args()) {
    unsigned index=argument.getArgNo();
    if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
        !function.getAttributes().hasParamAttr(index,"ebpfos.typed.object"))continue;
    auto *source=dyn_cast_or_null<DIType>(signature[index+1]);
    auto *record=ebpfos::readonlySourceRecordType(argument,source);
    if(!record || !llvm::any_of(argument.users(),[](User *user){return !isa<DbgInfoIntrinsic>(user);}))continue;
    SmallPtrSet<DILocalVariable *,8> variables;
    auto collect=[&](DILocalVariable *variable) {
      if(variable && variable->getScope()==scope && variable->getArg()==index+1)variables.insert(variable);
    };
    for(auto *node:scope->getRetainedNodes())collect(dyn_cast<DILocalVariable>(node));
    for(auto &instruction:instructions(function)) {
      if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))collect(debug->getVariable());
      for(auto &debug:instruction.getDbgValueRange())collect(debug.getVariable());
    }
    if(variables.empty())continue;
    auto profile=tags(**variables.begin());
    if(!llvm::all_of(variables,[&](DILocalVariable *variable){return variable->getType()==source && tags(*variable)==profile;}))continue;
    std::string option;
    bool mandatory=false;
    if(profile==std::set<std::string>{"arg:untrusted"} &&
        function.getAttributes().hasParamAttr(index,"ebpfos.inferred.read.object"))option="A";
    else if(profile==std::set<std::string>{"arg:trusted"} &&
        (mandatory=ebpfos::requiresIncomingMemoryObject(argument,record->getSizeInBits()/8)))option="B";
    if(option.empty())continue;
    options.insert(option);
    arguments.push_back(json::Object{{"argument",index},{"option",option},
        {"profile",option=="A"?"arg:untrusted":"arg:trusted"},
        {"record_bytes",record->getSizeInBits()/8},{"mandatory_source_access",mandatory}});
  }
  json::Array values;for(auto &option:options)values.push_back(option);
  report["options"]=std::move(values);report["arguments"]=std::move(arguments);return report;
}
// This complete emitted-body test proves that no memory, indirect-call or
// CPU/context narrowing is used. It does not establish verifier admission.
static bool scalarBodyWithoutNarrowing(Function &function) {
  if(function.isVarArg() || (!function.getReturnType()->isVoidTy() &&
      !function.getReturnType()->isIntegerTy()))return false;
  if(auto *scope=function.getSubprogram())
    if(!scope->getAnnotations().empty())return false;
  for(auto &argument:function.args())if(!argument.getType()->isIntegerTy())return false;
  for(auto &instruction:instructions(function)) {
    if(instruction.mayReadOrWriteMemory())return false;
    if(auto *call=dyn_cast<CallBase>(&instruction)) {
      auto *callee=call->getCalledFunction();
      if(!callee || !callee->isIntrinsic() || call->mayHaveSideEffects())return false;
      // Memory effects alone do not exclude context observations such as
      // llvm.thread.pointer. Admit only integer operations and debug records.
      if(callee->getName().starts_with("llvm.dbg."))continue;
      switch(callee->getIntrinsicID()) {
      case Intrinsic::bswap: case Intrinsic::bitreverse:
      case Intrinsic::ctpop: case Intrinsic::ctlz: case Intrinsic::cttz:
      case Intrinsic::abs: case Intrinsic::smax: case Intrinsic::smin:
      case Intrinsic::umax: case Intrinsic::umin:
      case Intrinsic::fshl: case Intrinsic::fshr:
      case Intrinsic::sadd_with_overflow: case Intrinsic::uadd_with_overflow:
      case Intrinsic::ssub_with_overflow: case Intrinsic::usub_with_overflow:
      case Intrinsic::smul_with_overflow: case Intrinsic::umul_with_overflow:
      case Intrinsic::sadd_sat: case Intrinsic::uadd_sat:
      case Intrinsic::ssub_sat: case Intrinsic::usub_sat:
      case Intrinsic::sshl_sat: case Intrinsic::ushl_sat:
      case Intrinsic::expect: case Intrinsic::expect_with_probability:
        break;
      default:return false;
      }
    }
  }
  return true;
}
static json::Object scopeRecord(Function &function, ebpfos::scope::BodyScope &bodies) {
  auto *metadata=function.getMetadata("ebpfos.verifier.scope");
  json::Object report{{"function",function.getName()},
      {"scope_record_status",metadata?"recorded":"absent"},
      {"scope_body_without_narrowing",scalarBodyWithoutNarrowing(function)},
      {"scope_argument_contracts",argumentContracts(function)},
      {"verifier_scope_options",nullptr},{"verifier_scope_enabled",nullptr}};
  if(auto *enabled=function.getMetadata("ebpfos.verifier.enabled")) {
    json::Array values;bool valid=true;
    for(auto &operand:enabled->operands()) {
      auto *value=dyn_cast_or_null<MDString>(operand.get());
      if(!value || (value->getString()!="E" && value->getString()!="F")){valid=false;break;}
      values.push_back(value->getString());
    }
    if(valid)report["verifier_scope_enabled"]=std::move(values);
  }
  // The source unit contains this function and its retained callees, before
  // a diagnostic loader can add argument factories. Their assumptions belong
  // to this unit's call closure, not to unrelated functions in a load object.
  json::Array members;std::set<std::string> unitOptions;bool complete=true;
  for(Function &member:*function.getParent())if(!member.isDeclaration()) {
    members.push_back(member.getName());
    for(Instruction &instruction:instructions(member))if(auto *call=dyn_cast<CallBase>(&instruction))
      if(auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases()))
        if(callee->isDeclaration() && !callee->isIntrinsic() && !ebpfos::koperationFunction(instruction))
          complete=false;

    auto *record=member.getMetadata("ebpfos.verifier.scope");
    auto argument=argumentContracts(member);
    auto *arguments=argument.getArray("options");
    bool known=record && member.getMetadata("ebpfos.verifier.enabled") && arguments;
    if(record)for(auto &operand:record->operands()) {
      auto *value=dyn_cast_or_null<MDString>(operand.get());
      if(value && value->getString().size()==1 && StringRef("ABCDEF").contains(value->getString()))
        unitOptions.insert(value->getString().str());
      else known=false;
    }
    if(arguments)for(auto &option:*arguments)if(auto value=option.getAsString())unitOptions.insert(value->str());
    complete &= known || bodies.facts.at(&member).complete();
  }
  json::Array unitValues;for(auto &option:unitOptions)unitValues.push_back(option);
  report["scope_unit_members"]=std::move(members);
  report["scope_unit_options"]=std::move(unitValues);
  report["scope_unit_complete"]=complete;
  auto &body=bodies.facts.at(&function);
  report["scope_closed_scalar_candidate"]=body.complete();
  report["scope_closed_scalar_stop"]=body.stop;
  report["scope_closed_scalar_local_stop"]=body.localStop;
  report["scope_private_stack_accesses"]=body.stackAccesses;
  report["scope_defined_calls"]=body.definedCalls;
  if(!metadata)return report;
  std::set<std::string> options;
  for(const auto &operand:metadata->operands()) {
    auto *value=dyn_cast_or_null<MDString>(operand.get());
    if(!value || value->getString().size()!=1 ||
        !StringRef("ABCDEF").contains(value->getString())) {
      report["scope_record_status"]="invalid";return report;
    }
    options.insert(value->getString().str());
  }
  json::Array values;for(const auto &option:options)values.push_back(option);
  report["verifier_scope_options"]=std::move(values);
  return report;
}
static int scopeRecords(const char *manifestPath,const char *program) {
  std::ifstream manifest(manifestPath);std::string line;
  while(std::getline(manifest,line)) {
    StringRef row(line);auto [id,rest]=row.split('\t');auto [name,path]=rest.split('\t');
    if(id.empty() || name.empty() || path.empty())return 3;
    LLVMContext context;SMDiagnostic diagnostic;auto data=unpack(path.str());
    auto buffer=MemoryBuffer::getMemBufferCopy(data,path);
    auto module=parseIR(buffer->getMemBufferRef(),diagnostic,context);
    if(!module){diagnostic.print(program,errs());return 4;}
    auto *function=module->getFunction(name);if(!function || function->isDeclaration())return 5;
    ebpfos::scope::BodyScope bodies(*module);
    auto report=scopeRecord(*function,bodies);report["id"]=id;
    outs()<<json::Value(std::move(report))<<'\n';outs().flush();
  }
  return manifest.eof()?0:8;
}
static json::Object inspect(Function &function,ebpfos::ImageTypes &types,StringRef mode) {
  unsigned possibleA=0,possibleB=0,existingA=0,changed=0,indirect=0,percpu=0;
  // This compiler currently emits the original five-register interface.
  bool objectABI=function.arg_size()<=5;
  for(auto &i:instructions(function)) {
    if(auto *call=dyn_cast<CallBase>(&i)) {
      indirect+=!call->isInlineAsm() && !call->getCalledFunction() &&
          !isa<ConstantExpr>(call->getCalledOperand());
      auto *callee=call->getCalledFunction();
      if(callee && (callee->getName().contains("percpu") ||
          callee->getName().contains("cpu_")))++percpu;
    }
  }
  auto *scope=function.getSubprogram();
  if(!scope || !scope->getType())return json::Object{{"function",function.getName()},
      {"status","missing_debug_signature"},{"indirect_calls",indirect},{"cpu_named_calls",percpu}};
  auto signature=scope->getType()->getTypeArray();
  if(signature.size()!=function.arg_size()+1)return json::Object{{"function",function.getName()},
      {"status","physical_signature_mismatch"},{"indirect_calls",indirect},{"cpu_named_calls",percpu}};
  DenseMap<DILocalVariable *,DILocalVariable *> replacements;
  json::Array arguments;
  for(auto &argument:function.args()) {
    unsigned n=argument.getArgNo()+1;
    if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
        argument.hasByValAttr() || argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
        argument.hasPreallocatedAttr())continue;
    auto *description=dyn_cast_or_null<DIType>(signature[n]);
    auto id=types.fromDebug(description);
    auto *pointer=types.image.type(types.image.strip(id));
    auto *record=pointer && btf_is_ptr(pointer)?types.image.type(types.image.strip(pointer->type)):nullptr;
    if(!record || !btf_is_struct(record) || !record->size ||
        !ebpfos::objectParameterLayout(types,id,description))continue;
    SmallVector<DILocalVariable *,4> variables;
    auto collect=[&](DILocalVariable *v){if(v && v->getScope()==scope && v->getArg()==n && !is_contained(variables,v))variables.push_back(v);};
    for(auto *node:scope->getRetainedNodes())collect(dyn_cast<DILocalVariable>(node));
    for(auto &i:instructions(function)) {
      if(auto *v=dyn_cast<DbgVariableIntrinsic>(&i))collect(v->getVariable());
      for(auto &v:i.getDbgValueRange())collect(v.getVariable());
    }
    std::set<std::string> before;
    bool consistent=true;
    for(auto *v:variables) {
      auto t=tags(*v);if(v!=variables.front() && t!=before)consistent=false;before=std::move(t);
      consistent &= v->getType()==description;
    }
    if(!consistent)continue;
    bool ordinary=llvm::all_of(before,[](const std::string &t){return t=="arg:trusted" ||
        t=="arg:untrusted" || t=="arg:nullable" || t=="arg:nonnull";});
    bool used=llvm::any_of(argument.users(),[](User *u){return !isa<DbgInfoIntrinsic>(u);});
    if(!ordinary || !used)continue;
    existingA+=before.count("arg:untrusted");
    bool a=objectABI && before.empty();
    bool inferred=before.empty() || function.getAttributes().hasParamAttr(n-1,"ebpfos.typed.object") ||
        function.getAttributes().hasParamAttr(n-1,"ebpfos.inferred.read.object") ||
        function.getAttributes().hasParamAttr(n-1,"ebpfos.scope.inferred.object");
    bool b=objectABI && inferred && ebpfos::requiresIncomingMemoryObject(argument,record->size) &&
        (!before.count("arg:trusted") || before.count("arg:nullable"));
    possibleA+=a;possibleB+=b;
    json::Array previous;for(auto &tag:before)previous.push_back(tag);
    arguments.push_back(json::Object{{"argument",n-1},{"A_candidate",a},{"B_candidate",b},
        {"existing_untrusted",bool(before.count("arg:untrusted"))},{"tags",std::move(previous)}});
    if(!((mode=="A" && a) || (mode=="B" && b)))continue;
    auto &context=function.getContext();
    argument.addAttr(Attribute::get(context,"ebpfos.scope.inferred.object"));
    auto *annotations=MDTuple::get(context,{MDTuple::get(context,{
        MDString::get(context,"btf_decl_tag"),MDString::get(context,mode=="A"?"arg:untrusted":"arg:trusted")})});
    auto replacement=[&](DILocalVariable *v){return DILocalVariable::get(context,scope,v->getName(),v->getFile(),
        v->getLine(),description,n,v->getFlags(),v->getAlignInBits(),annotations);};
    for(auto *v:variables)replacements[v]=replacement(v);
    if(variables.empty()) {
      auto *v=DILocalVariable::get(context,scope,argument.getName(),scope->getFile(),scope->getLine(),
          description,n,DINode::FlagArtificial,0,annotations);
      SmallVector<Metadata *,8> retained(scope->getRetainedNodes().begin(),scope->getRetainedNodes().end());
      retained.push_back(v);scope->replaceRetainedNodes(MDTuple::get(context,retained));
    }
    ++changed;
  }
  if(changed) {
    SmallVector<Metadata *,8> retained;
    for(auto *node:scope->getRetainedNodes()) {
      auto *v=dyn_cast<DILocalVariable>(node);retained.push_back(v && replacements.count(v)?replacements[v]:node);
    }
    scope->replaceRetainedNodes(MDTuple::get(function.getContext(),retained));
    for(auto &i:instructions(function)) {
      if(auto *v=dyn_cast<DbgVariableIntrinsic>(&i))if(replacements.count(v->getVariable()))v->setVariable(replacements[v->getVariable()]);
      for(auto &v:i.getDbgValueRange())if(replacements.count(v.getVariable()))v.setVariable(replacements[v.getVariable()]);
    }
    ebpfos::scope::record(function,mode);
  }
  return json::Object{{"function",function.getName()},{"status","inspected"},{"A_candidates",possibleA},
      {"B_candidates",possibleB},{"existing_untrusted",existingA},{"changed_arguments",changed},
      {"A_register_interface",objectABI},{"B_register_interface",objectABI},
      {"indirect_calls",indirect},{"cpu_named_calls",percpu},{"arguments",std::move(arguments)}};
}
int main(int argc,char **argv) {
  if(argc==4 && StringRef(argv[1])=="--component-records") {
    LLVMContext context;SMDiagnostic diagnostic;auto data=unpack(argv[3]);
    auto buffer=MemoryBuffer::getMemBufferCopy(data,argv[3]);
    auto module=parseIR(buffer->getMemBufferRef(),diagnostic,context);
    if(!module){diagnostic.print(argv[0],errs());return 4;}
    ebpfos::ImageTypes types(argv[2],module->getDataLayout());
    ebpfos::scope::BodyScope bodies(*module);
    ebpfos::scope::SourceContext contexts(*module,types);
    for(auto &function:*module)if(!function.isDeclaration()) {
      auto report=scopeRecord(function,bodies);
      report["D_candidate"]=!contexts.sources[&function].empty();
      json::Array sources;
      for(auto &source:contexts.sources[&function])sources.push_back(source);
      report["D_context_sources"]=std::move(sources);
      outs()<<json::Value(std::move(report))<<'\n';
    }
    return 0;
  }
  if(argc==3 && StringRef(argv[1])=="--records")return scopeRecords(argv[2],argv[0]);
  if(argc==6 && StringRef(argv[1])=="--image") {
    StringRef mode=argv[4];if(mode!="inventory" && mode!="A" && mode!="B")return 2;
    LLVMContext context;SMDiagnostic diagnostic;auto data=unpack(argv[3]);
    auto buffer=MemoryBuffer::getMemBufferCopy(data,argv[3]);
    auto module=parseIR(buffer->getMemBufferRef(),diagnostic,context);
    if(!module){diagnostic.print(argv[0],errs());return 4;}
    ebpfos::ImageTypes types(argv[2],module->getDataLayout());
    for(auto &function:*module)if(!function.isDeclaration()) {
      auto report=inspect(function,types,mode);report["mode"]=mode;
      outs()<<json::Value(std::move(report))<<'\n';outs().flush();
    }
    if(verifyModule(*module,&errs()))return 6;
    std::error_code error;raw_fd_ostream output(argv[5],error);if(error)return 7;
    WriteBitcodeToFile(*module,output,true);return 0;
  }
  if(argc!=5){errs()<<"usage: scope-arguments IMAGE_BTF MANIFEST.tsv inventory|A|B|D|D-record OUTPUT_DIRECTORY\n"
      "       scope-arguments --records MANIFEST.tsv\n";return 2;}
  StringRef mode=argv[3];if(mode!="inventory" && mode!="A" && mode!="B" && mode!="D" && mode!="D-record")return 2;
  DataLayout layout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
  ebpfos::ImageTypes types(argv[1],layout);
  std::ifstream manifest(argv[2]);std::string line;
  while(std::getline(manifest,line)) {
    StringRef row(line);auto [id,rest]=row.split('\t');auto [name,path]=rest.split('\t');
    if(id.empty() || name.empty() || path.empty())return 3;
    LLVMContext context;SMDiagnostic diagnostic;
    auto data=unpack(path.str());auto buffer=MemoryBuffer::getMemBufferCopy(data,path);
    auto module=parseIR(buffer->getMemBufferRef(),diagnostic,context);
    if(!module){diagnostic.print(argv[0],errs());return 4;}
    types.debugIds.clear();types.enclosingIds.clear();
    auto *function=module->getFunction(name);if(!function || function->isDeclaration())return 5;
    ebpfos::scope::SourceContext contextUse(*module,types);
    // D reports an existing source assumption. It must not rewrite bitcode
    // or perturb the BTF consumed by the ordinary verifier.
    unsigned metadataChanged=0;
    auto report=inspect(*function,types,mode);report["id"]=id;report["mode"]=mode;
    ebpfos::scope::BodyScope bodies(*module);
    report["preparation_scope_record"]=scopeRecord(*function,bodies);
    report["D_candidate"]=!contextUse.sources[function].empty();
    report["D_direct_operations"]=contextUse.directOperations[function];
    report["D_metadata_functions"]=metadataChanged;
    json::Array contextSources;for(auto &name:contextUse.sources[function])contextSources.push_back(name);
    report["D_context_sources"]=std::move(contextSources);
    if(mode!="inventory" && (report.getInteger("changed_arguments").value_or(0) || metadataChanged)) {
      std::error_code error;std::string output=std::string(argv[4])+"/"+id.str()+".bc";
      if(verifyModule(*module,&errs()))return 6;
      // Scope metadata must not reorder instruction users before backend
      // selection: even identical LLVM instructions can otherwise allocate
      // registers differently after a bitcode roundtrip.
      raw_fd_ostream stream(output,error);if(error)return 7;WriteBitcodeToFile(*module,stream,true);
      report["output"]=output;
    }
    outs()<<json::Value(std::move(report))<<'\n';outs().flush();
  }
  return manifest.eof()?0:8;
}
