#!/usr/bin/env python3
"""Report a weighted ownership cut from in-Kbuild IR records."""
import argparse
import collections
import csv
import pathlib
import subprocess
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[3]
PRIVATE = {"eventfd": {"eventfd_ctx"}, "pipe": {"pipe_inode_info", "pipe_buffer"},
           "brd": {"brd_device"}, "dummy": set()}
TARGET = {"eventfd": ("fs/eventfd.c", "eventfd_fops"),
          "pipe": ("fs/pipe.c", "pipeanon_fops"),
          "brd": ("drivers/block/brd.c", "brd_fops"),
          "dummy": ("drivers/net/dummy.c", "dummy_netdev_ops")}
FAMILY = {"file": "file_binding", "inode": "inode_mapping",
          "address_space": "folio_mapping", "page": "folio_mapping",
          "folio": "folio_mapping", "task_struct": "task_context",
          "bio": "bio_transaction", "bio_vec": "bio_transaction",
          "block_device": "block_binding", "gendisk": "block_binding",
          "net_device": "net_device_state", "sk_buff": "packet_transfer",
          "pipe_buffer": "pipe_buffer_transfer", "pipe_inode_info": "pipe_ring",
          "eventfd_ctx": "eventfd_counter",
          "socket": "socket_binding", "sock": "socket_binding"}
SERVICE = (
    ("lock", ("mutex_lock", "mutex_unlock", "spin_lock", "spin_unlock", "_raw_spin_", "xa_lock", "xa_unlock")),
    ("wait", ("wait_event", "prepare_to_wait", "finish_wait")),
    ("wake", ("wake_up", "__wake_up")),
    ("poll", ("poll_wait",)),
    ("user_copy", ("copy_from_user", "copy_to_user", "copy_from_iter", "copy_to_iter", "access_ok")),
    ("net", ("dev_kfree_skb", "consume_skb", "netif_carrier_")),
    ("current", ("get_current",)),
    ("signal", ("signal_pending", "send_sig")),
    ("fasync", ("kill_fasync",)),
    ("ref", ("get_page", "put_page", "get_file", "fput")),
)
IGNORE = ("llvm.", "__asan", "__tsan", "__ubsan", "__builtin")


def module_name(path):
    if path.startswith(("source/", "kernel/")):
        return path.split("/", 1)[1]
    for marker in ("/kernel/", "/source/"):
        if marker in path:
            return path.split(marker, 1)[1]
    return path


def records(directory, tag):
    for path in sorted(directory.glob("*.tsv")):
        with path.open(errors="replace") as source:
            for line in source:
                p = line.rstrip("\n").split("\t")
                if p[0] == tag and len(p) >= 3:
                    yield p[1], module_name(p[2]), p[3:]


def read_ir(directory, inventory):
    data = collections.defaultdict(lambda: {"functions": set(), "calls": collections.defaultdict(set),
                                     "call_sites": [], "sites": [], "tables": collections.defaultdict(list),
                                     "handoff_call_sites": [],
                                     "mustlocks": collections.defaultdict(list),
                                     "asm": set(), "exports": set(), "signatures": {},
                                     "linkage": {},
                                     "callbacks": [], "table_uses": [], "module_entries": []})
    for kind, module, p in records(directory, "E2IR"):
        item = data[module]
        if kind == "function" and len(p) == 3:
            item["functions"].add(p[0])
            item["linkage"][p[0]] = p[1]
        elif kind == "call" and len(p) == 2:
            item["calls"][p[0]].add(p[1])
        elif kind == "callmust" and len(p) == 4:
            fn, callee, loc, must = p
            if callee in {"spin_unlock_irq", "spin_lock_irq", "spin_unlock",
                          "spin_lock", "schedule"}:
                item["handoff_call_sites"].append((fn, callee, loc))
            if module_name(loc.split(":")[0]) == module:
                item["call_sites"].append((fn, callee, loc, must))
        elif kind == "mustlock" and len(p) == 6:
            fn, cls, field, mode, loc, held = p
            if module_name(loc.split(":")[0]) == module:
                item["mustlocks"][(fn, cls, field, mode, loc)].append(
                    set() if held == "-" else set(held.split(",")))
        elif kind == "access" and len(p) == 8 and p[4] == "exact":
            fn, cls, field, mode, _, loc, scope, mssa = p
            if module_name(loc.split(":")[0]) == module:
                item["sites"].append((fn, cls, field, mode, loc, scope, mssa))
    for kind, module, p in records(inventory, "PPLAN"):
        item = data[module]
        if kind == "table" and len(p) == 4:
            table, typ, slot, fn = p
            item["tables"][table].append((typ, slot, fn))
        elif kind == "table_use" and len(p) == 7:
            item["table_uses"].append(tuple(p))
        elif kind == "asm" and len(p) == 1:
            item["asm"].add(p[0])
        elif kind == "signature" and len(p) == 3:
            item["signatures"][p[0]] = p[1]
        elif kind in {"callback", "callback_unresolved"} and len(p) == 3:
            # Older inventories mistook llvm.read_register and setup helpers
            # with no callback argument for runtime callback registrations.
            if not p[1].startswith("llvm.") and (kind == "callback" or
                    "setup" not in p[1]):
                item["callbacks"].append((kind, *p))
    return data


def exported_providers(data):
    providers = collections.defaultdict(list)
    for module, item in data.items():
        if not item["tables"]:
            continue
        for name in item["exports"]:
            if name in item["functions"]:
                providers[name].append((module, item["signatures"].get(name)))
    return providers


def native_symbols(data, modules_order):
    build = modules_order.parent
    exports = []
    imports = []
    function_sources = collections.defaultdict(list)
    for module, item in data.items():
        for name in item["functions"]:
            function_sources[name].append(module)
    objects = [("vmlinux", build / "vmlinux")]
    objects += [(name.removesuffix(".o"), build / (name.removesuffix(".o") + ".ko"))
                for name in modules_order.read_text().splitlines()]
    for label, path in objects:
        if not path.exists():
            continue
        if label != "vmlinux":
            symbols = collections.defaultdict(set)
            table = subprocess.run(["readelf", "-Ws", str(path)], capture_output=True,
                                   text=True, check=True).stdout
            for line in table.splitlines():
                fields = line.split()
                if len(fields) >= 8 and fields[3] == "FUNC" and fields[6].isdigit():
                    symbols[(fields[1], fields[6])].add(fields[7])
            for names in symbols.values():
                for alias in names & {"init_module", "cleanup_module"}:
                    targets = [name for name in names - {alias}
                               if name in function_sources and not name.startswith("__pfx_")]
                    if len(targets) == 1:
                        for source in function_sources[targets[0]]:
                            data[source]["module_entries"].append((alias, targets[0]))
        result = subprocess.run(["nm", "-a", str(path)], capture_output=True, text=True,
                                check=True)
        for line in result.stdout.splitlines():
            parts = line.split()
            if not parts:
                continue
            symbol = parts[-1]
            if symbol.startswith("__ksymtab_"):
                name = symbol.removeprefix("__ksymtab_")
                sources = function_sources.get(name, ())
                source = sources[0] if len(sources) == 1 else label
                if len(sources) == 1:
                    data[source]["exports"].add(name)
                exports.append((source, name, label))
            elif len(parts) >= 2 and parts[-2] in {"U", "w"} and label != "vmlinux":
                imports.append((label, symbol))
    return exports, imports


def discovery(data, syscall_table, native_exports, native_imports):
    rows = []
    for module, item in sorted(data.items()):
        for table, slots in sorted(item["tables"].items()):
            rows.append(("ops_table", module, table, slots[0][0] if slots else "", len(slots)))
        for kind, caller, registrar, target in item["callbacks"]:
            rows.append((kind, module, target, registrar + " from " + caller, 1))
        for alias, target in item["module_entries"]:
            rows.append(("module_entry", module, target, alias, 1))
    with syscall_table.open() as source:
        for line in source:
            p = line.split()
            if not p or p[0].startswith("#") or len(p) < 4 or p[1] not in {"64", "common"}:
                continue
            rows.append(("syscall_table", "arch/x86/entry/syscalls/syscall_64.tbl",
                         p[3], p[0] + ":" + p[1] + ":" + p[2], 1))
    rows += [("exported_symbol", source, name, origin, 1)
             for source, name, origin in native_exports]
    rows += [("module_import", module, symbol, "undefined ELF symbol", 1)
             for module, symbol in native_imports]
    return rows


def composition(data, providers):
    rows = []
    for module, item in sorted(data.items()):
        if not item["tables"]:
            continue
        for caller, callees in item["calls"].items():
            if caller not in item["functions"]:
                continue
            for callee in callees:
                matches = [(source, signature) for source, signature in providers.get(callee, ())
                           if source != module and signature and
                           signature == item["signatures"].get(callee)]
                if matches:
                    for source, signature in matches:
                        rows.append((module, caller, callee, source, signature,
                                     "LLVM_type_match_BTF_unchecked"))
    return rows


def dynamics(path):
    counts = collections.Counter()
    with path.open() as source:
        for row in csv.DictReader(source, delimiter="\t"):
            key = (row["module"], row["function"], row["struct"], row["field"],
                   row["mode"], row["source_line"])
            counts[key] += int(row["executions"])
    return counts


def dynamic_match_summary(data, dynamic):
    sources = collections.defaultdict(set)
    for source, item in data.items():
        for fn, cls, field, mode, location, *_ in item["sites"]:
            key = (pathlib.Path(source).name, fn, cls, field, mode,
                   location.rsplit(":", 1)[-1])
            if key in dynamic:
                sources[key].add(source)
    matched = {key for key in sources if len(sources[key]) == 1}
    ambiguous = {key for key in sources if len(sources[key]) > 1}
    return {"measured_keys": len(dynamic),
            "measured_executions": sum(dynamic.values()),
            "exact_key_matches": len(matched),
            "matched_executions": sum(dynamic[key] for key in matched),
            "unmatched_keys": len(set(dynamic) - set(sources)),
            "unmatched_executions": sum(dynamic[key] for key in set(dynamic) - set(sources)),
            "ambiguous_source_keys": len(ambiguous),
            "ambiguous_source_executions": sum(dynamic[key] for key in ambiguous)}


def family(cls, field):
    if cls == "pipe_inode_info" and field not in {"head", "tail", "ring_size", "max_usage", "bufs"}:
        return "pipe_liveness"
    return FAMILY.get(cls, cls + "_state")


def transaction_families(crossings, imports):
    groups = collections.defaultdict(lambda: {"fields": set(), "directions": set(),
                                              "calls": set(), "providers": set(), "sites": 0})
    for row in crossings:
        if row["classification"] != "handle_call":
            continue
        group = groups[row["transaction_family"]]
        group["fields"].add(row["struct"] + "." + row["field"])
        group["directions"].add(row["direction"])
        group["sites"] += 1
    for row in imports:
        if row["classification"] != "handle_call":
            continue
        name = "import_" + row["callee"]
        row["transaction_family"] = name
        group = groups[name]
        group["calls"].add(row["callee"])
        group["providers"].add(row["provider"])
        group["sites"] += 1
    result = {}
    for name, group in sorted(groups.items()):
        entry = {"handle_call": "handle_" + name,
                 "fields": sorted(group["fields"]),
                 "directions": sorted(group["directions"]),
                 "sites": group["sites"]}
        if group["calls"]:
            entry["calls"] = sorted(group["calls"])
            entry["providers"] = sorted(group["providers"])
        result[name] = entry
    return result


def service(name):
    if name == "<indirect>":
        return "unresolved_indirect"
    if name.startswith(IGNORE):
        return "compiler"
    if name in {"schedule", "do_wait_intr_irq", "__init_waitqueue_head", "init_wait_entry"}:
        return "wait"
    for effect, names in SERVICE:
        if any(name.startswith(prefix) for prefix in names):
            return effect
    return None


def external_definitions(data):
    definitions = collections.defaultdict(list)
    for source, item in data.items():
        for fn in item["functions"]:
            if item["linkage"].get(fn) == "external":
                definitions[fn].append((source, item["signatures"].get(fn)))
    return definitions


def external_entries(module, slots, data, definitions):
    resolved, unresolved = [], []
    item = data[module]
    for typ, slot, fn in slots:
        if fn in item["functions"]:
            continue
        signature = item["signatures"].get(fn)
        matches = [(source, defined_type) for source, defined_type in definitions.get(fn, ())
                   if signature and signature == defined_type]
        if len(matches) != 1:
            unresolved.append({"slot": slot, "target": fn, "type": typ,
                               "reason": "missing_declared_signature" if not signature else
                               "ambiguous_matching_definitions" if len(matches) > 1 else
                               "no_matching_external_definition"})
            continue
        source = matches[0][0]
        provider = data[source]
        callbacks = collections.defaultdict(set)
        for kind, caller, _, target in provider["callbacks"]:
            if kind == "callback" and target in provider["functions"]:
                callbacks[caller].add(target)
        closure = {fn}
        queue = [fn]
        for caller in queue:
            for callee in provider["calls"].get(caller, set()) | callbacks[caller]:
                if callee in provider["functions"] and callee not in closure:
                    closure.add(callee)
                    queue.append(callee)
        imports = {callee for caller in closure for callee in provider["calls"].get(caller, ())
                   if callee not in provider["functions"] and service(callee) != "compiler"}
        resolved.append({"slot": slot, "target": fn, "type": typ, "source": source,
                         "type_status": "LLVM_signature_match_BTF_unchecked",
                         "source_unit_closure": sorted(closure),
                         "unresolved_cross_unit_calls": sorted(imports)})
    return resolved, unresolved


def combined_cut(module, plan, data, private, dynamic, solver, definitions, providers):
    """Cut the owning source and uniquely resolved external entry closures together."""
    functions = {(module, fn) for fn in plan["inside_functions"] + plan["outside_functions"]}
    roots = {(module, fn) for fn in plan["entries"] + plan["callback_entries"]}
    for entry in plan["external_entry_slots"]:
        source = entry["source"]
        functions.update((source, fn) for fn in entry["source_unit_closure"])
        roots.add((source, entry["target"]))
    for source, item in data.items():
        for kind, caller, _, target in item["callbacks"]:
            if kind == "callback" and (source, caller) in functions and (source, target) in functions:
                roots.add((source, target))
    nodes = {key: i + 2 for i, key in enumerate(sorted(functions))}
    sites = [(source, fn, cls, field, mode, loc, scope, mssa)
             for source, fn in sorted(functions)
             for fn_site, cls, field, mode, loc, scope, mssa in data[source]["sites"]
             if fn_site == fn]
    types = sorted({row[2] for row in sites} | private)
    type_nodes = {cls: i + 2 + len(nodes) for i, cls in enumerate(types)}
    inf = 10**12
    edges = [(0, nodes[key], inf) for key in roots]
    edges += [(0, vertex, inf) if cls in private else (vertex, 1, inf)
              for cls, vertex in type_nodes.items()]

    def call_target(source, callee):
        local = (source, callee)
        if local in functions:
            return local
        signature = data[source]["signatures"].get(callee)
        matches = [(provider, callee) for provider, defined_type in definitions.get(callee, ())
                   if signature and signature == defined_type and (provider, callee) in functions]
        return matches[0] if len(matches) == 1 else None

    calls = []
    for source, fn in sorted(functions):
        for caller, callee, loc, must in data[source]["call_sites"]:
            if caller != fn:
                continue
            target = call_target(source, callee)
            calls.append((source, fn, callee, loc, must, target))
            if target:
                edges.extend(((nodes[(source, fn)], nodes[target], 1),
                              (nodes[target], nodes[(source, fn)], 1)))
            elif service(callee) != "compiler":
                edges.append((nodes[(source, fn)], 1, 1))
    repeated = collections.Counter((pathlib.Path(source).name, fn, cls, field, mode,
                                    loc.rsplit(":", 1)[-1])
                                   for source, fn, cls, field, mode, loc, *_ in sites)
    allocated = collections.Counter()
    weighted_sites = []
    for source, fn, cls, field, mode, loc, scope, mssa in sites:
        key = (pathlib.Path(source).name, fn, cls, field, mode, loc.rsplit(":", 1)[-1])
        observed = dynamic[key] // repeated[key] + (allocated[key] < dynamic[key] % repeated[key])
        allocated[key] += 1
        edges.extend(((nodes[(source, fn)], type_nodes[cls], 1 + observed),
                      (type_nodes[cls], nodes[(source, fn)], 1 + observed)))
        weighted_sites.append((source, fn, cls, field, mode, loc, scope, mssa, observed))
    graph = f"{2 + len(nodes) + len(type_nodes)} {len(edges)}\n" + "".join(
        f"{a} {b} {weight}\n" for a, b, weight in edges)
    result = subprocess.run([str(solver)], input=graph, text=True, capture_output=True, check=True)
    inside = {int(line.split("\t")[0]) for line in result.stdout.splitlines()
              if line.endswith("\t1")}
    decisions = []
    for source, fn, cls, field, mode, loc, scope, mssa, observed in weighted_sites:
        if (nodes[(source, fn)] in inside) != (type_nodes[cls] in inside):
            decisions.append({"source": source, "function": fn, "struct": cls,
                              "field": field, "direction": mode, "location": loc,
                              "dynamic_executions": observed, "scope_candidate": scope,
                              "memory_ssa": mssa, "classification": "handle_call",
                              "transaction_family": family(cls, field)})
    foreign = []
    for source, item in data.items():
        for fn, cls, field, mode, loc, scope, mssa in item["sites"]:
            if cls in private and (source, fn) not in functions:
                foreign.append({"source": source, "function": fn, "struct": cls,
                                "field": field, "direction": mode, "location": loc,
                                "scope_candidate": scope, "memory_ssa": mssa,
                                "classification": "handle_call",
                                "transaction_family": family(cls, field)})
    decisions.extend(foreign)
    imports, inline = [], []
    for source, fn, callee, loc, must, target in calls:
        if nodes[(source, fn)] not in inside:
            continue
        if target:
            if nodes[target] in inside:
                inline.append({"source": source, "caller": fn, "helper": callee,
                               "provider": target[0], "location": loc})
            else:
                imports.append({"source": source, "caller": fn, "callee": callee,
                                "location": loc, "classification": "unmapped_import",
                                "reason": "included helper placed across cut"})
            continue
        effect = service(callee)
        if effect == "compiler":
            continue
        matches = [(provider, signature) for provider, signature in providers.get(callee, ())
                   if provider != source and signature and
                   signature == data[source]["signatures"].get(callee)]
        imp = {"source": source, "caller": fn, "callee": callee, "location": loc,
               "must_lock": must,
               "classification": "L1_service" if effect and effect != "unresolved_indirect" else
               "handle_call" if len(matches) == 1 else
               "unmapped_import"}
        if effect and effect != "unresolved_indirect":
            imp["effect_kind"] = effect
        elif len(matches) == 1:
            imp["provider"] = matches[0][0]
        imports.append(imp)
    split = collections.Counter(row["classification"] for row in decisions + imports)
    split["inlined_helper"] = len(inline)
    baseline_fields = sum(cls not in private for _, _, cls, *_ in sites) + len(foreign)
    baseline_imports = sum(target is None and service(callee) != "compiler"
                           for _, _, callee, _, _, target in calls)
    return {"closure_functions": len(functions),
            "inside_functions": [f"{source}:{fn}" for source, fn in sorted(functions)
                                 if nodes[(source, fn)] in inside],
            "outside_functions": [f"{source}:{fn}" for source, fn in sorted(functions)
                                  if nodes[(source, fn)] not in inside],
            "field_crossings_before": baseline_fields,
            "external_imports_before": baseline_imports,
            "crossings_before": baseline_fields + baseline_imports,
            "crossings_after": len(decisions) + len(imports),
            "matched_dynamic_executions": sum(row[-1] for row in weighted_sites),
            "weighted_cut_cost": sum(weight for a, b, weight in edges
                                     if (a in inside or a == 0) and b not in inside),
            "split": dict(sorted(split.items())),
            "transaction_families": transaction_families(decisions, imports),
            "crossings": decisions,
            "imports": imports, "inlined_helpers": inline,
            "unmapped_imports": sorted({row["callee"] for row in imports
                                         if row["classification"] == "unmapped_import"})}


def cut(module, table, data, private, dynamic, solver, providers=None, module_mode=False,
        definitions=None):
    item = data[module]
    providers = providers or {}
    slots = item["tables"].get(table, [])
    external, unresolved_slots = external_entries(module, slots, data,
                                                   definitions if definitions is not None else
                                                   external_definitions(data))
    entries = {fn for _, _, fn in item["tables"].get(table, [])
               if fn in item["functions"]}
    if module_mode:
        entries |= {fn for slots in item["tables"].values() for _, _, fn in slots
                    if fn in item["functions"]}
        entries |= item["exports"] & item["functions"]
        entries |= {fn for _, fn in item["module_entries"] if fn in item["functions"]}
    entries = sorted(entries)
    callbacks_by_caller = collections.defaultdict(set)
    for kind, caller, _, target in item["callbacks"]:
        if kind == "callback" and target in item["functions"]:
            callbacks_by_caller[caller].add(target)
    closure = set(entries)
    queue = list(entries)
    for fn in queue:
        for callee in item["calls"].get(fn, set()) | callbacks_by_caller[fn]:
            if callee in item["functions"] and callee not in closure:
                closure.add(callee); queue.append(callee)
    callback_entries = {target for fn in closure for target in callbacks_by_caller[fn]}
    verification_units = []
    for entry in entries:
        visited = {entry}
        visit_queue = [entry]
        for fn in visit_queue:
            for callee in item["calls"].get(fn, set()) | callbacks_by_caller[fn]:
                if callee in item["functions"] and callee not in visited:
                    visited.add(callee); visit_queue.append(callee)
        verification_units.append({"entry": entry, "source": module,
                                   "closure_functions": len(visited)})
    verification_units += [{"entry": row["target"], "source": row["source"],
                            "closure_functions": len(row["source_unit_closure"])}
                           for row in external]
    nodes = {name: index + 2 for index, name in enumerate(sorted(closure))}
    types = {cls for fn, cls, *_ in item["sites"] if fn in closure}
    types.update(private)
    type_nodes = {name: index + 2 + len(nodes) for index, name in enumerate(sorted(types))}
    edges = []
    inf = 10**12
    for fn in set(entries) | callback_entries:
        edges.append((0, nodes[fn], inf))
    for cls, vertex in type_nodes.items():
        edges.append((0, vertex, inf) if cls in private else (vertex, 1, inf))
    for fn, callee, _, _ in item["call_sites"]:
        if fn in closure and callee in closure:
            edges.extend(((nodes[fn], nodes[callee], 1), (nodes[callee], nodes[fn], 1)))
    sites = []
    repeated = collections.Counter((pathlib.Path(module).name, fn, cls, field, mode,
                                    loc.rsplit(":", 1)[-1])
                                   for fn, cls, field, mode, loc, *_ in item["sites"]
                                   if fn in closure)
    allocated = collections.Counter()
    for fn, cls, field, mode, loc, scope, mssa in item["sites"]:
        if fn not in closure:
            continue
        line = loc.rsplit(":", 1)[-1]
        key = (pathlib.Path(module).name, fn, cls, field, mode, line)
        observed = dynamic[key] // repeated[key] + (allocated[key] < dynamic[key] % repeated[key])
        allocated[key] += 1
        edges.extend(((nodes[fn], type_nodes[cls], 1 + observed),
                      (type_nodes[cls], nodes[fn], 1 + observed)))
        sites.append({"function": fn, "struct": cls, "field": field, "direction": mode,
                      "location": loc, "dynamic_executions": observed,
                      "scope_candidate": scope, "memory_ssa": mssa})
    graph = f"{2 + len(nodes) + len(type_nodes)} {len(edges)}\n" + "".join(
        f"{a} {b} {weight}\n" for a, b, weight in edges)
    result = subprocess.run([str(solver)], input=graph, text=True, capture_output=True, check=True)
    inside = {int(line.split("\t")[0]) for line in result.stdout.splitlines()
              if line.endswith("\t1")}
    decisions = []
    for site in sites:
        fn, cls = site["function"], site["struct"]
        if (nodes[fn] in inside) == (type_nodes[cls] in inside):
            continue
        site["classification"] = "handle_call"
        site["transaction_family"] = family(cls, site["field"])
        decisions.append(site)
    imports = []
    inline = []
    unresolved = set()
    for fn, callee, loc, must in item["call_sites"]:
        if fn not in closure or nodes[fn] not in inside:
            continue
        if callee in closure:
            if nodes[callee] in inside:
                inline.append({"caller": fn, "helper": callee, "location": loc})
            else:
                unresolved.add(callee)
                decisions.append({"caller": fn, "callee": callee, "location": loc,
                                  "classification": "unmapped_import",
                                  "reason": "local helper placed across cut"})
            continue
        effect = service(callee)
        if effect == "compiler":
            continue
        matches = [(source, signature) for source, signature in providers.get(callee, ())
                   if source != module and signature and signature == item["signatures"].get(callee)]
        entry = {"caller": fn, "callee": callee, "location": loc,
                 "must_lock": must,
                 "classification": "L1_service" if effect and effect != "unresolved_indirect" else
                 "handle_call" if len(matches) == 1 else
                 "unmapped_import"}
        if effect and effect != "unresolved_indirect": entry["effect_kind"] = effect
        elif len(matches) == 1: entry["provider"] = matches[0][0]
        else: unresolved.add(callee)
        imports.append(entry)
    foreign = []
    if private:
        for other, view in data.items():
            if other == module: continue
            for fn, cls, field, mode, loc, scope, mssa in view["sites"]:
                if cls in private:
                    foreign.append({"module": other, "function": fn, "struct": cls,
                                    "field": field, "direction": mode, "location": loc,
                                    "scope_candidate": scope, "memory_ssa": mssa,
                                    "classification": "handle_call",
                                    "transaction_family": family(cls, field)})
    decisions += foreign
    baseline_fields = sum(cls not in private for fn, cls, *_ in item["sites"] if fn in closure) + len(foreign)
    baseline_imports = sum(service(callee) != "compiler"
                           for fn, callee, _, _ in item["call_sites"]
                           if fn in closure and callee not in closure)
    split = collections.Counter(row["classification"] for row in decisions + imports)
    split["inlined_helper"] = len(inline)
    families = transaction_families(decisions, imports)
    mutated = collections.Counter(cls for fn, cls, _, mode, *_ in item["sites"]
                                  if fn in closure and cls in private and "W" in mode)
    owned_exact_sites = sum(fn in closure and cls in private
                            for fn, cls, *_ in item["sites"])
    merge_with = []
    if any(count >= 4 for count in mutated.values()):
        for other, other_slots in item["tables"].items():
            if other == table: continue
            other_closure = {fn for _, _, fn in other_slots if fn in item["functions"]}
            other_queue = list(other_closure)
            for fn in other_queue:
                for callee in item["calls"].get(fn, ()):
                    if callee in item["functions"] and callee not in other_closure:
                        other_closure.add(callee); other_queue.append(callee)
            other_mutated = collections.Counter(cls for fn, cls, _, mode, *_ in item["sites"]
                                                if fn in other_closure and cls in private and "W" in mode)
            if any(mutated[cls] >= 4 and other_mutated[cls] >= 4 for cls in private):
                merge_with.append(other)
    return {"source": module, "table": table, "entries": entries,
            "external_entry_slots": external,
            "unresolved_entry_slots": unresolved_slots,
            "granularity": {"replacement_unit": "module" if module_mode else "object_class",
                            "verification_units": verification_units,
                            "publication_unit": "atomic_package",
                            "merge_with": sorted(merge_with),
                            "merge_rule": "each table closure writes the same owned struct at >=4 exact IR sites"},
            "callback_entries": sorted(callback_entries),
            "callbacks": [{"kind": kind, "caller": caller, "registrar": registrar,
                           "target": target} for kind, caller, registrar, target in item["callbacks"]
                          if caller in closure],
            "entry_slots": [{"slot": slot, "target": fn, "type": typ}
                            for typ, slot, fn in slots],
            "entry_table_uses": [
                {"function": fn, "kind": kind, "sink": sink,
                 **({"field_index": int(index), "field_offset_bytes": int(offset),
                     "destination_size_bytes": int(size)} if kind == "store" and index != "-1" else {}),
                 **({"argument_index": int(index)} if kind == "call_arg" and index != "-1" else {})}
                for fn, used_table, kind, sink, index, offset, size in sorted(item["table_uses"])
                if used_table == table],
            "closure_functions": len(closure), "inside_functions": sorted(
                fn for fn in closure if nodes[fn] in inside),
            "outside_functions": sorted(fn for fn in closure if nodes[fn] not in inside),
            "crossings_before": baseline_fields + baseline_imports,
            "crossings_after": len(decisions) + len(imports),
            "field_crossings_before": baseline_fields,
            "external_imports_before": baseline_imports,
            "split": dict(sorted(split.items())),
            "transaction_families": families,
            "crossings": decisions, "imports": imports, "inlined_helpers": inline,
            "unmapped_imports": sorted(unresolved),
            "inline_assembly_functions": sorted(item["asm"] & closure),
            "private_structs": sorted(private),
            "owned_exact_sites": owned_exact_sites,
            "evidence_gap": "owned struct has no exact IR access in entry closure"
                            if private and not owned_exact_sites else None,
            "outside_structs": sorted(types - private)}


def coverage(data, modules_order, dynamic, solver, providers, definitions):
    rows = []
    build = modules_order.parent
    for object_path in modules_order.read_text().splitlines():
        name = object_path.removesuffix(".o")
        mod = build / (name + ".mod")
        sources = ([line.removesuffix(".o") + ".c" for line in mod.read_text().splitlines()]
                   if mod.exists() else [name + ".c"])
        options = [(module, table) for module in sources
                   for table, slots in data[module]["tables"].items()
                   if any("operations" in typ or "ops" in typ for typ, _, _ in slots)]
        module, chosen = next(iter(sorted(options)), (sources[0], ""))
        reason = "multi_tu_closure_unresolved" if len(sources) > 1 else ""
        rows.append(("module", name, module, chosen,
                     reason or ("no_ops_anchor" if not chosen else ""), 0))
    for module, item in sorted(data.items()):
        for table, slots in sorted(item["tables"].items()):
            if not any("file_operations" in typ for typ, _, _ in slots):
                continue
            name = module + ":" + table
            rows.append(("file_class", name, module, table, "", 0))
    report = []
    gaps = collections.defaultdict(set)
    for kind, name, module, table, reason, _ in rows:
        if not table or module not in data:
            report.append((kind, name, "outside", reason or "missing_ir", "")); continue
        private = next((PRIVATE[key] for key, value in TARGET.items()
                        if value[0] == module), set())
        plan = cut(module, table, data, private, dynamic, solver, providers,
                   module_mode=kind == "module", definitions=definitions)
        for callee in plan["unmapped_imports"]:
            gaps[callee].add(name)
        reasons = [reason] if reason else []
        if not plan["entries"]: reasons.append("missing_entry_IR")
        if plan["unresolved_entry_slots"]: reasons.append("unresolved_entry_slot")
        if plan["external_entry_slots"] and (module, table) not in TARGET.values():
            reasons.append("cross_unit_entry_uncut")
        if kind == "file_class" and not private: reasons.append("unknown_private_ownership")
        if private: reasons.append("unproved_anchor")
        if private and not plan["owned_exact_sites"]: reasons.append("owned_struct_unobserved")
        if plan["unmapped_imports"]: reasons.append("unmapped_import")
        if any("provider" in imp for imp in plan["imports"]):
            reasons.append("btf_type_unverified")
        if plan["inline_assembly_functions"]: reasons.append("assembly_origin_unresolved")
        if plan["outside_functions"]: reasons.append("split_local_closure")
        calls = {callee for fn in plan["inside_functions"] for callee in data[module]["calls"].get(fn, ())}
        if any("lock" in callee or "rcu" in callee or "wait" in callee for callee in calls):
            reasons.append("unproved_lock_lifetime")
        if any(callee.startswith(("msleep", "ssleep", "io_schedule")) for callee in calls):
            reasons.append("non_wait_blocking")
        if not reasons: reasons.append("uncertified_pointer_provenance")
        report.append((kind, name, "outside", ",".join(reasons),
                       str(len(plan["unmapped_imports"]))))
    return report, gaps


def import_btf_evidence(contracts, data, image, probe, out):
    symbols = sorted({row["callee"] for plan in contracts["objects"].values()
                      for cut in (plan, plan["combined_cut"])
                      for row in cut["imports"] if row["classification"] == "handle_call"})
    result = subprocess.run([str(probe), str(image), *symbols], text=True,
                            capture_output=True, check=True)
    types = {row["symbol"]: row for row in csv.DictReader(result.stdout.splitlines(),
                                                          delimiter="\t")}
    if set(types) != set(symbols):
        raise ValueError("BTF function probe omitted or added imported symbols")
    rows = []
    for object_name, plan in contracts["objects"].items():
        for cut_name, cut in (("local", plan), ("combined", plan["combined_cut"])):
            for imp in cut["imports"]:
                if imp["classification"] != "handle_call":
                    continue
                info = types[imp["callee"]]
                source = imp.get("source", plan["source"])
                caller = data[source]["signatures"].get(imp["callee"])
                provider = data[imp["provider"]]["signatures"].get(imp["callee"])
                if caller != provider:
                    status = "llvm_signature_mismatch"
                elif info["status"] != "abi_shape":
                    status = info["status"]
                else:
                    status = ("coarse_abi_match" if caller == info["abi_signature"] else
                              "coarse_abi_mismatch")
                imp["type_evidence"] = {
                    "status": status, "llvm_signature": caller,
                    "provider_llvm_signature": provider,
                    "btf_function_id": int(info["func_id"]),
                    "btf_proto_id": int(info["proto_id"]),
                    "btf_abi_signature": info["abi_signature"]}
                rows.append((object_name, cut_name, source, imp["callee"],
                             imp["provider"], imp["location"], status, caller, provider,
                             info["func_id"], info["proto_id"], info["abi_signature"]))
    with (out / "import-btf-checks.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("object", "cut", "consumer", "callee", "provider", "location",
                         "status", "consumer_llvm", "provider_llvm", "btf_func_id",
                         "btf_proto_id", "btf_abi"))
        writer.writerows(rows)


def import_set8_evidence(contracts, image, out):
    report = out / "import-set8-checks.tsv"
    subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("btf_set8_membership.py")),
                    "--image", str(image), "--imports", str(out / "import-btf-checks.tsv"),
                    "--out", str(report)], check=True)
    with report.open(newline="") as stream:
        rows = {row["callee"]: row for row in csv.DictReader(stream, delimiter="\t")}
    expected = set()
    for plan in contracts["objects"].values():
        for cut in (plan, plan["combined_cut"]):
            for imp in cut["imports"]:
                if imp["classification"] != "handle_call":
                    continue
                name = imp["callee"]
                expected.add(name)
                row = rows[name]
                if int(row["btf_func_id"]) != imp["type_evidence"]["btf_function_id"]:
                    raise ValueError(f"set8 report used a different FUNC ID for {name}")
                imp["type_evidence"]["static_vmlinux_set8"] = {
                    "status": ("present_in_vmlinux_set8" if int(row["set8_memberships"]) else
                               "absent_from_vmlinux_set8"),
                    "sets": row["sets"].split(",") if row["sets"] else []}
    if set(rows) != expected:
        raise ValueError("set8 report omitted or added native import providers")


def attach_lock_candidates(contracts, data):
    for plan in contracts["objects"].values():
        for cut in (plan, plan["combined_cut"]):
            for row in cut["crossings"]:
                if row["classification"] != "handle_call":
                    continue
                source = row.get("source", row.get("module", plan["source"]))
                key = (row["function"], row["struct"], row["field"],
                       row["direction"], row["location"])
                records = data[source].get("mustlocks", {}).get(key, [])
                common = set.intersection(*records) if records else set()
                row["must_lock_candidate_paths"] = sorted(
                    path for path in common if not path.endswith(":unknown"))
                unknown = sorted(
                    path.removesuffix(":unknown") for path in common
                    if path.endswith(":unknown"))
                if unknown:
                    row["must_lock_unknown_kinds"] = unknown
                if len(records) != 1:
                    row["must_lock_records"] = len(records)


def attach_wait_handoffs(contracts, data, definitions):
    patterns = (("irq_spin", {"spin_unlock_irq", "schedule", "spin_lock_irq"}),
                ("spin", {"spin_unlock", "schedule", "spin_lock"}))
    for plan in contracts["objects"].values():
        for cut in (plan, plan["combined_cut"]):
            for imp in cut["imports"]:
                if imp["classification"] != "L1_service" or imp.get("effect_kind") != "wait":
                    continue
                source = imp.get("source", plan["source"])
                consumer_sig = data[source]["signatures"].get(imp["callee"])
                providers = [(module, sig) for module, sig in definitions.get(imp["callee"], ())
                             if sig and sig == consumer_sig]
                if len(providers) != 1:
                    continue
                provider, sig = providers[0]
                calls = data[provider]["calls"].get(imp["callee"], set())
                for kind, required in patterns:
                    if required <= calls:
                        candidate = {
                            "kind": kind, "provider": provider,
                            "llvm_signature": sig,
                            "provider_calls": sorted(required)}
                        listing = [(name, loc) for fn, name, loc in data[provider]["handoff_call_sites"]
                                   if fn == imp["callee"] and name in required]
                        if len(listing) == len(required) and {name for name, _ in listing} == required:
                            candidate["provider_ir_listing"] = [
                                {"call": name, "location": loc} for name, loc in listing]
                        imp["wait_handoff_candidate"] = candidate
                        break


def attach_table_member_evidence(contracts, image, probe):
    cache = {}
    for plan in contracts["objects"].values():
        table_types = {slot["type"].removeprefix("struct.") for slot in plan["entry_slots"]}
        if len(table_types) != 1:
            continue
        expected = next(iter(table_types))
        for use in plan["entry_table_uses"]:
            if use["kind"] != "store" or "field_offset_bytes" not in use:
                continue
            key = (use["sink"].removeprefix("struct."),
                   use["destination_size_bytes"], use["field_offset_bytes"])
            if key not in cache:
                result = subprocess.run([str(probe), str(image), key[0], str(key[1]),
                                         str(key[2])], text=True, capture_output=True,
                                        check=True)
                cache[key] = list(csv.DictReader(result.stdout.splitlines(), delimiter="\t"))
            rows = cache[key]
            matching = [row for row in rows if row["pointee_name"] == expected]
            names = {row["member"] for row in matching if row["member"]}
            variants = int(rows[0]["struct_variants"]) if rows else 0
            matched_variants = len({row["struct_id"] for row in matching})
            use["btf_destination"] = {
                "status": "same_member_all_size_matched_variants"
                if len(names) == 1 and matched_variants == variants and variants else
                "unresolved",
                "member_candidates": sorted(names), "pointee": expected,
                "same_size_struct_variants": variants,
                "matched_variants": matched_variants}


def attach_table_call_evidence(contracts, data, definitions, build, image, probe, out):
    from import_dwarf_compare import prototypes

    rows = []
    for name, plan in contracts["objects"].items():
        table_types = {slot["type"].removeprefix("struct.") for slot in plan["entry_slots"]}
        if len(table_types) != 1:
            continue
        expected = next(iter(table_types))
        source = plan["source"]
        for use in plan["entry_table_uses"]:
            if use["kind"] != "call_arg" or "argument_index" not in use:
                continue
            callee, index = use["sink"], use["argument_index"]
            signature = data[source]["signatures"].get(callee)
            providers = [provider for provider, provider_sig in definitions.get(callee, ())
                         if signature and signature == provider_sig]
            provider = providers[0] if len(providers) == 1 else ""
            consumer_arg = provider_arg = ""
            c_match = False
            c_param_count = 0
            if provider:
                consumer_obj = build / (source.removesuffix(".c") + ".o")
                provider_obj = build / (provider.removesuffix(".c") + ".o")
                consumer_types = prototypes(consumer_obj, callee, "llvm-dwarfdump")
                provider_types = prototypes(provider_obj, callee, "llvm-dwarfdump",
                                            require_definition=True)
                if len(consumer_types) == len(provider_types) == 1 and consumer_types == provider_types:
                    _, parameters = next(iter(consumer_types))
                    c_param_count = len(parameters)
                    if index < len(parameters):
                        consumer_arg = provider_arg = parameters[index]
                        c_match = consumer_arg.endswith(expected + " *")
            result = subprocess.run([str(probe), str(image), callee, str(index)],
                                    text=True, capture_output=True, check=True)
            btf = list(csv.DictReader(result.stdout.splitlines(), delimiter="\t"))
            if len(btf) != 1:
                raise ValueError(f"BTF argument probe returned {len(btf)} rows for {callee}")
            btf = btf[0]
            btf_match = (btf["status"] == "pointer" and btf["pointee_name"] == expected
                         and int(btf["argument_index"]) == index
                         and int(btf["argument_count"]) == c_param_count)
            status = "same_build_table_pointer_parameter" if c_match and btf_match else "unresolved"
            use["callee_parameter_evidence"] = {
                "status": status, "provider": provider or None,
                "consumer_c": consumer_arg or None, "provider_c": provider_arg or None,
                "btf_status": btf["status"], "btf_pointee": btf["pointee_name"],
                "btf_func_id": int(btf["func_id"]),
                "btf_proto_id": int(btf["proto_id"])}
            rows.append((name, source, use["function"], callee, index, provider,
                         consumer_arg, provider_arg, btf["status"],
                         btf["pointee_name"], status))
    with (out / "table-call-argument-checks.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("object", "consumer", "caller", "callee", "argument_index",
                         "provider", "consumer_c", "provider_c", "btf_status",
                         "btf_pointee", "status"))
        writer.writerows(rows)


def attach_table_parameter_flow(contracts, report, image, probe):
    flows = collections.defaultdict(list)
    with report.open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            flows[(row["root_function"], int(row["root_argument"]))].append(row)
    expected = set()
    btf_cache = {}
    for plan in contracts["objects"].values():
        table_types = {slot["type"].removeprefix("struct.") for slot in plan["entry_slots"]}
        if len(table_types) != 1:
            continue
        table_type = next(iter(table_types))
        for use in plan["entry_table_uses"]:
            if use["kind"] != "call_arg" or "argument_index" not in use:
                continue
            key = (use["sink"], use["argument_index"])
            expected.add(key)
            if key not in flows:
                raise ValueError(f"table flow report omitted {key}")
            stores = []
            for row in flows[key]:
                if row["status"] != "direct_ssa_store":
                    continue
                raw_name = row["struct"].removeprefix("struct.")
                # A shared LLVMContext appends numeric suffixes when separate TUs
                # define the same named type; BTF retains the original C name.
                name, dot, suffix = raw_name.rpartition(".")
                if dot and suffix.isdecimal():
                    raw_name = name
                size, offset = int(row["struct_size_bytes"]), int(row["offset_bytes"])
                btf_key = (raw_name, size, offset)
                if btf_key not in btf_cache:
                    result = subprocess.run([str(probe), str(image), raw_name,
                                             str(size), str(offset)], text=True,
                                            capture_output=True, check=True)
                    btf_cache[btf_key] = list(csv.DictReader(
                        result.stdout.splitlines(), delimiter="\t"))
                btf = btf_cache[btf_key]
                variants = int(btf[0]["struct_variants"]) if btf else 0
                matched = [entry for entry in btf if entry["pointee_name"] == table_type]
                members = {entry["member"] for entry in matched if entry["member"]}
                matched_variants = len({entry["struct_id"] for entry in matched})
                stores.append({
                    "status": "same_member_all_size_matched_variants"
                    if variants and matched_variants == variants and len(members) == 1
                    else "unresolved",
                    "store_function": row["store_function"],
                    "destination_struct": raw_name,
                    "destination_size_bytes": size,
                    "field_index": int(row["field_index"]),
                    "field_offset_bytes": offset,
                    "member_candidates": sorted(members),
                    "pointee": table_type,
                    "same_size_struct_variants": variants,
                    "matched_variants": matched_variants,
                    "direct_call_path": row["call_path"].split(" -> ")})
            use["callee_state_flow_candidate"] = {
                "scope": "same-build direct-call SSA forwarding to direct stores; memory aliases, "
                         "indirect calls, registration and lifetime unresolved",
                "stores": stores}
    if set(flows) != expected:
        raise ValueError(f"table flow roots differ from contract: {set(flows) ^ expected}")


def attach_table_return_uses(contracts, report):
    uses = collections.defaultdict(list)
    with report.open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            key = (row["callee"], int(row["argument_index"]), row["table"])
            uses[key].append(row)
    expected = set()
    for plan in contracts["objects"].values():
        for use in plan["entry_table_uses"]:
            if use["kind"] != "call_arg" or "argument_index" not in use:
                continue
            key = (use["sink"], use["argument_index"], plan["table"])
            expected.add(key)
            if key not in uses:
                raise ValueError(f"table return report omitted {key}")
            use["caller_result_uses"] = {
                "scope": "immediate caller SSA uses of the result; memory aliases, "
                         "indirect calls and later registration unresolved",
                "uses": [{"caller": row["caller"], "kind": row["use_kind"],
                          "sink": row["sink"],
                          "sink_argument": int(row["sink_argument"])
                          if row["sink_argument"] else None,
                          "destination_offset_bytes": int(row["destination_offset_bytes"])
                          if row["destination_offset_bytes"] else None}
                         for row in uses[key]]}
    if set(uses) != expected:
        raise ValueError(f"table return roots differ from contract: {set(uses) ^ expected}")


def attach_table_output_slots(contracts, report):
    rows = collections.defaultdict(list)
    with report.open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            rows[(row["origin_callee"], row["table"])].append(row)
    matched = set()
    for plan in contracts["objects"].values():
        for use in plan["entry_table_uses"]:
            if use["kind"] != "call_arg" or "caller_result_uses" not in use:
                continue
            key = (use["sink"], plan["table"])
            escapes = {(row["caller"], row["sink_argument"],
                        row["destination_offset_bytes"])
                       for row in use["caller_result_uses"]["uses"]
                       if row["kind"] == "memory_escape" and
                       row["sink"] == "caller_argument"}
            candidates = []
            for row in rows.get(key, ()):
                root = (row["producer"], int(row["producer_argument"]),
                        int(row["slot_offset_bytes"]))
                if root not in escapes:
                    raise ValueError(f"output slot does not match return escape: {key} {root}")
                path = row["direct_call_path"].split(" -> ")
                if path[0] != row["producer"] or path[-1] != row["load_function"]:
                    raise ValueError(f"output slot call path differs from endpoints: {key}")
                candidates.append({"producer": row["producer"],
                                   "producer_argument": root[1],
                                   "slot_offset_bytes": root[2],
                                   "load_function": row["load_function"],
                                   "sink": row["sink"],
                                   "sink_argument": int(row["sink_argument"]),
                                   "direct_call_path": path,
                                   "status": row["status"]})
                matched.add(key)
            if escapes:
                use["output_slot_sink_candidates"] = {
                    "scope": "same-TU constant-offset caller slot; producer call dominates "
                             "load; intervening writes and alias effects unresolved",
                    "uses": candidates}
    if set(rows) != matched:
        raise ValueError(f"output slot report has unmatched origins: {set(rows) - matched}")


def attach_wait_ir_evidence(contracts, provider_report, caller_report, consumer_source):
    with provider_report.open(newline="") as file:
        providers = {row["function"]: row for row in csv.DictReader(file, delimiter="\t")}
    with caller_report.open(newline="") as file:
        callers = {row["function"]: row for row in csv.DictReader(file, delimiter="\t")}
    for plan in contracts["objects"].values():
        for cut in (plan, plan["combined_cut"]):
            for imp in cut["imports"]:
                candidate = imp.get("wait_handoff_candidate")
                if not candidate or imp.get("source", plan["source"]) != consumer_source:
                    continue
                provider = providers.get(imp["callee"])
                caller = callers.get(imp["caller"])
                if provider and caller:
                    candidate["ir_evidence"] = {
                        "provider_status": provider["status"],
                        "caller_status": caller["status"],
                        "caller_block": caller["block"],
                        "caller_ssa_operand": caller["operand"],
                    }


def attach_service_declarations(contracts, data, report):
    with report.open(newline="") as file:
        rows = {(row["consumer"], row["callee"], row["effect_kind"]): row
                for row in csv.DictReader(file, delimiter="\t")}
    for plan in contracts["objects"].values():
        for cut in (plan, plan["combined_cut"]):
            for imp in cut["imports"]:
                if imp["classification"] != "L1_service":
                    continue
                source = imp.get("source", plan["source"])
                key = (source, imp["callee"], imp["effect_kind"])
                row = rows.get(key)
                if row is None or row["llvm_signature"] != data[source]["signatures"].get(imp["callee"]):
                    raise ValueError(f"missing or stale service declaration audit: {key}")
                imp["native_declaration_evidence"] = {
                    "status": row["status"], "provider": row["provider"],
                    "consumer_c": row["consumer_c"], "provider_c": row["provider_c"]}


def attach_service_btf(contracts, data, report):
    with report.open(newline="") as file:
        rows = {(row["consumer"], row["callee"], row["effect_kind"]): row
                for row in csv.DictReader(file, delimiter="\t")}
    for plan in contracts["objects"].values():
        for cut in (plan, plan["combined_cut"]):
            for imp in cut["imports"]:
                if imp["classification"] != "L1_service":
                    continue
                source = imp.get("source", plan["source"])
                key = (source, imp["callee"], imp["effect_kind"])
                row = rows.get(key)
                if row is None or row["llvm_signature"] != data[source]["signatures"].get(imp["callee"]):
                    raise ValueError(f"missing or stale service BTF audit: {key}")
                declaration = imp.get("native_declaration_evidence")
                if declaration and row["provider"] != declaration["provider"]:
                    raise ValueError(f"service BTF provider differs from declaration audit: {key}")
                imp["native_btf_evidence"] = {
                    "status": row["btf_status"],
                    "function_id": int(row["btf_func_id"]),
                    "prototype_id": int(row["btf_proto_id"]),
                    "abi_signature": row["btf_abi"],
                    "static_vmlinux_set8": {
                        "status": row["static_set8_status"],
                        "sets": row["sets"].split(",") if row["sets"] else []}}


def exact_access_counts(ir, sought):
    counts = collections.Counter()
    for kind, module, fields in records(ir, "E2IR"):
        if kind == "access" and len(fields) == 8 and fields[4] == "exact":
            key = (module, fields[1])
            if key in sought:
                counts[key] += 1
    return counts


def import_object_evidence(contracts, ir, build, out, raw_out,
                           btf_image=None, named_type_probe=None):
    audit = raw_out / "import-types"
    audit.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("import_dwarf_compare.py")),
                    "--imports", str(out / "import-btf-checks.tsv"), "--build", str(build),
                    "--out", str(audit)], check=True)
    subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("import_layout_compare.py")),
                    "--prototypes", str(audit / "import-dwarf-checks.tsv"), "--build", str(build),
                    "--out", str(audit / "layouts")], check=True)
    subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("import_second_hop_compare.py")),
                    "--nested-report", str(audit / "layouts/nested-layout-checks.tsv"),
                    "--build", str(build), "--out", str(audit / "layouts/second-hop")], check=True)
    subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("import_typedef_member_compare.py")),
                    "--layouts", str(audit / "layouts/import-layout-checks.tsv"),
                    "--build", str(build), "--out", str(audit / "layouts")], check=True)
    subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("import_callback_target_compare.py")),
                    "--members", str(audit / "layouts/typedef-member-checks.tsv"),
                    "--build", str(build), "--out", str(audit / "layouts")], check=True)
    with (audit / "import-dwarf-checks.tsv").open(newline="") as stream:
        declarations = {(row["consumer"], row["provider"], row["callee"]): row
                        for row in csv.DictReader(stream, delimiter="\t")}
    layouts = collections.defaultdict(dict)
    with (audit / "layouts/import-layout-checks.tsv").open(newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            layouts[(row["consumer"], row["provider"], row["callee"])][row["pointee"]] = row["status"]
    typedef_members = collections.defaultdict(lambda: collections.defaultdict(dict))
    with (audit / "layouts/typedef-member-checks.tsv").open(newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            key = (row["consumer"], row["provider"], row["callee"])
            typedef_members[key][row["pointee"]][row["member"]] = {
                "alias": row["alias"], "status": row["status"],
                "consumer": row["consumer_type"], "provider": row["provider_type"]}
    callback_targets = collections.defaultdict(
        lambda: collections.defaultdict(lambda: collections.defaultdict(dict)))
    with (audit / "layouts/callback-target-checks.tsv").open(newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            key = (row["consumer"], row["provider"], row["callee"])
            callback_targets[key][row["pointee"]][row["member"]][row["target"]] = {
                "kind": row["kind"], "depth": int(row["depth"]), "status": row["status"]}
    nested = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    missing_targets = collections.defaultdict(set)
    missing_rows = []
    with (audit / "layouts/nested-layout-checks.tsv").open(newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            key = (row["consumer"], row["provider"], row["callee"])
            nested[key][row["pointee"]][row["status"]] += 1
            if row["status"] != "layout_match":
                missing_targets[key].add(row["target"])
                missing_rows.append(row)
    second_hop = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    second_missing_targets = collections.defaultdict(set)
    second_missing_rows = []
    with (audit / "layouts/second-hop/second-hop-checks.tsv").open(newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            key = (row["consumer"], row["provider"], row["callee"])
            second_hop[key][row["pointee"]][row["status"]] += 1
            if row["status"] != "layout_match":
                second_missing_targets[key].add(row["target"])
                second_missing_rows.append(row)
    sought = {(module, target) for targets_by_pair in (missing_targets, second_missing_targets)
              for (consumer, provider, _), targets in targets_by_pair.items()
              for module in (consumer, provider) for target in targets}
    exact = exact_access_counts(ir, sought)
    with (audit / "layouts/nested-access-checks.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("consumer", "provider", "callee", "pointee", "target",
                         "layout_status", "consumer_exact_sites", "provider_exact_sites"))
        for row in missing_rows:
            writer.writerow((row["consumer"], row["provider"], row["callee"],
                             row["pointee"], row["target"], row["status"],
                             exact[(row["consumer"], row["target"])],
                             exact[(row["provider"], row["target"])]))
    with (audit / "layouts/second-hop/missing-access-checks.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("consumer", "provider", "callee", "pointee", "parent", "target",
                         "layout_status", "consumer_exact_sites", "provider_exact_sites"))
        for row in second_missing_rows:
            writer.writerow((row["consumer"], row["provider"], row["callee"],
                             row["pointee"], row["parent"], row["target"], row["status"],
                             exact[(row["consumer"], row["target"])],
                             exact[(row["provider"], row["target"])]))
    image_types = {}
    if named_type_probe and (missing_rows or second_missing_rows):
        names = sorted({row["target"] for row in missing_rows + second_missing_rows})
        result = subprocess.run([str(named_type_probe), str(btf_image), *names],
                                text=True, capture_output=True, check=True)
        (audit / "layouts/named-image-types.tsv").write_text(result.stdout)
        image_types = {row["name"]: row for row in csv.DictReader(
            result.stdout.splitlines(), delimiter="\t")}
        if set(image_types) != set(names):
            raise ValueError("named BTF probe omitted a missing pointer target")
        with (audit / "layouts/nested-image-checks.tsv").open("w", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
            writer.writerow(("consumer", "provider", "callee", "pointee", "target",
                             "image_btf_status", "type_id", "size"))
            for row in missing_rows:
                typ = image_types[row["target"]]
                writer.writerow((row["consumer"], row["provider"], row["callee"],
                                 row["pointee"], row["target"], typ["status"],
                                 typ["type_id"], typ["size"]))
        with (audit / "layouts/second-hop/image-checks.tsv").open("w", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
            writer.writerow(("consumer", "provider", "callee", "pointee", "parent",
                             "target", "image_btf_status", "type_id", "size"))
            for row in second_missing_rows:
                typ = image_types[row["target"]]
                writer.writerow((row["consumer"], row["provider"], row["callee"],
                                 row["pointee"], row["parent"], row["target"],
                                 typ["status"], typ["type_id"], typ["size"]))
    expected = set()
    for plan in contracts["objects"].values():
        for cut in (plan, plan["combined_cut"]):
            for imp in cut["imports"]:
                if imp["classification"] != "handle_call":
                    continue
                key = (imp.get("source", plan["source"]), imp["provider"], imp["callee"])
                expected.add(key)
                row = declarations.get(key)
                if row is None:
                    raise ValueError(f"object type audit omitted native import {key}")
                imp["type_evidence"]["c_declaration"] = {
                    "status": row["status"], "consumer": row["consumer_c"],
                    "provider": row["provider_c"]}
                imp["type_evidence"]["direct_pointee_layouts"] = dict(sorted(layouts.get(key, {}).items()))
                if key in typedef_members:
                    imp["type_evidence"]["typedef_pointer_members"] = {
                        root: dict(sorted(members.items()))
                        for root, members in sorted(typedef_members[key].items())}
                if key in callback_targets:
                    imp["type_evidence"]["callback_target_layouts"] = {
                        root: {member: dict(sorted(targets.items()))
                               for member, targets in sorted(members.items())}
                        for root, members in sorted(callback_targets[key].items())}
                imp["type_evidence"]["nested_pointer_layouts"] = {
                    root: dict(sorted(counts.items())) for root, counts in sorted(nested.get(key, {}).items())}
                if key in second_hop:
                    imp["type_evidence"]["second_hop_pointer_layouts"] = {
                        root: dict(sorted(counts.items()))
                        for root, counts in sorted(second_hop[key].items())}
                second_targets = second_missing_targets.get(key, set())
                if second_targets:
                    imp["type_evidence"]["missing_second_hop_target_exact_accesses"] = {
                        "consumer": sum(exact[(key[0], target)] for target in second_targets),
                        "provider": sum(exact[(key[1], target)] for target in second_targets)}
                    if image_types:
                        imp["type_evidence"]["missing_second_hop_image_btf"] = dict(sorted(
                            collections.Counter(image_types[target]["status"]
                                                for target in second_targets).items()))
                targets = missing_targets.get(key, set())
                if targets:
                    imp["type_evidence"]["missing_nested_target_exact_accesses"] = {
                        "consumer": sum(exact[(key[0], target)] for target in targets),
                        "provider": sum(exact[(key[1], target)] for target in targets)}
                    if image_types:
                        imp["type_evidence"]["missing_nested_image_btf"] = dict(sorted(
                            collections.Counter(image_types[target]["status"]
                                                for target in targets).items()))
    if (set(declarations) != expected or set(layouts) - expected or
            set(nested) - expected or set(second_hop) - expected or
            set(typedef_members) - expected or
            set(callback_targets) - expected):
        raise ValueError("object type audit contains unexpected native imports")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ir", type=pathlib.Path, required=True)
    parser.add_argument("--inventory", type=pathlib.Path, required=True)
    parser.add_argument("--modules-order", type=pathlib.Path, required=True)
    parser.add_argument("--dynamic", type=pathlib.Path, required=True)
    parser.add_argument("--solver", type=pathlib.Path, required=True)
    parser.add_argument("--btf-checker", type=pathlib.Path)
    parser.add_argument("--btf-image", type=pathlib.Path)
    parser.add_argument("--btf-function-probe", type=pathlib.Path)
    parser.add_argument("--object-build", type=pathlib.Path,
                        help="same-build DWARF objects for native import type evidence")
    parser.add_argument("--btf-named-type-probe", type=pathlib.Path,
                        help="same-image named BTF aggregate availability probe")
    parser.add_argument("--btf-member-probe", type=pathlib.Path,
                        help="same-image BTF member at typed table-store offset")
    parser.add_argument("--btf-function-arg-probe", type=pathlib.Path,
                        help="same-image BTF parameter for direct ops-table call uses")
    parser.add_argument("--table-flow-report", type=pathlib.Path,
                        help="same-build direct-call SSA parameter-to-store report TSV")
    parser.add_argument("--table-return-report", type=pathlib.Path,
                        help="same-build direct caller uses of typed table call results TSV")
    parser.add_argument("--table-output-slot-report", type=pathlib.Path,
                        help="same-TU constant-offset caller output-slot load uses TSV")
    parser.add_argument("--wait-provider-ir", type=pathlib.Path,
                        help="same-build provider handoff IR audit TSV")
    parser.add_argument("--wait-caller-ir", type=pathlib.Path,
                        help="same-build caller lock-path IR audit TSV")
    parser.add_argument("--wait-caller-source",
                        help="source unit for the caller IR audit, relative to the kernel tree")
    parser.add_argument("--service-dwarf-report", type=pathlib.Path,
                        help="same-build native service C declaration audit TSV")
    parser.add_argument("--service-btf-report", type=pathlib.Path,
                        help="same-image native service BTF and static set8 audit TSV")
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--raw-out", type=pathlib.Path, required=True)
    parser.add_argument("--syscall-table", type=pathlib.Path,
                        default=ROOT / "kernel/arch/x86/entry/syscalls/syscall_64.tbl")
    args = parser.parse_args()
    if bool(args.btf_checker) != bool(args.btf_image):
        parser.error("--btf-checker and --btf-image must be provided together")
    if args.btf_function_probe and not args.btf_image:
        parser.error("--btf-function-probe requires --btf-image")
    if args.object_build and not args.btf_function_probe:
        parser.error("--object-build requires --btf-function-probe")
    if args.btf_named_type_probe and not args.object_build:
        parser.error("--btf-named-type-probe requires --object-build")
    if args.btf_member_probe and not args.btf_image:
        parser.error("--btf-member-probe requires --btf-image")
    if args.btf_function_arg_probe and not (args.btf_image and args.object_build):
        parser.error("--btf-function-arg-probe requires --btf-image and --object-build")
    if args.table_flow_report and not (args.btf_image and args.btf_member_probe):
        parser.error("--table-flow-report requires --btf-image and --btf-member-probe")
    if args.table_output_slot_report and not args.table_return_report:
        parser.error("--table-output-slot-report requires --table-return-report")
    if any((args.wait_provider_ir, args.wait_caller_ir, args.wait_caller_source)) and not all(
            (args.wait_provider_ir, args.wait_caller_ir, args.wait_caller_source)):
        parser.error("wait IR evidence requires both reports and --wait-caller-source")
    args.out.mkdir(parents=True, exist_ok=True)
    args.raw_out.mkdir(parents=True, exist_ok=True)
    data = read_ir(args.ir, args.inventory)
    dynamic = dynamics(args.dynamic)
    native_exports, native_imports = native_symbols(data, args.modules_order)
    providers = exported_providers(data)
    definitions = external_definitions(data)
    contracts = {"version": "p-plan-1", "weight": "1 static exact IR site + observed E2 executions",
                 "dynamic_evidence": str(args.dynamic.resolve().relative_to(ROOT)),
                 "dynamic_scope": "earlier E2 KVM workloads; unmatched current sites get static weight only",
                 "dynamic_key_match": dynamic_match_summary(data, dynamic),
                 "type_validation": "LLVM opaque-pointer signature prefilter only; BTF compatibility unchecked",
                 "objects": {}}
    for name, (module, table) in TARGET.items():
        plan = cut(module, table, data, PRIVATE[name], dynamic, args.solver, providers,
                   module_mode=name in {"brd", "dummy"}, definitions=definitions)
        plan["combined_cut"] = combined_cut(module, plan, data, PRIVATE[name], dynamic,
                                            args.solver, definitions, providers)
        contracts["objects"][name] = plan
    if args.btf_member_probe:
        attach_table_member_evidence(contracts, args.btf_image, args.btf_member_probe)
    if args.btf_function_arg_probe:
        attach_table_call_evidence(contracts, data, definitions, args.object_build,
                                   args.btf_image, args.btf_function_arg_probe, args.raw_out)
    if args.table_flow_report:
        attach_table_parameter_flow(contracts, args.table_flow_report,
                                    args.btf_image, args.btf_member_probe)
    if args.table_return_report:
        attach_table_return_uses(contracts, args.table_return_report)
    if args.table_output_slot_report:
        attach_table_output_slots(contracts, args.table_output_slot_report)
    attach_lock_candidates(contracts, data)
    attach_wait_handoffs(contracts, data, definitions)
    if args.wait_caller_ir:
        attach_wait_ir_evidence(contracts, args.wait_provider_ir, args.wait_caller_ir,
                                args.wait_caller_source)
    if args.service_dwarf_report:
        attach_service_declarations(contracts, data, args.service_dwarf_report)
    if args.service_btf_report:
        attach_service_btf(contracts, data, args.service_btf_report)
    if args.btf_checker:
        contracts["btf_scope"] = ("same-build ELF BTF; exact return/argument type IDs or "
                                  "recursive BTF type-shape match; pointer ownership, lifetime "
                                  "and callable admission remain unchecked")
        btf_rows = []
        for name, plan in contracts["objects"].items():
            for entry in plan["external_entry_slots"]:
                ops_type = entry["type"].removeprefix("struct.")
                result = subprocess.run([str(args.btf_checker), str(args.btf_image), ops_type,
                                         entry["slot"], entry["target"]],
                                        text=True, capture_output=True, check=True)
                status, member, target, expected, actual, differences = result.stdout.rstrip("\n").split("\t")
                if target != entry["target"]:
                    raise ValueError(f"BTF checker returned {target} for {entry['target']}")
                entry["btf"] = {"status": status, "ops_member": member,
                                "expected_proto_id": int(expected),
                                "function_proto_id": int(actual),
                                "type_id_differences": differences.rstrip(",")}
                btf_rows.append((name, entry["slot"], member, target, status,
                                 expected, actual, differences.rstrip(",")))
        with (args.out / "btf-entry-checks.tsv").open("w") as out:
            writer = csv.writer(out, delimiter="\t", lineterminator="\n")
            writer.writerow(("object", "slot", "ops_member", "function", "status",
                             "expected_proto_id", "function_proto_id", "type_id_differences"))
            writer.writerows(btf_rows)
    if args.btf_function_probe:
        import_btf_evidence(contracts, data, args.btf_image,
                            args.btf_function_probe, args.out)
        import_set8_evidence(contracts, args.btf_image, args.out)
        contracts["type_validation"] = (
            "LLVM signature equality, same-image BTF coarse ABI and static vmlinux set8 "
            "membership checked for native handle imports; pointer shapes, ownership, "
            "lifetime and live kfunc callable admission unchecked")
    if args.object_build:
        import_object_evidence(contracts, args.ir, args.object_build, args.out, args.raw_out,
                               args.btf_image, args.btf_named_type_probe)
        contracts["type_validation"] = (
            "LLVM/BTF coarse ABI, static vmlinux set8 membership and same-build C "
            "declarations checked for native handle "
            "imports; direct aggregates, scalar typedef chains, named pointer "
            "targets through two bounded hops, plain typedef pointer members, and direct callback targets "
            "compared where available; "
            "deeper pointers, ownership, lifetime and "
            "kfunc callable admission unchecked")
    with (args.out / "contract.yaml").open("w") as out:
        yaml.safe_dump(contracts, out, sort_keys=False, width=100)
    with (args.out / "boundary-summary.tsv").open("w") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(("object", "slots", "local_entry_roots", "external_entries", "unresolved_slots",
                         "combined_closure_functions", "inside_functions", "outside_functions",
                         "local_crossings_before", "local_crossings_after",
                         "combined_crossings_before", "combined_crossings_after", "L1_service",
                         "handle_call", "inlined_helper", "unmapped_import"))
        for name, plan in contracts["objects"].items():
            combined = plan["combined_cut"]
            split = combined["split"]
            writer.writerow((name, len(plan["entry_slots"]), len(plan["entries"]),
                             len(plan["external_entry_slots"]), len(plan["unresolved_entry_slots"]),
                             combined["closure_functions"], len(combined["inside_functions"]),
                             len(combined["outside_functions"]), plan["crossings_before"],
                             plan["crossings_after"], combined["crossings_before"],
                             combined["crossings_after"],
                             split.get("L1_service", 0), split.get("handle_call", 0),
                             split.get("inlined_helper", 0), split.get("unmapped_import", 0)))
    rows, gaps = coverage(data, args.modules_order, dynamic, args.solver, providers, definitions)
    with (args.out / "coverage.tsv").open("w") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(("kind", "object", "subset", "reasons", "unmapped_imports"))
        writer.writerows(rows)
    reasons = collections.Counter(reason for row in rows for reason in row[3].split(",") if reason)
    with (args.out / "taxonomy.tsv").open("w") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(("reason", "objects"))
        writer.writerows(reasons.most_common())
    with (args.out / "service-gaps.tsv").open("w") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(("unmapped_import", "candidate_objects"))
        writer.writerows((name, len(objects))
                         for name, objects in sorted(gaps.items(), key=lambda entry: (-len(entry[1]), entry[0])))
    with (args.raw_out / "service-gap-objects.tsv").open("w") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(("unmapped_import", "candidate_objects", "objects"))
        writer.writerows((name, len(objects), ",".join(sorted(objects)))
                         for name, objects in sorted(gaps.items(), key=lambda entry: (-len(entry[1]), entry[0])))
    found = discovery(data, args.syscall_table, native_exports, native_imports)
    with (args.raw_out / "discovery.tsv").open("w") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(("kind", "source", "symbol", "detail", "slots"))
        writer.writerows(found)
    with (args.out / "discovery-summary.tsv").open("w") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(("kind", "records"))
        writer.writerows(collections.Counter(row[0] for row in found).most_common())
    composed = composition(data, providers)
    with (args.raw_out / "composition-edges.tsv").open("w") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(("consumer", "caller", "import", "provider", "LLVM_signature", "status"))
        writer.writerows(composed)
    edge_counts = collections.Counter(row[0] for row in composed)
    with (args.out / "composition.tsv").open("w") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(("consumer", "proposed_edges", "type_status"))
        writer.writerows((module, count, "LLVM_match_BTF_unchecked")
                         for module, count in edge_counts.most_common())
    print(f"planned {len(contracts['objects'])} targets; screened {len(rows)} candidates; "
          f"certified subset 0; taxonomy={dict(reasons)}")


if __name__ == "__main__":
    main()
