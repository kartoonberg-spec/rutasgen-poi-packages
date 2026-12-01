# Heritage staging (experimental)

Run from the repository root with Python 3.12:

```sh
python -m unittest discover -s tools -p test_import_heritage.py -v
python tools/import_heritage.py --ign BTN_POI_Cultura_Ocio_ES.csv --ign BTN_POI_Construcciones_ES.csv --gva 22_IGPCV.csv --output heritage-stage.sqlite
```

The GVA adapter requires an explicitly verified CRS (`--gva-epsg`) and pyproj installed separately. Without that argument, eligible GVA rows are counted as pending CRS. This is a staging database, NOT the Android package format. Do not publish it. Every candidate requires review, including category, public access, archaeology sensitivity, provenance and licence. Name matches are heuristic; UNESCO needs an authoritative designation source. Cross-source/OSM deduplication and Android integration are not implemented. Do not commit raw inventories until redistribution terms are verified. No changes to the OSM release workflow.
