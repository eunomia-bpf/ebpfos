// SPDX-License-Identifier: MIT
// Experimental call-site extraction of a declared byte extent from LLVM IR.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/LazyValueInfo.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/ConstantRange.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdlib>
#include <string>

using namespace llvm;

static bool isMapLookup(Value *value, StringRef mapName)
{
	auto *call = dyn_cast<CallBase>(value);
	if (!call || call->arg_size() != 2)
		return false;
	auto *map = dyn_cast<GlobalVariable>(call->getArgOperand(0)->stripPointerCasts());
	if (!map || map->getName() != mapName)
		return false;
	auto *cast = dyn_cast<ConstantExpr>(call->getCalledOperand());
	if (!cast || cast->getOpcode() != Instruction::IntToPtr)
		return false;
	auto *helper = dyn_cast<ConstantInt>(cast->getOperand(0));
	return helper && helper->getZExtValue() == 1;
}

int main(int argc, char **argv)
{
	if (argc != 6) {
		errs() << "usage: extract <ir> <entry> <callee> <map> <state-offset>\n";
		return 2;
	}
	SMDiagnostic diagnostic;
	LLVMContext context;
	auto module = parseIRFile(argv[1], diagnostic, context);
	if (!module) {
		diagnostic.print(argv[0], errs());
		return 1;
	}
	auto *entry = module->getFunction(argv[2]);
	if (!entry || entry->isDeclaration()) {
		errs() << "missing entry: " << argv[2] << "\n";
		return 1;
	}
	char *end = nullptr;
	long long expectedOffset = std::strtoll(argv[5], &end, 10);
	if (!end || *end || expectedOffset < 0) {
		errs() << "invalid state offset\n";
		return 2;
	}
	int matches = 0;
	AssumptionCache assumptions(*entry);
	LazyValueInfo lvi(&assumptions, &module->getDataLayout());
	json::Object result;
	for (auto &block : *entry) {
		for (auto &instruction : block) {
			auto *call = dyn_cast<CallBase>(&instruction);
			if (!call || !call->getCalledFunction() ||
			    call->getCalledFunction()->getName() != argv[3])
				continue;
			if (call->arg_size() != 4) {
				errs() << "unexpected initializer argument count\n";
				return 1;
			}
			uint64_t maxEsize = 0;
			StringRef elementKind;
			if (auto *esize = dyn_cast<ConstantInt>(call->getArgOperand(3))) {
				maxEsize = esize->getZExtValue();
				elementKind = "constant";
			} else {
				auto range = lvi.getConstantRangeAtUse(
					call->getArgOperandUse(3), false);
				if (range.isFullSet() || range.isEmptySet() ||
				    range.getUnsignedMin().isZero() ||
				    range.getUnsignedMax().isMaxValue()) {
					errs() << "unbounded or zero element size at call site\n";
					return 1;
				}
				maxEsize = range.getUnsignedMax().getZExtValue();
				elementKind = "range_upper_bound";
			}
			if (!maxEsize) {
				errs() << "zero element size\n";
				return 1;
			}
			uint64_t maxBytes = 0;
			StringRef extentKind;
			if (auto *bytes = dyn_cast<ConstantInt>(call->getArgOperand(2))) {
				maxBytes = bytes->getZExtValue();
				extentKind = "constant";
			} else {
				auto range = lvi.getConstantRangeAtUse(
					call->getArgOperandUse(2), false);
				if (range.isFullSet() || range.isEmptySet() ||
				    range.getUnsignedMax().isMaxValue()) {
					errs() << "unbounded byte extent at call site\n";
					return 1;
				}
				maxBytes = range.getUnsignedMax().getZExtValue();
				extentKind = "range_upper_bound";
			}
			if (!maxBytes) {
				errs() << "zero byte extent\n";
				return 1;
			}
			int64_t offset = 0;
			Value *base = GetPointerBaseWithConstantOffset(
				call->getArgOperand(1), offset, module->getDataLayout());
			if (offset != expectedOffset || !isMapLookup(base, argv[4])) {
				errs() << "buffer does not trace to map value at expected offset\n";
				return 1;
			}
			result["entry"] = argv[2];
			result["callee"] = argv[3];
			result["map"] = argv[4];
			result["state_offset"] = offset;
			result["capacity_upper_bound_bytes"] = maxBytes;
			result["extent_kind"] = extentKind;
			result["element_bytes"] = maxEsize;
			result["element_kind"] = elementKind;
			matches++;
		}
	}
	if (matches != 1) {
		errs() << "expected one matching initializer call, found " << matches << "\n";
		return 1;
	}
	outs() << formatv("{0:2}", json::Value(std::move(result))) << "\n";
	return 0;
}
