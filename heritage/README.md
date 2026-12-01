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
