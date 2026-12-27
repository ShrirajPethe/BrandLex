"""Offline candidate discovery baseline, not a validated brandability model.
Install: pip install cmudict
Run: python brandability_baseline.py --output candidates.csv
Optional: --brands brands.txt (one name per line; used to compare character patterns)
"""
import argparse, csv, math, random, re
from collections import Counter, defaultdict
from pathlib import Path
import cmudict

ALPHABET = 'abcdefghijklmnopqrstuvwxyz$'
VOWELS = set('aeiou')

def clean(s):
    s = s.strip().lower()
    return s if re.fullmatch('[a-z]{4,10}', s) else None

class CharModel:
    def __init__(self, words, order=2, alpha=.2):
        self.order, self.alpha = order, alpha
        self.counts = defaultdict(Counter)
        for w in words:
            padded = '^' * order + w + '$'
            for i in range(order, len(padded)):
                self.counts[padded[i-order:i]][padded[i]] += 1
    def logp(self, word):
        s = '^' * self.order + word + '$'
        total = 0.
        for i in range(self.order, len(s)):
            c = self.counts[s[i-self.order:i]]
            total += math.log((c[s[i]] + self.alpha) / (sum(c.values()) + self.alpha * len(ALPHABET)))
        return total / (len(word) + 1)
    def sample(self, rng):
        s = '^' * self.order
        for _ in range(11):
            c = self.counts.get(s[-self.order:])
            if not c:
                return ''
            ch = rng.choices(list(c), weights=list(c.values()))[0]
            if ch == '$':
                return s[self.order:]
            s += ch
        return ''

def shape_ok(w):
    return .25 <= sum(c in VOWELS for c in w)/len(w) <= .60 and not re.search(r'([^aeiou])\1\1|[^aeiou]{4}',w)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--brands', type=Path)
    p.add_argument('--attempts', type=int, default=50000)
    p.add_argument('--top', type=int, default=200)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--output', type=Path, default=Path('candidates.csv'))
    a = p.parse_args()
    rng = random.Random(a.seed)
    words = sorted({w for x in cmudict.words() if (w := clean(x))})
    known = set(words)
    # Hold out words for a length-specific reference distribution.
    rng.shuffle(words)
    cut = int(.8*len(words))
    lex = CharModel(words[:cut])
    ref = defaultdict(list)
    for w in words[cut:]:
        ref[len(w)].append(lex.logp(w))
    for v in ref.values(): v.sort()
    brands = set()
    if a.brands:
        brands = {w for line in a.brands.read_text(encoding='utf-8').splitlines() if (w := clean(line))}
        if len(brands) < 100:
            p.error('Provide at least 100 unique 4–10-letter brand names for the optional comparison.')
    brand_model = CharModel(sorted(brands)) if brands else None
    from bisect import bisect_right
    generated = {w for _ in range(a.attempts) if (w := lex.sample(rng)) and clean(w) and shape_ok(w) and w not in known and w not in brands}
    if brand_model:
        generated.update(w for _ in range(a.attempts//2) if (w := brand_model.sample(rng)) and clean(w) and shape_ok(w) and w not in known and w not in brands)
    rows = []
    # Heuristic: prefer candidates with relatively familiar spelling patterns;
    # penalize only the very low end. This is NOT a human preference score.
    for w in generated:
        lp = lex.logp(w)
        pct = bisect_right(ref[len(w)], lp)/len(ref[len(w)])
        ratio = brand_model.logp(w)-lp if brand_model else None
        rows.append({'name':w, 'length':len(w), 'letter_fluency_percentile':round(pct*100,2), 'brand_vs_lexicon_log_ratio':round(ratio,5) if ratio is not None else '', 'candidate_type':'coined_or_unlisted', 'domain_status':'unchecked', 'trademark_status':'unchecked'})
    rows.sort(key=lambda r: (-(r['letter_fluency_percentile'] if not brand_model else (r['letter_fluency_percentile'] + 15*max(-3,min(3,r['brand_vs_lexicon_log_ratio'])))), r['name']))
    fields = ['name','length','letter_fluency_percentile','brand_vs_lexicon_log_ratio','candidate_type','domain_status','trademark_status']
    with a.output.open('w', newline='', encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(rows[:a.top])
    print(f'CMU lexicon: {len(words):,}; held out: {len(words)-cut:,}; unique candidates: {len(rows):,}; saved: {min(a.top,len(rows)):,}')

if __name__ == '__main__':
    main()
