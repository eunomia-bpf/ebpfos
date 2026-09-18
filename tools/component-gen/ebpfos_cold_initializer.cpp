// Extract a finite cold-state write recipe from LLVM, never execute component code.
#include "llvm/IR/Constants.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SHA256.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FormatVariadic.h"
#include <map>
#include <set>
using namespace llvm;
static void fail(const Twine &s) { errs() << "cold initializer: " << s << '\n'; exit(2); }
static std::string printed(Function &f) { std::string s; raw_string_ostream o(s); f.print(o); return s; }
static std::string digest(StringRef s) {
  auto bytes = SHA256::hash(ArrayRef<uint8_t>(reinterpret_cast<const uint8_t *>(s.data()), s.size()));
  static const char hex[] = "0123456789abcdef";
  std::string r; for (auto b : bytes) { r += hex[b >> 4]; r += hex[b & 15]; } return r;
}
struct Fact { bool self = false; int64_t offset = 0; ConstantInt *integer = nullptr; bool null = false; };
struct Extractor {
  const DataLayout &dl; Function &fill; uint64_t size;
  json::Array writes; std::map<std::string, std::string> identities; std::set<Function *> active;
  Fact fact(Value *v, const std::map<Value *, Fact> &facts) {
    if (v->getType()->isPointerTy() && v->getType()->getPointerAddressSpace() != 0) fail("unsupported pointer address space");
    if (auto i = dyn_cast<ConstantInt>(v)) return {false, 0, i, false};
    if (isa<ConstantPointerNull>(v)) return {false, 0, nullptr, true};
    auto it = facts.find(v); if (it != facts.end()) return it->second;
    if (auto g = dyn_cast<GEPOperator>(v)) {
      Fact base = fact(g->getPointerOperand(), facts); APInt off(dl.getIndexTypeSizeInBits(g->getType()), 0);
      if (!base.self || !g->accumulateConstantOffset(dl, off) || !off.isSignedIntN(63))
        fail("GEP has no unique constant object provenance");
      int64_t delta = off.getSExtValue();
      if (__builtin_add_overflow(base.offset, delta, &base.offset) || base.offset < 0 || uint64_t(base.offset) > size)
        fail("GEP is outside constructor object");
      return base;
    }
    return {};
  }
  void bound(Fact f, uint64_t width) {
    if (!f.self || f.offset < 0 || width > size || uint64_t(f.offset) > size - width)
      fail("write lacks bounded constructor-object authority");
  }
  bool isFill(Function &f) {
    auto old = fill.getName().str(); fill.setName(f.getName());
    bool result = printed(f) == printed(fill); fill.setName(old); return result;
  }
  void visit(Function &f, ArrayRef<Fact> args) {
    if (active.size() > 64 || writes.size() > 65536) fail("constructor extraction bound exceeded");
    if (f.isDeclaration() || f.doesNotReturn() || f.isVarArg() || args.size() != f.arg_size() || !f.getReturnType()->isVoidTy() || !active.insert(&f).second)
      fail("unsupported external, recursive or non-void constructor call");
    identities[f.getName().str()] = digest(printed(f));
    if (isFill(f)) {
      if (args.size() != 4 || !args[1].integer || !args[2].integer || !args[3].integer ||
          !args[3].integer->isZero() || args[2].integer->getValue().getActiveBits() > 63)
        fail("fill arguments are not bounded constants");
      uint64_t width = args[2].integer->getZExtValue(); bound(args[0], width);
      writes.push_back(json::Object{{"kind", "fill"}, {"offset", args[0].offset}, {"bytes", int64_t(width)},
                                  {"value", int64_t(args[1].integer->getZExtValue())}});
    } else {
      if (f.size() != 1) fail("constructor has unsupported control flow");
      std::map<Value *, Fact> facts; unsigned n = 0; for (auto &a : f.args()) facts[&a] = args[n++];
      for (auto &i : f.front()) {
        if (isa<GetElementPtrInst>(i)) { facts[&i] = fact(&i, facts); continue; }
        if (auto r = dyn_cast<ReturnInst>(&i)) { if (r->getReturnValue()) fail("nonvoid return"); continue; }
        if (auto s = dyn_cast<StoreInst>(&i)) {
          if (s->isAtomic()) fail("atomic constructor store");
          auto *ty = s->getValueOperand()->getType();
          if (!(ty->isPointerTy() || ty->isIntegerTy()) || dl.getTypeStoreSize(ty).isScalable()) fail("unsupported store type");
          uint64_t width = dl.getTypeStoreSize(ty).getFixedValue();
          if (!width || width > 8 || (ty->isIntegerTy() && ty->getIntegerBitWidth() != width * 8)) fail("unsupported integer width");
          Fact target = fact(s->getPointerOperand(), facts), value = fact(s->getValueOperand(), facts); bound(target, width);
          if (s->getAlign().value() > 16 || uint64_t(target.offset) % s->getAlign().value()) fail("store alignment exceeds frozen object contract");
          json::Object w{{"offset", target.offset}, {"bytes", int64_t(width)}};
          if (ty->isPointerTy() && value.self) { w["kind"] = "self"; w["target_offset"] = value.offset; }
          else if (value.null || value.integer) {
            w["kind"] = "constant";
            // Hex avoids JSON's signed integer limit and preserves exact APInt bits.
            SmallString<32> bits; if (value.integer) value.integer->getValue().toString(bits, 16, false); else bits = "0";
            w["hex"] = bits.str().str();
          } else fail("stored value lacks constant or self provenance");
          writes.push_back(std::move(w)); continue;
        }
        if (auto c = dyn_cast<CallInst>(&i)) {
          if (isa<DbgInfoIntrinsic>(c)) continue;
          if (c->doesNotReturn() || c->hasOperandBundles() || c->isInlineAsm() || !c->getCalledFunction()) fail("unsupported call identity");
          std::vector<Fact> callargs; for (auto &a : c->args()) callargs.push_back(fact(a, facts));
          visit(*c->getCalledFunction(), callargs); continue;
        }
        fail(Twine("unsupported constructor instruction: ") + i.getOpcodeName());
      }
    }
    active.erase(&f);
  }
};
int main(int argc, char **argv) {
  if (argc < 5 || (argc - 3) % 2) fail("expected module, canonical-fill IR, constructor/size pairs");
  LLVMContext ctx; SMDiagnostic error;
  auto m = parseIRFile(argv[1], error, ctx); if (!m) { error.print(argv[0], errs()); return 2; }
  auto ref = parseIRFile(argv[2], error, ctx); if (!ref) fail("invalid canonical fill module");
  if (verifyModule(*m, &errs()) || verifyModule(*ref, &errs())) fail("invalid LLVM module");
  if (!m->getDataLayout().isLittleEndian() || m->getDataLayout().getPointerSize() != 8) fail("unsupported object layout");
  Function *fill = nullptr;
  for (Function &candidate : *ref) {
    if (candidate.isDeclaration() || candidate.hasLocalLinkage() ||
        !candidate.getReturnType()->isVoidTy() || candidate.arg_size() != 4)
      continue;
    if (fill) fail("canonical fill module is ambiguous");
    fill = &candidate;
  }
  if (!fill) fail("canonical fill module lacks its public provider");
  json::Array recipes;
  for (int i = 3; i < argc; i += 2) {
    uint64_t size; if (StringRef(argv[i+1]).getAsInteger(10, size) || size < 1 || size > 8192) fail("invalid object bound");
    auto *f = m->getFunction(argv[i]); if (!f || f->arg_size() != 1 || !f->getArg(0)->getType()->isPointerTy() || f->getArg(0)->getType()->getPointerAddressSpace() != 0) fail("invalid constructor root");
    Extractor e{m->getDataLayout(), *fill, size}; e.visit(*f, {Fact{true, 0, nullptr, false}});
    json::Object ids; for (auto &kv : e.identities) ids[kv.first] = kv.second;
    recipes.push_back(json::Object{{"constructor", argv[i]}, {"object_bytes", int64_t(size)}, {"object_alignment", 16},
                                  {"functions", std::move(ids)}, {"writes", std::move(e.writes)}});
  }
  outs() << formatv("{0:2}\n", json::Value(std::move(recipes)));
}
