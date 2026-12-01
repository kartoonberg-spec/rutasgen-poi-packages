# Heritage staging (experimental)

Run from the repository root with Python 3.12:

```sh
python -m unittest discover -s tools -p test_import_heritage.py -v
python tools/import_heritage.py --ign BTN_POI_Cultura_Ocio_ES.csv --ign BTN_POI_Construcciones_ES.csv --gva 22_IGPCV.csv --output heritage-stage.sqlite
```

The GVA adapter requires an explicitly verified CRS (`--gva-epsg`) and pyproj installed separately. Without that argument, eligible GVA rows are counted as pending CRS. This is a staging database, NOT the Android package format. Do not publish it. Every candidate requires review, including category, public access, archaeology sensitivity, provenance and licence. Name matches are heuristic; UNESCO needs an authoritative designation source. Cross-source/OSM deduplication and Android integration are not implemented. Do not commit raw inventories until redistribution terms are verified. No changes to the OSM release workflow.

## Initial real-data audit (classification rules reproduced locally)

81,418 source rows: 6,696 IGN candidates, 1,228 GVA candidates pending verified CRS, 73,494 initially excluded. Counts are not unique new discoveries. False positives include Monument a l'Alcalde Salvador Castell, Cruz de La Atalaya and Monumento al Molino. Improve type precedence and review name-only matches before publication. Full importer regression suite and cross-source matching still pending.

## Android icon backlog

Review existing icons before adding distinct assets for megaliths, rock art, abandoned settlements, historic mills, historic shelters, aqueducts, Roman ruins and watchtowers. UNESCO should be evaluated as an additional designation rather than a second discovery. Maintain map legibility, clustering, filters, legend and existing XP semantics; do not modify Android until data categories are validated. These are proposed tasks, not completed features.

## Conservative classifier validation (v2)

Code commit: b44a276. Official specific types take precedence, name rules match the beginning of the object label, and broad archaeological types retain their general category when a subtype is uncertain. Generic fortifications and unrelated GVA types are not automatically promoted to castles. Trincheras and almazaras remain outside the selected categories. This intentionally trades recall for precision: some genuine subtypes (e.g. necropolis megalitica and estacion de arte rupestre) fall back to archaeological sites; other legitimate complex-name records need manual review. UNESCO remains pending authoritative designation data.

The local Python heritage suite (six test methods, including 28 classification examples and an unknown-source regression, plus the original importer tests) passed. Local Git blob hashes matched the four repository source/test files. Actual staging run with all three CSVs and without a GVA CRS override:

| Input | Rows | Accepted for review | Excluded by rules | Pending CRS |
|---|---:|---:|---:|---:|
| IGN Cultura y ocio | 68251 | 6547 | 61704 | 0 |
| IGN Construcciones | 7815 | 121 | 7694 | 0 |
| GVA 22_IGPCV | 5352 | 0 | 4290 | 1062 |
| Total | 81418 | 6668 | 73688 | 1062 |

SQLite integrity_check returned ok; all 6668 stored rows have status=review, and publishable=false. No release, Android modifications, or raw data uploads. These are candidate records, not deduplicated discoveries. The next gate is to verify the GVA CRS against official metadata and then review the candidates and cross-reference OSM. Icon backlog remains pending.

## GVA coordinate audit (provisional, 2026-12-01)


Source CSV SHA-256: 7fdfa9977c79ee19d1cfc4c04d66062a842f052a08192519e201a990e5b0960b. All 5352 geometries are POINT and transform successfully using candidate EPSG:25830 to EPSG:4326 with always_xy=True. Bounds longitude -1.522402 to 0.514211, latitude 37.863168 to 40.731605; zero outside broad screening rectangle [-2,1] x [37.7,41]. Maximum forward/inverse round-trip discrepancy 2.8e-9 m (numerical consistency only, not positional accuracy). ICV official general cartography uses ETRS89 UTM zone 30, but exact BRL CSV CRS metadata/WFS capabilities could not be retrieved. Do NOT treat this as definitive CRS certification or municipal boundary validation.

Official dataset: https://dadesobertes.gva.es/es/dataset/inventario-general-del-patrimonio-cultural-valenciano-seccion-2-bienes-de-relevancia-local-brl
General cartography CRS corroboration: https://dadesobertes.gva.es/es/dataset/cartografia-oficial-de-la-comunitat-valenciana-a-escala-1-25-000-del-institut-cartografic-valen

Local experimental run with --gva-epsg 25830: 6668 IGN + 1062 GVA = 7730 candidates, all review; no invalid coordinates or duplicate source IDs reported among accepted candidates. SQLite integrity_check ok, publishable=false, six unit tests passed. No raw inventory or database uploaded. Keep GVA provisional until exact source CRS is independently verified. Cross-source/OSM deduplication, access/sensitivity review, licensing and Android icon work remain pending.

## Read-only duplicate audit v1

Run `python tools/audit_heritage_duplicates.py heritage-stage.sqlite --output duplicate-audit.json` (new output path required). This is an audit, not a merge. Spherical distance, 100 m spatial search; same specific normalized name and category <=8 m strong, <=30 m probable, <=100 m review; compatible categories within 30 m review. Different incompatible categories ignored. All decisions review_only; generic-name matches never strong, GVA pairs provisional, multiple matches flagged. No transitive merges. Exact-name heuristics may miss translated names or displaced geometries; generic-name list is not exhaustive. Thresholds are experimental, not validated precision estimates.

Local run on provisional V3 staging: 7730 records, 308 pairs (3 strong, 4 probable, 301 review), 307 distinct implicated records, 9 cross-source pairs, 90 pairs involving GVA, 212 pairs flagged multiple_matches. 16 local heritage unit tests passed (10 new). Input database SHA-256 unchanged: cfbff2fca31dd15e6c293e0063c3a74652828a459f48330be64489ab2d415654. No records merged or removed. No raw inventory or pair report published. OSM comparison remains pending; obtain actual Spain package and inspect its identity/geometry format first. CRS certification, public access, licences, icons and Android remain pending.

## Evidence gate: CRS and duplicate decisions (2026-12-01)

Official dataset catalogue https://datos.gob.es/es/catalogo/a10002983-inventario-general-del-patrimonio-cultural-valenciano-seccion-2-bienes-de-relevancia-local-brl links the exact BRL CSV and GPKG distributions. Field dictionary https://icvficherosweb.icv.gva.es/04/geonetwork/definicion_datos/22_igpcv_brl_mdatos.pdf does not declare the CRS. WFS capabilities and GeoNetwork metadata could not be retrieved; exact source CRS is NOT certified. Obtain the official GPKG and verify its gpkg_geometry_columns and gpkg_spatial_ref_sys, and compare matching identifiers/coordinates to the CSV before clearing the hold.

Recomputed the duplicate audit on the local staging database: identical to previous report; all 16 unit tests passed. Reviewed all seven strong/probable pairs against source names, municipalities and references. Distinct official references or possible component features prevent automatic merging; all 308 pair decisions remain unresolved. No automatic aliasing or deletion.

Local non-publishable decision gate: 6494 IGN candidates without flagged pairs eligible for OSM audit only; 174 IGN candidates held for unresolved pairs; 929 GVA held for unverified CRS only; 133 GVA held for both. Total 7730; 1236 held, zero deleted. The gate is an audit output, not an Android package or publication authorization. No raw inventory or decision IDs uploaded. Both requested evidence gates remain open. No Android or main changes.

## CRS evidence gate closed (2026-12-01)

User supplied 22_IGPCV.gpkg. Local read-only inspection: gpkg_contents and gpkg_geometry_columns declare BRL POINT EPSG:25830; gpkg_spatial_ref_sys declares ETRS89 / UTM zone 30N, metre, EPSG authority 25830. All 5352 geometry headers also declare 25830. SQLite integrity_check ok. Compared all CSV IDs and decoded GeoPackage WKB POINT coordinates: 5352 unique IDs in each, identical ID sets, 5352 exact XY matches, maximum difference 0 m. CSV SHA-256 7fdfa9977c79ee19d1cfc4c04d66062a842f052a08192519e201a990e5b0960b; GeoPackage SHA-256 0b05ea3163bb7c3d13796e9a3f2186bf6fd3dd3c1044e76574560130cf1128fe. This supersedes previous provisional CRS gate for this exact dataset, not positional accuracy, access or licence verification. Existing transformation EPSG:25830 to 4326 is correct. Prior decision gate had 6494 IGN + 929 GVA without flagged pairs = 7423 eligible for OSM audit only; 174 IGN + 133 GVA = 307 records remain held for unresolved duplicate pairs. Duplicate audit code still flags GVA as provisional and must be revised to consume verified evidence before further automated decisions. No merges or publication; no raw data uploaded.

## Evidence-bound alias resolution v1

Run `python tools/resolve_heritage_duplicates.py heritage-stage.sqlite --output resolution-v1.json`. The resolver accepts only the exact previously verified staging SHA-256, clears provisional CRS flags in its output only, and proposes three isolated cross-source aliases with public evidence: Castillo de Castalla, Acueducto Medieval/Ojival de Biar, and Refugio Antiaéreo Plaza Tetuán. IGN IDs selected as proposed canonical identities, original IDs retained. No actual merge, no XP implementation, no publication. Local execution yielded 3 proposed aliases, 305 pending pairs, 301 held records, 7426 eligible identities for OSM audit only (7730 - 301 - 3). The 16 existing tests passed; the new resolver was exercised on the actual snapshot, but dedicated regression tests remain pending. Input database SHA-256 unchanged. The original audit still marks GVA provisional; the evidence-bound resolver supersedes this only for the verified snapshot. Remaining cases require more evidence; do not infer identity from proximity or shared BIC alone.

## Resolver regression tests

Eight dedicated tests passed locally on Python 3.13 using temporary SQLite fixtures and the exact resolver/audit/classifier Git blobs. Command: `python -W error::ResourceWarning -m unittest discover -s tools -p test_resolve_heritage_duplicates.py -v`. Covers verified snapshot, changed snapshot, missing/ambiguous aliases, category and source conflicts, pending pairs, identity counts and unchanged input hash. Initial fixture connection warning fixed using contextlib.closing. Previous 16 tests not rerun in this step. No new real-data identity decisions; 305 pairs remain pending per last audit. Main and Android unchanged.

## Full remaining-pair triage (2026-12-01)

Reconstructed candidate records from the three local CSVs using the repository classifier rules and an independent spherical spatial search (SciPy cKDTree), reproducing 7730 candidates and 308 pairs. Reviewed the 305 remaining pairs by source names, references, municipalities and distances. Decisions: 205 preserve distinct catalogue entries (numbered components or differentiated features), 9 possible ensemble/component relationships, 17 additional alias candidates requiring documentary confirmation, 74 insufficient evidence. The three previous alias proposals remain unchanged. A local UTF-8 CSV contains all 308 pair decisions and reasons; not uploaded to the public repository. This is a conservative triage, NOT final physical identity verification, a merge, an XP decision, or a release. All 301 previously held records remain held until identity, positional accuracy and discovery-unit policy are validated. No records removed; no additional aliases enacted. Existing resolver unchanged; prior unit tests not rerun in this step. Source CSV SHA-256: GVA 7fdfa9977c79ee19d1cfc4c04d66062a842f052a08192519e201a990e5b0960b; IGN constructions 283278e8687b57e9e5e802d747cd5a390e8fcfefb8e581ccc1f5bd2f702467a4; IGN culture cab4a5de6f1a5f217f4abe07e343f265b79b02c8a2340f5a5bf4e75859c87d61. No main or Android changes.

## Discovery unit policy v2 — user-approved (2026-12-01)

A documented heritage ensemble earns one discovery and one XP reward, not one per member. Preserve original source IDs and catalogue entries. A duplicate/alias may share the same discovery unit, while different physical components of a confirmed ensemble remain separate catalogue entries. The plan's `unit_id` is the proposed future Android `discovery_unit_id`; it is not an implemented XP ledger. A nearby feature, a common BIC number or a shared coordinate alone is insufficient to identify an ensemble. Require explicit evidence, preserve stable keys, avoid transitive merges and withhold the entire unit if a conflicting pair has not been verified. Example documented ensembles: [Molinos de la Plana](https://macma.org/turismo/patrimonio/molins-de-vent-de-la-plana), [Pla de Petracos](https://arampi.cultura.gob.es/cuevas-abrigos/comunitat-valenciana/conjuntos-arte-rupestre-visitable/pla-de-petracos.html). In particular, 14 records of separately numbered Barranc de l'Infern ensembles have mapped points spanning less than 0.5 m, an apparent location ambiguity rather than proof of a shared visit point; retain their cross-unit conflicts outside the eligible set.

New code: `tools/build_discovery_plan.py` and `tools/test_build_discovery_plan.py`. The user can reproduce the plan with the privately delivered `RutasGen_resolucion_patrimonio_v2.zip` (audit snapshot of IDs/pairs, decisions with documentary references, final CSV, resulting JSON, code/tests and instructions; not uploaded to the public repository). CLI: `python tools/build_discovery_plan.py audit_snapshot.json decisions.json --output discovery_plan.json` (new output path). The snapshot must match the manifest SHA-256. The program applies explicit decisions; it does not independently certify the documentary evidence. Its output remains publishable=false.

Real-data result: all 308 flagged pairs have a disposition for this edition: 22 alias shared-reward pairs, 130 ensemble shared-reward pairs, 3 catalogued-distinct pairs and 153 excluded-unverified pairs. The last category is NOT factual resolution of physical identity. 62 declared units (42 ensembles, 20 aliases, including held units). 7730 source records conserved; 7584 eligible records representing 7472 discovery units for OSM audit only; 146 held records representing 136 held units; zero deletions. Earlier three alias proposals included. Do not equate pair counts with POI counts. Cases outside the eligible set can only be reconsidered with additional evidence; no automatically reactivated exclusions. This supersedes previous eligibility counts and is a first-edition operational gate, not a guarantee of exhaustive deduplication (out-of-radius matches and other evidence remain possible). All 11 new unit tests passed locally, plus actual dataset invariants (complete source coverage, every excluded pair held, consistent membership/hold state for each declared unit); private delivery independently reproduced byte-identically. Code/test Git blob hashes match the locally tested files: 113e7ac7102ce7d4ffb8b226fc98840f0503e1d0 and 8ae5889f38774f98e26009c5c5e9075aced20083. Previous tests were not rerun here.

Private snapshot SHA-256: 8554765aa2a622772625ce4a253e584aa15ebdd3c9dd9625b093938901b01bae; decision manifest SHA-256: 7cdec79efdb3a6d498fa2ba7a21a6871bf3874b73a9475614aad2937cd249da6. Original full audit SHA-256: 0c4f566f6591125e38234c5c234b74d9c2567b6b69a06f0ffb76f8be1814ac97. Source CSV/GPKG hashes were checked against the prior documentation. Preserve the private manifest and mapping for OSM comparison. Main, Android and published packages unchanged. Access and archaeological sensitivity review, licences, OSM matching, icons and package/Android integration remain pending. On Android, the XP ledger must enforce transactional uniqueness per user/discovery unit and retain previous awards and existing discovery semantics; never multiply the XP value by number of components.
