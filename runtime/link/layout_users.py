"""Prepare one publication from source layout users and final native units."""
from pathlib import Path
import json
import subprocess

from runtime.link.link_units import units


def _component_users(catalog, prepared, names, inventory):
    """Close source copies through private holders, then check their entries.

    A private member has no independent text update. Its source accounting is
    still required, but patchability belongs to the component entries that
    replace it. Native inline copies outside those holders remain obligations.
    """
    by_name={row['function']:row for row in prepared}
    by_source={};definitions={};members={};entries={}
    for row in prepared:
        by_source.setdefault(row['source_name'],[]).append(row)
        for symbol in row['native_definitions']:
            definitions.setdefault(symbol,[]).append(row['function'])
    for component in catalog['components']:
        for name in set(component['members'])|set(component.get('source_functions',[])):
            members.setdefault(name,[]).append(component)
        bindings=component.get('entry_bindings')or[dict(target=n)for n in component['entry_points']]
        for binding in bindings:entries.setdefault(binding['target'],[]).append(component)
    unpatchable={}
    for entry in inventory['entries']:
        unpatchable.setdefault(entry['symbol'],[]).append(entry['entry_kind'])
    unpatchable={symbol:kinds[0]for symbol,kinds in unpatchable.items()
                 if len(kinds)==1 and kinds[0]not in ['ftrace','reserved_instruction']}
    selected={};pending=list(sorted(names));checked=set()
    def include(component):
        if not component['replaceable']:
            raise ValueError('user component is not replaceable: '+component['id'])
        if component.get('operations_tables'):
            raise ValueError('operations-table layout epochs are not implemented')
        if component['id']not in selected:
            selected[component['id']]=component
            pending.extend(component['entry_points'])
    while pending:
        name=pending.pop()
        row=by_name.get(name)
        if row is None:
            candidates=by_source.get(name,[])
            if len({(r['file'],r['line'],r['source_name'])for r in candidates})==1:
                row=candidates[0]
        if row is None:
            raise ValueError('source user unit refused: unknown or ambiguous source function: '+name)
        if row['function']in checked:continue
        checked.add(row['function'])
        # Ignore only the lack of a patchable site, and only after accounting
        # for that copy through a private member below. Source/range ambiguity
        # and incomplete inline records must never be hidden by the catalog.
        failures=[];private_copies=set()
        for component in members.get(row['function'],[]):include(component)
        for symbol in row['symbols']:
            holders=entries.get(symbol,[])
            if len(holders)>1:raise ValueError('ambiguous user entry: '+symbol)
            for component in holders:include(component)
            sources=definitions.get(symbol,[])
            if len(sources)>1:raise ValueError('ambiguous native copy source: '+symbol)
            copies=members.get(sources[0],[])if sources else []
            for component in copies:include(component)
            if copies and all(sources[0]in c.get('private_members',[])for c in copies):
                private_copies.add(symbol)
            if not holders and not copies:
                raise ValueError('missing user entry or private holder: '+symbol)
        for failure in row['refusals']:
            # units() uses the actual entry kind as its patch-site refusal.
            # Accounting failures remain even when attached to the same copy.
            if failure['symbol']in private_copies and failure['reason']==unpatchable.get(failure['symbol']):
                continue
            failures.append(failure)
        if failures:
            raise ValueError('source user unit refused: '+json.dumps(failures))
    return selected


def discover(source, arguments, types=(), *, plugin, out, compiler='clang-18', cwd=None, log=None):
    """Use the configured C command's flags; run for every relevant source unit."""
    command=[str(compiler),*map(str,arguments),'-fsyntax-only','-Xclang','-load','-Xclang',str(plugin),
             '-Xclang','-add-plugin','-Xclang','ebpfos-layout-users']
    for argument in [str(out),*types]:
        command+=['-Xclang','-plugin-arg-ebpfos-layout-users','-Xclang',argument]
    subprocess.run([*command,str(source)],check=True,cwd=cwd,stdout=log,stderr=log)
    return json.loads(Path(out).read_text())


def publication(catalog, documents, inventory, types, *, population_users=None):
    """Include inline holders and every entry of each containing component.

    Documents must come from the configured sources for the current image.
    This closes those source users; it supplies no ownership, population,
    differential-effect or arbitrary assembly proof. Explicit population users
    cover opaque allocation/free paths whose signatures erase the selected type.
    """
    selected=set(types)
    if not selected:raise ValueError('changed layout types required')
    lifetime={}
    for name,functions in (population_users or {}).items():
        if name not in selected:raise ValueError('population user names an unselected type: '+name)
        if not isinstance(functions,(list,tuple)) or any(not isinstance(f,str) or not f for f in functions):
            raise ValueError('population users need source function names: '+name)
        lifetime[name]=sorted(set(functions))
    prepared=units(inventory);by_declaration={}
    for row in prepared:
        key=(str(Path(row['file']).resolve()),row['line'],row['source_name'])
        by_declaration.setdefault(key,[]).append(row['function'])
    records={};users={};functions=set()
    from runtime.link.layout_sources import documents as source_documents
    expanded=[]
    for document in documents:
        expanded.extend(source_documents(document, selected) if 'units' in document else [document])
    from runtime.link.layout_flow import derive
    source_flow=derive(expanded)
    for record in source_flow["records"]:
        if record["name"] in selected:
            for user in record["users"]:
                key=(str(Path(user["debug_file"]).resolve()),user["line"],user["name"])
                users[key]=user
    for document in expanded:
        if not document['assembly_complete']:raise ValueError('unaccounted source assembly')
        for record in document['records']:
            if record['name']not in selected:continue
            key=(str(Path(record.get('debug_file',record['file'])).resolve()),record['line'],record['name'])
            records.setdefault(record['name'],set()).add(key)
            if record['non_function_layout_use']:raise ValueError('layout-dependent data needs publication: '+record['name'])
            for user in record['users']:
                key=(str(Path(user.get('debug_file',user['file'])).resolve()),user['line'],user['name'])
                users[key]=user
    for name in selected:
        if len(records.get(name,()))!=1:raise ValueError('missing or ambiguous source type: '+name)
    for key,user in users.items():
        matches=by_declaration.get(key,[])
        if not matches:raise ValueError('missing final source user: '+user['name'])
        functions.update(matches)
    for names in lifetime.values():functions.update(names)
    if not functions:raise ValueError('layout has no resolved live users')
    components=_component_users(catalog,prepared,functions,inventory)
    targets=set()
    for component in components.values():
        targets.update(b['target']for b in component.get('entry_bindings',[]))
        if not component.get('entry_bindings'):targets.update(component['entry_points'])
    result=dict(types=sorted(selected),components=sorted(components),targets=sorted(targets),
                users=sorted(functions),source_users=list(users.values()),status='prepared',
                scope='configured source users and declared population users with complete native entry units; ownership, population and compatibility remain obligations')
    if any('source_flow' in document for document in expanded):
        result['source_populations']=[row for row in source_flow['records'] if row['name'] in selected]
    if lifetime:result['population_users']=lifetime
    return result


def owned_publication(catalog, documents, inventory, types=None, *, population_users=None):
    """Prepare all source users and include their original-source type owners.

    The caller supplies the complete original image to production ownership
    analysis. Positive allocation/closed-writer facts authorize ownership only;
    the live population, its extents, lifetime and compatibility are separate.
    """
    if types is None:
        types=sorted({record['name'] for component in catalog['components'] for record in component.get('owned_types',[])})
    plan=publication(catalog,documents,inventory,types,population_users=population_users)
    selected=set(plan['components']);records=[]
    for name in plan['types']:
        matches=[(component,record)for component in catalog['components']
                 for record in component.get('owned_types',[])if record['name']==name]
        if not matches:
            raise ValueError('missing or ambiguous original-source owner: '+name)
        _,record=matches[0]
        owners=record.get('owners',[record['owner']])
        if not record.get('version') or not record.get('bytes') or not owners or record['owner']not in owners:
            raise ValueError('invalid source ownership: '+name)
        identity=('version','bytes','source_btf_id','file','line')
        holding={c['id']for c in catalog['components']if set(owners)&set(c['members'])}
        if {c['id']for c,_ in matches}!=holding:
            raise ValueError('missing or ambiguous original-source owner: '+name)
        for component,copy in matches:
            # The source fact may appear in several objects only when they
            # contain the same original allocators/writers and native layout.
            # Distinct allocations in unrelated components stay shared.
            if set(copy.get('owners',[copy['owner']]))!=set(owners)or any(
                    copy.get(key)!=record.get(key)for key in identity)or not set(owners)<=set(component['members']):
                raise ValueError('missing or ambiguous original-source owner: '+name)
            if not component['replaceable'] or component.get('operations_tables'):
                raise ValueError('type owner has no supported epoch entries: '+component['id'])
            selected.add(component['id'])
        original=dict(record)
        if len(matches)==1:original['component']=matches[0][0]['id']
        else:original['components']=sorted(holding)
        records.append(original)
    targets=set()
    for component in catalog['components']:
        if component['id']not in selected:continue
        bindings=component.get('entry_bindings')or[dict(target=n)for n in component['entry_points']]
        targets.update(binding['target']for binding in bindings)
    return dict(plan,components=sorted(selected),targets=sorted(targets),owned_types=records,
                scope='original-source owners and configured source users; live population, lifetime, storage extents and compatibility remain obligations')


def epoch_publication(sources, types):
    """Derive one layout publication from image-wide source/compiler inputs.

    types comes from the compiler's layout comparison. No caller-supplied user
    list or cached publication can override the configured source closure.
    Live population adapters and their safety properties remain separate.
    """
    from runtime.link.link_units import read
    def load(value):
        return read(value) if isinstance(value, (str, Path)) else value
    return owned_publication(load(sources['catalog']),
        [load(document) for document in sources['users']], load(sources['inventory']), types)
