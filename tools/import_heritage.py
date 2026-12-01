"""Experimental heritage CSV importer. No Android or release writes."""
import argparse
import csv
import hashlib
import json
import math
import re
import sqlite3
import unicodedata
from collections import Counter
from pathlib import Path

def norm(value):
    return "".join(c for c in unicodedata.normalize("NFKD", value or "")
                   if not unicodedata.combining(c)).casefold().strip()

def classify(kind, name, source):
    k, n = norm(kind), norm(name)
    if source == "ign" and k not in {
        "monumento", "restos arqueologicos", "fortaleza/castillo",
        "muralla", "conjunto historico", "acueducto", "otros cultura-ocio"
    }:
        return None
    if "entorno de proteccion" in n:
        return None
    if re.search(r"\b(dolmen(?:es)?|menhir(?:es)?|megalit\w+)\b", n):
        return "megalitos"
    if re.search(r"\b(arte rupestre|pinturas? rupestres?|grabados? rupestres?)\b", n):
        return "arte_rupestre"
    if re.search(r"\b(ruinas romanas|villa romana|termas romanas|teatro romano)\b", n):
        return "ruinas_romanas"
    if re.search(r"\b(torre de vigilancia|torre vigia|torre de defensa|torre defensiva|atalaya)\b", n) or "torres defensivas" in k:
        return "torres"
    if "refugios de guerra" in k or re.search(r"\b(refugio antiaereo|refugio de guerra)\b", n):
        return "refugios_historicos"
    if re.search(r"\b(poblado abandonado|pueblo abandonado|despoblado|despoblat)\b", n):
        return "poblados_abandonados"
    if "acueducto" in k or re.search(r"\b(acueducto|aqueducte)\b", n):
        return "acueductos"
    if "molinos" in k or re.search(r"\b(molino|moli|molino de viento)\b", n):
        return "molinos"
    if "ermitas" in k or re.search(r"\b(ermita|ermitage)\b", n):
        return "ermitas"
    if k == "fortaleza/castillo" or "castillos" in k or "fortificaciones" in k and "trincheras" not in k or re.search(r"\b(castillo|castell|fortaleza)\b", n):
        return "castillos"
    if "arqueolog" in k:
        return "yacimientos"
    return None

def coordinates(row, source, transformer=None):
    if source == "ign":
        lat, lon = float(row["latitud"]), float(row["longitud"])
    else:
        if transformer is None:
            raise ValueError("GVA requires explicitly selected source CRS")
        m = re.fullmatch(r"POINT\s*\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)", row["WKT"])
        if not m:
            raise ValueError("Unsupported WKT")
        lon, lat = transformer.transform(float(m[1]), float(m[2]))
    if not (math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Invalid coordinates")
    return lat, lon

def run(inputs, output, gva_epsg=None):
    transformer = None
    if gva_epsg is not None:
        from pyproj import Transformer
        transformer = Transformer.from_crs(gva_epsg, 4326, always_xy=True)
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    tmp = output.with_suffix(output.suffix + ".tmp")
    if tmp.exists():
        raise FileExistsError(tmp)
    stats = {}
    try:
        with sqlite3.connect(tmp) as db:
            db.executescript("""
            CREATE TABLE candidates (
                id TEXT PRIMARY KEY, source TEXT NOT NULL, source_id TEXT NOT NULL,
                name TEXT NOT NULL, latitude REAL NOT NULL, longitude REAL NOT NULL,
                category TEXT NOT NULL, original_type TEXT NOT NULL, province TEXT,
                municipality TEXT, reference TEXT, status TEXT NOT NULL
            );
            CREATE INDEX candidates_location ON candidates(latitude, longitude);
            CREATE TABLE metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
            INSERT INTO metadata VALUES ('format','rutasgen-heritage-staging-v1');
            INSERT INTO metadata VALUES ('publishable','false');
            """)
            for source, path in inputs:
                path = Path(path)
                key = source + ":" + path.name
                if key in stats:
                    raise ValueError("Repeated input")
                counts = Counter()
                categories = Counter()
                with path.open(encoding="utf-8-sig", newline="") as stream:
                    reader = csv.DictReader(stream)
                    fields = ("id_ign","nombre","clase","latitud","longitud") if source == "ign" else ("id","denominacion","tipologia","WKT")
                    if not set(fields).issubset(reader.fieldnames or []):
                        raise ValueError("Invalid CSV headers: " + path.name)
                    for row in reader:
                        counts["total"] += 1
                        sid, name, kind = (str(row.get(f) or "").strip() for f in fields[:3])
                        category = classify(kind, name, source)
                        if category is None:
                            counts["excluded"] += 1
                            continue
                        if not sid or not name:
                            counts["missing_identity"] += 1
                            continue
                        if source == "gva" and transformer is None:
                            counts["pending_crs"] += 1
                            continue
                        try:
                            lat, lon = coordinates(row, source, transformer)
                        except (ValueError, TypeError, KeyError):
                            counts["invalid_coordinates"] += 1
                            continue
                        ref = row.get("bic") if source == "ign" else row.get("ficha")
                        municipality = row.get("municipio") if source == "ign" else row.get("noms_mun")
                        try:
                            db.execute("INSERT INTO candidates VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                                       (source + ":" + sid, source, sid, name, lat, lon, category,
                                        kind, row.get("provincia"), municipality, ref, "review"))
                        except sqlite3.IntegrityError:
                            counts["duplicate_source_id"] += 1
                            continue
                        counts["accepted"] += 1
                        categories[category] += 1
                with path.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                stats[key] = {"counts": dict(counts), "categories": dict(categories), "sha256": digest}
            db.execute("INSERT INTO metadata VALUES (?,?)", ("report", json.dumps(stats, ensure_ascii=False)))
            db.execute("INSERT INTO metadata VALUES (?,?)", ("gva_epsg", str(gva_epsg)))
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("SQLite integrity check failed")
        db.close()
        tmp.replace(output)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    return stats

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ign", action="append", default=[])
    parser.add_argument("--gva", action="append", default=[])
    parser.add_argument("--gva-epsg", type=int)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    inputs = [("ign", p) for p in args.ign] + [("gva", p) for p in args.gva]
    if not inputs:
        parser.error("Provide at least one source")
    print(json.dumps(run(inputs, args.output, args.gva_epsg), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
