"""Real brand / company names: load, normalise to the core name, classify the name type."""
import json
import re
import unicodedata

import pandas as pd

from . import RAW

# Legal-form and listing words that are never part of the brand itself.
LEGAL = {"inc", "incorporated", "corp", "corporation", "co", "company", "companies", "ltd", "limited", "llc",
         "plc", "ag", "sa", "nv", "se", "lp", "llp", "pbc", "gmbh", "bv", "spa", "holdings", "holding", "group",
         "the", "trust", "bancorp", "bancshares", "na", "ab", "asa", "oyj", "kk"}
# Generic category words that founders bolt on ("Scale AI", "Mercury Systems").
GENERIC = {"ai", "labs", "lab", "hq", "health", "healthcare", "bio", "biosciences", "biotherapeutics",
           "therapeutics", "pharmaceuticals", "pharma", "medical", "technologies", "technology", "tech",
           "robotics", "software", "systems", "security", "capital", "financial", "finance", "energy", "data",
           "cloud", "app", "apps", "network", "networks", "studio", "studios", "analytics", "solutions",
           "services", "ventures", "games", "media", "interactive", "space", "aerospace", "motors", "brands",
           "international", "global", "industries", "enterprises", "resources", "partners", "bank", "realty",
           "properties", "communications", "entertainment", "foods", "restaurants", "stores", "worldwide",
           "io", "com", "hq", "inc", "usa", "america", "devices", "dynamics", "robots", "platforms"}
LISTING_CUT = re.compile(r"\s+(common stock|class [a-z]\b|ordinary shares|american depositary|depositary|series [a-z]\b"
                         r"|subordinate voting|common shares|\(the\)|- class).*$", re.I)
SKIP_LISTING = re.compile(r"\b(warrants?|rights?|units?|preferred|notes|debentures|etf|fund|acquisition corp"
                          r"|acquisition company|capital trust|depositary shares representing)\b", re.I)


def ascii_fold(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


def load_sources():
    """(source, raw_name) rows from every brand corpus in data/raw."""
    rows = [("simple_icons", x["title"]) for x in json.loads((RAW / "simple-icons.json").read_text())]
    yc = json.loads((RAW / "yc_all.json").read_text())
    rows += [("yc", x["name"]) for x in yc]
    rows += [("sp500", s) for s in pd.read_csv(RAW / "sp500.csv")["Security"]]
    rows += [("fortune500", s) for s in pd.read_csv(RAW / "fortune500_2019.csv")["company"]]
    for ex in ("nasdaq", "nyse", "amex"):
        for x in json.loads((RAW / f"us_{ex}.json").read_text()):
            if not SKIP_LISTING.search(x["name"]):
                rows += [("us_listed", LISTING_CUT.sub("", x["name"]))]
    return pd.DataFrame(rows, columns=["source", "raw"])


def core_tokens(raw):
    """Strip legal forms, listing text, domain endings and generic category words."""
    s = ascii_fold(str(raw))
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"\.(com|ai|io|co|app|so|xyz|dev|net|org|me|ly|gg|tv)\b", " ", s, flags=re.I)
    s = s.replace("'", "").replace("\u2019", "")
    s = re.sub(r"[,&/+:!?.]", " ", s)
    toks = [t for t in re.split(r"\s+", s.strip()) if t]
    while toks and toks[0].lower() == "the":
        toks = toks[1:]
    changed = True
    while changed and len(toks) > 1:
        changed = False
        if toks[-1].lower().strip("-") in LEGAL | GENERIC:
            toks = toks[:-1]
            changed = True
    return toks


def camel_parts(tok):
    return re.findall(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+", tok)


def classify(orig, common_fn, surnames, firstnames, zipf_fn, segment_fn):
    """Name type of one single-token brand name.

    initialism | dictionary | compound | person_name | coined  (coined = fanciful,
    blends, respellings, foreign words)
    """
    t = orig.lower()
    letters = orig.replace("-", "")
    if (letters.isupper() and len(letters) <= 3) or not re.search(r"[aeiouy]", t) or \
            (letters.isupper() and re.search(r"[^aeiouy]{3,}", t)):
        return "initialism"
    if "-" in orig:  # Coca-Cola, Hewlett-Packard ...
        parts = [p.lower() for p in orig.split("-") if p]
        if all(common_fn(p) or zipf_fn(p) >= 3.0 for p in parts):
            return "compound"
        return "coined"
    if common_fn(t):
        return "dictionary"
    parts = camel_parts(orig)
    if len(parts) >= 2 and all(zipf_fn(p.lower()) >= 3.0 for p in parts):
        return "compound"
    seg = segment_fn(t)
    if 2 <= len(seg) <= 3 and all(len(s) >= 2 and common_fn(s) and zipf_fn(s) >= 3.0 for s in seg):
        return "compound"
    for i in range(3, len(t) - 2):  # closed compounds the segmenter keeps whole (whitespace)
        a, b = t[:i], t[i:]
        if zipf_fn(a) >= 3.5 and zipf_fn(b) >= 3.5 and common_fn(a) and common_fn(b):
            return "compound"
    if t in surnames or t in firstnames:
        return "person_name"
    return "coined"


def build_brand_table(common_fn, surnames, firstnames, df=None):
    """One row per (source, name): core name, single-token flag, name type.

    `df` may be any DataFrame with columns source, raw (defaults to all brand corpora).
    """
    import wordsegment
    from wordfreq import zipf_frequency

    wordsegment.load()
    df = load_sources() if df is None else df.copy()
    toks = df["raw"].map(core_tokens)
    df["n_words"] = toks.map(len)
    df["core"] = toks.map(lambda t: " ".join(t))
    single = df["n_words"] == 1
    df["token"] = ""
    df.loc[single, "token"] = df.loc[single, "core"]
    df["key"] = df["token"].str.replace("-", "", regex=False).str.lower()
    zf = lambda w: zipf_frequency(w, "en")
    types = {}

    def typ(row):
        if row.n_words == 0:
            return "empty"
        if row.n_words > 1:
            return "multiword"
        tok = row.token
        if re.search(r"\d", tok):
            return "alphanumeric"
        if not re.fullmatch(r"[A-Za-z-]+", tok):
            return "other"
        if tok not in types:
            types[tok] = classify(tok, common_fn, surnames, firstnames, zf, wordsegment.segment)
        return types[tok]

    df["name_type"] = [typ(r) for r in df.itertuples()]
    return df[df["name_type"] != "empty"].reset_index(drop=True)
