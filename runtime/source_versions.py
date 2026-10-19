"""Keep explicit source versions separate through dependency and entry selection."""
from collections import defaultdict


def provider_for(caller, candidates):
    version = caller.get('version', '')
    local = [row for row in candidates if row.get('version', '') == version]
    choices = local or [row for row in candidates if not row.get('version', '')]
    if len(choices) != 1:
        raise ValueError('ambiguous_provider' if choices else 'provider_version_unavailable')
    return choices[0]


def entry_catalog(prepared, rows):
    """Preserve every source instance, including refused same-name versions.

    Older single-version preparation receipts can be joined by their unique
    name. A same-name family needs its actual ID; directory names are not IDs.
    """
    by_id = {str(row['id']): row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError('duplicate source instance id')
    by_name = defaultdict(list)
    for row in rows:
        by_name[row['function']].append(row)
    catalog = []
    retained = set()
    for offer in prepared:
        if 'id' in offer:
            original = by_id[str(offer['id'])]
        else:
            choices = by_name[offer['function']]
            if len(choices) != 1:
                raise ValueError('same-name preparation needs source instance id')
            original = choices[0]
        if original['function'] != offer['function']:
            raise ValueError('prepared source instance has different function')
        item = dict(offer, id=original['id'])
        if 'version' in original:
            item['version'] = original['version']
        catalog.append(item)
        retained.add(str(original['id']))
    for row in rows:
        if str(row['id']) in retained:
            continue
        verdict = row.get('verdict', {})
        stage = row.get('stage', 'prepare')
        if stage == 'ready':
            stage = verdict.get('compiler_stage') or ('prepare' if verdict.get('admitted') else 'admission')
        reason = (row.get('diagnostic') or verdict.get('load_verifier_message') or
                  verdict.get('verifier_message') or verdict.get('diagnostic') or 'entry not prepared')
        item = dict(id=row['id'], function=row['function'], module=row.get('module', ''),
                    status='native', stage=stage, reason=reason.strip())
        if 'version' in row:
            item['version'] = row['version']
        catalog.append(item)
    return catalog


def split_catalog(catalog, exports=None):
    versions = sorted({row['version'] for row in catalog if row.get('version')}) or ['']
    families = defaultdict(list)
    for row in catalog:
        families[row['function']].append(row)
    result = []
    for version in versions:
        selected = []
        for name in sorted(set(exports) if exports is not None else families):
            try:
                selected.append(dict(provider_for(dict(version=version), families[name])))
            except ValueError as error:
                selected.append(dict(function=name, version=version, status='native',
                                     stage='version_selection', reason=str(error)))
        result.append((version, selected))
    return result
