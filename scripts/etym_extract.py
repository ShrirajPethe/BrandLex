#!/usr/bin/env python3
"""Stream the Wiktionary (kaikki.org) English JSONL and keep compact per-word
etymology / POS / morphology facts for a target word set.

Source: data/kaikki/kaikki-English.jsonl  (Wiktionary, CC BY-SA 4.0 + GFDL; attribution required)
Targets: brand tokens, dictionary lexicon words, generated dictionary candidates.
Output: data/processed/etymology.jsonl.gz-free CSV: data/processed/etymology.csv
"""
import argparse, csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BK = ROOT / "legacy" / "brandkit" / "data" / "processed"

LANG_FAMILY = {  # Wiktionary language code -> coarse origin group
    "la": "Latin", "LL.": "Latin", "VL.": "Latin", "ML.": "Latin", "NL.": "Latin", "itc-pro": "Latin",
    "grc": "Greek", "el": "Greek", "gkm": "Greek",
    "fr": "French", "frm": "French", "fro": "French", "xno": "French", "roa-oca": "French",
    "ang": "Old English", "enm": "Middle English", "en": "English",
    "gem-pro": "Germanic", "non": "Norse", "got": "Germanic", "goh": "German", "gmh": "German", "de": "German",
    "nl": "Dutch", "dum": "Dutch", "odt": "Dutch", "fy": "Dutch", "nds": "German", "yi": "German",
    "it": "Italian", "es": "Spanish", "pt": "Spanish", "ca": "Spanish", "osp": "Spanish",
    "ine-pro": "Proto-Indo-European",
    "ar": "Arabic", "he": "Semitic", "hbo": "Semitic", "akk": "Semitic", "arc": "Semitic",
    "sa": "Indic", "hi": "Indic", "pra": "Indic", "ur": "Indic", "bn": "Indic", "ta": "Dravidian",
    "zh": "East Asian", "ja": "East Asian", "ko": "East Asian", "yue": "East Asian",
    "ru": "Slavic", "pl": "Slavic", "cs": "Slavic", "sla-pro": "Slavic",
    "fa": "Persian", "ota": "Turkic", "tr": "Turkic", "sga": "Celtic", "ga": "Celtic", "cy": "Celtic",
    "gd": "Celtic", "gmw-pro": "Germanic", "sv": "Norse", "da": "Norse", "no": "Norse", "is": "Norse",
    "fi": "Uralic", "hu": "Uralic", "haw": "Austronesian", "mi": "Austronesian", "id": "Austronesian",
    "ms": "Austronesian", "tl": "Austronesian", "sw": "African", "nci": "Indigenous American",
    "qu": "Indigenous American", "arn": "Indigenous American", "ay": "Indigenous American",
}
KINDS = {"inh": "inherited", "bor": "borrowed", "lbor": "learned-borrowing", "der": "derived", "cog": "cognate",
         "af": "affix", "affix": "affix", "suf": "suffix", "pre": "prefix", "com": "compound", "compound": "compound",
         "bl": "blend", "blend": "blend", "clipping": "clipping", "back-formation": "back-formation",
         "onom": "onomatopoeic", "onomatopoeic": "onomatopoeic", "m": None, "ng": None, "doublet": "doublet",
         "calque": "calque", "pcal": "calque", "cal": "calque", "abbrev": "abbreviation", "acronym": "acronym",
         "initialism": "initialism", "named-after": "eponym", "eponym": "eponym", "surf": "surface-analysis",
         "univerbation": "compound", "pseudo-loan": "pseudo-loan", "blend of": "blend"}


def fam(code):
    if not code:
        return None
    if code in LANG_FAMILY:
        return LANG_FAMILY[code]
    base = code.split("-")[0]
    return LANG_FAMILY.get(base, "Other:" + code)


def load_targets(extra):
    t = set()
    lex = BK / "lexicon.csv"
    if lex.exists():
        with lex.open(encoding="utf-8") as f:
            t.update(r["word"].lower() for r in csv.DictReader(f))
    br = BK / "brand_names.csv"
    if br.exists():
        with br.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                for k in ("token", "key"):
                    if r.get(k):
                        t.add(r[k].lower())
    for p in extra:
        with open(p, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                t.add(r["name"].lower())
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(ROOT / "data/kaikki/kaikki-English.jsonl"))
    ap.add_argument("--out", default=str(BK / "etymology.csv"))
    ap.add_argument("--extra", nargs="*", default=[str(ROOT / "outputs/run/candidates.csv")])
    a = ap.parse_args()
    targets = load_targets([p for p in a.extra if Path(p).exists()])
    print(f"targets: {len(targets):,}", file=sys.stderr)
    agg = {}
    n = 0
    with open(a.src, encoding="utf-8") as f:
        for line in f:
            n += 1
            if '"word"' not in line[:60]:
                pass
            try:
                e = json.loads(line)
            except Exception:
                continue
            w = e.get("word", "")
            lw = w.lower()
            if lw not in targets or " " in w:
                continue
            d = agg.setdefault(lw, {"forms": set(), "pos": [], "n_senses": 0, "langs": [], "kinds": [], "etym": "",
                                    "proper": 0, "cats": set(), "form_of": 0, "cased": w != lw})
            d["forms"].add(w)
            pos = e.get("pos")
            if pos and pos not in d["pos"]:
                d["pos"].append(pos)
            if pos in ("name", "proper noun"):
                d["proper"] = 1
            senses = e.get("senses", [])
            d["n_senses"] += len(senses)
            if any("form_of" in s or "alt_of" in s for s in senses):
                d["form_of"] += 1
            for s in senses:
                for c in s.get("categories", []) or []:
                    nm = c.get("name") if isinstance(c, dict) else c
                    if nm and ("English terms derived" in nm or "English terms borrowed" in nm
                               or "English terms inherited" in nm or "English words" in nm
                               or "English eponyms" in nm or "English blends" in nm or "English clippings" in nm
                               or "English back-formations" in nm or "English onomatopoeias" in nm
                               or "English coinages" in nm or "English trademarks" in nm
                               or "English genericized" in nm or "English terms prefixed" in nm
                               or "English terms suffixed" in nm or "English compound" in nm):
                        d["cats"].add(nm)
            et = e.get("etymology_text") or ""
            if len(et) > len(d["etym"]):
                d["etym"] = et
            for t in e.get("etymology_templates", []) or []:
                nm = t.get("name")
                args = t.get("args", {}) or {}
                k = KINDS.get(nm)
                if k:
                    d["kinds"].append(k)
                if nm in ("inh", "bor", "lbor", "der", "cal", "pcal", "calque", "slbor", "obor"):
                    src = args.get("2") or args.get("3")
                    if src:
                        d["langs"].append(src)
    print(f"scanned {n:,} lines, matched {len(agg):,} words", file=sys.stderr)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["word", "pos_all", "n_pos", "n_senses", "origin_langs", "origin_families", "first_hop_family",
                     "deep_family", "etym_kinds", "wikt_categories", "is_proper", "is_form_of_only", "capitalised_only",
                     "etymology_text"])
        for w, d in sorted(agg.items()):
            langs = list(dict.fromkeys(d["langs"]))
            fams = list(dict.fromkeys(fam(c) for c in langs if fam(c)))
            wr.writerow([w, "|".join(d["pos"]), len(d["pos"]), d["n_senses"], "|".join(langs), "|".join(fams),
                         fams[0] if fams else "", fams[-1] if fams else "",
                         "|".join(dict.fromkeys(d["kinds"])), "|".join(sorted(d["cats"]))[:400], d["proper"],
                         int(d["form_of"] == len(d["pos"]) and d["form_of"] > 0), int(d["cased"] and w not in d["forms"]),
                         d["etym"][:500].replace("\n", " ")])
    print(f"wrote {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
