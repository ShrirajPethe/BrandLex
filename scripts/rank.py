#!/usr/bin/env python3
"""Rank BrandLex candidates: normalise, dedupe, score, diversify, write outputs.

Input CSV: column `name` (required); optional `family`, `sector`, `branch`, `seed_word`, `source`.

Scores are separate heuristic columns:
  linguistic_score   phonotactic/length/syllable/spelling heuristic on the name alone
  brand_resemblance  0-100 similarity to the nearest brand in the reference corpus (collision proxy)
  sector_fit         0-100 weak lexical proxy: similarity to the sector seed words (not semantic fit)
  rank_score         ordering value = 0.55*linguistic + 0.25*(100-brand_resemblance) + 0.20*sector_fit
                     minus penalties for pronounce risk and spelling ambiguity
Domain availability and trademark risk are NOT scored. Rows carry
domain_status='unchecked', trademark_status='unscreened', commercial_status='unvalidated'.

Brand reference corpus: distinct nearest_brand values and used_by_real_company names found in
legacy/brandkit/out/*.csv. The full corpus (legacy/brandkit/data/raw) is not bundled, so this is a proxy.

Standard library only. Uses rapidfuzz for brand similarity if importable, else difflib.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

try:
    from rapidfuzz import fuzz as rf_fuzz
    from rapidfuzz import process as rf_process
except ImportError:
    rf_fuzz = rf_process = None

ROOT = Path(__file__).resolve().parents[1]
BRAND_DIR = ROOT / "legacy/brandkit/out"
DEFAULT_IN = ROOT / "outputs/run/candidates.csv"
DEFAULT_OUT = ROOT / "outputs/run"
DEFAULT_CFG = ROOT / "config/discovery.json"
FAMILIES = ["dictionary", "affix", "coined", "blend", "compound"]
VOWELS = "aeiouy"
TRUE = {"1", "1.0", "true", "yes"}
RANK_WEIGHTS = {"linguistic": 0.55, "distinct": 0.25, "sector": 0.20}
PENALTY = {"pronounce_risk": 4.0, "spelling_ambiguous": 3.0}
NEAR_BRAND_FLAG = 75.0
TOPK_BRANDS = 60
MAX_POSTING = 1500  # trigrams in more brands than this do not discriminate; skipped for speed
QUEUE_SIZE = 200
SPELL_AMBIG = re.compile(r"ph|ck|gh|x|q|c(?=[eiy])")
LEN_FIT = {4: 0.7, 5: 0.9, 6: 1.0, 7: 1.0, 8: 0.9, 9: 0.75, 10: 0.6}
SYL_FIT = {1: 0.85, 2: 1.0, 3: 0.85}

POOL_COLS = [
    "pool_rank", "shortlist_rank", "name", "primary_family", "families", "primary_sector", "sectors",
    "branches", "seed_words", "sources", "rank_score", "linguistic_score", "brand_resemblance",
    "nearest_brand", "sector_fit", "sector_seed_missing", "n_letters", "n_syllables_est", "vowel_ratio",
    "max_consonant_run", "max_repeat_run", "flag_length_ok", "flag_pronounce_risk",
    "flag_spelling_ambiguous", "domain_status", "trademark_status", "commercial_status", "rationale",
]


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:.4f}"
    return str(v)


def write_csv(path, rows, cols):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: fmt(r.get(k)) for k in cols})
    return sha256(path)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize(raw):
    s = unicodedata.normalize("NFKD", (raw or "").strip())
    return s.encode("ascii", "ignore").decode("ascii").lower()


def is_letters(s):
    return re.fullmatch(r"[a-z]+", s or "") is not None


def add_unique(lst, value):
    if value and value not in lst:
        lst.append(value)


def trigrams(s):
    p = f"^{s}$"
    return {p[i:i + 3] for i in range(len(p) - 2)}


def load_brands():
    if not BRAND_DIR.is_dir():
        sys.exit(f"brand corpus directory missing: {BRAND_DIR}")
    files = sorted(BRAND_DIR.glob("*.csv"))
    corpus, known = set(), set()
    for p in files:
        with p.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                nb = normalize(row.get("nearest_brand"))
                if is_letters(nb):
                    corpus.add(nb)
                nm = normalize(row.get("name"))
                if is_letters(nm) and (row.get("used_by_real_company") or "").strip().lower() in TRUE:
                    known.add(nm)
    if not corpus:
        sys.exit("brand corpus is empty")
    return sorted(corpus), known | corpus, [p.name for p in files]


class BrandIndex:
    """Nearest-brand similarity on a 0-100 scale, comparable to the legacy nearest_brand_sim."""

    def __init__(self, names):
        self.names = names
        self.postings = defaultdict(list)
        for i, n in enumerate(names):
            for t in trigrams(n):
                self.postings[t].append(i)

    def best(self, name):
        if rf_process is not None:
            hit = rf_process.extractOne(name, self.names, scorer=rf_fuzz.ratio)
            return float(hit[1]), hit[0]
        cnt = Counter()
        for t in trigrams(name):
            post = self.postings.get(t, [])
            if len(post) <= MAX_POSTING:
                cnt.update(post)
        cands = [i for i, _ in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[:TOPK_BRANDS]]
        best = (0.0, "")
        for i in cands:
            s = 100.0 * SequenceMatcher(None, name, self.names[i]).ratio()
            if s > best[0] or (s == best[0] and self.names[i] < best[1]):
                best = (s, self.names[i])
        return best


def syllables(name):
    n = len(re.findall(r"[aeiouy]+", name))
    if name.endswith("e") and n > 1 and not name.endswith(("le", "ie")):
        n -= 1
    return max(1, n)


def fit_range(x, lo, hi, slope):
    if lo <= x <= hi:
        return 1.0
    d = lo - x if x < lo else x - hi
    return max(0.0, 1.0 - slope * d)


def linguistic(name):
    n = len(name)
    syl = syllables(name)
    vr = sum(c in VOWELS for c in name) / n
    trans = sum((name[i] in VOWELS) != (name[i + 1] in VOWELS) for i in range(n - 1))
    alt = trans / (n - 1) if n > 1 else 0.0
    maxcons = max((len(x) for x in re.findall(r"[^aeiouy]+", name)), default=0)
    maxrep = max((len(m.group(0)) for m in re.finditer(r"(.)\1*", name)), default=1)
    ambig = len(SPELL_AMBIG.findall(name))
    comps = {
        "length": LEN_FIT.get(n, 0.0),
        "syllable": SYL_FIT.get(syl, 0.5),
        "vowel": fit_range(vr, 0.3, 0.6, 4),
        "alternation": fit_range(alt, 0.45, 0.85, 2),
        "cluster": 1.0 if maxcons <= 2 else (0.7 if maxcons == 3 else 0.2),
        "repeat": 1.0 if maxrep <= 2 else (0.4 if maxrep == 3 else 0.0),
    }
    score = 100.0 * sum(comps.values()) / len(comps) - min(15.0, 6.0 * ambig)
    pron_risk = comps["cluster"] <= 0.2 or comps["repeat"] == 0 or comps["vowel"] < 0.5 or syl >= 4
    return {
        "linguistic_score": max(0.0, min(100.0, score)),
        "n_letters": n,
        "n_syllables_est": syl,
        "vowel_ratio": vr,
        "max_consonant_run": maxcons,
        "max_repeat_run": maxrep,
        "flag_length_ok": int(LEN_FIT.get(n, 0) > 0),
        "flag_pronounce_risk": int(pron_risk),
        "flag_spelling_ambiguous": int(ambig > 0),
    }


def sector_fit(name, seeds):
    if not seeds:
        return 50.0  # neutral when the sector has no seed words
    return 100.0 * max(SequenceMatcher(None, name, s).ratio() for s in seeds)


def levenshtein(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def near_duplicate(a, b):
    d = levenshtein(a, b)
    return d <= 1 or (d <= 2 and a[:4] == b[:4])


def select(rows, limit, quotas=None, cap=None):
    """Greedy, rank-ordered selection. Family quotas first, then fill; skips near-variants
    (edit distance <=1, or <=2 with a shared 4-letter prefix) and over-used prefix/suffix stems."""
    chosen, names = [], set()
    prefix, suffix = Counter(), Counter()
    by_pre, by_suf = defaultdict(list), defaultdict(list)

    def admissible(r, use_caps, use_near):
        n = r["name"]
        if n in names:
            return False
        if use_caps and cap and (prefix[n[:4]] >= cap or suffix[n[-3:]] >= cap):
            return False
        if use_near:
            for m in list(by_pre.get(n[:3], [])) + list(by_suf.get(n[-3:], [])):
                if near_duplicate(n, m):
                    return False
        return True

    def admit(r):
        n = r["name"]
        chosen.append(r)
        names.add(n)
        prefix[n[:4]] += 1
        suffix[n[-3:]] += 1
        by_pre[n[:3]].append(n)
        by_suf[n[-3:]].append(n)

    if quotas:
        for fam, frac in quotas.items():
            target = int(limit * frac)
            got = 0
            for r in rows:
                if len(chosen) >= limit or got >= target:
                    break
                if r["primary_family"] == fam and admissible(r, True, True):
                    admit(r)
                    got += 1
    for use_caps, use_near in ((True, True), (False, True), (False, False)):
        for r in rows:
            if len(chosen) >= limit:
                break
            if admissible(r, use_caps, use_near):
                admit(r)
    return chosen


def build_records(a, cfg, seed, index, exact_known, counts):
    min_l, max_l = cfg["min_letters"], cfg["max_letters"]
    briefs = {k: [normalize(s) for s in v] for k, v in cfg.get("briefs", {}).items()}
    groups = {}
    with a.input.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or "name" not in reader.fieldnames:
            sys.exit("input CSV needs a 'name' column")
        for row in reader:
            counts["input_rows"] += 1
            name = normalize(row.get("name"))
            if not is_letters(name):
                counts["rejected_invalid_chars"] += 1
                continue
            if not min_l <= len(name) <= max_l:
                counts["rejected_length"] += 1
                continue
            if name in exact_known:
                counts["rejected_exact_known_brand"] += 1
                continue
            g = groups.get(name)
            if g is None:
                g = groups[name] = {"families": [], "sectors": [], "branches": [], "seeds": [], "sources": []}
            else:
                counts["duplicate_rows_merged"] += 1
            add_unique(g["families"], (row.get("family") or "").strip().lower() or "unlabeled")
            add_unique(g["sectors"], (row.get("sector") or "").strip() or "general")
            add_unique(g["branches"], (row.get("branch") or "").strip())
            sw = normalize(row.get("seed_word"))
            if is_letters(sw):
                add_unique(g["seeds"], sw)
            add_unique(g["sources"], (row.get("source") or "").strip())

    records = []
    for name, g in groups.items():
        sim, nearest = index.best(name)
        if sim > cfg["max_nearest_brand_similarity"]:
            counts["rejected_over_similar"] += 1
            continue
        ling = linguistic(name)
        primary_sector = g["sectors"][0]
        seeds = briefs.get(primary_sector, []) + g["seeds"]
        sf = sector_fit(name, seeds)
        penalties = PENALTY["pronounce_risk"] * ling["flag_pronounce_risk"] \
            + PENALTY["spelling_ambiguous"] * ling["flag_spelling_ambiguous"]
        rank_score = (RANK_WEIGHTS["linguistic"] * ling["linguistic_score"]
                      + RANK_WEIGHTS["distinct"] * (100.0 - sim)
                      + RANK_WEIGHTS["sector"] * sf - penalties)
        primary_family = g["families"][0]
        flags = [x for x, on in [("pronounce_risk", ling["flag_pronounce_risk"]),
                                 ("spelling_ambiguous", ling["flag_spelling_ambiguous"])] if on]
        rationale = (f"{primary_family} in {primary_sector}; linguistic {ling['linguistic_score']:.1f}; "
                     f"nearest brand '{nearest}' {sim:.1f}; sector_fit {sf:.0f}"
                     + (f"; flags: {','.join(flags)}" if flags else ""))
        rec = {
            "name": name,
            "primary_family": primary_family,
            "families": ";".join(g["families"]),
            "primary_sector": primary_sector,
            "sectors": ";".join(g["sectors"]),
            "branches": ";".join(g["branches"]),
            "seed_words": ";".join(g["seeds"]),
            "sources": ";".join(g["sources"]),
            "rank_score": rank_score,
            "linguistic_score": ling["linguistic_score"],
            "brand_resemblance": sim,
            "nearest_brand": nearest,
            "sector_fit": sf,
            "sector_seed_missing": int(not seeds),
            "flag_length_ok": ling["flag_length_ok"],
            "flag_pronounce_risk": ling["flag_pronounce_risk"],
            "flag_spelling_ambiguous": ling["flag_spelling_ambiguous"],
            "n_letters": ling["n_letters"],
            "n_syllables_est": ling["n_syllables_est"],
            "vowel_ratio": ling["vowel_ratio"],
            "max_consonant_run": ling["max_consonant_run"],
            "max_repeat_run": ling["max_repeat_run"],
            "domain_status": "unchecked",
            "trademark_status": "unscreened",
            "commercial_status": "unvalidated",
            "rationale": rationale,
            "shortlist_rank": "",
        }
        records.append(rec)
    counts["eligible_unique"] = len(records)
    # Deterministic: score desc, then seed-keyed hash tie-break, then name.
    records.sort(key=lambda r: (-round(r["rank_score"], 6),
                                hashlib.sha256(f"{seed}:{r['name']}".encode()).hexdigest(), r["name"]))
    for i, r in enumerate(records, 1):
        r["pool_rank"] = i
    return records


def read_back(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def verify(out, limit, eligible, n_shortlist_expected):
    checks = {}
    pool = read_back(out / "ranked_pool.csv")
    sl = read_back(out / "shortlist.csv")
    names = [r["name"] for r in pool]
    checks["pool_names_unique"] = len(names) == len(set(names))
    checks["pool_names_valid_letters"] = all(is_letters(n) for n in names)
    checks["pool_rank_contiguous"] = [int(r["pool_rank"]) for r in pool] == list(range(1, len(pool) + 1))
    scores = [float(r["rank_score"]) for r in pool]
    checks["rank_score_monotonic_non_increasing"] = all(x >= y for x, y in zip(scores, scores[1:]))
    checks["pool_count_equals_eligible"] = len(pool) == eligible
    snames = [r["name"] for r in sl]
    checks["shortlist_count_expected"] = len(sl) == n_shortlist_expected
    checks["shortlist_names_unique"] = len(snames) == len(set(snames))
    checks["shortlist_subset_of_pool"] = set(snames) <= set(names)
    checks["shortlist_rank_contiguous"] = [int(r["shortlist_rank"]) for r in sl] == list(range(1, len(sl) + 1))
    pr = [int(r["pool_rank"]) for r in sl]
    checks["shortlist_order_follows_pool_rank"] = pr == sorted(pr)
    checks["status_defaults_unchecked_unscreened"] = all(
        r["domain_status"] == "unchecked" and r["trademark_status"] == "unscreened" for r in pool)
    top30 = [r["name"] for r in read_back(out / "top_30.csv")]
    top100 = [r["name"] for r in read_back(out / "top_100.csv")]
    checks["top30_is_shortlist_head"] = top30 == snames[:30]
    checks["top100_is_shortlist_head"] = top100 == snames[:100]
    return checks


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", type=Path, default=DEFAULT_IN)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--config", type=Path, default=DEFAULT_CFG)
    ap.add_argument("--limit", type=int, help="shortlist size (default: config shortlist_size)")
    ap.add_argument("--seed", type=int, help="tie-break seed (default: config seed)")
    a = ap.parse_args()
    if not a.input.is_file():
        ap.error(f"input not found: {a.input}")
    cfg = json.loads(a.config.read_text(encoding="utf-8"))
    seed = cfg["seed"] if a.seed is None else a.seed
    limit = a.limit or cfg["shortlist_size"]
    if limit < 1:
        ap.error("--limit must be positive")

    brands, exact_known, brand_files = load_brands()
    index = BrandIndex(brands)
    counts = Counter()
    pool = build_records(a, cfg, seed, index, exact_known, counts)
    counts["rejected_over_similar"] = counts.get("rejected_over_similar", 0)

    cap = max(3, limit // 75)
    shortlist = select(pool, limit, quotas=cfg.get("per_family_fraction"), cap=cap)
    shortlist.sort(key=lambda r: r["pool_rank"])
    for i, r in enumerate(shortlist, 1):
        r["shortlist_rank"] = i

    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    hashes = {}
    hashes["ranked_pool.csv"] = write_csv(out / "ranked_pool.csv", pool, POOL_COLS)
    hashes["shortlist.csv"] = write_csv(out / "shortlist.csv", shortlist, POOL_COLS)
    hashes["top_100.csv"] = write_csv(out / "top_100.csv", shortlist[:100], POOL_COLS)
    hashes["top_30.csv"] = write_csv(out / "top_30.csv", shortlist[:30], POOL_COLS)

    written_families, skipped_families = [], []
    for fam in FAMILIES:
        rows = [r for r in pool if r["primary_family"] == fam][:500]
        path = out / f"top_{fam}.csv"
        if rows:
            hashes[path.name] = write_csv(path, rows, POOL_COLS)
            written_families.append(fam)
        else:
            skipped_families.append(fam)
            if path.exists():
                path.unlink()

    sectors = list(dict.fromkeys(r["primary_sector"] for r in pool))
    top_by_sector, sector_counts = [], {}
    (out / "by_sector").mkdir(exist_ok=True)
    for sector in sectors:
        rows = [r for r in pool if r["primary_sector"] == sector]
        picks = select(rows, 100, cap=max(3, 100 // 75))
        sector_counts[sector] = {"eligible": len(rows), "top_selected": len(picks)}
        slug = re.sub(r"[^a-z0-9]+", "_", sector.lower()).strip("_") or "sector"
        hashes[f"by_sector/{slug}.csv"] = write_csv(out / "by_sector" / f"{slug}.csv", picks, POOL_COLS)
        top_by_sector.extend(picks[:30])
    hashes["top_by_sector.csv"] = write_csv(out / "top_by_sector.csv", top_by_sector, POOL_COLS)

    queue = []
    for i, r in enumerate(shortlist[:QUEUE_SIZE], 1):
        reasons = ["domain_unchecked", "trademark_unscreened"]
        if r["primary_family"] == "dictionary":
            reasons.append("dictionary_word_trademark_conflict_likely")
        if r["brand_resemblance"] >= NEAR_BRAND_FLAG:
            reasons.append(f"nearest_brand_sim_ge_{NEAR_BRAND_FLAG:g}:{r['nearest_brand']}")
        if r["flag_spelling_ambiguous"]:
            reasons.append("spelling_ambiguous")
        if r["flag_pronounce_risk"]:
            reasons.append("pronounce_risk")
        if ";" in r["sectors"]:
            reasons.append("multi_sector")
        queue.append({**r, "queue_rank": i, "reasons": ";".join(reasons)})
    hashes["screening_queue.csv"] = write_csv(
        out / "screening_queue.csv", queue,
        ["queue_rank", "shortlist_rank", "name", "primary_family", "primary_sector", "nearest_brand",
         "brand_resemblance", "reasons", "domain_status", "trademark_status"])

    hashes["ranked_pool.csv"] = hashes["ranked_pool.csv"]
    checks = verify(out, limit, len(pool), min(limit, len(pool)))
    if not all(checks.values()):
        print(json.dumps(checks, indent=2))
        sys.exit("acceptance checks failed")

    summary = {
        "input": str(a.input),
        "input_sha256": sha256(a.input),
        "seed": seed,
        "shortlist_limit": limit,
        "similarity_backend": "rapidfuzz" if rf_process is not None else "difflib",
        "brand_reference": {"files": brand_files, "names": len(brands), "exact_known_names": len(exact_known)},
        "counts": dict(counts),
        "eligible_unique": len(pool),
        "shortlist_count": len(shortlist),
        "shortlist_family_counts": dict(Counter(r["primary_family"] for r in shortlist)),
        "eligible_family_counts": dict(Counter(r["primary_family"] for r in pool)),
        "shortlist_sector_counts": dict(Counter(r["primary_sector"] for r in shortlist)),
        "sector_counts": sector_counts,
        "families_written": written_families,
        "families_skipped_empty": skipped_families,
        "family_quotas": cfg.get("per_family_fraction"),
        "prefix4_suffix3_cap": cap,
        "rank_weights": RANK_WEIGHTS,
        "penalties": PENALTY,
        "max_nearest_brand_similarity": cfg["max_nearest_brand_similarity"],
        "domain_status": "unchecked",
        "trademark_status": "unscreened",
        "checks": checks,
        "output_sha256": hashes,
    }
    (out / "run_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ["eligible_unique", "shortlist_count", "counts",
                                               "shortlist_family_counts", "families_skipped_empty",
                                               "checks"]}, indent=2))


if __name__ == "__main__":
    main()
