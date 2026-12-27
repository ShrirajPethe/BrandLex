#!/usr/bin/env python3
"""Generate and rank brand-name candidates for a brief.

Examples
  python generate.py --seeds soil crop orbit
  python generate.py --seeds pay split --feel light --shape round --max-letters 8 --top 100
  python generate.py --seeds tea leaf --weights brand_fit=0.4 meaning=0.2 --out out/tea.csv

--seeds   words that describe what you are naming (used for compounds, blends,
          stems and WordNet neighbours). Without seeds you get coined names and
          evocative dictionary words only.
--feel    light (small, fast, gentle) | neutral | strong (big, solid, powerful)
          -> scored with sound symbolism (front vs back vowels, fricatives vs stops)
--shape   sharp | neutral | round  -> bouba/kiki sound shape
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from bk import OUT  # noqa: E402
from bk import gen as G  # noqa: E402
from bk.app import App  # noqa: E402
from bk.features import CharLM  # noqa: E402
from bk.score import FEEL, SHAPE  # noqa: E402


def parse_weights(items):
    w = {}
    for it in items or []:
        k, v = it.split("=")
        w[k.strip()] = float(v)
    return w


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", nargs="*", default=[])
    ap.add_argument("--feel", choices=list(FEEL), default=None)
    ap.add_argument("--shape", choices=list(SHAPE), default=None)
    ap.add_argument("--max-letters", type=int, default=10)
    ap.add_argument("--coined", type=int, default=4000, help="how many character-model names to sample")
    ap.add_argument("--top", type=int, default=60)
    ap.add_argument("--weights", nargs="*", help="override weights, e.g. brand_fit=0.4 meaning=0.2")
    ap.add_argument("--out", default=str(OUT / "candidates.csv"))
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()

    seeds = [s.lower() for s in a.seeds]
    app = App(parse_weights(a.weights))
    rng = np.random.default_rng(a.seed)
    parts = []
    lexfeat = app.lexfeat
    parts.append(G.dictionary_candidates(lexfeat, seeds))
    if seeds:
        bw = app.brandable_words
        short = (bw[(bw.knockout.isna()) & bw.name.str.len().between(3, 5) & (bw.n_syll == 1)]
                 .head(300).name.tolist() if bw is not None else [])
        parts.append(G.compound_candidates(short, rng, seeds=seeds))
        parts.append(G.blend_candidates(seeds))
    if app.letter_lifts is not None:
        parts.append(G.affix_candidates(seeds or [], G.brand_endings(app.letter_lifts, app.common)))
    if a.coined:
        clm = CharLM(app.brands.loc[app.brands.name_type == "coined", "name"].tolist(), order=3)
        parts.append(G.coined_candidates(clm, rng, n=a.coined, max_len=min(a.max_letters, 9)))
    cand = pd.concat(parts, ignore_index=True)
    cand = cand[cand.name.str.fullmatch(rf"[a-z]{{3,{a.max_letters}}}")].drop_duplicates("name")
    print(f"{len(cand):,} candidates from {cand.strategy.value_counts().to_dict()}")

    f = app.featurize(cand.name.tolist())
    meaning = None
    if seeds:
        d = cand.set_index("name").loc[f["name"]]
        from_seed = d.strategy.isin(["compound", "blend", "affix"]).values | d.detail.str.startswith("related").values
        meaning = from_seed.astype(float)
    feel = FEEL[a.feel] if a.feel else None
    shape = SHAPE[a.shape] if a.shape else None
    res = app.scorer.score(f, feel=feel, shape=shape, meaning=meaning)
    res = res.merge(cand, on="name", how="left").sort_values("score", ascending=False)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(a.out, index=False)
    app.pron.save()

    show = res[res.knockout == ""]
    cols = ["name", "score", "strategy", "detail", "flags"]
    pd.set_option("display.width", 200)
    pd.set_option("display.max_colwidth", 60)
    print(f"\nTop {a.top} (knock-outs removed) - full list with every component in {a.out}\n")
    print(show.head(a.top)[cols].round(1).to_string(index=False))
    for s in show.strategy.unique():
        print(f"\nbest {s}: " + ", ".join(show[show.strategy == s].head(12).name))


if __name__ == "__main__":
    main()
