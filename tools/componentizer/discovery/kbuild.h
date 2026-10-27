// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Read build declarations with GNU make. The extra variables record object
// assignments in their original conditional/expansion context. No kernel C,
// IR, object code or original build file is changed.
#include "llvm/ADT/SmallVector.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/Program.h"
#include <filesystem>
#include <fstream>
#include <functional>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <vector>

namespace ebpfos::components {
using BuildNames = std::set<std::string>;
struct BuildGroup {
  BuildNames units, objects, declarations;
};
struct BuildDiscovery {
  std::map<std::string, BuildGroup> groups;
  llvm::json::Array evaluations, unresolved;
  BuildNames unmappedUnits, generatedUnits;
  bool complete = true;
};
inline std::string readBuildFile(const std::filesystem::path &path) {
  std::ifstream stream(path);return {std::istreambuf_iterator<char>(stream), {}};
}
inline BuildNames buildWords(const std::string &value) {
  BuildNames words;std::istringstream stream(value);std::string word;
  while (stream >> word) words.insert(word);return words;
}
inline BuildDiscovery discoverBuild(const BuildNames &units, const std::string &source,
                                    const std::string &config, const std::string &work,
                                    const std::string &arch) {
  using namespace llvm;namespace fs = std::filesystem;
  BuildDiscovery result;
  std::map<std::string, std::string> unitObjects;
  std::map<std::string, std::string> generatedCandidates;
  BuildNames declaredObjects;
  BuildNames directories;
  for (auto &unit : units) {
    // Debug paths may retain a removed build prefix. Use the longest existing
    // source-path suffix, preserving the complete directory path beneath it.
    StringRef suffix(unit);std::string relative;
    while (!suffix.empty()) {
      if (!sys::path::is_absolute(suffix)) {
        auto path = fs::path(source) / suffix.str();
        if (fs::is_regular_file(path)) {relative = suffix.str();break;}
        if (fs::is_regular_file(path.parent_path() / "Makefile") ||
            fs::is_regular_file(path.parent_path() / "Kbuild")) {
          relative = suffix.str();auto object = fs::path(relative);object.replace_extension(".o");
          generatedCandidates[unit] = object.generic_string();break;
        }
      }
      auto slash = suffix.find('/');if (slash == StringRef::npos) break;
      suffix = suffix.drop_front(slash + 1);
      if (!suffix.contains('/')) break;
    }
    if (relative.empty()) {result.unmappedUnits.insert(unit);continue;}
    auto object = fs::path(relative);object.replace_extension(".o");unitObjects[unit] = object.generic_string();
    for (auto dir = fs::path(relative).parent_path();!dir.empty();dir = dir.parent_path())
      directories.insert(dir.generic_string());
  }
  auto make = sys::findProgramByName("make");
  if (!make) {result.complete = false;return result;}
  unsigned ordinal = 0;
  for (auto &directory : directories) {
    fs::path original = fs::path(source) / directory / "Kbuild";
    if (!fs::is_regular_file(original)) original = fs::path(source) / directory / "Makefile";
    if (!fs::is_regular_file(original)) continue;
    auto local = fs::path(work) / std::to_string(ordinal++);fs::create_directories(local);
    std::string rewritten;
    struct Declaration {std::string feature, variable, location, owner;};
    std::vector<Declaration> declarations;
    std::istringstream input(readBuildFile(original));std::string line;unsigned lineNumber = 0, defineDepth = 0;
    while (std::getline(input, line)) {
      unsigned first = ++lineNumber;
      while (!line.empty() && line.back() == '\\') {
        std::string next;if (!std::getline(input, next)) break;
        ++lineNumber;line += '\n' + next;
      }
      rewritten += line + '\n';StringRef text = StringRef(line).trim();
      if (text.starts_with("define ")) {++defineDepth;continue;}
      if (text == "endef") {if (defineDepth) --defineDepth;continue;}
      if (defineDepth) {
        if (text.contains("-$(CONFIG_")) {
          result.complete = false;result.unresolved.push_back(json::Object{{"file",original.string()},
            {"line",int64_t(first)},{"reason","config_assignment_in_make_macro"}});
        }
        continue;
      }
      if (text.starts_with("#")) continue;
      // Recognize only a make assignment to <object>-$(CONFIG_...). GNU make
      // still interprets its RHS, operators, includes and conditional blocks.
      auto equal = text.find('=');if (equal == StringRef::npos) continue;
      StringRef left = text.take_front(equal).rtrim(), operation = "=";
      if (left.ends_with("+") || left.ends_with(":") || left.ends_with("?")) {
        operation = text.slice(equal - 1, equal + 1);left = left.drop_back().rtrim();
      }
      auto marker = left.find("-$(CONFIG_");
      if (marker == StringRef::npos) continue;
      bool compound = !left.ends_with(")") || left.drop_front(marker + 3).drop_back().contains(')');
      std::string feature = compound ? "" : left.slice(marker + 3, left.size() - 1).str();
      std::string variable = "rt-component-" + std::to_string(declarations.size());
      declarations.push_back({feature, variable, directory + "/" + original.filename().string() + ":" + std::to_string(first),left.take_front(marker).str()});
      rewritten += variable + " " + operation.str() + " " + text.drop_front(equal + 1).str() + "\n";
    }
    auto buildFile = local / "Kbuild", harness = local / "inventory.mk";
    std::ofstream(buildFile) << rewritten;
    std::ofstream makefile(harness);
    makefile << ".DEFAULT_GOAL := rt-component-inventory\n"
             << "srctree := " << source << "\nsrcroot := " << source << "\nobjtree := " << local.string()
             << "\nsrc := " << source << '/' << directory << "\nobj := " << directory
             << "\nARCH := " << arch << "\nSRCARCH := " << arch
             << "\nCC := clang-18\nLD := ld.lld-18\nCONFIG_SHELL := /bin/sh\n"
             << "include " << config << "\nBITS := $(if $(filter y,$(CONFIG_64BIT)),64,32)\n"
             << "include $(srctree)/scripts/Kbuild.include\n";
    if (fs::exists(fs::path(source) / "scripts/Makefile.compiler"))
      makefile << "include $(srctree)/scripts/Makefile.compiler\n";
    makefile << "include " << buildFile.string() << '\n';
    for (auto &declaration : declarations)
      if (declaration.feature.empty())
        makefile << "$(info RT_COMPONENT_UNKNOWN|" << declaration.variable << "|$(" << declaration.variable << "))\n";
      else
        makefile << "$(info RT_COMPONENT_GROUP|" << declaration.feature << "|$(" << declaration.feature
                 << ")|" << declaration.variable << "|$(" << declaration.variable << "))\n";
    makefile << "$(foreach v,$(filter %-y %-m %-objs %-,$(.VARIABLES)),$(info RT_COMPONENT_VARIABLE|$(v)|$($(v))))\n"
             << "$(info RT_COMPONENT_FILES|$(MAKEFILE_LIST))\n"
             << ".PHONY: rt-component-inventory\nrt-component-inventory: ; @:\n";
    makefile.close();auto output = (local / "stdout").string(), error = (local / "stderr").string();
    std::vector<StringRef> args{*make,"-rR","--no-print-directory","-s","-C",source,"-f"};
    auto harnessName = harness.string();args.push_back(harnessName);args.push_back("rt-component-inventory");
    std::optional<StringRef> redirects[]{StringRef(""),StringRef(output),StringRef(error)};
    int status = sys::ExecuteAndWait(*make,args,std::nullopt,redirects,30);
    result.evaluations.push_back(json::Object{{"directory",directory},{"file",original.string()},
      {"status",int64_t(status)},{"declarations",int64_t(declarations.size())},
      {"stdout",output},{"stderr",error}});
    if (status) {result.complete = false;continue;}
    std::map<std::string, BuildNames> variables, selected;
    std::set<std::string> modular;
    BuildNames includedFiles;
    std::istringstream lines(readBuildFile(output));
    while (std::getline(lines,line)) {
      SmallVector<StringRef, 6> parts;StringRef(line).split(parts,'|');
      if (parts.size() == 3 && parts[0] == "RT_COMPONENT_VARIABLE") variables[parts[1].str()] = buildWords(parts[2].str());
      if (parts.size() == 2 && parts[0] == "RT_COMPONENT_FILES")
        for (auto &included : buildWords(parts[1].str())) {
          if (!StringRef(included).starts_with(source + "/") || StringRef(included).starts_with(source + "/scripts/")) continue;
          includedFiles.insert(included);
        }
      if (parts.size() == 3 && parts[0] == "RT_COMPONENT_UNKNOWN")
        for (auto &word : buildWords(parts[2].str())) if (StringRef(word).ends_with(".o") || StringRef(word).ends_with("/")) {
          result.complete = false;result.unresolved.push_back(json::Object{{"file",original.string()},
            {"variable",parts[1]},{"target",word},{"reason","compound_config_object_assignment"}});
        }
      if (parts.size() == 5 && parts[0] == "RT_COMPONENT_GROUP" && (parts[2] == "y" || parts[2] == "m")) {
        selected[parts[3].str()] = buildWords(parts[4].str());
        if (parts[2] == "m") modular.insert(parts[3].str());
      }
    }
    // A generated source is admitted to the build inventory only if GNU make
    // actually selects its object. A matching directory alone is insufficient.
    // Exactly scripts/Makefile.build's real-search: expand a selected obj
    // once. A helper variable like file-mmu-y can name file-mmu.o itself;
    // that does not make that primitive object another composite target.
    auto parts = [&](const std::string &target, bool module) {
      BuildNames active;bool composite = false;
      if (StringRef(target).ends_with(".o")) {
        auto stem = StringRef(target).drop_back(2).str();
        for (auto suffix : {"-objs","-y","-m","-"}) {
          if (StringRef(suffix) == "-m" && !module) continue;
          auto found = variables.find(stem + suffix);
          if (found == variables.end() || found->second.empty()) continue;
          composite = true;
          if (StringRef(suffix) != "-") active.insert(found->second.begin(),found->second.end());
        }
      }
      return composite ? active : BuildNames{target};
    };
    BuildNames selectedTargets;
    for (auto root : {"obj-y","obj-m","lib-y","lib-m"})
      for (auto &target : variables[root]) {
        selectedTargets.insert(target);
        auto leaves = StringRef(root).starts_with("obj-") ? parts(target,StringRef(root).ends_with("m")) : BuildNames{target};
        for (auto &leaf : leaves) {
          selectedTargets.insert(leaf);
          if (StringRef(leaf).ends_with(".o"))
            declaredObjects.insert((fs::path(directory) / leaf).lexically_normal().generic_string());
        }
      }
    for (auto &included : includedFiles) {
      std::istringstream content(readBuildFile(included));std::string includedLine;
      while (std::getline(content,includedLine)) {
        auto text = StringRef(includedLine).trim();if (text.starts_with("#")) continue;
        auto marker = text.find("-$(CONFIG_");if (marker == StringRef::npos) continue;
        auto variable = text.take_front(marker).trim();
        // Included compiler flags are not object declarations. A conditional
        // part of a selected composite object still requires attribution.
        bool objectAssignment = variable == "obj" || variable == "lib" || variable == "subdir";
        for (auto suffix : {"-y","-m","-objs"})
          for (auto &target : variables[variable.str() + suffix])
            objectAssignment |= selectedTargets.count(target);
        if (!objectAssignment) continue;
        result.complete = false;result.unresolved.push_back(json::Object{{"file",included},
          {"directory",directory},{"reason","config_object_assignment_in_included_makefile"}});
      }
    }
    for (auto &declaration : declarations) {
      auto found = selected.find(declaration.variable);if (found == selected.end() || found->second.empty()) continue;
      auto &group = result.groups[declaration.feature];group.declarations.insert(declaration.location);
      auto expand = [&](const std::string &target) {
        fs::path file = fs::path(directory) / target;auto relative = file.lexically_normal().generic_string();
        if (target.find('$') != std::string::npos) {
          result.complete = false;result.unresolved.push_back(json::Object{{"file",declaration.location},
            {"target",target},{"reason","unexpanded_object"}});return;
        }
        bool subtree = StringRef(target).ends_with("/");
        if (subtree && !StringRef(relative).ends_with("/")) relative += '/';
        for (auto &[unit, object] : unitObjects)
          if (object == relative || (subtree && StringRef(object).starts_with(relative))) {
            group.units.insert(unit);group.objects.insert(object);
          }
      };
      for (auto &target : found->second) {
        auto leaves = declaration.owner == "obj" ? parts(target,modular.count(declaration.variable)) : BuildNames{target};
        for (auto &leaf : leaves) expand(leaf);
      }
    }
  }
  for (auto &[unit, object] : generatedCandidates) {
    if (declaredObjects.count(object)) {result.generatedUnits.insert(unit);continue;}
    result.unmappedUnits.insert(unit);
    for (auto &[name, group] : result.groups) {group.units.erase(unit);group.objects.erase(object);}
  }
  for (auto it = result.groups.begin();it != result.groups.end();)
    if (it->second.units.empty()) it = result.groups.erase(it);else ++it;
  if (!result.unmappedUnits.empty()) result.complete = false;
  return result;
}
}
