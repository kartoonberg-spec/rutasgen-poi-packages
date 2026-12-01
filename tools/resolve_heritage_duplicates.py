"""Evidence-bound identity decisions, no writes to the staging database."""
import argparse
import hashlib
import json
from pathlib import Path
from audit_heritage_duplicates import run

VERIFIED_SHA = 'cfbff2fca31dd15e6c293e0063c3a74652828a459f48330be64489ab2d415654'
ALIASES = {
    ('gva:5188', 'ign:120262417'): 'https://www.castalla.org/la-ciudad/monumentos/',
    ('gva:874', 'ign:179342808'): 'https://www.comunitatvalenciana.com/es/alacant-alicante/biar/monumentos/acueducto-medieval',
    ('gva:5102', 'ign:233149142'): 'https://mucc.castello.es/es/sedes/refugio-antiaereo/',
}

def resolve(path):
    with open(path, 'rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != VERIFIED_SHA:
            raise ValueError('Unverified staging snapshot; revalidate CRS and decisions')
    result = run(path)
    resolved, pending = [], []
    for p in result['pairs']:
        p['provisional_coordinates'] = False
        key = (p['a'], p['b'])
        if key in ALIASES and not p['multiple_matches'] and p['same_category'] and p['cross_source']:
            p.update(decision='alias_proposed', canonical_id=p['b'], evidence=ALIASES[key])
            resolved.append(p)
        else:
            pending.append(p)
    if len(resolved) != len(ALIASES):
        raise ValueError('Expected evidence pair missing or ambiguous')
    held = {p[k] for p in pending for k in ('a','b')}
    return {'snapshot_sha256': VERIFIED_SHA, 'crs_verified': True,
            'source_records': result['candidate_count'], 'proposed_aliases': resolved,
            'pending_pairs': pending, 'held_records': len(held),
            'eligible_identities_for_osm_audit': result['candidate_count']-len(held)-len(resolved),
            'publishable': False}

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database'); parser.add_argument('--output',required=True)
    args=parser.parse_args()
    result=resolve(args.database)
    with Path(args.output).open('x',encoding='utf-8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
