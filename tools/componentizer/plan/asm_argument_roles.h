// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_lifter.h"
#include "asm_function_lifter.h"
#include "llvm/Passes/PassBuilder.h"
#include "asm_register_results.h"
#include "../idioms/buffer_size_arguments.h"
#include "../idioms/image_nonnull_arguments.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <optional>

namespace asm_lifter {
// User addresses describe scalar representations. Only the kernel-buffer
// role carries a span, copied from the caller's already-described ABI.
struct AsmArgumentRole {
  enum Kind { Scalar, UserAddress, KernelBuffer } kind=Scalar;
  int sizeArgument=-1;
  bool readonly=false;
  bool nonnull=false;
};

class AsmArgumentRoleSpecializer {
  struct Fact {
    enum Kind { Pending, Unknown, User, Kernel, Conflict } kind=Unknown;
    llvm::Value *size=nullptr;
    bool readonly=false;
  };
  struct Tags {
    bool address=false,readonly=false,nonnull=false,conflict=false;
    std::optional<unsigned> size;
  };
  llvm::Module &module;
  std::map<std::pair<llvm::Function *,std::string>,llvm::Function *> variants;
  std::string refusal;
  unsigned work=0;
  std::set<llvm::Value *> active;
  bool fail(llvm::StringRef why) {refusal=why.str();return false;}
  static bool word(llvm::Type *type) {
    return type->isIntegerTy(64) ||
      (type->isPointerTy() && !type->getPointerAddressSpace());
  }
  static llvm::SmallVector<llvm::DILocalVariable *,4> parameters(llvm::Function &function,unsigned index) {
    using namespace llvm;
    SmallVector<DILocalVariable *,4> found;SmallPtrSet<DILocalVariable *,8> seen;
    auto *scope=function.getSubprogram();if (!scope)return found;
    auto add=[&](DILocalVariable *variable) {
      if (variable && variable->getScope()==scope && variable->getArg()==index+1 &&
          seen.insert(variable).second) found.push_back(variable);
    };
    for (DINode *node:scope->getRetainedNodes()) add(dyn_cast<DILocalVariable>(node));
    for (auto &instruction:instructions(function)) {
      if (auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction)) add(debug->getVariable());
      for (DPValue &debug:instruction.getDbgValueRange()) add(debug.getVariable());
    }
    return found;
  }
  static Tags tags(llvm::Function &function,unsigned index) {
    using namespace llvm;
    Tags result;
    for (auto *variable:parameters(function,index))
      if (auto *annotations=variable->getAnnotations().get())
        for (const MDOperand &operand:annotations->operands()) {
          auto *pair=dyn_cast_or_null<MDNode>(operand.get());
          auto *kind=pair && pair->getNumOperands()==2?dyn_cast<MDString>(pair->getOperand(0)):nullptr;
          auto *value=kind?dyn_cast<MDString>(pair->getOperand(1)):nullptr;
          if (!kind || !value || kind->getString()!="btf_decl_tag")continue;
          StringRef text=value->getString();unsigned size;
          if (text=="arg:address")result.address=true;
          else if (text=="arg:readonly")result.readonly=true;
          else if (text=="arg:nonnull")result.nonnull=true;
          else if (text.consume_front("arg:sz:")) {
            if (text.getAsInteger(10,size) || (result.size && *result.size!=size))result.conflict=true;
            else result.size=size;
          } else if (text.starts_with("arg:"))result.conflict=true;
        }
    result.conflict|=result.address && (bool(result.size) || result.nonnull);
    return result;
  }
  static Fact merge(Fact a,Fact b) {
    if (a.kind==Fact::Pending)return b;
    if (b.kind==Fact::Pending)return a;
    if (a.kind==Fact::Conflict || b.kind==Fact::Conflict)return {Fact::Conflict};
    if (a.kind==Fact::Unknown || b.kind==Fact::Unknown)return {};
    if (a.kind!=b.kind ||
        (a.kind==Fact::Kernel && a.size!=b.size))return {Fact::Conflict};
    a.readonly|=b.readonly;return a;
  }
  Fact seed(llvm::Argument &argument) {
    auto &owner=*argument.getParent();auto description=tags(owner,argument.getArgNo());
    bool readonly=false,user=false;
    auto *scope=owner.getSubprogram();
    auto types=scope && scope->getType()?scope->getType()->getTypeArray():llvm::DITypeRefArray();
    auto *source=types.size()==owner.arg_size()+1?
      llvm::dyn_cast_or_null<llvm::DIType>(types[argument.getArgNo()+1]):nullptr;
    for (auto *variable:parameters(owner,argument.getArgNo()))
      if (variable->getType()!=source)return {Fact::Conflict};
    bool byte=ebpfos::byteBufferSource(source,readonly,user);
    bool logicalUser=ebpfos::userAddressType(source)!=nullptr;
    if (description.conflict || (logicalUser && (description.size || description.nonnull)))return {Fact::Conflict};
    if (logicalUser || description.address) return {Fact::User,nullptr,description.readonly || readonly};
    auto sizes=ebpfos::bufferSizeArguments(owner);
    auto found=sizes.find(argument.getArgNo());
    if (found==sizes.end() || !argument.getType()->isPointerTy() ||
        argument.getType()->getPointerAddressSpace() || !byte || user ||
        found->second>=owner.arg_size() || !owner.getArg(found->second)->getType()->isIntegerTy(64))return {};
    return {Fact::Kernel,owner.getArg(found->second),description.readonly || readonly};
  }
  Fact clipped(llvm::Value *input,llvm::Value *limit) {
    Fact origin=fact(input),bound=fact(limit);
    if (origin.kind==Fact::Kernel || origin.kind==Fact::Conflict ||
        bound.kind==Fact::Kernel || bound.kind==Fact::Conflict)return {Fact::Conflict};
    if (origin.kind!=Fact::User)return origin.kind==Fact::Pending?origin:Fact{};
    // Unsigned min cannot increase this user representation. The limit
    // supplies no memory capability and this proves no numeric user bound.
    return origin;
  }
  static bool debugUser(llvm::Value *value) {
    using namespace llvm;
    auto *instruction=dyn_cast<Instruction>(value);
    Function *function=instruction?instruction->getFunction():
      isa<Argument>(value)?cast<Argument>(value)->getParent():nullptr;
    if (!function)return false;
    auto exact=[&](auto &debug) {
      return debug.getExpression()->getNumElements()==0 &&
        debug.getNumVariableLocationOps()==1 && debug.getVariableLocationOp(0)==value &&
        ebpfos::userAddressType(debug.getVariable()->getType());
    };
    for (Instruction &site:instructions(function)) {
      if (auto *debug=dyn_cast<DbgValueInst>(&site);debug && exact(*debug))return true;
      for (DPValue &debug:site.getDbgValueRange())if (debug.isDbgValue() && exact(debug))return true;
    }
    return false;
  }
  Fact fact(llvm::Value *value) {
    using namespace llvm;
    if (++work>8192 || !word(value->getType()))return {};
    if (auto *argument=dyn_cast<Argument>(value)) {
      Fact result=seed(*argument);
      if (debugUser(value)) {
        if (result.kind==Fact::Kernel || result.kind==Fact::Conflict)return {Fact::Conflict};
        return {Fact::User};
      }
      return result;
    }
    if (!active.insert(value).second)return {Fact::Pending};
    Fact result=[&]() -> Fact {
      if (auto *cast=dyn_cast<BitCastInst>(value))return fact(cast->getOperand(0));
      if (auto *cast=dyn_cast<PtrToIntInst>(value))return fact(cast->getOperand(0));
      if (auto *cast=dyn_cast<IntToPtrInst>(value))return fact(cast->getOperand(0));
      if (auto *gep=dyn_cast<GetElementPtrInst>(value)) {
        Fact original=fact(gep->getPointerOperand());
        if (original.kind==Fact::Kernel && !gep->hasAllZeroIndices())return {};
        return original;
      }
      if (auto *phi=dyn_cast<PHINode>(value)) {
        Fact join{Fact::Pending};std::set<BasicBlock *> seen;
        for (unsigned i=0;i<phi->getNumIncomingValues();++i) {
          if (!seen.insert(phi->getIncomingBlock(i)).second)return {};
          join=merge(join,fact(phi->getIncomingValue(i)));
        }
        return join;
      }
      if (auto *select=dyn_cast<SelectInst>(value)) {
        if (auto *compare=dyn_cast<ICmpInst>(select->getCondition())) {
          if (compare->getPredicate()==ICmpInst::ICMP_UGT &&
              compare->getOperand(0)==select->getFalseValue() && compare->getOperand(1)==select->getTrueValue())
            return clipped(select->getFalseValue(),select->getTrueValue());
          if (compare->getPredicate()==ICmpInst::ICMP_ULT &&
              compare->getOperand(0)==select->getTrueValue() && compare->getOperand(1)==select->getFalseValue())
            return clipped(select->getTrueValue(),select->getFalseValue());
        }
        return merge(fact(select->getTrueValue()),fact(select->getFalseValue()));
      }
      return {};
    }();
    active.erase(value);
    if (debugUser(value)) {
      if (result.kind==Fact::Kernel || result.kind==Fact::Conflict)return {Fact::Conflict};
      return {Fact::User};
    }
    return result;
  }
  static bool roleAnnotation(llvm::Metadata *operand) {
    using namespace llvm;
    auto *pair=dyn_cast_or_null<MDNode>(operand);
    auto *kind=pair && pair->getNumOperands()==2?dyn_cast<MDString>(pair->getOperand(0)):nullptr;
    auto *value=kind?dyn_cast<MDString>(pair->getOperand(1)):nullptr;
    return kind && value && kind->getString()=="btf_decl_tag" &&
      (value->getString()=="arg:address" || value->getString()=="arg:readonly" ||
       value->getString().starts_with("arg:sz:"));
  }
  // The address declaration requires the logical user type as well. Add
  // only its domain qualifier to the imported pointer; retain the original
  // pointee, wrappers and physical ABI. Other domain/lifetime tags refuse.
  static llvm::DIType *userDomain(llvm::DIType *type,unsigned depth=0) {
    using namespace llvm;
    if (ebpfos::userAddressType(type))return type;
    auto *derived=dyn_cast_or_null<DIDerivedType>(type);
    if (!derived || depth>16 || !derived->getAnnotations().empty())return nullptr;
    unsigned tag=derived->getTag();DIType *base=derived->getBaseType();
    DINodeArray annotations;
    if (tag==dwarf::DW_TAG_pointer_type) {
      if (derived->getSizeInBits()!=64 || derived->getDWARFAddressSpace())return nullptr;
      auto &context=type->getContext();
      annotations=MDTuple::get(context,{MDTuple::get(context,{
          MDString::get(context,"btf_type_tag"),MDString::get(context,"user")})});
    } else {
      if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)return nullptr;
      base=userDomain(base,depth+1);if (!base)return nullptr;
    }
    return DIDerivedType::get(type->getContext(),tag,derived->getName(),derived->getFile(),
        derived->getLine(),derived->getScope(),base,derived->getSizeInBits(),
        derived->getAlignInBits(),derived->getOffsetInBits(),derived->getDWARFAddressSpace(),
        derived->getFlags(),derived->getExtraData(),annotations);
  }
  llvm::Function *clone(llvm::Function &source,const std::vector<AsmArgumentRole> &roles,
      llvm::StringRef key) {
    using namespace llvm;
    auto *copy=Function::Create(source.getFunctionType(),GlobalValue::ExternalLinkage,
        "__ebpfos_asm_role_"+source.getName()+"_"+key,module);
    copy->copyAttributesFrom(&source);copy->setComdat(nullptr);
    auto *old=source.getSubprogram();DIBuilder debug(module);
    SmallVector<Metadata *,8> types;
    for (DIType *type:old->getType()->getTypeArray())types.push_back(type);
    for (unsigned i=0;i<roles.size();++i)
      if (roles[i].kind==AsmArgumentRole::UserAddress)
        types[i+1]=userDomain(cast<DIType>(types[i+1]));
    auto *prototype=debug.createSubroutineType(debug.getOrCreateTypeArray(types),
        old->getType()->getFlags(),old->getType()->getCC());
    auto *scope=debug.createFunction(old->getScope(),copy->getName(),copy->getName(),old->getFile(),
        old->getLine(),prototype,old->getScopeLine(),old->getFlags(),old->getSPFlags(),
        old->getTemplateParams(),old->getDeclaration(),old->getThrownTypes(),old->getAnnotations());
    scope->replaceUnit(old->getUnit());copy->setSubprogram(scope);
    ValueToValueMapTy mapping;mapping[&source]=copy;mapping.MD()[old]=TrackingMDRef(scope);
    SmallVector<Metadata *,8> retained;
    auto next=copy->arg_begin();
    for (Argument &argument:source.args()) {
      next->setName(argument.getName());mapping[&argument]=&*next++;
      unsigned index=argument.getArgNo();auto originals=parameters(source,index);
      SmallVector<Metadata *,4> annotations;
      for (auto *original:originals) if (auto *tuple=original->getAnnotations().get())
        for (auto &operand:tuple->operands())if (!roleAnnotation(operand.get()) &&
            !is_contained(annotations,operand.get()))annotations.push_back(operand.get());
      auto tag=[&](StringRef text) {annotations.push_back(MDTuple::get(module.getContext(),{
          MDString::get(module.getContext(),"btf_decl_tag"),MDString::get(module.getContext(),text)}));};
      const auto &role=roles[index];
      if (role.kind==AsmArgumentRole::UserAddress)tag("arg:address");
      if (role.kind==AsmArgumentRole::KernelBuffer) {
        tag("arg:sz:"+std::to_string(role.sizeArgument));
        if (role.readonly)tag("arg:readonly");
        if (role.nonnull && !tags(source,index).nonnull)tag("arg:nonnull");
      }
      auto *type=dyn_cast_or_null<DIType>(types[index+1]);
      auto *parameter=debug.createParameterVariable(scope,argument.getName(),index+1,old->getFile(),
          old->getLine(),type,true,DINode::FlagZero,MDTuple::get(module.getContext(),annotations));
      retained.push_back(parameter);
      for (auto *original:originals)mapping.MD()[original]=TrackingMDRef(parameter);
    }
    SmallVector<ReturnInst *,8> returns;
    CloneFunctionInto(copy,&source,mapping,CloneFunctionChangeType::LocalChangesOnly,returns);
    copy->setSubprogram(scope);scope->replaceRetainedNodes(MDTuple::get(module.getContext(),retained));
    debug.finalize();return copy;
  }
public:
  explicit AsmArgumentRoleSpecializer(llvm::Module &module):module(module) {
    ebpfos::describeBufferSizeArguments(module);
  }
  std::optional<std::vector<AsmArgumentRole>> classify(llvm::CallInst &call,
      llvm::Function &callee,const RegisterResultProjection &projection) {
    using namespace llvm;
    refusal.clear();work=0;active.clear();
    auto *scope=callee.getSubprogram();
    if (!call.isInlineAsm() || callee.isDeclaration() || callee.isVarArg() ||
        !callee.hasFnAttribute("ebpfos.asm.register-abi") || !scope || !scope->getType() ||
        scope->getType()->getTypeArray().size()!=callee.arg_size()+1) {
      fail("requires defined register ABI and original debug prototype");return std::nullopt;
    }
    SmallVector<Value *,8> actual;
    if (projection.inputs.empty())actual.append(call.arg_begin(),call.arg_end());
    else for (unsigned index:projection.arguments) {
      if (index>=call.arg_size()) {fail("invalid reduced register argument map");return std::nullopt;}
      actual.push_back(call.getArgOperand(index));
    }
    if (actual.size()!=callee.arg_size()) {fail("reduced argument count mismatch");return std::nullopt;}
    std::vector<AsmArgumentRole> roles(actual.size());bool user=false;
    DominatorTree dominance(*call.getFunction());
    SmallPtrSet<const Argument *,8> noNewInference;
    ebpfos::ImageNonnullOptions nonnullOptions;
    nonnullOptions.checkedNonnull=[](const Argument &argument) {
      return argument.getParent()->getAttributes().hasParamAttr(
          argument.getArgNo(),ebpfos::InferredNonnullAttribute);
    };
    for (unsigned i=0;i<actual.size();++i) {
      if (actual[i]->getType()!=callee.getFunctionType()->getParamType(i)) {
        fail("role specialization preserves physical prototype");return std::nullopt;
      }
      Fact role=fact(actual[i]);auto original=tags(callee,i);
      bool formalReadonly=false,formalUser=false;
      ebpfos::byteBufferSource(dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[i+1]),formalReadonly,formalUser);
      if (original.conflict || role.kind==Fact::Conflict ||
          ((original.address || formalUser) && role.kind!=Fact::User)) {
        fail("conflicting source argument roles");return std::nullopt;
      }
      if (role.kind==Fact::User) {
        if (original.nonnull) {fail("user address cannot inherit a pointer nonnull contract");return std::nullopt;}
        if (!userDomain(dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[i+1]))) {
          fail("user role cannot erase imported domain or lifetime type");return std::nullopt;
        }
        roles[i]={AsmArgumentRole::UserAddress,-1,false};user=true;continue;
      }
      if (role.kind==Fact::Kernel) {
        int count=-1;
        for (unsigned j=0;j<actual.size();++j) if (actual[j]==role.size) {
          if (count>=0) {fail("ambiguous original size argument");return std::nullopt;}
          count=j;
        }
        if (count<0) {fail("kernel span count not forwarded unchanged");return std::nullopt;}
        roles[i]={AsmArgumentRole::KernelBuffer,count,role.readonly || original.readonly || formalReadonly,
            original.nonnull || ebpfos::sourceNonnullAt(actual[i],call,dominance,
                noNewInference,nonnullOptions)};
      } else if (actual[i]->getType()->isPointerTy() || original.address) {
        fail("unknown pointer role");return std::nullopt;
      }
    }
    if (!user) {fail("no user representation context");return std::nullopt;}
    return roles;
  }
  llvm::Function *select(llvm::CallInst &call,llvm::Function &callee,
      const RegisterResultProjection &projection) {
    auto roles=classify(call,callee,projection);if (!roles)return &callee;
    std::string key;
    for (auto &role:*roles) {
      if (role.kind==AsmArgumentRole::Scalar)key+="s_";
      if (role.kind==AsmArgumentRole::UserAddress)key+="u_";
      if (role.kind==AsmArgumentRole::KernelBuffer)
        key+=(role.readonly?"kr":"kw")+std::to_string(role.sizeArgument)+
            (role.nonnull?"n_":"_");
    }
    auto identity=std::make_pair(&callee,key);
    if (auto found=variants.find(identity);found!=variants.end())return found->second;
    auto *variant=clone(callee,*roles,key);variants.emplace(identity,variant);
    llvm::errs()<<"ASM_ARGUMENT_ROLES "<<callee.getName()<<" variant="<<variant->getName()<<" context="<<key<<'\n';
    return variant;
  }
  llvm::StringRef reason() const {return refusal;}
};
} // namespace asm_lifter
