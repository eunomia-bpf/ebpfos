#!/usr/bin/env python3
"""Summarize a shared image, migration checks and completed control suites."""
import argparse
import collections
import csv
import gzip
import json
import itertools
import re
from pathlib import Path


def without_range_proofs(value):
    """Audit identical IR across reader versions; never normalize admission."""
    if isinstance(value, list):
        return [without_range_proofs(item) for item in value]
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if key == 'range_independent' and value.get('kind') == 'write':
                assert isinstance(item, bool)
                continue
            if key == 'overlapping' and value.get('kind') == 'write':
                assert item is True
                continue
            result[key] = without_range_proofs(item)
        return result
    return value


def audit_function_addresses(before, after):
    """Compare retained IR across readers, never normalize link admission."""
    targets = after.get('function_addresses', {})
    def prior(item):
        if isinstance(item, str):
            for name in targets:item = item.replace('function('+name+')', 'unknown(address_taken_function)')
            return item
        if isinstance(item, list):return [prior(part) for part in item]
        if isinstance(item, dict):return {prior(key):prior(part) for key, part in item.items()}
        return item
    for name, body in before['definitions'].items():
        current = json.loads(json.dumps(after['definitions'][name]))
        if name == '$entry':
            # An escaped entry's result is now observable as a callback result.
            for old, new in zip(body['blocks'], current['blocks']):
                if 'return' not in old:new.pop('return', None)
        assert without_range_proofs(body) == prior(without_range_proofs(current)), ('original source graph changed', name)
        for old, new in zip(body['blocks'], after['definitions'][name]['blocks']):
            for a, b in zip(old['events'], new['events']):
                if a.get('kind') == 'write':
                    assert not b.get('range_independent') or a.get('range_independent'), 'new numeric proof'
    assert set(before['unresolved'])-set(after['unresolved']) <= {'address_taken_function'}
    for key, value in before.items():
        if key in ('definitions','unresolved','complete'):continue
        assert key in after, ('source metadata removed',key)
        if isinstance(value, dict):
            normalized = prior(after[key])
            for name, item in value.items():assert normalized.get(name) == item, ('source binding changed',key,name)
        else:assert value == after[key], ('source header changed',key)
    assert not before['complete'] or after['complete'], 'completeness regression'


def audit_qualified_pointers(before, after):
    """Audit the same IR; qualifier retention never normalizes admission."""
    assert without_range_proofs(before['definitions']) == without_range_proofs(after['definitions']), 'source graph changed'
    for name, body in before['definitions'].items():
        for old, new in zip(body['blocks'], after['definitions'][name]['blocks']):
            for a, b in zip(old['events'],new['events']):
                if a.get('kind')=='write':
                    assert not b.get('range_independent') or a.get('range_independent'), 'new numeric proof'
    assert set(before['unresolved'])-set(after['unresolved']) <= {
        'unresolved_shared_memory_base','memory_without_source_storage'}, 'unrelated refusal removed'
    for key, value in before.items():
        if key in ('definitions','unresolved','complete'):continue
        assert key in after,('source metadata removed',key)
        if isinstance(value,dict):
            for name, item in value.items():assert after[key].get(name)==item,('source binding changed',key,name)
        else:assert value==after[key],('source header changed',key)
    assert not before['complete'] or after['complete'],'completeness regression'


def qualified_pointer_migration(record):
    rows=memory_classification(record);counts=collections.Counter()
    pairs=list(csv.DictReader(Path(record['pairs']).open()))
    for pair in pairs:
        complete={side:[] for side in ('before','after')}
        for version in ('old','new'):
            effects=[]
            for side in ('before','after'):
                with opened(Path(record[side])/(pair['index']+'-'+version+'-effects.json'))as stream:effect=json.load(stream)
                effects.append(effect);complete[side].append(effect['complete'])
            before,after=effects;audit_qualified_pointers(before,after);counts['source_reports_audited']+=1
            counts['qualifier_bindings']+=len(after.get('source_type_qualifiers',{}))
            counts['new_complete_reports']+=not before['complete'] and after['complete']
            for binding in after.get('source_type_qualifiers',{}).values():
                for part in binding['details']:
                    for annotation in part.get('annotations',[]):
                        if isinstance(annotation,list) and len(annotation)==2 and annotation[0]=='btf_type_tag':
                            counts['retained_tag:'+annotation[1]]+=1
            for name,body in before['definitions'].items():
                for old,new in zip(body['blocks'],after['definitions'][name]['blocks']):
                    for a,b in zip(old['events'],new['events']):
                        counts['numeric_proofs_disabled']+=bool(a.get('range_independent') and not b.get('range_independent'))
        for side,values in complete.items():counts[side+'_complete_pairs']+=all(values)
    rows.extend(dict(kind='qualified_pointer_migration',item=key,count=value)for key,value in sorted(counts.items()))
    return rows


def audit_flexible_fields(before, after):
    """Audit retained source IR; keep old views and all ordinary effects."""
    assert without_range_proofs(before['definitions'])==without_range_proofs(after['definitions']), 'source graph changed'
    for name,body in before['definitions'].items():
        for old,new in zip(body['blocks'],after['definitions'][name]['blocks']):
            for a,b in zip(old['events'],new['events']):
                if a.get('kind')=='write':
                    assert not b.get('range_independent') or a.get('range_independent'), 'new numeric proof'
                    if a.get('range_independent') and not b.get('range_independent'):
                        assert b.get('overlapping')is True, 'unrelated numeric proof removed'
    assert set(before['unresolved'])-set(after['unresolved']) <= {
        'unresolved_shared_memory_base','memory_without_source_storage','unresolved_shared_byte_extent'}, 'unrelated refusal removed'
    for key,value in before.items():
        if key in ('definitions','unresolved','complete'):continue
        assert key in after,('source metadata removed',key)
        if isinstance(value,dict):
            for name,item in value.items():assert after[key].get(name)==item,('source view lost',key,name)
        else:assert value==after[key],('source header changed',key)
    assert not before['complete'] or after['complete'],'completeness regression'


def flexible_field_migration(record):
    rows=memory_classification(record);counts=collections.Counter()
    pairs=list(csv.DictReader(Path(record['pairs']).open()))
    for pair in pairs:
        complete={side:[] for side in ('before','after')}
        for version in ('old','new'):
            effects=[]
            for side in ('before','after'):
                with opened(Path(record[side])/(pair['index']+'-'+version+'-effects.json'))as stream:effect=json.load(stream)
                effects.append(effect);complete[side].append(effect['complete'])
            before,after=effects;audit_flexible_fields(before,after);counts['source_reports_audited']+=1
            declarations=after.get('source_flexible_arrays',{})
            counts['flexible_array_declarations']+=len(declarations)
            for declaration in declarations.values():assert declaration['extent_proved']is False
            counts['new_complete_reports']+=not before['complete'] and after['complete']
            for name,body in before['definitions'].items():
                for old,new in zip(body['blocks'],after['definitions'][name]['blocks']):
                    for a,b in zip(old['events'],new['events']):
                        counts['numeric_proofs_disabled_for_pointer_storage']+=bool(a.get('range_independent')and not b.get('range_independent'))
        for side,values in complete.items():counts[side+'_complete_pairs']+=all(values)
    rows.extend(dict(kind='flexible_field_migration',item=key,count=value,
                     detail='observations across paired reports; no allocation/index/loop fact')for key,value in sorted(counts.items()))
    return rows


def scalar_byte_migration(record):
    rows=memory_classification(record);counts=collections.Counter()
    for pair in csv.DictReader(Path(record['pairs']).open()):
        complete={side:[] for side in ('before','after')}
        for version in ('old','new'):
            effects=[]
            for side in ('before','after'):
                with opened(Path(record[side])/(pair['index']+'-'+version+'-effects.json'))as stream:effect=json.load(stream)
                effects.append(effect);complete[side].append(effect['complete'])
            before,after=effects;audit_flexible_fields(before,after);counts['source_reports_audited']+=1
            assert before['definitions']==after['definitions'], 'source operations/range facts changed'
            views=after.get('source_scalar_byte_views',{})
            counts['scalar_byte_views']+=len(views)
            for view in views.values():assert view['extent_proved']is False and view['element_identity_proved']is False
            counts['new_complete_reports']+=not before['complete'] and after['complete']
        for side,values in complete.items():counts[side+'_complete_pairs']+=all(values)
    rows.extend(dict(kind='scalar_byte_migration',item=key,count=value,
                     detail='observations across paired reports; no pointer-cell, allocation/index/loop fact')for key,value in sorted(counts.items()))
    return rows


def function_address_migration(record):
    rows=memory_classification(dict(record,diagnostics='memory'))
    counts=collections.Counter();pairs=list(csv.DictReader(Path(record['pairs']).open()))
    for pair in pairs:
        reports={side:[] for side in ('before','after')}
        for version in ('old','new'):
            for side in reports:
                with opened(Path(record[side])/(pair['index']+'-'+version+'-effects.json'))as stream:reports[side].append(json.load(stream))
            before,after=reports['before'][-1],reports['after'][-1]
            audit_function_addresses(before,after);counts['source_reports_audited']+=1
            counts['function_address_bindings']+=len(after.get('function_addresses',{}))
            counts['added_source_bodies']+=len(set(after['definitions'])-set(before['definitions']))
        old_missing=any('address_taken_function'in effect['unresolved']for effect in reports['before'])
        external=any(any(error.startswith('address_taken_external:')for error in effect['unresolved'])for effect in reports['after'])
        counts['address_pairs_before']+=old_missing
        counts['address_pairs_with_unavailable_targets']+=external
        counts['address_pairs_all_targets_available']+=old_missing and not external
        for side in reports:counts[side+'_complete_pairs']+=all(effect['complete']for effect in reports[side])
    rows.extend(dict(kind='function_address_migration',item=key,count=value)for key,value in sorted(counts.items()))
    return rows


def prior_address_expressions(value, conversions):
    """Audit captured IR across readers; never normalize link admission.

    Use the reader's exact diagnostic expressions, including nested operands,
    to check pre-existing graph data outside newly represented conversions.
    """
    replacements = sorted(((part['expression'], part['previous_expression']) for part in conversions
                           if part['previous_expression']), key=lambda pair: -len(pair[0]))
    def walk(item):
        if isinstance(item, str):
            for current, prior in replacements:item = item.replace(current, prior)
            return item
        if isinstance(item, list):return [walk(part) for part in item]
        if isinstance(item, dict):
            result = {}
            for key, part in item.items():
                key, part = walk(key), walk(part)
                assert key not in result or result[key] == part, 'different address layouts collapsed'
                result[key] = part
            return result
        return item
    return walk(value)


def without_read_identities(value):
    """Audit the same captured IR across reader versions; never admit code.

    Preserve all existing data while removing the new read ordinals. Older
    layout maps collapsed repeated loads into one identical layout binding.
    """
    if isinstance(value, str):
        return re.sub(r'load\(r\d+:', 'load(', value)
    if isinstance(value, list):
        return [without_read_identities(item) for item in value]
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if key == 'id' and value.get('kind') == 'read':
                assert re.fullmatch(r'r\d+', item), item
                continue
            key, item = without_read_identities(key), without_read_identities(item)
            assert key not in result or result[key] == item, 'different source layouts collapsed'
            result[key] = item
        return result
    return value


def opened(path):
    return path.open('rb') if path.exists() else gzip.open(str(path) + '.gz', 'rb')


def same(left, right):
    with opened(left) as a, opened(right) as b:
        while True:
            x, y = a.read(1 << 20), b.read(1 << 20)
            if x != y:
                return False
            if not x:
                return True


def read_identity_migration(record):
    with Path(record['pairs']).open() as stream:
        pairs = list(csv.DictReader(stream))
    reports = reads = repeated = owners = 0
    for pair in pairs:
        for version in record.get('versions', ['old', 'new']):
            effects = []
            for side in ('before', 'after'):
                with opened(Path(record[side]) / (pair['index'] + '-' + version + '-effects.json')) as stream:
                    effects.append(json.load(stream))
            before, after = effects
            assert without_read_identities(before) == without_read_identities(after), ('source effect changed beyond read identities', pair['function'], version)
            for definition in after['definitions'].values():
                events = [event for block in definition['blocks'] for event in block['events'] if event['kind'] == 'read']
                assert [event['id'] for event in events] == ['r' + str(i) for i in range(len(events))]
                reads += len(events)
                groups = collections.Counter((event['type'], without_read_identities(event['address'])) for event in events)
                repeated += sum(count > 1 for count in groups.values())
                owners += any(count > 1 for count in groups.values())
            reports += 1
    return [dict(kind='read_identity_migration', item=record['name'] + ':' + name, count=count) for name, count in [
        ('retained_source_version_reports', reports), ('distinct_read_events', reads),
        ('repeated_address_read_groups', repeated), ('definitions_with_repeated_reads', owners)]]


def global_storage_migration(record):
    """Audit the same captured IR; no normalization is used for admission."""
    with Path(record['pairs']).open() as stream:
        pairs = list(csv.DictReader(stream))
    counts = collections.Counter()
    for pair in pairs:
        for version in record.get('versions', ['old', 'new']):
            effects = []
            for side in ('before', 'after'):
                with opened(Path(record[side]) / (pair['index']+'-'+version+'-effects.json')) as stream:
                    effects.append(json.load(stream))
            before, after = effects
            globals = after.pop('global_storage', {})
            old_errors, new_errors = [set(effect.pop('unresolved')) for effect in effects]
            assert old_errors <= new_errors, ('lost source refusal', pair['index'], version)
            for effect in effects:
                effect.pop('complete')
            assert before == after, ('existing source data changed', pair['index'], version)
            counts['reports'] += 1
            counts['global_bindings'] += len(globals)
            counts['constant_initializers'] += sum('initializer' in g for g in globals.values())
            counts['reports_with_globals'] += bool(globals)
            counts['newly_unresolved_reports'] += bool(new_errors-old_errors)
            counts.update({'new_refusal:'+name: 1 for name in new_errors-old_errors})
    return [dict(kind='global_storage_migration', item=record['name']+':'+name, count=count)
            for name, count in sorted(counts.items())]


def record_storage_migration(record):
    """Audit added source storage against the same captured IR."""
    with Path(record['pairs']).open() as stream:
        pairs = list(csv.DictReader(stream))
    counts = collections.Counter()
    rows = []
    for pair in pairs:
        for version in record.get('versions', ['old', 'new']):
            effects = []
            for side in ('before', 'after'):
                with opened(Path(record[side]) / (pair['index']+'-'+version+'-effects.json')) as stream:
                    effects.append(json.load(stream))
            before, after = effects
            if record.get('exact_definitions'):
                assert before['definitions'] == after['definitions'], ('source graph changed',pair['index'],version)
            added = 0
            for key in ('loaded_record_storage', 'record_choice_storage', 'source_pointer_storage'):
                old, new = [effect.pop(key, {}) for effect in effects]
                assert old.items() <= new.items(), ('lost source layout', pair['index'], version, key)
                delta = len(new)-len(old)
                counts['new_'+key+'_bindings'] += delta
                added += delta
            old_errors, new_errors = [set(effect.pop('unresolved')) for effect in effects]
            assert old_errors-new_errors <= {'unresolved_shared_memory_base', 'memory_without_source_storage'}, (pair['index'], version)
            prior, current = [effect.pop('complete') for effect in effects]
            assert not prior or current, ('complete source regressed', pair['index'], version)
            assert without_range_proofs(before) == without_range_proofs(after), ('existing source graph changed', pair['index'], version)
            counts.update(reports=1, complete_before=int(prior), complete_after=int(current),
                          newly_complete=int(current)-int(prior), reports_with_new_layouts=int(bool(added)))
            counts.update({'new_refusal:'+name: 1 for name in new_errors-old_errors})
            if record.get('originals'):
                assert pair['allowed'] == pair['self_old'] == pair['old_complete'] == str(int(current))
                rows.append(dict(kind='array_original_self_comparison', item=pair['function'], count=int(current),
                    detail='before_complete='+str(int(prior))+'; added_source_layouts='+str(added)+
                           '; unresolved='+'|'.join(sorted(new_errors))+'; no admission/link credit'))
    rows.extend(dict(kind=record.get('kind','array_storage_migration'), item=record['name']+':'+name, count=count)
                for name, count in sorted(counts.items()))
    return rows


def change_study_effects(record):
    """Join source-only replays to all fixes without crediting absent pairs."""
    with opened(Path(record['table'])) as stream:
        study = list(csv.DictReader(line.decode() for line in stream))
    with Path(record['pairs']).open() as stream:
        pairs = list(csv.DictReader(stream))
    fixes = {row['commit']: row for row in study}
    assert len(fixes) == len(study)
    grouped = collections.defaultdict(list)
    failures = collections.defaultdict(set)
    rows = []
    for pair in pairs:
        assert pair['commit'] in fixes, 'source replay is outside the shared change study'
        assert pair['function'] in fixes[pair['commit']]['functions'].split(';')
        grouped[pair['commit']].append(pair)
        errors = set()
        for version in ('old', 'new'):
            with opened(Path(record['effects']) / (pair['index']+'-'+version+'-effects.json')) as stream:
                errors.update(json.load(stream)['unresolved'])
        for error in errors:
            failures[error].add((pair['commit'], pair['function']))
    complete = unresolved = accepted = 0
    for commit in fixes:
        values = grouped.get(commit, [])
        covered = (bool(values) and len(values) == int(fixes[commit]['functions_evaluated']) and
                   {row['function'] for row in values} == set(fixes[commit]['functions'].split(';')))
        done = covered and all(row['old_complete'] == row['new_complete'] == '1' for row in values)
        unknown = any(row['reason'] == 'unresolved_source_effects' for row in values)
        allowed = (done and fixes[commit]['c_body_footprint_complete'] == 'True' and
                   fixes[commit]['header_files'] == '0' and all(row['allowed'] == '1' for row in values))
        complete += done;unresolved += unknown;accepted += allowed
        rows.append(dict(kind='change_study_source_fix', item=commit, count=int(allowed),
            detail='replayed_function_pairs='+str(len(values))+'; complete='+str(int(done))+
                   '; all_changed_functions_replayed='+str(int(covered))+
                   '; unresolved='+str(int(unknown))+'; no verifier/link run'))
    rows.extend(dict(kind='change_study_source_summary', item=name, count=count) for name, count in [
        ('fixes', len(study)), ('fixes_replayed', len(grouped)), ('fixes_not_replayed', len(study)-len(grouped)),
        ('function_pairs', len(pairs)), ('complete_function_pairs', sum(row['old_complete'] == row['new_complete'] == '1' for row in pairs)),
        ('complete_replayed_fixes', complete), ('unresolved_replayed_fixes', unresolved), ('accepted_replayed_fixes', accepted)])
    rows.extend(dict(kind='change_study_source_refusal', item=error, count=len(affected),
                     detail='affected_fixes='+str(len({commit for commit, function in affected})))
                for error, affected in sorted(failures.items(), key=lambda item: (-len(item[1]), item[0])))
    return rows


def memory_classification(record):
    with Path(record['pairs']).open() as stream:
        pairs = list(csv.DictReader(stream))
    rows = []
    diagnostic = record.get('diagnostics', 'memory')
    assert diagnostic in ('memory', 'assembly', None)
    for side in ('before', 'after'):
        failures = collections.defaultdict(set)
        sites = collections.Counter()
        owners = collections.defaultdict(set)
        complete = allowed = 0
        for pair in pairs:
            errors = set()
            for version in ('old', 'new'):
                prefix = Path(record[side]) / (pair['index']+'-'+version)
                with opened(Path(str(prefix)+'-effects.json')) as stream:
                    effect = json.load(stream)
                errors.update(effect['unresolved'])
                diagnostics = []
                if diagnostic:
                    with opened(Path(str(prefix)+'-'+diagnostic+'.json')) as stream:
                        diagnostics = json.load(stream)
                for access in diagnostics:
                    category = access['base_kind'] if diagnostic == 'memory' else access.get('classification', 'opaque')
                    if diagnostic == 'memory' and access.get('erased_input_kind'):
                        category += ':conversion_from_'+access['erased_input_kind']
                    key = ('root:' if access['function'] == pair['function'] else 'callee:')+category
                    sites[key] += 1
                    owners[key].add((pair['commit'], pair['function']))
            for error in errors:
                failures[error].add((pair['commit'], pair['function']))
            with opened(Path(record[side]) / (pair['index']+'-comparison.json')) as stream:
                comparison = json.load(stream)
            complete += comparison['self_allowed']['old'] and comparison['self_allowed']['new']
            allowed += comparison['tool']['allowed']
        rows.extend(dict(kind='effects_class_'+side, item=error, count=len(affected),
                         detail='affected_fixes='+str(len({commit for commit, function in affected})))
                    for error, affected in sorted(failures.items(), key=lambda item: (-len(item[1]), item[0])))
        rows.extend(dict(kind=('memory_base_' if diagnostic == 'memory' else 'assembly_sites_')+side, item=key, count=count,
                         detail='affected_pairs='+str(len(owners[key]))+'; affected_fixes='+
                                str(len({commit for commit, function in owners[key]}))+
                                '; access observations across both source versions, not unique image instructions')
                    for key, count in sorted(sites.items(), key=lambda item: (-item[1], item[0])))
        if diagnostic=='memory':
            groups=collections.defaultdict(set)
            for key,affected in owners.items():groups[key.split(':',1)[1]].update(affected)
            rows.extend(dict(kind='memory_base_group_'+side,item=key,count=len(affected),
                             detail='affected_fixes='+str(len({commit for commit,function in affected}))+
                                    '; union of entry/callee observations across both source versions')
                        for key,affected in sorted(groups.items(),key=lambda item:(-len(item[1]),item[0])))
        rows.extend(dict(kind=(diagnostic or 'source_effects')+'_classification_summary', item=side+':'+name, count=count)
                    for name, count in [('pairs', len(pairs)), ('complete_pairs', complete), ('allowed_pairs', allowed)])
    return rows


def declaration_classification(record):
    rows=memory_classification(dict(record,diagnostics=None))
    with Path(record['pairs']).open() as stream:pairs=list(csv.DictReader(stream))
    counts=collections.Counter()
    for pair in pairs:
        for version in ('old','new'):
            effects=[]
            for side in ('before','after'):
                with opened(Path(record[side])/(pair['index']+'-'+version+'-effects.json')) as stream:
                    effects.append(json.load(stream))
            before,after=effects
            for name,binding in after.get('global_storage',{}).items():
                old=before.get('global_storage',{}).get(name,{})
                counts['recovered_global_source_bindings']+=bool(binding.get('source') and not old.get('source'))
                counts['retained_global_annotations']+=bool(binding.get('source_annotations'))
            assert not before['complete'] or after['complete'],('complete effects regressed',pair['index'],version)
    rows.extend(dict(kind='declaration_migration',item=name,count=count,
                     detail='binding observations across source pairs/versions, not unique whole-image globals')
                for name,count in sorted(counts.items()))
    with opened(Path(record['code_comparisons'])) as stream:receipts=json.load(stream)
    assert all(row['data_unchanged'] and row['rc']==0 and not row['stdout'] and not row['stderr'] for row in receipts)
    rows.extend(dict(kind='declaration_migration',item=name,count=count,
                     detail='original data/aliases/module assembly compared; all original function IR compared by LLVM')
                for name,count in [('source_modules_compared',len(receipts)),
                                  ('original_definitions_compared',sum(len(row['functions']) for row in receipts))])
    return rows


def union_migration(record):
    """Audit exact byte operations and a stricter proof rule for overlaps."""
    rows=memory_classification(dict(record,diagnostics=None))
    with Path(record['pairs']).open() as stream:pairs=list(csv.DictReader(stream))
    counts=collections.Counter();sites=collections.Counter();owners=collections.defaultdict(set)
    for pair in pairs:
        for version in ('old','new'):
            prefix=pair['index']+'-'+version
            effects=[]
            for side in ('before','after'):
                with opened(Path(record[side])/(prefix+'-effects.json'))as stream:effects.append(json.load(stream))
            before,after=effects
            overlay=after.pop('overlapping_storage',{})
            counts['overlapping_storage_bindings']+=len(overlay)
            for name,body in after['definitions'].items():
                for index,block in enumerate(body['blocks']):
                    prior=before['definitions'][name]['blocks'][index]['events']
                    for old_event,event in zip(prior,block['events']):
                        if event.get('kind')!='write':continue
                        assert not event.get('range_independent',False) or old_event.get('range_independent',False),('new numeric proof',prefix)
                        if old_event.get('range_independent',False) and not event.get('range_independent',False):
                            assert event.get('overlapping')is True,('lost unrelated proof',prefix)
                            counts['numeric_proofs_disabled_for_overlaps']+=1
            for body in after['definitions'].values():
                for block in body['blocks']:
                    for event in block['events']:
                        if event.get('overlapping'):
                            assert event['kind']=='write' and not event.get('range_independent',False)
                            counts['exact_overlapping_writes']+=1
            old_errors,new_errors=[set(effect.pop('unresolved'))for effect in effects]
            assert old_errors-new_errors<={'union_or_negative_storage_access'},(prefix,old_errors-new_errors)
            old_complete,new_complete=[effect.pop('complete')for effect in effects]
            assert not old_complete or new_complete,('complete source regressed',prefix)
            assert without_range_proofs(before)==without_range_proofs(after),('source operations/layouts changed',prefix)
            counts.update(reports=1,newly_complete=int(new_complete)-int(old_complete))
            with opened(Path(record['before'])/(prefix+'-union.json'))as stream:diagnostics=json.load(stream)
            for site in diagnostics:
                kind='negative_offset'if site['negative']else 'union_inside_record'if site['source_tag']==19 else 'union_object'
                sites[kind]+=1;owners[kind].add((pair['commit'],pair['function']))
    rows.extend(dict(kind='union_migration',item=key,count=value)for key,value in sorted(counts.items()))
    rows.extend(dict(kind='union_source_class',item=key,count=value,
                     detail='affected_pairs='+str(len(owners[key]))+'; affected_fixes='+str(len({c for c,f in owners[key]}))+
                     '; access observations across both source versions, not unique image instructions')for key,value in sites.items())
    return rows


def address_classification(record):
    rows = memory_classification(dict(record, diagnostics=None))
    with Path(record['pairs']).open() as stream:pairs = list(csv.DictReader(stream))
    sites, owners = collections.Counter(), collections.defaultdict(set)
    unchanged = newly_complete = 0
    for pair in pairs:
        for version in ('old', 'new'):
            prefix = pair['index']+'-'+version
            effects = []
            for side in ('before', 'after'):
                with opened(Path(record[side])/(prefix+'-effects.json')) as stream:effects.append(json.load(stream))
            before, after = effects
            with opened(Path(record['after'])/(prefix+'-addresses.json')) as stream:conversions = json.load(stream)
            assert not before['complete'] or after['complete'], ('complete effects regressed',prefix)
            newly_complete += int(after['complete'])-int(before['complete'])
            if not conversions:
                assert before == after, ('unrelated source effects changed',prefix)
                unchanged += 1
            for conversion in conversions:
                key = ('root:' if conversion['function']==pair['function'] else 'callee:')+conversion['class']
                sites[key] += 1;owners[key].add((pair['commit'],pair['function']))
    rows.extend(dict(kind='address_conversions',item=key,count=count,
                     detail='affected_pairs='+str(len(owners[key]))+'; affected_fixes='+str(len({commit for commit,function in owners[key]}))+
                     '; observations across both source versions, not unique whole-image instructions')
                for key,count in sorted(sites.items(),key=lambda item:(-item[1],item[0])))
    rows.extend(dict(kind='address_migration',item=key,count=count) for key,count in [
        ('identical_reports_without_conversions',unchanged),('newly_complete_versions',newly_complete)])
    return rows


def assembly_migration(record):
    """Audit the same source IR; never use normalization for admission."""
    def prior_events(value):
        if isinstance(value, list):
            return [prior_events(item) for item in value]
        if isinstance(value, dict):
            if value.get('kind') == 'assembly':
                return dict(kind='unresolved_call')
            return {key: prior_events(item) for key, item in value.items()}
        return value

    counts = collections.Counter()
    with Path(record['pairs']).open() as stream:
        pairs = list(csv.DictReader(stream))
    for pair in pairs:
        for version in ('old', 'new'):
            effects = []
            for side in ('before', 'after'):
                path = Path(record[side]) / (pair['index']+'-'+version+'-effects.json')
                with opened(path) as stream:
                    effects.append(json.load(stream))
            before, after = effects
            for key in ('loaded_record_storage', 'record_choice_storage', 'source_pointer_storage', 'global_storage'):
                old, new = [effect.pop(key, {}) for effect in effects]
                assert old.items() <= new.items(), ('lost source binding', pair['index'], version, key)
                counts['new_'+key+'_bindings'] += len(new)-len(old)
            old_errors, new_errors = [set(effect.pop('unresolved')) for effect in effects]
            counts.update({'new_obligation:'+name: 1 for name in new_errors-old_errors})
            assert old_errors-new_errors <= {'opaque_inline_assembly'}, (pair['index'], version)
            prior, current = [effect.pop('complete') for effect in effects]
            assert not prior or current, ('complete effects regressed', pair['index'], version)
            assert without_range_proofs(before) == without_range_proofs(prior_events(after)), (
                'non-assembly source effects changed', pair['index'], version)
            events = [event for function in after['definitions'].values() for block in function.get('blocks', [])
                      for event in block['events'] if event.get('kind') == 'assembly']
            counts.update(reports=1, complete_before=int(prior), complete_after=int(current),
                          decoded_assembly_events=len(events),
                          bound_memory_accesses=sum(len(event['accesses']) for event in events),
                          retained_temporary_stack_events=sum(event['temporary_stack'] for event in events))
    return [dict(kind='assembly_migration', item=name, count=count,
                 detail='same source IR; existing events/layouts retained; new unknowns exposed by machine operands')
            for name, count in sorted(counts.items())]


def check_width_migration(before, after):
    """Only scalar write widths may change in this source inventory step."""
    count = widths = 0
    with before.open() as left, after.open() as right:
        for old, new in itertools.zip_longest(csv.DictReader(left), csv.DictReader(right)):
            assert old is not None and new is not None, 'source inventory row count changed'
            a, b = old.pop('bytes'), new.pop('bytes')
            assert old == new, ('source inventory changed beyond widths', count)
            if old['source'] == 'source_scalar_writer':
                assert not a and b and 1 <= int(b) <= 8, ('invalid scalar write width', count, a, b)
                widths += 1
            else:
                assert a == b, ('non-scalar write width changed', count)
            count += 1
    return count, widths


def atomic_migration(before, after):
    """Account for recovered atomic writes without dropping earlier facts."""
    def inventory(path):
        with path.open() as stream:
            yield from csv.DictReader(stream)
    def site(row):
        return row['function'], row['instruction']
    def field(row):
        return (*site(row), row['btf_id'], row['offset'])
    opaque = {site(row) for row in inventory(before) if row['kind'] == 'unknown' and
              row['operation'] == 'unmodeled_assembly'}
    atomic_fields, new_opaque, unresolved = set(), set(), set()
    operations = {}
    for row in inventory(after):
        if row['kind'] == 'memory_effect' and row['operation'].startswith('atomic_'):
            assert site(row) in opaque and 'phase_obligation=1' in row['detail']
            atomic_fields.add(field(row))
            operations[row['operation']] = operations.get(row['operation'], 0) + 1
        if row['kind'] == 'unknown':
            unresolved.add(site(row))
            if row['operation'] == 'unmodeled_assembly':
                new_opaque.add(site(row))
    assert new_opaque <= opaque, 'new opaque assembly source sites'
    assert opaque - new_opaque <= unresolved | {entry[:2] for entry in atomic_fields}, \
        'opaque writer removed without a destination or an unresolved replacement'
    stable = {'function', 'call', 'assembly', 'lock', 'rcu', 'refcount', 'lock_annotation',
              'field_read', 'initializer'}
    def unchanged(row):
        if row['kind'] in stable:
            return True
        return row['kind'] in ('unknown', 'memory_effect') and site(row) not in opaque
    retained = 0
    for old, new in itertools.zip_longest((r for r in inventory(before) if unchanged(r)),
                                         (r for r in inventory(after) if unchanged(r))):
        assert old == new and old is not None, ('non-atomic source fact changed', retained)
        retained += 1
    old_writes = (r for r in inventory(before) if r['kind'] == 'field_write')
    expected = next(old_writes, None)
    added = matched = 0
    for row in inventory(after):
        if row['kind'] != 'field_write':
            continue
        if row == expected:
            matched += 1
            expected = next(old_writes, None)
        else:
            assert field(row) in atomic_fields, ('write added without exact atomic footprint', row)
            added += 1
    assert expected is None, 'earlier source write lost or changed'
    result = [dict(kind='migration', item='unchanged_non_atomic_source_rows', count=retained),
              dict(kind='migration', item='retained_field_write_rows', count=matched),
              dict(kind='migration', item='new_atomic_field_write_rows', count=added),
              dict(kind='migration', item='opaque_assembly_sites_before', count=len(opaque)),
              dict(kind='migration', item='opaque_assembly_sites_after', count=len(new_opaque)),
              dict(kind='migration', item='replaced_opaque_assembly_sites', count=len(opaque - new_opaque)),
              dict(kind='migration', item='replacements_with_remaining_unknown_span',
                   count=len((opaque - new_opaque) & unresolved)),
              dict(kind='migration', item='decoded_sites_with_complete_field_destination',
                   count=len({entry[:2] for entry in atomic_fields} - unresolved),
                   detail='new-word and phase obligations remain; no read facts')]
    result += [dict(kind='decoded_atomic_observations', item=name, count=count) for name, count in sorted(operations.items())]
    return result


def protocol_migration(before, after):
    """Only source protocol observations may be added to this image."""
    with before.open() as stream:
        previous = csv.DictReader(stream)
        expected = next(previous, None)
        retained = added = 0
        families, apis, functions = {}, {}, set()
        with after.open() as current:
            for row in csv.DictReader(current):
                assert row['read_promotion'] == '0'
                if row == expected:
                    retained += 1
                    expected = next(previous, None)
                    continue
                assert row['kind'] in ('lock', 'rcu', 'refcount') and row['operation'] == 'observed_api_use', row
                assert row['source'] in ('direct_call', 'direct_call_source_name', 'inlined_source_scope'), row
                assert 'use observation' in row['detail'] or 'debug scope only' in row['detail'], row
                added += 1
                key = row['kind'] + ':' + row['source']
                families[key] = families.get(key, 0) + 1
                key = row['kind'] + ':' + row['callee']
                apis[key] = apis.get(key, 0) + 1
                functions.add(row['function'])
        assert expected is None, 'previous image row lost or changed'
    rows = [dict(kind='migration', item='unchanged_prior_image_rows', count=retained),
            dict(kind='migration', item='new_image_rows', count=retained + added),
            dict(kind='migration', item='added_protocol_observations', count=added,
                 detail='named source uses only; no trusted primitive, read fact or balanced-protocol proof'),
            dict(kind='migration', item='functions_with_added_protocol_observations', count=len(functions))]
    rows += [dict(kind='new_protocol_observations', item=name, count=count) for name, count in sorted(families.items())]
    rows += [dict(kind='new_protocol_API_uses', item=name, count=count) for name, count in sorted(apis.items())]
    return rows


def stack_migration(before, after, *, bulk=False):
    """Keep all earlier rows; new field writes need a retained stack phase."""
    def inventory(path):
        with path.open() as stream:
            yield from csv.DictReader(stream)
    def site(row):
        return row['function'], row['instruction']
    def field(row):
        return (*site(row), row['btf_id'], row['offset'], row['bytes'])
    prior = 'bulk_unresolved_destination_or_layout' if bulk else 'stack_construction_write'
    stack = {site(row) for row in inventory(before) if row['kind'] == 'unknown' and
             row['operation'] == prior}
    phases = {field(row) for row in inventory(after) if row['kind'] == 'memory_effect' and
              row['operation'] == 'stack_construction_write' and row['btf_id']}
    original = (row for row in inventory(before) if row['kind'] != 'field_hint')
    expected = next(original, None)
    retained = writes = phase_rows = atomic_rows = bulk_rows = unknown = exact = nulls = 0
    functions, fields, recovered_sites = set(), set(), set()
    for row in inventory(after):
        assert row['read_promotion'] == '0'
        if row['kind'] == 'field_hint':
            continue
        if row == expected:
            retained += 1
            expected = next(original, None)
            continue
        assert site(row) in stack, ('changed non-stack source row', row)
        if row['kind'] == 'field_write':
            assert field(row) in phases, ('stack field lost its phase obligation', row)
            writes += 1
            exact += row['value_kind'] == 'exact_unsigned_word'
            nulls += row['value_kind'] == 'null'
            functions.add(row['function'])
            fields.add((row['btf_id'], row['offset']))
            recovered_sites.add(site(row))
        elif row['kind'] == 'memory_effect':
            operations = ('stack_construction_write', 'bulk_fill', 'bulk_copy') if bulk else (
                'stack_construction_write', 'atomic_compare_exchange',
                'atomic_read_modify_write', 'atomic_bit_update')
            assert field(row) in phases and row['operation'] in operations, row
            if row['operation'] == 'stack_construction_write':
                phase_rows += 1
            elif row['operation'] in ('bulk_fill', 'bulk_copy'):
                bulk_rows += 1
            else:
                atomic_rows += 1
        else:
            assert not bulk and row['kind'] == 'unknown' and row['operation'] in (
                'partial_or_unbound_scalar_field', 'unresolved_destination_span'), row
            unknown += 1
    assert expected is None, ('earlier source row lost or changed', expected)
    result = [dict(kind='bulk_stack_source_migration' if bulk else 'stack_source_migration', item=name, count=count) for name, count in [
        ('retained_original_rows_except_hint_metadata', retained),
        ('earlier_unresolved_bulk_sites' if bulk else 'earlier_stack_write_sites', len(stack)),
        ('new_stack_field_write_rows', writes), ('new_stack_field_phases', phase_rows),
        ('new_stack_atomic_effects', atomic_rows),
        ('new_exact_scalar_values', exact), ('new_null_pointer_values', nulls),
        ('new_partial_or_unresolved_diagnostics', unknown), ('functions_with_recovered_stack_fields', len(functions)),
        ('declaring_fields_with_stack_writes', len(fields))]]
    if bulk:
        result.append(dict(kind='bulk_stack_source_migration', item='new_bulk_field_effects', count=bulk_rows))
        result.append(dict(kind='bulk_stack_source_migration', item='bulk_sites_with_recovered_fields', count=len(recovered_sites)))
    return result


def retained_hint_migration(before, after):
    """Compare the same proposals; do not widen bounds to fit new writers."""
    def summary(path):
        with path.open() as stream:
            return list(csv.DictReader(stream))
    a, b = summary(before), summary(after)
    old = {row['item']: row for row in a if row['kind'] == 'field_write_contract'}
    new = {row['item']: row for row in b if row['kind'] == 'field_write_contract'}
    assert old.keys() == new.keys(), 'retained field proposals changed'
    result = []
    def values(row):
        return dict(part.split('=', 1) for part in row['detail'].split('; ') if '=' in part)
    extra = 0
    for name, row in new.items():
        previous, current = values(old[name]), values(row)
        extra += int(current['violations']) > int(previous['violations'])
        result.append(dict(kind='retained_hint_write_contract', item=name, count=int(row['count']),
                           detail='prior_violations=' + previous['violations'] + '; ' + row['detail']))
    for side, records in [('before', a), ('after', b)]:
        for row in records:
            if row['kind'] in ('write_observations', 'hint_proposals'):
                result.append(dict(kind='retained_hint_' + side, item=row['item'], count=row['count']))
            if row['kind'] == 'delivered' and row['item'] == 'accepted_field_read_facts':
                assert row['count'] == '0'
    result.append(dict(kind='retained_hint_migration', item='proposals_with_additional_out_of_range_writes', count=extra))
    return result



def differential_study(record):
    """Paired source gate only; never infer execution or publication credit."""
    directory=Path(record['effects'])
    pairs=list(csv.DictReader((directory/'pairs.csv').open()))
    rows=[];reasons=collections.Counter();obligations=collections.Counter();outcomes=collections.Counter();memory_operations=collections.Counter()
    resolution_context=collections.defaultdict(collections.Counter)
    # These are definite negative decisions in the shared comparator. An
    # unresolved description can coexist with one; resolving that description
    # alone would not remove the recorded refusal. Never infer an admission.
    refusals={'affected_effect_not_covered','protocol_or_call_added',
              'protocol_or_call_removed','protocol_or_call_execution_differs'}
    for pair in pairs:
        with gzip.open(directory/(pair['index']+'-comparison.json.gz'),'rt')as stream:receipt=json.load(stream)
        tool=receipt['tool'];assert bool(int(pair['allowed']))==tool['allowed']==receipt['host']['allowed']
        assert bool(int(pair['checkable']))==tool['checkable']
        differences=tool['differences'];classes=sorted({item['reason']for item in differences})
        unresolved={issue for item in differences for issue in item.get('obligations',[])}
        reasons.update(classes);obligations.update(unresolved)
        refused=bool(refusals.intersection(classes))
        for issue in unresolved:
            context=resolution_context[issue]
            context['other_unresolved_classes']+=int(len(unresolved)>1)
            context['recorded_refusal']+=int(refused)
            context['only_class_with_recorded_refusal']+=int(len(unresolved)==1 and refused)
            context['only_class_without_recorded_refusal']+=int(len(unresolved)==1 and not refused)
        memory_operations.update({d.get('operation','unknown')for d in differences if d['reason']=='affected_memory_dependency_unresolved'})
        outcomes[pair['reason']]+=1
        rows.append(dict(kind='differential_source_pair',item=pair['function']+':'+pair['commit'],count=pair['allowed'],
            detail='checkable='+pair['checkable']+'; reason='+pair['reason']+'; affected='+str(tool.get('affected_old_effects',''))+'/'+str(tool.get('affected_new_effects',''))+
                   '; refusal_classes='+','.join(classes)+'; unresolved='+','.join(sorted(unresolved))))
    for key,value in dict(pairs=len(pairs),checkable=sum(int(p['checkable'])for p in pairs),allowed=sum(int(p['allowed'])for p in pairs),
                          refused=sum(not int(p['allowed'])for p in pairs),unresolved=sum(not int(p['checkable'])for p in pairs)).items():
        rows.append(dict(kind='differential_source_totals',item=key,count=value,detail='pair checkability; individual absolute descriptions are not required'))
    rows.extend(dict(kind='affected_refusal_class',item=key,count=value,detail='pairs; classes overlap')for key,value in sorted(reasons.items()))
    for key,value in sorted(obligations.items(),key=lambda item:(-item[1],item[0])):
        context=resolution_context[key]
        rows.append(dict(kind='affected_resolution_class',item=key,count=value,
            detail='pairs; classes overlap; '+ '; '.join(name+'='+str(count)for name,count in context.items())+
                   '; saved decisions only, not predicted gains'))
    rows.extend(dict(kind='differential_source_outcome',item=key,count=value)for key,value in sorted(outcomes.items()))
    rows.extend(dict(kind='memory_dependency_operation',item=key,count=value,detail='pairs; operations overlap')for key,value in sorted(memory_operations.items()))
    if record.get('before'):
        previous=list(csv.DictReader(Path(record['before']).open()))
        if all(p['old_complete']==''for p in previous):
            indexed={(p['commit'],p['function']):p for p in previous}
            assert set(indexed)=={(p['commit'],p['function'])for p in pairs}
            for item,field in [('checkable','checkable'),('allowed','allowed')]:
                rows.append(dict(kind='prior_differential',item=item,count=sum(int(p[field])for p in previous)))
                for direction in ['gained','lost']:
                    names=[p['function']+':'+p['commit']for p in pairs if (int(p[field])>int(indexed[p['commit'],p['function']][field])if direction=='gained'else int(p[field])<int(indexed[p['commit'],p['function']][field]))]
                    rows.append(dict(kind='differential_delta',item=item+'_'+direction,count=len(names),detail=';'.join(names)))
        else:
            rows.extend([dict(kind='prior_absolute_descriptions',item='complete_pairs',count=sum(p['old_complete']==p['new_complete']=='1'for p in previous),detail='different criterion: full descriptions of both versions'),
                         dict(kind='prior_absolute_descriptions',item='allowed_pairs',count=sum(int(p['allowed'])for p in previous))])
    with gzip.open(record['frozen'],'rt')as stream:frozen=json.load(stream)
    with Path(record['names']).open()as stream:names=json.load(stream)
    for cohort,expected in names.items():
        actual=[r for r in frozen if r['set']==cohort]
        assert sorted(r['function']for r in actual)==sorted(expected)
        losses=[r['function']for r in actual if not r['allowed']]
        assert not losses,losses
        rows.append(dict(kind='frozen_source_gate',item=cohort,count=len(actual),detail='losses=0; unchanged source IR, same checker fast path; no compiler or KVM census rerun'))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    config = json.loads(a.config.read_text())
    rows = []
    if config.get('image_summary'):
        with Path(config['image_summary']).open() as stream:
            rows = list(csv.DictReader(stream))
        if config.get('image_summary_scope'):
            rows.append(dict(kind='scope', item='image_summary_source', count=1, detail=config['image_summary_scope']))
    unchanged = 0
    if config.get('differential_study'):
        rows.extend(differential_study(config['differential_study']))
    if config.get('protocol_migration'):
        record = config['protocol_migration']
        rows.extend(protocol_migration(Path(record['old']), Path(record['new'])))
    if config.get('atomic_migration'):
        record = config['atomic_migration']
        rows.extend(atomic_migration(Path(record['old']), Path(record['new'])))
    if config.get('stack_migration'):
        record = config['stack_migration']
        rows.extend(stack_migration(Path(record['old']), Path(record['new'])))
    if config.get('bulk_stack_migration'):
        record = config['bulk_stack_migration']
        rows.extend(stack_migration(Path(record['old']), Path(record['new']), bulk=True))
    if config.get('retained_hint_migration'):
        record = config['retained_hint_migration']
        rows.extend(retained_hint_migration(Path(record['old']), Path(record['new'])))
    for record in config.get('read_identity_migrations', []):
        rows.extend(read_identity_migration(record))
    for record in config.get('global_storage_migrations', []):
        rows.extend(global_storage_migration(record))
    for record in config.get('record_storage_migrations', []):
        rows.extend(record_storage_migration(record))
    if config.get('change_study'):
        rows.extend(change_study_effects(config['change_study']))
    if config.get('memory_classification'):
        rows.extend(memory_classification(config['memory_classification']))
    if config.get('assembly_classification'):
        rows.extend(memory_classification(dict(config['assembly_classification'], diagnostics='assembly')))
        rows.extend(assembly_migration(config['assembly_classification']))
    if config.get('declaration_classification'):
        rows.extend(declaration_classification(config['declaration_classification']))
    if config.get('union_migration'):
        rows.extend(union_migration(config['union_migration']))
    if config.get('function_address_migration'):
        rows.extend(function_address_migration(config['function_address_migration']))
    if config.get('qualified_pointer_migration'):
        rows.extend(qualified_pointer_migration(config['qualified_pointer_migration']))
    if config.get('flexible_field_migration'):
        rows.extend(flexible_field_migration(config['flexible_field_migration']))
    if config.get('scalar_byte_migration'):
        rows.extend(scalar_byte_migration(config['scalar_byte_migration']))
    if config.get('address_classification'):
        rows.extend(address_classification(config['address_classification']))
    if config.get('array_inventory'):
        record = config['array_inventory']
        inventories = []
        for side in ('before', 'after'):
            with opened(Path(record[side])) as stream:
                inventories.append(json.load(stream))
        before, after = inventories
        functions = before['functions']
        assert functions == after['functions']
        reported = {int(row['count']) for row in rows if row['kind'] == 'scope' and row['item'] == 'source_functions'}
        assert not reported or reported == {functions}, 'source image cohort changed'
        old = {(row['function'], row['instruction']): row for row in before['loads']}
        new = {(row['function'], row['instruction']): row for row in after['loads']}
        assert old.items() <= new.items(), 'lost source pointer load'
        extra = [row for key, row in new.items() if key not in old]
        candidates = {row['function'] for row in extra}
        rows.extend(dict(kind='fixed_array_source_candidates', item=name, count=count) for name, count in [
            ('source_functions', functions), ('new_pointer_loads', len(extra)),
            ('functions_with_new_pointer_loads', len(candidates))])
        if record.get('cohort'):
            with opened(Path(record['cohort'])) as stream:
                selected = set(json.load(stream)['selected'])
            blocked = set()
            with Path(config['image_csv']).open() as stream:
                for row in csv.DictReader(stream):
                    if row['function'] not in candidates:
                        continue
                    if ((row['kind'] == 'call' and not row['callee'].startswith('llvm.')) or
                        row['kind'] == 'assembly' or 'assembly' in row['operation'] or 'assembly' in row['property']):
                        blocked.add(row['function'])
            assert selected == candidates-blocked, 'source cohort omitted an eligible candidate'
            rows.append(dict(kind='fixed_array_source_candidates', item='call_and_assembly_free_originals',
                             count=len(selected), detail='all eligible candidates, selected from shared source CSV'))
        if record.get('frontier'):
            with Path(record['frontier']).open() as stream:
                frontier = {row['function']: row['stop_class'] for row in csv.DictReader(stream)}
            for category, count in sorted(collections.Counter(frontier.values()).items()):
                rows.append(dict(kind='fixed_array_retained_stop_class', item=category, count=count,
                    associated_functions=sum(name in candidates and kind == category for name, kind in frontier.items()),
                    verified_gain=0, linked_gain=0,
                    detail='source pointer-cell layouts only; no field range, live-pointer or loop bound'))
    if config.get('choice_inventory'):
        with opened(Path(config['choice_inventory'])) as stream:
            inventory = json.load(stream)
        candidates = {row['function'] for row in inventory['choices']}
        rows.extend(dict(kind='record_choice_candidates', item=name, count=count) for name, count in [
            ('source_functions', inventory['functions']), ('typed_record_choices', len(inventory['choices'])),
            ('functions_with_candidates', len(candidates))])
        if config.get('choice_frontier'):
            with Path(config['choice_frontier']).open() as stream:
                frontier = {row['function']: row['stop_class'] for row in csv.DictReader(stream)}
            for category, count in sorted(collections.Counter(frontier.values()).items()):
                rows.append(dict(kind='record_choice_retained_stop_class', item=category, count=count,
                    associated_functions=sum(name in candidates and kind == category for name, kind in frontier.items()),
                    verified_gain=0, linked_gain=0,
                    detail='source layout candidates only; no field-range, loop or verifier-work bound'))
    if config.get('choice_source_cohort'):
        record = config['choice_source_cohort']
        with Path(record['pairs']).open() as stream:
            cohort = list(csv.DictReader(stream))
        before_count = after_count = bindings = 0
        for row in cohort:
            effects = []
            for side in ('before', 'after'):
                with opened(Path(record[side]) / (row['index'] + '-old-effects.json')) as stream:
                    effects.append(json.load(stream))
            before, after = effects
            prior, current = before['complete'], after['complete']
            assert not prior or current, row['function']
            assert row['old_complete'] == row['new_complete'] == row['self_old'] == row['self_new'] == row['allowed'] == str(int(current))
            for effect in effects:
                effect.pop('complete')
                effect.pop('unresolved')
            storage = after.pop('record_choice_storage', {})
            assert before == after, ('original source graph changed', row['function'])
            before_count += prior
            after_count += current
            bindings += len(storage)
            rows.append(dict(kind='original_record_choice_self_comparison', item=row['function'], count=int(current),
                detail='before_complete=' + str(int(prior)) + '; accessed_choice_layouts=' + str(len(storage)) +
                       '; unchanged source self-comparison only; no admission/link credit'))
        rows.extend(dict(kind='original_record_choice_self_comparison', item=name, count=count) for name, count in [
            ('functions', len(cohort)), ('complete_before', before_count), ('complete_after', after_count),
            ('newly_complete', after_count - before_count), ('accessed_choice_layout_bindings', bindings)])
    if config.get('width_migration'):
        record = config['width_migration']
        count, widths = check_width_migration(Path(record['old']), Path(record['new']))
        rows.append(dict(kind='migration', item='retained_source_rows', count=count,
                         detail='all earlier cells identical; scalar write widths appended'))
        rows.append(dict(kind='migration', item='scalar_writes_with_width', count=widths))
    if config.get('byte_contract_cohort'):
        controls = Path(config['byte_contract_cohort'])
        with controls.open() as stream:
            cohort = [row for row in csv.DictReader(stream) if row.get('function')]
        assert cohort and all(row['passed'] == '1' and row['kvm_runs'] == '0' and
                              row['self_allowed'] == row['complete'] for row in cohort)
        before = sum(int(row['baseline_complete']) for row in cohort)
        after = sum(int(row['complete']) for row in cohort)
        assert all(int(row['baseline_complete']) <= int(row['complete']) for row in cohort)
        for row in cohort:
            with opened(controls.parent / (row['case'] + '.json')) as stream:
                effect = json.load(stream)
            assert effect['complete'] == bool(int(row['complete']))
            operations = sum(event['kind'] == 'byte_operation' for definition in effect['definitions'].values()
                             for block in definition['blocks'] for event in block['events'])
            rows.append(dict(kind='source_contract_cohort', item=row['function'], count=row['complete'],
                detail='baseline_complete=' + row['baseline_complete'] + '; byte_operations=' + str(operations) +
                       '; unresolved=' + '|'.join(effect['unresolved']) +
                       '; self-comparison only; no admission/link credit'))
        rows.extend(dict(kind='source_contract_cohort', item=name, count=count) for name, count in
                    [('selected_original_leaves', len(cohort)), ('complete_before', before),
                     ('complete_after', after), ('newly_complete', after - before)])
    if config.get('byte_storage_migration'):
        controls = Path(config['byte_storage_migration'])
        checked = removed = reclassified = 0
        with controls.open() as stream:
            cohort = [row for row in csv.DictReader(stream) if row.get('function')]
        for row in cohort:
            effects = []
            for suffix in ('-baseline.json', '.json'):
                with opened(controls.parent / (row['case'] + suffix)) as stream:
                    effects.append(json.load(stream))
            before, after = effects
            old_errors, new_errors = [set(effect.pop('unresolved')) for effect in effects]
            for effect in effects:
                effect.pop('complete')
            assert before == after, ('storage lookup changed source contract events', row['function'])
            dropped, added = old_errors - new_errors, new_errors - old_errors
            assert dropped <= {'unresolved_shared_byte_extent'}, row['function']
            assert not added or (dropped == {'unresolved_shared_byte_extent'} and
                                 added == {'memory_without_source_storage'}), row['function']
            checked += 1
            removed += bool(dropped and not added)
            reclassified += bool(added)
        assert checked
        rows.extend([dict(kind='migration', item='unchanged_original_source_contracts', count=checked,
                          detail='all events, layouts, CFG, calls and protocol comparisons exactly equal'),
                     dict(kind='migration', item='resolved_wrapper_byte_extents', count=removed,
                          detail='only unresolved_shared_byte_extent may disappear; remaining unknowns retained'),
                     dict(kind='migration', item='reclassified_missing_storage', count=reclassified,
                          detail='wrapper resolves to absent storage; still unresolved and refused')])
    if config.get('source_storage_migration') or config.get('loaded_storage_migration') or config.get('choice_storage_migration'):
        record = config.get('choice_storage_migration') or config.get('loaded_storage_migration') or config['source_storage_migration']
        removed, added, complete = collections.Counter(), collections.Counter(), collections.Counter()
        layouts = versions = retained = 0
        with Path(record['pairs']).open() as stream:
            pairs = list(csv.DictReader(stream))
        for pair in pairs:
            for version in ('old', 'new'):
                effects = []
                for side in ('before', 'after'):
                    with opened(Path(record[side]) / (pair['index'] + '-' + version + '-effects.json')) as stream:
                        effect = json.load(stream)
                    effects.append(effect)
                    complete[side] += bool(effect['complete'])
                before_effect, after_effect = effects
                if config.get('loaded_storage_migration') or config.get('choice_storage_migration'):
                    before_shape, after_shape = [dict(effect) for effect in effects]
                    for shape in (before_shape, after_shape):
                        shape.pop('complete')
                        shape.pop('unresolved')
                    key = 'record_choice_storage' if config.get('choice_storage_migration') else 'loaded_record_storage'
                    assert key not in before_shape
                    storage = after_shape.pop(key, {})
                    assert before_shape == after_shape, ('existing source effects changed', pair['index'], version)
                    assert set(before_effect['unresolved']) - set(after_effect['unresolved']) <= {'unresolved_shared_memory_base'}
                    assert set(after_effect['unresolved']) - set(before_effect['unresolved']) <= {
                        'unresolved_shared_byte_extent', 'union_or_negative_storage_access'}
                    retained += 1
                    layouts += len(storage)
                    versions += bool(storage)
                removed.update(set(before_effect['unresolved']) - set(after_effect['unresolved']))
                added.update(set(after_effect['unresolved']) - set(before_effect['unresolved']))
        rows.extend(dict(kind='source_storage_migration', item=side + '_complete_version_reports', count=count)
                    for side, count in sorted(complete.items()))
        rows.extend(dict(kind='source_error_removed', item=reason, count=count,
                         detail='source-version reports; remaining errors still refuse')
                    for reason, count in sorted(removed.items()))
        rows.extend(dict(kind='source_error_added', item=reason, count=count,
                         detail='explicit unresolved local source, union or extent obligation')
                    for reason, count in sorted(added.items()))
        if config.get('loaded_storage_migration') or config.get('choice_storage_migration'):
            kind = 'choice_storage_migration' if config.get('choice_storage_migration') else 'loaded_storage_migration'
            rows.extend(dict(kind=kind, item=name, count=count) for name, count in [
                ('unchanged_source_version_events_and_signatures', retained),
                ('source_versions_with_record_choice_layouts' if config.get('choice_storage_migration') else 'source_versions_with_loaded_record_layouts', versions),
                ('record_choice_layout_bindings' if config.get('choice_storage_migration') else 'loaded_record_layout_bindings', layouts)])
    for record in config.get('identical_outputs', []):
        assert same(Path(record['old']), Path(record['new'])), record['name']
        rows.append(dict(kind='migration', item=record['name'], count=1,
                         detail='byte-identical shared output: ' + record['new']))
        unchanged += 1
    for suffix in (('scalar', 'sites', 'pointers', 'nulls', 'hints', 'hints.writers.tsv',
                   'hints.writers.tsv.fields.tsv', 'hints.writers.tsv.effects.tsv',
                   'hints.writers.tsv.unknown.tsv', 'hints.writers.tsv.arguments.tsv') if config.get('baseline') else ()):
        assert same(Path(config['baseline']) / ('image.' + suffix), Path(config['tables']) / ('fields.' + suffix)), suffix
        rows.append(dict(kind='migration', item=suffix, count=1, detail='byte-identical to prior shared field analysis'))
        unchanged += 1
    total = 0
    for suite in config['suites']:
        path = Path(suite['path'])
        if suite['format'] == 'json_list':
            controls = json.loads(path.read_text())
        else:
            with path.open() as stream:
                controls = list(csv.DictReader(stream))
            if suite['format'] == 'host_control':
                controls = [r for r in controls if r.get('kind') == 'host_control']
                assert all(r['expected'] == r['actual'] for r in controls)
            elif suite['format'] in ('passed', 'passed_source_cohort', 'read_bindings', 'global_storage'):
                if suite['format'] == 'passed_source_cohort':
                    controls = [row for row in controls if row.get('function')]
                assert all(r['passed'] == '1' and r['kvm_runs'] == '0' for r in controls)
                for r in controls:
                    if r.get('before_allowed') in ('0','1') and (r['before_allowed']!=r.get('allowed') or r.get('before_checkable')!=r.get('checkable')):
                        rows.append(dict(kind='control_delta',item=r['case'],count=r['allowed'],
                            detail='allowed='+r['before_allowed']+'->'+r['allowed']+'; checkable='+r['before_checkable']+'->'+r['checkable']))
                if suite['format'] in ('read_bindings', 'global_storage'):
                    kind = 'read_binding_control' if suite['format'] == 'read_bindings' else 'global_storage_control'
                    for r in controls:
                        rows.append(dict(kind=kind, item=r['case'], count=r['allowed'],
                            detail='before_allowed=' + r['before_allowed'] + '; source_complete=' + r['complete'] +
                                   '; reason=' + r['reason'] + '; source/RT comparison only'))
                    item = ('formerly_accepted_rewirings_refused' if suite['format'] == 'read_bindings'
                            else 'formerly_accepted_changes_refused')
                    rows.append(dict(kind=kind, item=item,
                                     count=sum(r['before_allowed'] == '1' and r['allowed'] == '0' for r in controls)))
            elif suite['format'] == 'address_graph':
                assert all(r['complete'] == r['self_allowed'] and r['kvm_runs'] == '0' for r in controls)
                for r in controls:
                    rows.append(dict(kind='address_graph_case', item=r['case'], count=r['allowed'],
                                     detail='source_complete=' + r['complete'] + '; self_allowed=' +
                                     r['self_allowed'] + '; reason=' + r['reason']))
            elif suite['format'] == 'source_replay':
                assert all(r['self_old'] == r['old_complete'] and r['self_new'] == r['new_complete'] and
                           r['kvm_runs'] == '0' for r in controls)
                for r in controls:
                    rows.append(dict(kind='source_pair', item=r['function'] + ':' + r['commit'], count=r['allowed'],
                                     detail='source_complete=' + r['old_complete'] + '/' + r['new_complete'] +
                                     '; self_allowed=' + r['self_old'] + '/' + r['self_new'] + '; reason=' +
                                     r['reason'] + '; prior_reason=' + r['reference_reason']))
                rows.extend([dict(kind='source_replay', item='complete_pairs',
                                  count=sum(r['old_complete'] == r['new_complete'] == '1' for r in controls)),
                             dict(kind='source_replay', item='accepted_pairs', count=sum(int(r['allowed']) for r in controls)),
                             dict(kind='source_replay', item='unresolved_pairs',
                                  count=sum(r['reason'] == 'unresolved_source_effects' for r in controls))])
            elif suite['format'] == 'effect_contract':
                assert all(r['expected'] == r['tool'] and r['host'] in ('', r['tool']) and r['kvm_runs'] == '0' for r in controls)
                for r in controls:
                    rows.append(dict(kind='contract_case', item=r['case'], count=r['tool'],
                                     detail='expected=' + r['expected'] + '; host=' + r['host'] +
                                     '; checked_writes=' + r['checked_write_ranges'] +
                                     '; extension_used=' + r['extension_used'] + '; compared=' + r['compared']))
                    if r.get('guarded_update'):
                        rows[-1]['detail'] += '; guarded_update=' + r['guarded_update']
                    if r.get('commit'):
                        rows[-1]['detail'] += ('; upstream=' + r['commit'] + '; function=' + r['source_function'] +
                                               '; baseline_allowed=' + r['baseline_allowed'] +
                                               '; source_complete=' + r['old_complete'] + '/' + r['new_complete'])
                        if 'self_old' in r:
                            assert r['self_old'] == r['old_complete'] and r['self_new'] == r['new_complete']
                            rows[-1]['detail'] += ('; self_allowed=' + r['self_old'] + '/' + r['self_new'] +
                                                   '; reason=' + r['reason'])
                rows.append(dict(kind='controls', item='RT_host_preflights', count=sum(r['host'] != '' for r in controls)))
                if any(r.get('guarded_update') for r in controls):
                    rows.append(dict(kind='controls', item='guarded_update_containments',
                                     count=sum(r.get('guarded_update') == '1' for r in controls)))
                if any('self_old' in r for r in controls):
                    rows.append(dict(kind='controls', item='RT_host_self_preflights',
                                     count=2 * sum('self_old' in r for r in controls)))
        assert len(controls) == suite['expected'], suite['name']
        rows.append(dict(kind='controls', item=suite['name'], count=len(controls), detail=str(path)))
        total += len(controls)
    for name in config.get('retired', []):
        assert not Path(name).exists(), name
        rows.append(dict(kind='retired_private_code', item=name, count=1, detail='shared image.py/field_writes.cpp/test_image.py replace this implementation'))
    for reuse in config.get('reuse', []):
        rows.append(dict(kind='shared_or_historical_source', item=reuse['source'], count=1, detail=reuse['status']))
    rows.append(dict(kind='delivered', item='new_KVM_runs', count=0))
    a.out.mkdir(parents=True, exist_ok=True)
    target = a.out / 'results.csv'
    with target.open('w') as stream:
        table = csv.DictWriter(stream, fieldnames=['kind', 'item', 'count', 'associated_functions',
                                                   'verified_gain', 'linked_gain', 'detail'], lineterminator='\n')
        table.writeheader()
        table.writerows(rows)
    assert target.stat().st_size <= 1_000_000
    print(json.dumps(dict(controls=total, unchanged_outputs=unchanged, retired_private_files=len(config.get('retired', [])),
                          csv_bytes=target.stat().st_size, kvm_runs=0)))


if __name__ == '__main__':
    main()
