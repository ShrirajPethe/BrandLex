#!/usr/bin/env python3
"""Seeded candidate-attempt generator for BrandLex. Standard library only.

Reads only local files (no downloads, nothing invented):
  config/discovery.json                          seed, length limits, the 8 sector briefs
  legacy/brandkit/out/brandable_words.csv        dictionary words (dictionary branch, compounds, blends)
  legacy/brandkit/out/brandable_coined.csv       brandkit reference brand names (char model, reference set)
  legacy/brandkit/models/model_a.json            brandkit ending table (affix branch)

Writes:
  outputs/run/candidates.csv          one row per unique normalised name (first-seen attempt wins)
  outputs/run/generation_counts.json  attempted / rejected / deduplicated / per-branch counts

Attempts are generated per sector brief. A candidate is a generation attempt, not a validated name:
no availability, trademark or commercial claim is made here.
"""
import argparse
import csv
import hashlib
import json
import random
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORDS_CSV = ROOT / "legacy/brandkit/out/brandable_words.csv"
COINED_CSV = ROOT / "legacy/brandkit/out/brandable_coined.csv"
MODEL_A = ROOT / "legacy/brandkit/models/model_a.json"
DEFAULT_OUT = ROOT / "outputs/run/candidates.csv"

COLUMNS = ["name", "family", "sector", "branch", "seed_word", "source"]
FAMILIES = ("dictionary", "coined", "affix", "blend", "compound")
VOWELS = set("aeiouy")
AZ = re.compile(r"[a-z]+")

# Branch mix. Constants live here (not in discovery.json) so the shared config stays untouched.
BRANCH_WEIGHTS = {
    "dictionary": 0.30,      # (1) real words from brandable_words.csv
    "char_ngram": 0.18,      # (2) order-3 char model trained on brandkit reference brand names
    "cv_phonotactic": 0.12,  # (3) consonant-vowel syllable generation, letter stats from brand names
    "affix_root": 0.18,      # (4) stem/ending stitching, phonestheme onsets, seed roots
    "compound": 0.08,        # (5) seed + dictionary word, length-feasible, lexname-matched when possible
    "blend": 0.08,           # (6) shared-letter splice of a brief seed and a dictionary word
    "mutation": 0.06,        # (7) one modest spelling change applied to an earlier generated name
}
BRANCH_FAMILY = {
    "dictionary": "dictionary", "char_ngram": "coined", "cv_phonotactic": "coined",
    "affix_root": "affix", "compound": "compound", "blend": "blend", "mutation": "coined",
}
NGRAM_ORDER = 3
PHONESTHEME_TOP = 30
MUTATION_POOL = 50000
MUTATION_RULES = ["c_k", "ph_f", "ck_k", "drop_vowel", "double_consonant", "i_y", "s_z", "final_e"]


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def boundary_ok(prev, nxt):
    """Consonant/vowel boundary: stem end and ending start must be of opposite class."""
    return (prev in VOWELS) != (nxt in VOWELS)


class Sources:
    def __init__(self, cfg):
        lo, hi = cfg["min_letters"], cfg["max_letters"]
        word_rows = read_csv(WORDS_CSV)
        coined_rows = read_csv(COINED_CSV)
        self.input_rows = {"brandable_words.csv": len(word_rows), "brandable_coined.csv": len(coined_rows)}

        # Dictionary pool: real words without a knock-out flag, within the length limits.
        seen, self.dict_pool, self.lexname = set(), [], {}
        for r in word_rows:
            name = r["name"].strip().lower()
            if (r.get("knockout") or "").strip() or name in seen:
                continue
            if not AZ.fullmatch(name) or not lo <= len(name) <= hi:
                continue
            seen.add(name)
            self.dict_pool.append(name)
            self.lexname[name] = (r.get("lexname") or "").strip()
        self.by_len = defaultdict(list)
        self.by_len_lex = defaultdict(list)
        for w in self.dict_pool:
            self.by_len[len(w)].append(w)
            self.by_len_lex[(len(w), self.lexname[w])].append(w)

        # Known brand reference names: brandkit nearest-brand values plus words flagged as real companies.
        brand_ref = set()
        for r in word_rows + coined_rows:
            nb = (r.get("nearest_brand") or "").strip().lower()
            if AZ.fullmatch(nb):
                brand_ref.add(nb)
        for r in word_rows:
            if (r.get("used_by_real_company") or "").strip() == "1":
                brand_ref.add(r["name"].strip().lower())
        self.brand_ref = brand_ref
        train = sorted(n for n in brand_ref if 3 <= len(n) <= 12)

        # Letter statistics from brand reference names (CV branch).
        letters = Counter(ch for n in train for ch in n)
        self.cons = [c for c in "bcdfghjklmnpqrstvwxz" if letters[c]]
        self.cons_w = [letters[c] for c in self.cons]
        self.vows = [c for c in "aeiouy" if letters[c]]
        self.vow_w = [letters[c] for c in self.vows]

        # Phonestheme onsets: most frequent initial consonant pairs among dictionary words.
        onset = Counter(w[:2] for w in self.dict_pool
                        if len(w) >= 4 and w[0] not in VOWELS and w[1] not in VOWELS)
        top = onset.most_common(PHONESTHEME_TOP)
        self.onsets = [o for o, _ in top]
        self.onset_w = [c for _, c in top]

        # Ending table from brandkit model A (positive weights = endings real names over-use).
        model = json.loads(MODEL_A.read_text(encoding="utf-8"))
        self.endings = [(e, float(v)) for e, v in model["end_table"].items()
                        if float(v) > 0 and AZ.fullmatch(e) and 2 <= len(e) <= 3]
        self.end_names = [e for e, _ in self.endings]
        self.end_w = [v for _, v in self.endings]

        self.train_names = train
        self.char_tables = self.train_char_model(train, NGRAM_ORDER)
        self.n_train = len(train)

    @staticmethod
    def train_char_model(names, order):
        counts = {k: defaultdict(Counter) for k in range(1, order + 1)}
        for n in names:
            s = "^" * order + n + "$"
            for i in range(order, len(s)):
                for k in range(1, order + 1):
                    counts[k][s[i - k:i]][s[i]] += 1
        return {k: {ctx: (list(c.keys()), list(c.values())) for ctx, c in m.items()}
                for k, m in counts.items()}


class Generator:
    def __init__(self, src, rng, lo, hi):
        self.src, self.rng, self.lo, self.hi = src, rng, lo, hi

    # (2) char n-gram, backing off order 3 -> 2 -> 1 when a context is unseen
    def char_ngram(self, seed_word):
        rng, tables = self.rng, self.src.char_tables
        out, ctx_str = [], "^" * NGRAM_ORDER
        for _ in range(self.hi + 3):
            for k in range(NGRAM_ORDER, 0, -1):
                tab = tables[k].get(ctx_str[-k:])
                if tab:
                    break
            ch = rng.choices(tab[0], tab[1])[0]
            if ch == "$":
                break
            out.append(ch)
            ctx_str += ch
        return "".join(out), "", f"char {NGRAM_ORDER}-gram over {self.src.n_train} brandkit reference names"

    # (3) consonant-vowel syllables, letter frequencies from brand reference names
    def cv_phonotactic(self, seed_word):
        rng, s = self.rng, self.src
        n_syll = rng.choices([1, 2, 3], [0.15, 0.55, 0.30])[0]
        parts = []
        for _ in range(n_syll):
            onset = "" if rng.random() < 0.2 else rng.choices(s.cons, s.cons_w)[0]
            nucleus = rng.choices(s.vows, s.vow_w)[0]
            coda = "" if rng.random() < 0.5 else rng.choices(s.cons, s.cons_w)[0]
            parts.append(onset + nucleus + coda)
        return "".join(parts), "", f"CV syllables x{n_syll}, letter stats from brand reference names"

    # (4) stem+ending, phonestheme onset + seed rime, or seed root + ending
    def affix_root(self, seed_word):
        rng, s = self.rng, self.src
        mode = rng.random()
        if mode < 0.5:
            base = rng.choice(s.dict_pool)
            ks = [k for k in range(3, min(len(base) - 1, 6) + 1) if boundary_ok(base[k - 1], base[k])]
            if not ks:
                return None
            k = rng.choice(ks)
            stem = base[:k]
            e = rng.choices(s.end_names, s.end_w)[0]
            if not boundary_ok(stem[-1], e[0]):
                return None
            return stem + e, "", f"stem '{stem}' of '{base}' + ending '-{e}' (brandkit ending table)"
        if mode < 0.75:
            idx = next((i for i, ch in enumerate(seed_word) if ch in VOWELS), None)
            if idx is None:
                return None
            onset = rng.choices(s.onsets, s.onset_w)[0]
            return onset + seed_word[idx:], seed_word, f"phonestheme onset '{onset}' + rime of '{seed_word}'"
        ks = [k for k in range(3, len(seed_word)) if boundary_ok(seed_word[k - 1], seed_word[k])]
        if not ks:
            return None
        k = rng.choice(ks)
        e = rng.choices(s.end_names, s.end_w)[0]
        if not boundary_ok(seed_word[k - 1], e[0]):
            return None
        return seed_word[:k] + e, seed_word, f"seed root '{seed_word[:k]}' + ending '-{e}'"

    # (5) seed + dictionary word, partner length chosen so the joined name fits the length limits
    def compound(self, seed_word):
        rng, s = self.rng, self.src
        feasible = [L for L in range(max(3, self.lo - len(seed_word)), self.hi - len(seed_word) + 1)
                    if s.by_len.get(L)]
        if not feasible:
            return None
        L = rng.choice(feasible)
        lex = s.lexname.get(seed_word, "")
        bucket = s.by_len_lex.get((L, lex)) if lex else None
        if not bucket or rng.random() < 0.3:  # 30% of draws ignore lexname to keep variety
            bucket = s.by_len[L]
        w = rng.choice(bucket)
        name = seed_word + w if rng.random() < 0.5 else w + seed_word
        return name, seed_word, f"{seed_word}+{w} (lexname {lex or 'unknown'})"

    # (6) shared-letter splice: seed[:i+1] + word[j+1:] where seed[i] == word[j]
    def blend(self, seed_word):
        rng, s = self.rng, self.src
        if len(seed_word) < 4:
            return None
        w = rng.choice(s.dict_pool)
        i = rng.randrange(2, len(seed_word) - 1)
        c = seed_word[i]
        js = [j for j, ch in enumerate(w) if ch == c and 1 <= j <= len(w) - 2]
        if not js:
            return None
        j = rng.choice(js)
        return seed_word[:i + 1] + w[j + 1:], seed_word, f"overlap '{c}': '{seed_word[:i + 1]}|{w[j + 1:]}' from '{w}'"

    # (7) one modest spelling change to an earlier generated name
    def mutation(self, base_name, base_family):
        rng = self.rng
        rule = rng.choice(MUTATION_RULES)
        b = base_name
        out = None
        if rule == "c_k":
            i = b.find("c")
            out = b[:i] + "k" + b[i + 1:] if i >= 0 else None
        elif rule == "ph_f":
            out = b.replace("ph", "f", 1) if "ph" in b else None
        elif rule == "ck_k":
            out = b.replace("ck", "k", 1) if "ck" in b else None
        elif rule == "drop_vowel":
            idx = [i for i in range(1, len(b) - 1) if b[i] in "aeiou"]
            if idx:
                i = rng.choice(idx)
                out = b[:i] + b[i + 1:]
        elif rule == "double_consonant":
            idx = [i for i in range(1, len(b) - 1) if b[i] not in VOWELS and b[i] != b[i - 1]]
            if idx:
                i = rng.choice(idx)
                out = b[:i] + b[i] + b[i:]
        elif rule == "i_y":
            if "i" in b:
                out = b.replace("i", "y", 1)
            elif "y" in b[1:]:
                out = b.replace("y", "i", 1)
        elif rule == "s_z":
            out = b.replace("s", "z", 1) if "s" in b else None
        elif rule == "final_e":
            if b.endswith("e"):
                out = b[:-1]
            elif b[-1] not in VOWELS:
                out = b + "e"
        if not out or out == b:
            return None
        return out, "", f"{rule} on '{b}' ({base_family})"


def generate(attempts, seed, cfg, out_path, counts_path):
    t0 = time.perf_counter()
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    lo, hi = cfg["min_letters"], cfg["max_letters"]
    briefs = list(cfg["briefs"].items())
    rng = random.Random(seed)
    src = Sources(cfg)
    gen = Generator(src, rng, lo, hi)
    branch_names = list(BRANCH_WEIGHTS)
    branch_w = [BRANCH_WEIGHTS[b] for b in branch_names]

    rejected = Counter()
    attempts_by_branch = Counter()
    passed_by_branch = Counter()
    seen = set()
    rows = []
    duplicates = 0
    passed = 0
    reservoir, reservoir_seen = [], 0  # earlier generated names, base pool for mutation

    for _ in range(attempts):
        sector, seeds = briefs[rng.randrange(len(briefs))]
        seed_word = rng.choice(seeds)
        branch = rng.choices(branch_names, branch_w)[0]
        attempts_by_branch[branch] += 1

        if branch == "dictionary":
            w = rng.choice(src.dict_pool)
            res = (w, "", f"brandable_words.csv lexname={src.lexname[w] or 'unknown'}")
        elif branch == "char_ngram":
            res = gen.char_ngram(seed_word)
        elif branch == "cv_phonotactic":
            res = gen.cv_phonotactic(seed_word)
        elif branch == "affix_root":
            res = gen.affix_root(seed_word)
        elif branch == "compound":
            res = gen.compound(seed_word)
        elif branch == "blend":
            res = gen.blend(seed_word)
        else:  # mutation
            if not reservoir:
                res = None
            else:
                base_name, base_family = rng.choice(reservoir)
                res = gen.mutation(base_name, base_family)

        if res is None:
            rejected["no_candidate"] += 1
            continue
        raw, seed_out, source = res
        name = raw.lower()
        if not AZ.fullmatch(name):
            rejected["non_az"] += 1
            continue
        if not lo <= len(name) <= hi:
            rejected["length"] += 1
            continue
        passed += 1
        passed_by_branch[branch] += 1
        if name in seen:
            duplicates += 1
            continue
        seen.add(name)
        family = BRANCH_FAMILY[branch]
        rows.append((name, family, sector, branch, seed_out, source))
        reservoir_seen += 1
        if len(reservoir) < MUTATION_POOL:
            reservoir.append((name, family))
        else:
            j = rng.randrange(reservoir_seen)
            if j < MUTATION_POOL:
                reservoir[j] = (name, family)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        w.writerows(rows)

    unique_family = Counter(r[1] for r in rows)
    unique_branch = Counter(r[3] for r in rows)
    unique_sector = Counter(r[2] for r in rows)
    known_hits = sum(1 for r in rows if r[0] in src.brand_ref)
    total_rejected = sum(rejected.values())
    inputs = {}
    for p in (WORDS_CSV, COINED_CSV, MODEL_A, ROOT / "config/discovery.json"):
        inputs[str(p.relative_to(ROOT)).replace("\\", "/")] = {"sha256": sha256(p)}
    inputs[str(WORDS_CSV.relative_to(ROOT)).replace("\\", "/")]["rows"] = src.input_rows["brandable_words.csv"]
    inputs[str(COINED_CSV.relative_to(ROOT)).replace("\\", "/")]["rows"] = src.input_rows["brandable_coined.csv"]

    counts = {
        "run": {
            "started_utc": started, "seed": seed, "attempts_requested": attempts,
            "runtime_seconds": round(time.perf_counter() - t0, 2), "python": sys.version.split()[0],
            "output_csv": str(out_path.relative_to(ROOT)).replace("\\", "/") if out_path.is_relative_to(ROOT) else str(out_path),
            "command": "python scripts/generate.py --attempts " + str(attempts),
        },
        "attempted": attempts,
        "rejected_total": total_rejected,
        "rejected_by_reason": dict(rejected),
        "passed_filter": passed,
        "duplicates_removed": duplicates,
        "deduplicated": len(rows),
        "unique_by_family": {f: unique_family.get(f, 0) for f in FAMILIES},
        "unique_by_branch": dict(unique_branch),
        "unique_by_sector": dict(unique_sector),
        "attempts_by_branch": dict(attempts_by_branch),
        "passed_by_branch": dict(passed_by_branch),
        "known_brand_reference_exact_matches_in_output": known_hits,
        "source_sizes": {
            "dictionary_pool_words": len(src.dict_pool),
            "brand_reference_names": len(src.brand_ref),
            "char_model_training_names": src.n_train,
            "phonestheme_onsets": len(src.onsets),
            "ending_table_entries": len(src.endings),
        },
        "branch_weights": BRANCH_WEIGHTS,
        "length_limits": {"min_letters": lo, "max_letters": hi},
        "inputs": inputs,
        "notes": [
            "attempted = draws. rejected = failed a-z or length check or produced no candidate. "
            "deduplicated = unique names written to candidates.csv (first-seen attempt kept).",
            "Dictionary branch sector is the attempt's brief, not a measured relevance.",
            "Mutation outputs are labelled family=coined, since the spelling is no longer a dictionary word.",
            "Brand reference names are used for training and a known-name exact-match count only; "
            "they are not filtered out of the output.",
            "No availability, trademark or commercial claim is made by this script.",
        ],
    }
    counts_path.parent.mkdir(parents=True, exist_ok=True)
    counts_path.write_text(json.dumps(counts, indent=2), encoding="utf-8")
    return counts


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--attempts", type=int, default=200000, help="number of generation attempts (default 200000)")
    p.add_argument("--out", type=Path, default=DEFAULT_OUT, help="candidates CSV (default outputs/run/candidates.csv)")
    p.add_argument("--seed", type=int, default=None, help="RNG seed (default: config seed, 42)")
    p.add_argument("--config", type=Path, default=ROOT / "config/discovery.json")
    a = p.parse_args()
    if a.attempts < 1:
        p.error("--attempts must be positive")
    cfg = json.loads(a.config.read_text(encoding="utf-8"))
    seed = cfg["seed"] if a.seed is None else a.seed
    out = a.out if a.out.is_absolute() else ROOT / a.out
    counts_path = out.parent / "generation_counts.json"
    counts = generate(a.attempts, seed, cfg, out, counts_path)
    summary = {k: counts[k] for k in ("attempted", "rejected_total", "passed_filter",
                                      "duplicates_removed", "deduplicated", "unique_by_family")}
    summary["runtime_seconds"] = counts["run"]["runtime_seconds"]
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
