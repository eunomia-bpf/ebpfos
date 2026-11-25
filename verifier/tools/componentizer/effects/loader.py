"""Binding-state mode of obligations.py. Read-only, standalone and conditional.

This evaluates supplied package inventories and mechanism snapshots. It does
not obtain a locked kernel snapshot, prove source/native correspondence, or
make a publication/retirement decision. Missing premises remain open.
"""
import csv
import json
from pathlib import Path

from runtime.link.link_units import read


CLAIMS = "PaperClaims."
PREMISES = {
    "dependency_closure": ["claim_1_configuration.linked", "claim_1_configuration.wf", "claim_4_atomic_rollback.current"],
    "shared_effects": ["claim_2_scope_system.footprint", "claim_3_shared_only.footprint"],
    "shared_invariants": ["claim_2_scope_system.footprint", "claim_3_shared_only.footprint"],
    "shared_layout": ["claim_1_configuration.history", "claim_4_atomic_rollback.history"],
    # Empty on purpose: the tier policy is a scope/verifier contract, not one of
    # the four PaperClaims, so it is named in EXTERNAL instead of here.
    "verified_policy": [],
    "operation_boundary": ["claim_1_configuration.wf", "claim_1_configuration.linked", "claim_1_configuration.history", "claim_4_atomic_rollback.history"],
    "retirement": ["claim_1_configuration.wf", "claim_4_atomic_rollback.retained"],
    "unlink_order": ["claim_1_configuration.wf", "claim_4_atomic_rollback.retained"],
    "rollback": ["claim_4_atomic_rollback.disjoint", "claim_4_atomic_rollback.current", "claim_4_atomic_rollback.found", "claim_4_atomic_rollback.pending", "claim_4_atomic_rollback.prepared", "claim_4_atomic_rollback.inverse", "claim_4_atomic_rollback.retained"],
    "availability": ["claim_1_configuration.wf", "claim_4_atomic_rollback.retained"],
}
EXTERNAL = {
    "shared_invariants": ["component/environment shared-state invariant contract (external to the four claims)"],
    "shared_layout": ["component/environment representation or inverse-migration contract (external)"],
    "verified_policy": ["scope/verifier contract (external to the four claims)"],
    "rollback": ["old-version acceptance of all new shared writes (external; not claim_4.retained)"],
}
MECHANISMS = {
    "operation_boundary": ["kernel/kernel/ebpfos/kernel_rule.c:ebpfos_rule_resolve",
                           "kernel/kernel/ebpfos/rule_tasks.c:task_rule_resolve",
                           "kernel/arch/x86/kernel/text-poke-epoch.c:smp_text_poke_quiescent_transaction"],
    "rollback": ["runtime/link/component_version.c:update_link", "kernel/kernel/ebpfos/function_entries.c:entry_set"],
    "retirement": ["kernel/kernel/ebpfos/function_entries.c:entry_retained"],
}


def result(name, gaps, reason, **detail):
    return dict(status="open" if gaps else "discharged", reason="; ".join(gaps) if gaps else reason,
                premises=[CLAIMS + p for p in PREMISES[name]], external_contracts=EXTERNAL.get(name, []),
                mechanisms=MECHANISMS.get(name, []), **detail)


def load_package(path):
    """Read the producer's maps in place, including per-source map names.

    A description may reference these maps and additional existing unit/entry
    metadata. No object, source tree or compiler output is copied or compiled.
    """
    path = Path(path).resolve()
    if path.is_dir():
        path /= "files.json"
    document = read(path)
    base = path.parent
    if "captured_package" in document:
        capture = (base / document["captured_package"]).resolve()
        package = dict(read(capture))
        package["original_files"] = package.pop("files", None)
        package["captured_from"] = str(capture)
        files = {}
    elif "files" in document:
        package = dict(document)
        files = package["files"]
        files = read(base / files) if isinstance(files, str) else files
    elif all(isinstance(value, str) for value in document.values()):
        package, files = {}, document
    else:
        package, files = dict(document), {}
    for key in ("units", "entries"):
        if isinstance(package.get(key), str):
            package[key] = read(base / package[key])
    if isinstance(package.get("stored_address_sites"), str):
        sites_path = base / package["stored_address_sites"]
        if sites_path.suffix == ".csv":
            bindings = {}
            for row in package.get("program_bindings", []):
                bindings.setdefault(Path(row["object"]).name, []).append(row["provider"])
            with sites_path.open(newline="") as stream:
                package["stored_address_sites"] = [dict(row,
                    id=f"stored-address-{index}", version=package["id"],
                    providers=sorted({p for name in row.get("objects", "").split(";")
                                      for p in bindings.get(Path(name).name, [])}),
                    unmapped_objects=[name for name in row.get("objects", "").split(";")
                                      if not bindings.get(Path(name).name)])
                    for index, row in enumerate(csv.DictReader(stream), 1)]
        else:
            package["stored_address_sites"] = read(sites_path)
    rows = list(package.get("producer_entries", []))
    diagnostics = list(package.get("package_diagnostics", []))
    for logical, source in files.items():
        if logical == "image.tsv" or logical.startswith("image.tsv-"):
            try:
                for number, line in enumerate((base / source).read_text().splitlines(), 1):
                    if not line.strip() or line.lstrip().startswith("#"):
                        continue
                    fields = line.split()
                    if len(fields) < 5:
                        diagnostics.append(f"{logical}:{number}: incomplete entry row")
                        continue
                    obj, program, target, tier, _ = fields[:5]
                    rows.append(dict(object=obj, program=program, entry=target, tier=tier,
                                     table_only=len(fields) > 6 and fields[6] == "table"))
            except OSError as error:
                diagnostics.append(str(error))
    package.setdefault("id", str(path.parent))
    package["producer_entries"] = rows
    if rows and "entries" in package:
        produced = {(r["program"], r["entry"]) for r in rows}
        described = {(r.get("program", r.get("function")), r.get("entry", r.get("target"))) for r in package["entries"]}
        if produced != described:
            diagnostics.append("described entry map differs from producer image.tsv entries")
    package["package_diagnostics"] = diagnostics
    return package, base


def resident(state, provider):
    return any(row.get("id") == provider and row.get("resident") is True and row.get("runnable") is True
               for row in state.get("providers", []))


def fresh(package, state):
    gaps = []
    if not package.get("scope"):
        gaps.append("target scope unavailable")
    if state.get("operation", {}).get("kind") not in ("publish", "unlink"):
        gaps.append("publication/unlink operation unavailable")
    if not state.get("snapshot") or state.get("snapshot") != state.get("commit_snapshot"):
        gaps.append("binding snapshot is absent or differs from commit snapshot")
    if package.get("snapshot") != state.get("snapshot"):
        gaps.append("package link snapshot differs from current binding snapshot")
    if state.get("coherent") is not True:
        gaps.append("coherent mechanism-state capture is not supplied")
    return gaps


def complete(state, *names):
    return [f"complete {name} inventory unavailable" for name in names
            if state.get("complete", {}).get(name) is not True or name not in state]


def dependencies(package, state):
    gaps = fresh(package, state) + complete(state, "providers", "bindings", "rules")
    units = package.get("units")
    if package.get("dependencies_complete") is not True or not isinstance(units, list) or not units:
        gaps.append("complete per-unit entry/type dependency inventory unavailable")
    else:
        by_id = {p["id"]: p for p in state.get("providers", [])}
        if len(by_id) != len(state.get("providers", [])):
            gaps.append("ambiguous duplicate provider ID")
        roots = set()
        for unit in units:
            if "requires" not in unit:
                gaps.append(f"{unit.get('function')}: dependency list unavailable")
            for requirement in unit.get("requires", []):
                provider = by_id.get(requirement.get("provider"), {})
                roots.add(requirement.get("provider"))
                kind, value = requirement["kind"], requirement["name"]
                supplied = value in provider.get("entries" if kind == "entry" else "types", [])
                in_scope = package.get("scope") in provider.get("scopes", [])
                bound = (kind != "entry" or any(b.get("entry") == value and b.get("provider") == provider.get("id")
                         and b.get("scope") == package.get("scope") for b in state.get("bindings", [])))
                if kind not in ("entry", "type") or not (supplied and in_scope and bound and resident(state, provider.get("id"))):
                    gaps.append(f"{unit.get('function')}: unresolved {kind} {value} in target scope")
        seen = set()
        while roots:
            identity = roots.pop()
            if identity in seen:
                continue
            seen.add(identity)
            provider = by_id.get(identity, {})
            if not resident(state, identity) or package.get("scope") not in provider.get("scopes", []):
                gaps.append(f"{identity}: transitive provider absent or outside target scope")
            if "depends_on" not in provider:
                gaps.append(f"{identity}: transitive dependency edges unavailable")
            roots.update(set(provider.get("depends_on", [])) - seen)
    return result("dependency_closure", gaps, "all declared unit entry/type dependencies resolve in current target scope")


def source_obligation(package, state, source):
    gaps = fresh(package, state) + complete(state, "co_running")
    peers = [row["id"] for row in state.get("co_running", [])]
    if sorted(package.get("compared_versions", [])) != sorted(peers):
        gaps.append("source comparisons do not cover every co-running predecessor")
    functions = {u["function"] for u in package.get("units", [])}
    compared = {m["function"] for m in source.get("members", [])}
    if not functions or functions != compared:
        gaps.append("source comparisons do not cover every packaged unit")
    for member in source.get("members", []):
        expected = set(peers)
        if package.get("new_component") is True:
            contracts = component_contracts(package, state, member["function"])
            if not contracts:
                gaps.append(f"{member['function']}: declared image effect contract unavailable")
            expected.update("image-contract:" + c["id"] for c in contracts)
        origins = {c.get("old", {}).get("version") for c in member.get("comparisons", [])}
        if origins != expected:
            gaps.append(f"{member['function']}: source pairs do not identify every co-running predecessor")
    if package.get("new_component") is True:
        gaps += complete(state, "component_contracts")
    evidence = source.get("obligations", {}).get("shared_effects", {})
    if evidence.get("status") != "discharged":
        gaps.append(evidence.get("reason", "complete source effects unavailable"))
    return result("shared_effects", gaps, evidence.get("reason", ""), source=source)


def component_contracts(package, state, function):
    """Select declarations from the image state, independently of the proposal."""
    return [c for c in state.get("component_contracts", [])
            if c.get("scope") == package.get("scope") and c.get("function") == function]


def source_report(package, state, *, base, contract_base, out, reader, checker):
    from verifier.tools.componentizer.effects.obligations import version_report
    if package.get("new_component") is not True:
        return version_report(package, 0, base=base, out=out, reader=reader, checker=checker)
    members = []
    for member in package.get("members", []):
        references, owners = list(member.get("old", [])), []
        for contract in component_contracts(package, state, member["function"]):
            source = dict(contract.get("source", {}), version="image-contract:" + contract["id"])
            if "ir" in source:
                source["ir"] = str((contract_base / source["ir"]).resolve())
            references.append(source)
            # Proposed private addresses do not grant themselves ownership.
            owners.append(set(contract.get("owned_addresses", [])))
        owned = sorted(set.intersection(*owners)) if owners else []
        members.append(dict(member, old=references, owned_addresses=owned))
    return version_report(dict(package, members=members), 0, base=base, out=out, reader=reader, checker=checker)


def shared_writes(package):
    """A finite per-field summary is a supplied component contract.

    This does not infer authority, alias freedom or relational invariants from
    the stock verifier. Unsupported writes keep both affected rows open.
    """
    if package.get("writes_complete") is not True or not isinstance(package.get("writes"), list):
        return [], ["complete field-write/value summary unavailable"]
    writes, gaps = [], []
    for write in package["writes"]:
        if package.get("scope") and write.get("owner") == package["scope"] and write.get("shared") is False:
            continue
        if write.get("shared") is not True or not all(key in write for key in ("field", "type", "values")):
            gaps.append("unclassified or unsupported field write")
        else:
            writes.append(write)
    return writes, gaps


def accepted(write, contract):
    invariant = contract.get("invariant", {})
    return (contract.get("field") == write["field"] and contract.get("type") == write["type"]
            and invariant.get("kind") == "field_values" and isinstance(invariant.get("values"), list)
            and isinstance(write["values"], list) and bool(write["values"])
            and all(value in invariant["values"] for value in write["values"]))


def invariants(package, state):
    writes, gaps = shared_writes(package)
    gaps += fresh(package, state) + complete(state, "authority", "contracts", "co_running")
    for write in writes:
        if not any(a.get("scope") == package.get("scope") and a.get("type") == write["type"]
                   and a.get("field") == write["field"] for a in state.get("authority", [])):
            gaps.append(f"{write['field']}: no image field-write authority")
        if package.get("new_component") is True:
            declared = [c for c in state.get("contracts", []) if c.get("version") == "image"
                        and c.get("scope") == package.get("scope") and c.get("field") == write["field"]
                        and c.get("type") == write["type"]]
            if not declared or not all(accepted(write, c) for c in declared):
                gaps.append(f"{write['field']}: declared image invariant preservation unresolved")
        for peer in state.get("co_running", []):
            contracts = [c for c in state.get("contracts", []) if c.get("version") == peer["id"]
                         and c.get("field") == write["field"] and c.get("type") == write["type"]]
            if not contracts or not all(accepted(write, c) for c in contracts):
                gaps.append(f"{write['field']}: {peer['id']} invariant preservation unresolved")
    return result("shared_invariants", gaps, "declared private writes or authorized shared values preserve all supplied field invariants")


def layouts(package, state):
    gaps = fresh(package, state) + complete(state, "shared_types")
    if package.get("shared_types_complete") is not True or "shared_types" not in package:
        gaps.append("complete shared-type layout inventory unavailable")
    for proposed in package.get("shared_types", []):
        current = [t for t in state.get("shared_types", []) if t.get("name") == proposed.get("name")]
        # Compare full layout descriptions, not version names or local BTF IDs.
        layout = proposed.get("layout")
        described = (isinstance(layout, dict) and all(key in layout for key in ("size", "alignment", "fields"))
                     and isinstance(layout["fields"], list))
        if not current or not described or not all(t.get("layout") == layout for t in current):
            gaps.append(f"{proposed.get('name')}: layout changed or unknown; forward/inverse migration correctness unproved")
    return result("shared_layout", gaps, "every supplied shared representation has identical full layout")


def policy(package, state, base):
    from verifier.tools.componentizer.effects.obligations import verdict_obligation
    scope = [r for r in state.get("rules", []) if r.get("scope") == package.get("scope")]
    gaps = fresh(package, state) + complete(state, "rules")
    if not scope or any(type(r.get("require_verified")) is not bool for r in scope):
        gaps.append("target scope verified policy unavailable")
        return result("verified_policy", gaps, "")
    required = any(r["require_verified"] for r in scope)
    evidence = verdict_obligation({**package, "require_verified": required}, base)
    if evidence["status"] != "discharged":
        gaps.append(evidence["reason"])
    # One matched historical entry cannot cover an entire multi-entry package.
    entries = package.get("entries", package.get("producer_entries", []))
    if required:
        field = package.get("verdict", {}).get("entry_field", "function")
        wanted = {e.get("program", e.get("function")) for e in entries}
        recorded = {r.get(field) for r in evidence.get("records", [])}
        if not wanted or None in wanted or not wanted <= recorded:
            gaps.append("executed verified verdicts do not cover every packaged entry")
        if any(row.get("verify_rc") != "0" for row in evidence.get("records", [])):
            gaps.append("executed stock-verifier return code unavailable or unsuccessful")
    return result("verified_policy", gaps, evidence["reason"], evidence=evidence)


def boundaries(package, state):
    gaps = fresh(package, state) + complete(state, "active", "queued", "callbacks", "decisions", "providers")
    publication = state.get("publication", {})
    if not (publication.get("mechanism") == "text-poke-epoch" and publication.get("quiescent") is True
            and publication.get("operation_boundary") is True):
        gaps.append("quiescent operation-boundary publication state unavailable")
    if state.get("selection", {}).get("mechanism") != "kernel_rule/rule_tasks" or state.get("selection", {}).get("outermost") is not True:
        gaps.append("outermost rule-decision mechanism state unavailable")
    decisions = {d["id"]: d for d in state.get("decisions", [])}
    for work in state.get("active", []) + state.get("queued", []) + state.get("callbacks", []):
        decision = decisions.get(work.get("decision"), {})
        if not decision or work.get("captured_decision") != work.get("decision") or decision.get("retained") is not True:
            gaps.append(f"{work.get('id')}: captured decision not retained")
        if not decision.get("providers") or any(not resident(state, p) for p in decision.get("providers", [])):
            gaps.append(f"{work.get('id')}: decision provider not runnable")
        if work.get("providers") != decision.get("providers"):
            gaps.append(f"{work.get('id')}: work provider references differ from captured decision")
    return result("operation_boundary", gaps, "quiescent publication and outermost captured decisions retained for inventoried active/deferred work")


def escaped_addresses(package, state):
    """Per-site code leases; coverage never means a reachable site is retired."""
    sites = package.get("stored_address_sites")
    gaps, rows = [], []
    if package.get("stored_address_sites_complete") is not True or not isinstance(sites, list):
        gaps.append("complete stored-address site inventory unavailable")
    references = state.get("held_program_refs", [])
    providers = {p.get("id"): p for p in state.get("providers", [])}
    retiring = state.get("operation", {}).get("unlink_order", [])
    seen = set()
    for site in sites if isinstance(sites, list) else []:
        identity = site.get("id")
        missing, held = [], []
        if not identity or identity in seen:
            missing.append("missing or duplicate stored-address site ID")
        seen.add(identity)
        version = site.get("version", package.get("id"))
        required = site.get("providers")
        if site.get("unmapped_objects"):
            missing.append("containing objects lack program bindings: " + ";".join(site["unmapped_objects"]))
        if not isinstance(required, list) or not required:
            missing.append("containing program/provider correspondence unavailable")
            required = []
        for provider in required:
            record = providers.get(provider, {})
            matches = [r for r in references if r.get("provider") == provider and r.get("version") == version
                       and r.get("holder_alive") is True
                       and r.get("acquired_before_retirement") is True
                       and isinstance(r.get("holder_pid"), int) and r["holder_pid"] > 0
                       and record.get("program_id") is not None
                       and r.get("program_id") == record.get("program_id")
                       and ((r.get("kind") == "program_fd" and r.get("fd_open") is True
                             and isinstance(r.get("fd"), int) and r["fd"] >= 0
                             and r.get("fdinfo_program_id") == record.get("program_id"))
                            or (r.get("kind") == "program_pid_inventory" and any(
                                owner.get("pid") == r["holder_pid"]
                                for owner in record.get("observed", {}).get("pids", []))))]
            if not matches or record.get("resident") is not True:
                missing.append(f"{provider}: live matching holder program reference unavailable")
            else:
                held.append(dict(provider=provider, holder_pid=matches[0]["holder_pid"],
                                 fd=matches[0].get("fd"), evidence=matches[0]["kind"]))
            if provider in retiring:
                gaps.append(f"{identity}: reachable stored address still names a provider planned for retirement: {provider}")
        rows.append(dict(id=identity, version=version, storing_function=site.get("storing_function"),
                         callback=site.get("callback"), object_field=site.get("object_field"),
                         providers=required, status="open" if missing else "discharged",
                         reason="; ".join(missing) if missing else "live holder program references cover every containing graph",
                         held_references=held))
        gaps.extend(f"{identity}: {m}" for m in missing)
    return rows, gaps


def retirement(package, state):
    gaps = fresh(package, state) + complete(state, "threads", "active", "queued", "callbacks", "bindings", "rules", "journals", "decisions")
    operation = state.get("operation", {})
    if "unlink_order" not in operation:
        gaps.append("retirement plan unavailable")
    targets = operation.get("unlink_order", [])
    for category in ("threads", "active", "queued", "callbacks", "bindings", "rules", "journals", "decisions"):
        for row in state.get(category, []):
            refs = row.get("providers")
            if refs is None:
                gaps.append(f"{category}/{row.get('id')}: provider references unavailable")
            elif any(p in targets for p in refs):
                gaps.append(f"{category}/{row.get('id')}: old provider still referenced")
    escaped, missing = escaped_addresses(package, state)
    gaps += missing
    return result("retirement", gaps, "inventoried escaped addresses have held graph references; no reachable provider is being physically retired",
                  escaped_address_sites=escaped,
                  stored_address_sites_complete=package.get("stored_address_sites_complete") is True)


def unlink_order(package, state):
    gaps = fresh(package, state) + complete(state, "providers")
    order = state.get("operation", {}).get("unlink_order")
    if not isinstance(order, list):
        return result("unlink_order", gaps + ["provider unlink order unavailable"], "")
    positions = {provider: i for i, provider in enumerate(order)}
    if len(positions) != len(order):
        gaps.append("duplicate provider in unlink order")
    known = {p["id"] for p in state.get("providers", [])}
    if not set(order) <= known:
        gaps.append("unlink plan names unknown provider")
    for provider in state.get("providers", []):
        if "depends_on" not in provider:
            gaps.append(f"{provider['id']}: dependent edges unavailable")
        for dependency in provider.get("depends_on", []):
            if dependency in positions and (provider["id"] not in positions or positions[provider["id"]] >= positions[dependency]):
                gaps.append(f"{dependency}: provider would precede dependent {provider['id']}")
    return result("unlink_order", gaps, "all declared provider dependents unlink before their providers")


def rollback(package, state):
    writes, gaps = shared_writes(package)
    gaps += fresh(package, state) + complete(state, "journals", "bindings", "contracts", "providers")
    journal = next((j for j in state.get("journals", []) if j.get("version") == package.get("id")), {})
    patch = journal.get("patch", [])
    if not journal or journal.get("saved_before_publication") is not True or not patch:
        gaps.append("inverse journal saved before publication unavailable")
    if journal.get("snapshot") != state.get("snapshot"):
        gaps.append("journal before-bindings snapshot differs")
    if journal.get("pending") is not True or journal.get("remaining") != []:
        gaps.append("prepared pending inverse request unavailable")
    inverse = journal.get("inverse", [])
    expected = [dict(scope=e["scope"], entry=e["entry"], before=e["after"], after=e["before"]) for e in patch]
    if inverse != expected:
        gaps.append("saved inverse is not exact forward-patch inverse")
    keys = [(e["scope"], e["entry"]) for e in patch]
    if len(set(keys)) != len(keys):
        gaps.append("duplicate forward patch binding")
    for edit in patch:
        current = [b for b in state.get("bindings", []) if (b.get("scope"), b.get("entry")) == (edit["scope"], edit["entry"])]
        if len(current) != 1 or current[0].get("provider") != edit["before"]:
            gaps.append(f"{edit['entry']}: saved before binding differs from current")
        if not resident(state, edit["before"]) or not resident(state, edit["after"]):
            gaps.append(f"{edit['entry']}: forward/inverse provider not resident and runnable")
        if edit["before"] in state.get("operation", {}).get("unlink_order", []):
            gaps.append(f"{edit['entry']}: inverse provider scheduled for retirement")
    for foreign in state.get("journals", []):
        if "patch" not in foreign:
            gaps.append("foreign journal patch inventory unavailable")
        if foreign is not journal and any((e["scope"], e["entry"]) in keys for e in foreign.get("patch", [])):
            gaps.append("foreign inverse journal overlaps this patch")
    for write in writes:
        contracts = [c for c in state.get("contracts", []) if c.get("version") == journal.get("old_version")
                     and c.get("field") == write["field"] and c.get("type") == write["type"]]
        if not contracts or not all(accepted(write, c) for c in contracts):
            gaps.append(f"{write['field']}: old-version acceptance of new shared states unresolved")
    return result("rollback", gaps, "exact prepared inverse retains runnable providers; all supplied new writes satisfy old field-value acceptance")


def availability(package, state):
    gaps = fresh(package, state) + complete(state, "entries", "bindings", "rules", "providers")
    bindings = {(b["scope"], b["entry"]): b["provider"] for b in state.get("bindings", [])}
    if len(bindings) != len(state.get("bindings", [])):
        gaps.append("ambiguous duplicate current binding")
    retired = state.get("operation", {}).get("unlink_order", [])
    journal = next((j for j in state.get("journals", []) if j.get("version") == package.get("id")), {})
    patch = journal.get("patch", []) if state.get("operation", {}).get("kind") == "publish" else []
    projected = dict(bindings)
    for edit in patch:
        projected[edit["scope"], edit["entry"]] = edit["after"]
    if state.get("operation", {}).get("kind") == "publish" and not patch:
        gaps.append("publication entry patch unavailable")
    expected = {(e["scope"], e["entry"]) for e in state.get("entries", [])}
    expected |= {(r["scope"], e) for r in state.get("rules", []) for e in r.get("entries", [])}
    if not expected:
        gaps.append("nonempty complete required-entry map unavailable")
    for key in expected:
        for phase, view in (("current", bindings), ("after operation", projected)):
            provider = view.get(key)
            if not resident(state, provider) or phase == "after operation" and provider in retired:
                gaps.append(f"{key}: no runnable provider {phase}")
            elif not any(p.get("id") == provider and key[1] in p.get("entries", []) and key[0] in p.get("scopes", [])
                         for p in state.get("providers", [])):
                gaps.append(f"{key}: binding provider does not supply this entry {phase}")
    entries = package.get("entries", package.get("producer_entries", []))
    for entry in entries:
        key = package.get("scope"), entry.get("entry", entry.get("target"))
        if key not in expected:
            gaps.append(f"{key}: packaged entry absent from image inventory")
    if not entries:
        gaps.append("package entry map unavailable")
    return result("availability", gaps, "every declared image/rule/package entry retains a runnable binding before and after the operation")


def evaluate(package, state, *, base, source=None):
    """One independently evaluated answer per requested obligation."""
    checks = [dependencies, source_obligation, invariants, layouts, policy, boundaries,
              retirement, unlink_order, rollback, availability]
    obligations = {}
    for name, check in zip(PREMISES, checks):
        try:
            if package.get("package_diagnostics"):
                value = result(name, package["package_diagnostics"], "")
            elif check is source_obligation:
                value = check(package, state, source or {})
            elif check is policy:
                value = check(package, state, base)
            else:
                value = check(package, state)
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            value = result(name, [f"incomplete or unsupported evidence: {error}"], "")
        obligations[name] = value
    answer = dict(id=package["id"], scope=package.get("scope"), obligations=obligations)
    if "retained_review" in state:
        from verifier.tools.componentizer.effects.receipts import review
        try:
            answer = review(package, state, answer, base)
        except (OSError, ValueError, KeyError, TypeError) as error:
            for value in obligations.values():
                value.update(status="open", reason=f"retained evidence unavailable: {error}")
    return answer


def run(package_path, state_path, *, out, reader=None, checker=None, workers=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    try:
        package, base = load_package(package_path)
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as error:
        package = dict(id=str(package_path), package_diagnostics=[f"package evidence unavailable: {error}"])
        base = Path(package_path).resolve().parent
    try:
        state = read(state_path)
    except (OSError, ValueError) as error:
        state = dict(input_error=str(error))
        package.setdefault("package_diagnostics", []).append(f"binding-state evidence unavailable: {error}")
    # Keep the metadata actually consumed; never capture a second source tree.
    (out / "package.json").write_text(json.dumps(package, indent=2) + "\n")
    (out / "binding-state.json").write_text(json.dumps(state, indent=2) + "\n")
    source = {}
    if reader and checker and package.get("members"):
        try:
            source = source_report(package, state, base=base, contract_base=Path(state_path).resolve().parent,
                                   out=out, reader=reader, checker=checker)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            source = dict(obligations=dict(shared_effects=dict(status="open", reason=f"source contract evidence unavailable: {error}")))
    report = evaluate(package, state, base=base, source=source)
    answer = dict(report_only=True, versions=[report],
                  boundary="Conditional package and binding-state evidence, not native execution, a full model premise proof, or admission.",
                  assumptions=["Supplied inventories are complete, coherent and describe the actual package/image at commit.",
                               "Source summaries, field value sets, ownership, aliases and contracts faithfully describe all executions.",
                               "No mechanism name alone establishes deferred-work capture or reclamation; supplied state is required.",
                               "Equal epochs in files do not lock the kernel; a later state change invalidates this report."])
    if "retained_review" in state:
        answer["boundary"] = "Retained package/cohort evidence; no current-state freshness or publication authorization."
        answer["assumptions"] = [
            "The reviewed package/receipt correspondence and recorded kernel identify the historical transaction.",
            "Protocol consequences assume a well-formed original image and faithful execution of that kernel.",
            "Declared package entries bound availability coverage; complete shared-state and lifecycle premises remain separate."]
    (out / "report.json").write_text(json.dumps(answer, indent=2) + "\n")
    with (out / "escaped-addresses.csv").open("w", newline="") as stream:
        fields = ["id", "version", "storing_function", "callback", "object_field", "providers", "status", "reason", "held_references"]
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in report["obligations"]["retirement"].get("escaped_address_sites", []):
            writer.writerow({k: json.dumps(v) if isinstance(v, list) else v for k, v in row.items()})
    with (out / "obligations.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["version", "obligation", "status", "reason", "premises", "external_contracts"])
        writer.writeheader()
        for name, value in report["obligations"].items():
            writer.writerow(dict(version=report["id"], obligation=name, status=value["status"], reason=value["reason"],
                                 premises=";".join(value["premises"]), external_contracts=";".join(value["external_contracts"])))
    return answer
