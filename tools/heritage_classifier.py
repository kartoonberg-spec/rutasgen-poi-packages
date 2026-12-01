"""Conservative heritage classification; every result still requires review."""
import re
import unicodedata


def norm(value):
    return " ".join("".join(c for c in unicodedata.normalize("NFKD", value or "")
                            if not unicodedata.combining(c)).casefold().split())


# Name rules only describe the object itself, not arbitrary words in a name.
NAME_RULES = (
    ("megalitos", r"(?:dolmen(?:es)?|menhir(?:es)?|megalit\w+)\b"),
    ("arte_rupestre", r"(?:arte rupestre|pinturas? rupestres?|grabados? rupestres?)\b"),
    ("ruinas_romanas", r"(?:ruinas romanas|villa romana|termas romanas|teatro romano)\b"),
    ("torres", r"(?:torre de vigilancia|torre vigia|torre de defensa|torre defensiva|torre de guaita)\b"),
    ("refugios_historicos", r"(?:refugio antiaereo|refugio de guerra|refugi antiaeri)\b"),
    ("poblados_abandonados", r"(?:poblado abandonado|pueblo abandonado|despoblado|despoblat)\b"),
    ("acueductos", r"(?:acueducto|aqueducto|aqueducte)\b"),
    ("molinos", r"(?:molino|moli|moinho)\b"),
    ("ermitas", r"(?:ermita|ermitage)\b"),
    ("castillos", r"(?:castillo|castell|castelo|fortaleza|fortalesa)\b"),
)


def classify(kind, name, source):
    k, n = norm(kind), norm(name)
    if not n or re.search(r"\b(?:entorno de proteccion|entorn de proteccio)\b", n):
        return None
    if source == "ign":
        if k == "fortaleza/castillo":
            return "castillos"
        if k == "acueducto":
            return "acueductos"
        if k not in {"monumento", "restos arqueologicos", "conjunto historico", "otros cultura-ocio"}:
            return None
        archaeological = k == "restos arqueologicos"
        permitted = {"megalitos", "arte_rupestre", "ruinas_romanas", "poblados_abandonados"} if archaeological else None
    elif source == "gva":
        parts = set(k.split(" - "))
        if "trincheras" in parts or "almazaras" in parts:
            return None
        for types, category in (
            ({"castillos", "fuertes"}, "castillos"),
            ({"torres defensivas"}, "torres"),
            ({"refugios de guerra"}, "refugios_historicos"),
            ({"ermitas"}, "ermitas"),
            ({"molinos", "molinos hidraulicos", "molinos de viento"}, "molinos"),
            ({"acueductos"}, "acueductos"),
        ):
            if parts & types:
                return category
        archaeological = "yacimientos arqueologicos" in parts
        if archaeological:
            permitted = {"megalitos", "arte_rupestre", "ruinas_romanas", "poblados_abandonados"}
        elif "fortificaciones" in parts:
            permitted = {"castillos", "torres"}
        elif "asentamientos" in parts:
            permitted = {"poblados_abandonados"}
        elif not k:
            permitted = None
        else:
            return None
    else:
        raise ValueError("Unsupported heritage source: " + source)

    # A dedication, street name or cross mentioning a castle is not a castle.
    label = re.sub(r"^(?:el|la|los|las|o|a|os|as|els|les)\s+|^l['’]", "", n)
    for category, pattern in NAME_RULES:
        if (permitted is None or category in permitted) and re.match(pattern, label):
            return category
    return "yacimientos" if archaeological else None
