// Bind explicitly declared boot metadata to typed LLVM roots. This preserves the
// loaded canonical identity and uses the source allocation-failure edge on mismatch.
#include "llvm/IR/Constants.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FormatVariadic.h"
#include <set>
using namespace llvm;
static void fail(const Twine &s) { errs() << "published roots: " << s << '\n'; exit(2); }
static std::string string(const json::Object &o, StringRef key) {
  auto s = o.getString(key); if (!s) fail("missing string " + key); return s->str();
}
static uint64_t number(const json::Object &o, StringRef key) {
  auto n = o.getInteger(key); if (!n || *n < 0) fail("missing unsigned " + key); return *n;
}
static bool pointerSlot(const DataLayout &dl, Type *type, uint64_t offset) {
  if (auto *a = dyn_cast<ArrayType>(type)) {
    uint64_t stride = dl.getTypeAllocSize(a->getElementType());
    return stride && offset / stride < a->getNumElements() && pointerSlot(dl, a->getElementType(), offset % stride);
  }
  if (auto *s = dyn_cast<StructType>(type)) {
    if (s->isOpaque() || offset >= dl.getTypeAllocSize(s)) return false;
    unsigned field = dl.getStructLayout(s)->getElementContainingOffset(offset);
    return pointerSlot(dl, s->getElementType(field), offset - dl.getStructLayout(s)->getElementOffset(field));
  }
  return offset == 0 && type->isPointerTy() && type->getPointerAddressSpace() == 0;
}
static bool exactSlot(Value *v, GlobalVariable *storage, uint64_t offset, const DataLayout &dl) {
  APInt delta(64, 0);
  Value *base = v->stripAndAccumulateConstantOffsets(dl, delta, false);
  return base == storage && delta == offset;
}
// The source callee must access this argument as the declared complete object
// type. A source argument passed through an unmodified forwarding argument to
// another defined function witnesses the same type; any other typed use of the
// argument rejects the slot. A JSON type name cannot authorize an unrelated
// source object.
static bool typedThrough(Function *callee, unsigned arg, StructType *type,
                         unsigned depth) {
  if (!callee || callee->isDeclaration() || depth > 1) return false;
  Argument *argument = callee->getArg(arg);
  bool witnessed = false;
  for (User *u : argument->users()) {
    if (auto *gep = dyn_cast<GetElementPtrInst>(u)) {
      if (gep->getPointerOperand() != argument) continue;
      if (gep->getSourceElementType() != type) return false;
      witnessed = true;
    } else if (auto *fwd = dyn_cast<CallInst>(u)) {
      for (unsigned k = 0; k < fwd->arg_size(); ++k)
        if (fwd->getArgOperand(k) == argument &&
            typedThrough(fwd->getCalledFunction(), k, type, depth + 1))
          witnessed = true;
    }
  }
  return witnessed;
}
static bool typedParameter(CallInst &call, Value &load, StructType *type) {
  Function *callee = call.getCalledFunction();
  if (!callee || callee->isDeclaration()) return false;
  bool witnessed = false;
  for (unsigned n = 0; n < call.arg_size(); ++n) {
    if (call.getArgOperand(n) != &load) continue;
    if (n >= callee->arg_size()) return false;
    witnessed = typedThrough(callee, n, type, 0) || witnessed;
  }
  return witnessed;
}
// lower_direct_runtime_pointer_loads exposes a direct global load through a
// private noinline stub whose entire body is that load. The stub call with the
// global itself as its only argument is the same slot access.
static bool generatedLoadStub(Function *f) {
  if (!f || f->isDeclaration() || !f->hasLocalLinkage() ||
      !f->hasFnAttribute(Attribute::NoInline) || f->arg_size() != 1 ||
      !f->getArg(0)->getType()->isPointerTy())
    return false;
  BasicBlock *entry = &f->getEntryBlock();
  if (entry->size() != 2 || entry != &f->back()) return false;
  auto *load = dyn_cast<LoadInst>(&*entry->begin());
  auto *ret = dyn_cast<ReturnInst>(&*std::next(entry->begin()));
  if (!load || !ret || load->getType()->isPointerTy() == false ||
      load->getPointerOperand() != f->getArg(0) ||
      ret->getReturnValue() != load)
    return false;
  return true;
}
static bool checkedAllocation(Instruction &load, CallInst *&call, BasicBlock *&failure,
                              SmallVectorImpl<Value *> &incoming) {
  call = nullptr;
  for (User *u : load.users()) {
    auto *candidate = dyn_cast<CallInst>(u);
    if (!candidate || call || candidate->getParent() != load.getParent() ||
        candidate->hasOperandBundles() || !candidate->getCalledFunction() ||
        !candidate->getType()->isPointerTy() || !candidate->hasRetAttr(Attribute::NoAlias)) return false;
    call = candidate;
  }
  if (!call) return false;
  ICmpInst *comparison = nullptr;
  for (User *u : call->users()) {
    if (auto *cmp = dyn_cast<ICmpInst>(u)) {
      if (comparison || cmp->getParent() != call->getParent() || !cmp->isEquality()) return false;
      Value *other = cmp->getOperand(0) == call ? cmp->getOperand(1) : cmp->getOperand(0);
      if (!isa<ConstantPointerNull>(other)) return false;
      comparison = cmp;
    }
  }
  if (!comparison || !comparison->hasOneUse()) return false;
  auto *branch = dyn_cast<BranchInst>(*comparison->user_begin());
  if (!branch || !branch->isConditional() || branch->getParent() != call->getParent()) return false;
  failure = branch->getSuccessor(comparison->getPredicate() == ICmpInst::ICMP_EQ ? 0 : 1);
  // The rejection path skips only this allocation and pure argument computation.
  for (Instruction *i = load.getNextNode(); i && i != branch; i = i->getNextNode())
    if (i != call && (i->mayHaveSideEffects() || i->mayReadFromMemory())) return false;
  DominatorTree dt(*load.getFunction());
  for (PHINode &phi : failure->phis()) {
    Value *v = phi.getIncomingValueForBlock(load.getParent());
    if (v == call) v = ConstantPointerNull::get(cast<PointerType>(call->getType()));
    else if (auto *i = dyn_cast<Instruction>(v)) { if (!dt.dominates(i, &load)) return false; }
    incoming.push_back(v);
  }
  // Allocation's other uses must be unreachable from the failed branch before
  // joining a PHI; otherwise NULL failure already feeds a pointer-dependent effect.
  for (User *u : call->users()) {
    if (u == comparison || isa<PHINode>(u)) continue;
    auto *i = dyn_cast<Instruction>(u);
    if (!i || !dt.dominates(branch->getSuccessor(comparison->getPredicate() == ICmpInst::ICMP_EQ ? 1 : 0), i->getParent())) return false;
  }
  return true;
}
int main(int argc, char **argv) {
  if (argc != 5 && argc != 6) fail("expected input LLVM, boot declarations JSON, output LLVM, certificates JSON, optional BTF JSON");
  LLVMContext ctx; SMDiagnostic diagnostic;
  auto m = parseIRFile(argv[1], diagnostic, ctx);
  if (!m) { diagnostic.print(argv[0], errs()); return 2; }
  if (verifyModule(*m, &errs())) fail("invalid source LLVM");
  const DataLayout &dl = m->getDataLayout();
  if (!dl.isLittleEndian() || dl.getPointerSize() != 8) fail("unsupported layout");
  auto input = MemoryBuffer::getFile(argv[2]); if (!input) fail("cannot read boot declarations");
  auto value = json::parse((*input)->getBuffer()); if (!value) fail("invalid boot declarations JSON");
  auto *declarations = value->getAsArray(); if (!declarations) fail("declarations must be an array");
  GlobalVariable *rejected = nullptr;
  if (m->getNamedValue("__ebpfos_published_identity_rejected")) fail("rejection status identity already exists");
  std::optional<json::Value> btf;
  if (argc == 6) {
    auto file = MemoryBuffer::getFile(argv[5]); if (!file) fail("cannot read compiler BTF");
    auto parsed = json::parse((*file)->getBuffer()); if (!parsed) fail("invalid compiler BTF JSON");
    btf.emplace(std::move(*parsed));
  }
  json::Array records; std::set<std::pair<std::string, uint64_t>> seen;
  for (const json::Value &entry : *declarations) {
    auto *o = entry.getAsObject(); if (!o) fail("invalid declaration");
    std::string source = string(*o, "source_storage_symbol"), typeName = string(*o, "object_type");
    uint64_t offset = number(*o, "source_storage_offset");
    if (!seen.insert({source, offset}).second) fail("ambiguous source slot");
    GlobalVariable *storage = m->getGlobalVariable(source, true);
    StructType *type = StructType::getTypeByName(ctx, typeName);
    if (!storage || !type || type->isOpaque() || !pointerSlot(dl, storage->getValueType(), offset)) fail("source slot or typed object absent");
    if (string(*o, "object_lifetime") != "persistent-boot-metadata") fail("unsupported boot lifetime");
    uint64_t bytes = dl.getTypeAllocSize(type), alignment = dl.getABITypeAlign(type).value();
    const bool readonly = o->getString("object_access") == "read-only";
    uint64_t objectBtf = 0, kfuncBtf = 0;
    if (readonly) {
      if (!btf || !btf->getAsObject() || !btf->getAsObject()->getArray("types")) fail("readonly root requires compiler BTF types");
      StringRef btfName(typeName); if (!btfName.consume_front("struct.")) fail("readonly object requires named source struct");
      for (const json::Value &entry : *btf->getAsObject()->getArray("types")) {
        auto *t = entry.getAsObject(); if (!t) fail("invalid BTF type");
        if (t->getString("kind") == "STRUCT" && t->getString("name") == btfName) {
          if (objectBtf || number(*t, "size") != bytes) fail("LLVM/BTF object extent is ambiguous or different");
          objectBtf = number(*t, "id");
        }
        if (t->getString("kind") == "FUNC" && t->getString("name") == "bpf_rdonly_cast") {
          if (kfuncBtf) fail("readonly kfunc BTF identity is ambiguous");
          kfuncBtf = number(*t, "id");
        }
      }
      if (!objectBtf || !kfuncBtf) fail("readonly object or kfunc BTF identity absent");
    }

    std::string stem = "__ebpfos_published_" + source + "_" + std::to_string(offset);
    for (char &c : stem) if (!isalnum(static_cast<unsigned char>(c)) && c != '_') c = '_';
    if (m->getNamedValue(stem) || m->getNamedValue(stem + "_canonical")) fail("duplicate root symbol");
    auto *root = new GlobalVariable(*m, type, false, GlobalValue::ExternalLinkage, nullptr, stem);
    auto *canonical = new GlobalVariable(*m, Type::getInt8Ty(ctx), true, GlobalValue::ExternalLinkage, nullptr, stem + "_canonical");
    Function *cast = nullptr;
    if (readonly) {
      if (m->getNamedValue(stem + "_rdonly")) fail("readonly helper source identity collision");
      cast = Function::Create(FunctionType::get(PointerType::getUnqual(ctx),
          {PointerType::getUnqual(ctx), Type::getInt32Ty(ctx)}, false),
          GlobalValue::ExternalLinkage, stem + "_rdonly", *m);
      cast->setSection(".ksyms");
    }
    SmallVector<Instruction *> accesses;
    for (Function &f : *m) for (BasicBlock &b : f) for (Instruction &i : b) {
      if (auto *l = dyn_cast<LoadInst>(&i)) {
        if (l->getType()->isPointerTy() && !l->getType()->getPointerAddressSpace() &&
            exactSlot(l->getPointerOperand(), storage, offset, dl))
          accesses.push_back(l);
      } else if (auto *c = dyn_cast<CallInst>(&i)) {
        if (offset == 0 && c->getType()->isPointerTy() &&
            !c->getType()->getPointerAddressSpace() && c->getCalledFunction() &&
            generatedLoadStub(c->getCalledFunction()) &&
            c->getArgOperand(0) == storage)
          accesses.push_back(c);
      }
    }
    json::Array observations;
    for (Instruction *access : accesses) {
      CallInst *call; BasicBlock *failure; SmallVector<Value *> incoming;
      if (!checkedAllocation(*access, call, failure, incoming) ||
          !typedParameter(*call, *access, type))
        continue;
      if (!rejected) rejected = new GlobalVariable(*m, Type::getInt64Ty(ctx), false,
          GlobalValue::ExternalLinkage, ConstantInt::get(Type::getInt64Ty(ctx), 0),
          "__ebpfos_published_identity_rejected");
      BasicBlock *before = access->getParent();
      BasicBlock *valid = before->splitBasicBlock(access->getNextNode(), "ebpfos.published.accepted");
      before->getTerminator()->eraseFromParent();
      IRBuilder<> guard(before);
      Value *bits = guard.CreatePtrToInt(access, Type::getInt64Ty(ctx), "ebpfos.published.loaded.identity");
      Value *identity = ConstantExpr::getPtrToInt(canonical, Type::getInt64Ty(ctx));
      Value *isNull = guard.CreateICmpEQ(bits, guard.getInt64(0));
      Value *matches = guard.CreateICmpEQ(bits, identity, "ebpfos.published.identity.matches");
      BasicBlock *reject = BasicBlock::Create(ctx, "ebpfos.published.rejected", access->getFunction());
      BasicBlock *viewBlock = nullptr;
      Value *view = root;
      if (readonly) {
        BasicBlock *check = BasicBlock::Create(ctx, "ebpfos.published.nonnull", access->getFunction());
        viewBlock = BasicBlock::Create(ctx, "ebpfos.published.readonly", access->getFunction());
        guard.CreateCondBr(isNull, valid, check);
        IRBuilder<> checked(check); checked.CreateCondBr(matches, viewBlock, reject);
        IRBuilder<> bounded(viewBlock);
        view = bounded.CreateCall(cast, {root, bounded.getInt32(objectBtf)}, "ebpfos.published.readonly.view");
        bounded.CreateBr(valid);
      } else guard.CreateCondBr(guard.CreateOr(isNull, matches), valid, reject);
      IRBuilder<> refusal(reject);
      refusal.CreateStore(refusal.getInt64(1), rejected, true);
      refusal.CreateBr(failure);
      unsigned n = 0; for (PHINode &phi : failure->phis()) phi.addIncoming(incoming[n++], reject);
      IRBuilder<> accept(&*valid->begin());
      Value *pointer;
      if (readonly) {
        auto *phi = accept.CreatePHI(access->getType(), 2, "ebpfos.published.typed.object");
        phi->addIncoming(ConstantPointerNull::get(llvm::cast<PointerType>(access->getType())), before);
        phi->addIncoming(view, viewBlock); pointer = phi;
      } else pointer = accept.CreateSelect(isNull, ConstantPointerNull::get(llvm::cast<PointerType>(access->getType())), view, "ebpfos.published.typed.object");
      for (Use &arg : call->args()) if (arg.get() == access) arg.set(pointer);
      observations.push_back(json::Object{{"function", access->getFunction()->getName().str()},
                                          {"failure", "sticky-admission-rejection-then-checked-null-edge"},
                                          {"callee", call->getCalledFunction()->getName().str()}});
    }
    if (observations.empty()) { if (cast) cast->eraseFromParent(); canonical->eraseFromParent(); root->eraseFromParent(); continue; }
    records.push_back(json::Object{{"identity", "llvm-published-object:" + source + ":" + std::to_string(offset)},
      {"arena_root_symbol", stem}, {"canonical_identity_symbol", stem + "_canonical"},
      {"source_storage_symbol", source}, {"source_storage_offset", int64_t(offset)},
      {"object_type", typeName}, {"object_bytes", int64_t(bytes)}, {"object_alignment", int64_t(alignment)},
      {"object_access", readonly ? "read-only-btf" : "unchecked-diagnostic"},
      {"object_btf_id", int64_t(objectBtf)}, {"kfunc_btf_id", int64_t(kfuncBtf)},
      {"readonly_cast_symbol", readonly ? stem + "_rdonly" : ""},
      {"object_lifetime", "persistent-boot-metadata"}, {"runtime_segment", string(*o, "runtime_segment")},
      {"binding_identity", string(*o, "binding_identity")},
      {"rejection_status_symbol", "__ebpfos_published_identity_rejected"},
      {"observations", std::move(observations)}});
  }
  if (verifyModule(*m, &errs())) fail("transformed LLVM is invalid");
  std::error_code error; raw_fd_ostream ir(argv[3], error); if (error) fail("cannot write LLVM"); m->print(ir, nullptr);
  raw_fd_ostream certificates(argv[4], error); if (error) fail("cannot write certificates");
  certificates << formatv("{0:2}\n", json::Value(std::move(records)));
}
