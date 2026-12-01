"""Offline discovery-unit policy. No source deletion, no release, no XP writes."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(audit, manifest):
    ids = set(audit['rows'])
    pairs = {tuple(sorted((a, b))) for a, b, _ in audit['pairs']}
    if len(pairs) != len(audit['pairs']) or any(a == b or a not in ids or b not in ids for a, b in pairs):
        raise ValueError('Invalid audit pairs')
    membership = {i: 'poi:' + i for i in ids}
    declared = set()
    unit_details = {}
    for unit in manifest['units']:
        members = set(unit['members'])
        key = unit['id']
        if (len(members) < 2 or len(members) != len(unit['members']) or not members <= ids
                or members & declared or not key.startswith('heritage:') or key in unit_details
                or unit['kind'] not in ('alias', 'ensemble') or not unit['evidence']):
            raise ValueError('Invalid or overlapping declared unit: ' + key)
        declared |= members
        unit_details[key] = unit
        for i in members:
            membership[i] = key
    distinct = {}
    for entry in manifest['distinct_pairs']:
        key = tuple(sorted(entry['members']))
        if key not in pairs or key in distinct or not entry['evidence'] or membership[key[0]] == membership[key[1]]:
            raise ValueError('Invalid distinct pair')
        distinct[key] = entry['evidence']
    blocked = set()
    decisions = []
    for a, b in sorted(pairs):
        ua, ub = membership[a], membership[b]
        if ua == ub:
            state = 'shared_reward_' + unit_details[ua]['kind']
        elif (a, b) in distinct:
            state = 'distinct'
        else:
            state = 'excluded_unverified'
            blocked.update((ua, ub))
        decisions.append({'a': a, 'b': b, 'decision': state, 'unit_a': ua, 'unit_b': ub})
    eligible = set(membership.values()) - blocked
    result = {'source_records': len(ids), 'pair_count': len(pairs),
              'pair_counts': dict(Counter(p['decision'] for p in decisions)),
              'eligible_units_for_osm_audit': len(eligible),
              'held_units': len(blocked),
              'held_records': sum(u in blocked for u in membership.values()),
              'eligible_records': sum(u in eligible for u in membership.values()),
              'declared_units': len(unit_details), 'publishable': False,
              'membership': {i: {'unit_id': u, 'status': 'held' if u in blocked else 'osm_audit_only'}
                             for i, u in sorted(membership.items())},
              'pairs': decisions}
    return result


def run(audit_path, manifest_path):
    raw = Path(audit_path).read_bytes()
    manifest_raw = Path(manifest_path).read_bytes()
    manifest = json.loads(manifest_raw)
    audit_sha = hashlib.sha256(raw).hexdigest()
    if audit_sha != manifest['audit_sha256']:
        raise ValueError('Audit snapshot changed; revalidate decisions')
    result = build(json.loads(raw), manifest)
    result['audit_sha256'] = audit_sha
    result['manifest_sha256'] = hashlib.sha256(manifest_raw).hexdigest()
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audit'); parser.add_argument('manifest'); parser.add_argument('--output', required=True)
    args = parser.parse_args()
    result = run(args.audit, args.manifest)
    with Path(args.output).open('x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
