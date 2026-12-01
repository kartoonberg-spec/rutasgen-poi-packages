"""Read-only heritage duplicate audit; never merges or publishes records."""
import argparse
import json
import math
import sqlite3
import re
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from heritage_classifier import norm

R = 6371008.8
RADIUS = 100.0
ARCH = {"yacimientos", "megalitos", "arte_rupestre", "ruinas_romanas"}
GENERIC = {"castillo", "castell", "fortaleza", "ermita", "molino", "moli",
           "torre", "yacimiento", "restos arqueologicos", "ruinas", "acueducto",
           "refugio", "dolmen", "menhir", "sin nombre", "desconocido"}

def label(s):
    return " ".join(re.findall(r"\w+", norm(s)))

def distance(a, b):
    p, q = map(math.radians, (a[3], b[3]))
    dp = q-p
    dl = math.radians(b[4]-a[4])
    h = math.sin(dp/2)**2 + math.cos(p)*math.cos(q)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(min(1.0, max(0.0,h))))

def cell(row):
    lat, lon = map(math.radians, row[3:5])
    return tuple(math.floor(v/RADIUS) for v in
                 (R*math.cos(lat)*math.cos(lon), R*math.cos(lat)*math.sin(lon), R*math.sin(lat)))

def compare(a,b,d):
    same = a[5] == b[5]
    compatible = same or (a[5] in ARCH and b[5] in ARCH)
    if not compatible:
        return None
    x,y = label(a[2]),label(b[2])
    named = bool(x and x == y and x not in GENERIC)
    if named and same and d <= 8:
        level = "strong"
    elif named and same and d <= 30:
        level = "probable"
    elif (named and d <= RADIUS) or d <= 30:
        level = "review"
    else:
        return None
    return {"a":a[0],"b":b[0],"distance_m":round(d,3),
            "level":level,"same_name":named,"same_category":same,
            "cross_source":a[1]!=b[1],"provisional_coordinates":"gva" in (a[1],b[1]),
            "decision":"review_only"}

def audit(rows):
    buckets=defaultdict(list)
    pairs=[]
    for a in sorted(rows,key=lambda r:r[0]):
        if not (math.isfinite(a[3]) and math.isfinite(a[4]) and
                -90<=a[3]<=90 and -180<=a[4]<=180):
            raise ValueError("Invalid coordinates for "+a[0])
        x,y,z=cell(a)
        for i in (-1,0,1):
            for j in (-1,0,1):
                for k in (-1,0,1):
                    for b in buckets[x+i,y+j,z+k]:
                        d=distance(a,b)
                        if d<=RADIUS:
                            match=compare(b,a,d)
                            if match is not None:
                                pairs.append(match)
        buckets[x,y,z].append(a)
    degrees=Counter(p[k] for p in pairs for k in ("a","b"))
    for p in pairs:
        p["multiple_matches"]=degrees[p["a"]]>1 or degrees[p["b"]]>1
    return {"candidate_count":len(rows),"pair_counts":dict(Counter(p["level"] for p in pairs)),
            "cross_source_pairs":sum(p["cross_source"] for p in pairs),
            "provisional_pairs":sum(p["provisional_coordinates"] for p in pairs),
            "records_with_matches":len(degrees),"pairs":pairs,"publishable":False}

def run(path):
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)) as db:
        metadata=dict(db.execute("SELECT key,value FROM metadata"))
        if metadata.get("format")!="rutasgen-heritage-staging-v1":
            raise ValueError("Unexpected staging format")
        rows=db.execute("SELECT id,source,name,latitude,longitude,category FROM candidates").fetchall()
    return audit(rows)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database")
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    result=run(args.database)
    with Path(args.output).open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)

if __name__=="__main__":
    main()
