#!/usr/bin/env python3
"""Build report/index.html from the result files (every number on the page comes from results/ and out/)."""
import html
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from bk import MODELS, OUT, RESULTS, ROOT, read_table  # noqa: E402

R = RESULTS


def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


POS_NAME = {"noun": "noun", "verb": "verb", "adj": "adjective", "adv": "adverb"}
SPECIAL = {"adj.all": "adjectives", "adj.pert": "relational adjectives", "adv.all": "adverbs",
           "adj.ppl": "participle adjectives", "noun.Tops": "top-level nouns"}


def nice_lex(s):
    if not isinstance(s, str) or "." not in s:
        return ""
    if s in SPECIAL:
        return SPECIAL[s]
    pos, cat = s.split(".", 1)
    return f"{cat} ({POS_NAME.get(pos, pos)})"


def main():
    S = json.loads((R / "summary.json").read_text())
    V = json.loads((R / "validation.json").read_text())
    RN = json.loads((R / "renames_summary.json").read_text())
    MA, MB = json.loads((MODELS / "model_a.json").read_text()), json.loads((MODELS / "model_b.json").read_text())
    cmp_ = pd.read_csv(R / "compare_features.csv").set_index("feature")
    m = lambda f, g: float(cmp_.loc[f, f"mean_{g}"])  # noqa: E731

    # ---------------------------------------------------------------- fingerprint (hero chart)
    fp_feats = [("n_chars", "Letters"), ("n_syll", "Syllables"), ("ends_vowel", "Ends in a vowel sound"),
                ("non_initial_stress", "Stress after the 1st syllable"), ("rare_letters", "Uses j k q v x z"),
                ("initial_letter_k", "Starts with K"), ("initial_plosive", "Starts with p b t d k g"),
                ("double_letter", "Has a double letter"), ("frontness", "Front vowels (i, e)"),
                ("inward", "Inward consonants (lips to throat)"), ("vowel_letter_ratio", "Share of vowel letters"),
                ("old20", "Distance from other words"), ("phono_lp", "English-typical sound sequence")]
    share = {"ends_vowel", "non_initial_stress", "initial_letter_k", "initial_plosive", "double_letter", "inward"}
    fmt = lambda f, v: pct(v) if f in share else f"{v:.2f}"  # noqa: E731
    fp = []
    for f, lab in fp_feats:
        r = cmp_.loc[f]
        fp.append({"l": lab, "a": r["d_brand_vs_lex"], "alo": r["d_lo_brand_vs_lex"], "ahi": r["d_hi_brand_vs_lex"],
                   "c": r["d_coined_vs_lex"], "clo": r["d_lo_coined_vs_lex"], "chi": r["d_hi_coined_vs_lex"],
                   "w": fmt(f, r["mean_lex"]), "b": fmt(f, r["mean_brand"]), "k": fmt(f, r["mean_coined"])})
    fp.sort(key=lambda x: x["a"])

    # ---------------------------------------------------------------- dictionary words
    def qtab(name, labels):
        t = pd.read_csv(R / name)
        col = "rate_pct"
        return [{"l": lab, "v": float(v), "t": f"{v:.1f}%", "n": int(n)} for lab, v, n in
                zip(labels, t[col], t.iloc[:, 1])]

    val_q = qtab("dictword_valence_quintiles.csv", ["Most negative", "Negative", "Neutral", "Positive",
                                                    "Most positive"])
    conc_q = qtab("dictword_concreteness_quintiles.csv", ["Most abstract", "Abstract", "Middle", "Concrete",
                                                          "Most concrete"])
    fb = pd.read_csv(R / "dictword_frequency_bands.csv")
    band_lab = ["Zipf 2.5-3 (rare)", "3-3.5", "3.5-4", "4-4.5", "4.5-5", "5-5.5", "5.5+ (everyday)"]
    freq_b = [{"l": lab, "v": float(r.rate_pct), "t": f"{r.rate_pct:.1f}%", "n": int(r.n)}
              for lab, r in zip(band_lab, fb.itertuples())]
    sem = pd.read_csv(R / "dictword_semantic_lift.csv")
    sem_rows = [{"l": nice_lex(r.lexname), "v": float(r.lift), "t": f"{r.lift:.2f}x", "n": int(r.n),
                 "ex": str(r.examples) if isinstance(r.examples, str) else ""} for r in sem.itertuples()]
    sem_top, sem_bot = sem_rows[:8], sem_rows[-6:]
    dl = pd.read_csv(R / "dictword_logit.csv")
    dl_lab = {"zipf": "Word frequency", "n_syll": "Syllables", "concreteness": "Concreteness", "valence":
              "Positivity (valence)", "arousal": "Arousal (excitement)", "aoa": "Age of acquisition (later = adult word)",
              "iconicity": "Iconicity (sounds like its meaning)", "ends_vowel": "Ends in a vowel sound",
              "initial_plosive": "Starts with a plosive", "rare_letters": "Rare letters"}
    dl_rows = [{"l": dl_lab[r.predictor], "or": r.odds_ratio, "lo": r.ci_lo, "hi": r.ci_hi, "p": r.p}
               for r in dl.itertuples() if r.predictor in dl_lab]
    posl = pd.read_csv(R / "dictword_pos_lift.csv").set_index("pos")

    # ---------------------------------------------------------------- coined fingerprint
    ll = pd.read_csv(R / "letter_lifts.csv", keep_default_na=False)
    first = ll[ll.kind == "first letter"].sort_values("lift", ascending=False)
    first_top = first.head(8)
    first_bot = first.tail(5).iloc[::-1]
    lr = lambda t: [{"l": (r.part.upper() if len(r.part) == 1 else "-" + r.part), "v": float(r.lift),  # noqa: E731
                     "t": f"{r.lift:.1f}x", "bp": float(r.brand_pct), "wp": float(r.word_pct)} for r in t.itertuples()]
    ends = ll[ll.kind != "first letter"].sort_values("lift", ascending=False)
    ends_v = ends[ends.part.str[-1].isin(list("aoiy"))].head(10)
    ends_low = ends.tail(6).iloc[::-1]
    ma = pd.read_csv(R / "model_a_coefficients.csv")

    # ---------------------------------------------------------------- startups
    yc = pd.read_csv(R / "yc_outcomes.csv")
    yc = yc[np.isfinite(yc.ci_hi) & (yc.ci_hi < 50)]
    yc_lab = {"type_dictionary (vs coined)": "Dictionary-word name (vs coined)",
              "type_compound (vs coined)": "Compound name (vs coined)",
              "type_person_name (vs coined)": "Person's name (vs coined)",
              "type_multiword (vs coined)": "Two+ words (vs coined)",
              "n_chars": "Letters (per SD)", "n_syll": "Syllables (per SD)",
              "fem_count": "Feminine features (per SD)", "ends_vowel": "Ends in a vowel sound",
              "non_initial_stress": "Stress after 1st syllable", "inward": "Inward consonants",
              "initial_plosive": "Starts with a plosive", "phono_lp": "English-typical sounds (per SD)",
              "old20": "Distance from other words (per SD)", "rare_letters": "Rare letters (per SD)"}
    yc_rows = [{"l": yc_lab[r.predictor], "o": r.outcome, "or": r.odds_ratio, "lo": r.ci_lo, "hi": r.ci_hi,
                "p": r.p, "n": int(r.n)} for r in yc.itertuples() if r.predictor in yc_lab]
    yct = pd.read_csv(R / "yc_by_type.csv").set_index("name_type")
    tr = pd.read_csv(R / "renames_transitions.csv", index_col=0)
    grp = lambda t: {"coined": t.get("coined", 0), "dictionary": t.get("dictionary", 0),  # noqa: E731
                     "compound": t.get("compound", 0), "multiword": t.get("multiword", 0),
                     "other": sum(v for k, v in t.items() if k not in ("coined", "dictionary", "compound",
                                                                         "multiword"))}
    tot = tr.values.sum()
    before = {k: 100 * v / tot for k, v in grp(tr.sum(axis=1).to_dict()).items()}
    after = {k: 100 * v / tot for k, v in grp(tr.sum(axis=0).to_dict()).items()}

    comp = pd.read_csv(R / "composition_counts.csv", index_col=0)
    src_lab = {"yc": "Y Combinator startups", "simple_icons": "Simple Icons brands", "sp500": "S&P 500",
               "fortune500": "Fortune 500 (2019)", "us_listed": "US-listed companies", "ALL (rows)": "All rows"}
    comp_rows = []
    for s in ["yc", "simple_icons", "us_listed", "sp500", "fortune500", "ALL (rows)"]:
        r = comp.loc[s]
        n = r.sum()
        other = r.drop(["coined", "dictionary", "compound", "multiword"], errors="ignore").sum()
        comp_rows.append({"l": src_lab[s], "n": int(n), "parts": [100 * r.get("coined", 0) / n,
                                                                   100 * r.get("dictionary", 0) / n,
                                                                   100 * r.get("compound", 0) / n,
                                                                   100 * r.get("multiword", 0) / n,
                                                                   100 * other / n]})

    # ---------------------------------------------------------------- explorer
    w = read_table(OUT / "brandable_words.csv")
    w = w[w.knockout.isna()].head(400)
    words = [{"n": r.name, "s": round(float(r.score), 1), "c": nice_lex(r.lexname),
              "f": "" if pd.isna(r.flags) else str(r.flags)} for r in w.itertuples()]
    c = read_table(OUT / "brandable_coined.csv")
    c = c[c.knockout.isna()].head(400)
    coined = [{"n": r.name, "s": round(float(r.score), 1), "c": f"{r.strategy}: {r.detail}",
               "f": "" if pd.isna(r.flags) else str(r.flags)} for r in c.itertuples()]

    vq0, vq4 = val_q[0]["v"], val_q[-1]["v"]
    k_c, k_w = m("initial_letter_k", "coined"), m("initial_letter_k", "lex")
    data = {
        "fp": fp, "val": val_q, "conc": conc_q, "freq": freq_b, "semTop": sem_top, "semBot": sem_bot, "dl": dl_rows,
        "firstTop": lr(first_top), "firstBot": lr(first_bot), "endsTop": lr(ends_v), "endsLow": lr(ends_low),
        "ma": [{"l": r.feature, "v": float(r.coef_per_sd)} for r in ma.itertuples()],
        "yc": yc_rows, "before": before, "after": after, "comp": comp_rows,
        "valA": V["coined_vs_control"], "valB": V["dictionary_brand_vs_other"], "words": words, "coined": coined,
    }
    fill = {
        "N_BRANDS": f"{S['n_brand_wordlike_unique']:,}", "N_WORDS": f"{S['n_lexicon_analysis']:,}",
        "N_ROWS": f"{S['n_brand_rows']:,}", "N_COINED": f"{S['brand_type_counts_unique']['coined']:,}",
        "N_COMPOUND": f"{S['brand_type_counts_unique']['compound']:,}",
        "N_DICT": f"{S['brand_type_counts_unique']['dictionary']:,}",
        "N_PERSON": f"{S['brand_type_counts_unique']['person_name']:,}",
        "N_CTRL": f"{S['n_control_strings']:,}", "N_JOINS": f"{S['n_control_joins']:,}",
        "ENDV_C": pct(m("ends_vowel", "coined"), 0), "ENDV_W": pct(m("ends_vowel", "lex"), 0),
        "ENDV_B": pct(m("ends_vowel", "brand"), 0), "ENDV_CTRL": pct(m("ends_vowel", "control"), 0),
        "K_C": pct(k_c), "K_W": pct(k_w), "K_X": f"{k_c / k_w:.1f}",
        "X_LIFT": f"{first.set_index('part').loc['x', 'lift']:.0f}", "Z_LIFT": f"{first.set_index('part').loc['z', 'lift']:.0f}",
        "VAL_TOP": f"{vq4:.1f}%", "VAL_BOT": f"{vq0:.1f}%", "VAL_X": f"{vq4 / vq0:.1f}",
        "CONC_TOP": f"{conc_q[-1]['v']:.1f}%", "CONC_BOT": f"{conc_q[0]['v']:.1f}%",
        "CONC_X": f"{conc_q[-1]['v'] / conc_q[0]['v']:.1f}",
        "BASE": f"{S['dict_brand_base_rate_pct']:.1f}%", "AUC_A": f"{MA['cv_auc']:.2f}", "AUC_B": f"{MB['cv_auc']:.2f}",
        "AUC_CHAR": f"{MA['cv_auc_char_ngram']:.2f}", "AUC_SCORE_A": f"{V['coined_vs_control']['score']:.2f}",
        "AUC_SCORE_B": f"{V['dictionary_brand_vs_other']['score']:.2f}",
        "TOP10": pct(V["coined_top10pct_share_real"], 0), "BASE10": pct(V["coined_base_share_real"], 0),
        "LET_W": f"{m('n_chars', 'lex'):.1f}", "LET_B": f"{m('n_chars', 'brand'):.1f}",
        "LET_C": f"{m('n_chars', 'coined'):.1f}", "LET_D": f"{m('n_chars', 'dictbrand'):.1f}",
        "SYL_W": f"{m('n_syll', 'lex'):.1f}", "SYL_C": f"{m('n_syll', 'coined'):.1f}", "SYL_D": f"{m('n_syll', 'dictbrand'):.1f}",
        "ENDV_D": pct(m("ends_vowel", "dictbrand"), 0),
        "STR1_W": pct(1 - m("non_initial_stress", "lex"), 0), "STR1_D": pct(1 - m("non_initial_stress", "dictbrand"), 0),
        "STR1_C": pct(1 - m("non_initial_stress", "coined"), 0),
        "RARE_W": f"{m('rare_letters', 'lex'):.2f}", "RARE_D": f"{m('rare_letters', 'dictbrand'):.2f}",
        "RARE_C": f"{m('rare_letters', 'coined'):.2f}", "K_D": pct(m("initial_letter_k", "dictbrand")),
        "OLD_W": f"{m('old20', 'lex'):.2f}", "OLD_D": f"{m('old20', 'dictbrand'):.2f}", "OLD_C": f"{m('old20', 'coined'):.2f}",
        "DBL_W": pct(m("double_letter", "lex"), 0), "DBL_D": pct(m("double_letter", "dictbrand"), 0),
        "DBL_C": pct(m("double_letter", "coined"), 0),
        "PLO_W": pct(m("initial_plosive", "lex"), 0), "PLO_B": pct(m("initial_plosive", "brand"), 0),
        "PLO_C": pct(m("initial_plosive", "coined"), 0),
        "KS_W": pct(m("initial_k_sound", "lex")), "KS_B": pct(m("initial_k_sound", "brand")),
        "IN_W": pct(m("inward", "lex"), 0), "IN_B": pct(m("inward", "brand"), 0),
        "OUT_W": pct(m("outward", "lex"), 0), "OUT_B": pct(m("outward", "brand"), 0),
        "REP_W": pct(m("rep_syllable", "lex")), "REP_C": pct(m("rep_syllable", "coined")),
        "NIS_W": pct(m("non_initial_stress", "lex"), 0), "NIS_B": pct(m("non_initial_stress", "brand"), 0),
        "FRONT_W": f"{m('frontness', 'lex'):+.2f}", "FRONT_B": f"{m('frontness', 'brand'):+.2f}",
        "PLP_DC": f"{cmp_.loc['phono_lp', 'd_coined_vs_control']:+.2f}",
        "YC_N": f"{S['yc_n_2005_2019']:,}", "YC_INACT": f"{S['yc_inactive_pct']:.0f}%",
        "RN_PAIRS": f"{RN['pairs']:,}", "RN_WB": f"{RN['words_before']:.2f}", "RN_WA": f"{RN['words_after']:.2f}",
        "RN_MW_B": f"{before['multiword']:.1f}%", "RN_MW_A": f"{after['multiword']:.1f}%",
        "RN_D_B": f"{before['dictionary']:.1f}%", "RN_D_A": f"{after['dictionary']:.1f}%",
        "RN_EX": html.escape(" · ".join(x.replace(" -> ", " → ") for x in RN["examples"][:14])),
        "POS_N": f"{posl.loc['n', 'lift']:.2f}", "POS_V": f"{posl.loc['v', 'lift']:.2f}",
        "POS_A": f"{posl.loc['a', 'lift']:.2f}", "POS_R": f"{posl.loc['r', 'lift']:.2f}",
        "G2P": pct(S["g2p_share_brands"], 0), "MB_POS": f"{MB['n_pos']:,}", "MB_N": f"{MB['n_total']:,}",
        "NIS_YC": "", "N_LEX_ALL": f"{S['n_lexicon_all']:,}",
    }
    nis = yc[(yc.predictor == "non_initial_stress") & (yc.outcome == "inactive")].iloc[0]
    fill["NIS_YC"] = f"{nis.odds_ratio:.2f} ({nis.ci_lo:.2f}-{nis.ci_hi:.2f}), p = {nis.p:.3f}"
    pd_ = yc[(yc.predictor == "type_person_name (vs coined)") & (yc.outcome == "inactive")].iloc[0]
    fill["PERSON_YC"] = f"{pd_.odds_ratio:.2f} ({pd_.ci_lo:.2f}-{pd_.ci_hi:.2f})"
    fill["PERSON_N"] = f"{int(yct.loc['person_name', 'n'])}"
    mw = yc[(yc.predictor == "type_multiword (vs coined)") & (yc.outcome == "exit")].iloc[0]
    fill["MW_EXIT"] = f"{mw.odds_ratio:.2f} ({mw.ci_lo:.2f}-{mw.ci_hi:.2f}), p = {mw.p:.2f}"
    fill["N_TESTS"] = str(len(yc_rows))
    mv = pd.read_csv(R / "brand_vs_word_logit.csv").set_index("predictor")
    fill["MV_OLD"] = f"{mv.loc['old20', 'odds_ratio']:.1f}"
    fill["MV_LET"] = f"{mv.loc['n_chars', 'odds_ratio']:.2f}"
    fill["MV_PLO"] = f"{mv.loc['initial_plosive', 'odds_ratio']:.2f} ({mv.loc['initial_plosive', 'ci_lo']:.2f}-{mv.loc['initial_plosive', 'ci_hi']:.2f})"

    tpl = (ROOT / "report_template.html").read_text()
    for k, v in fill.items():
        tpl = tpl.replace("{{" + k + "}}", str(v))
    left = [x.split("}}")[0] for x in tpl.split("{{")[1:]]
    if left:
        raise SystemExit(f"unfilled placeholders: {left}")
    tpl = tpl.replace("/*DATA*/", json.dumps(data, default=float).replace("</", "<\\/"))
    dest = ROOT / "report" / "index.html"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(tpl, encoding="utf-8")
    print(f"wrote {dest} ({dest.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
