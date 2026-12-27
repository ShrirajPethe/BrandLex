"""Run every study program on the current data, then rebuild the report. s7 downloads the needed US columns once if its cache is missing; nothing else is downloaded. Run from the kit root:
python scripts/study/run_study.py        (add a program's short name, e.g. s3, to run only that one plus the report)"""
import subprocess, sys, time, os

STEPS = ['s1_language_pairs', 's2_closeness_category', 's3_popularity', 's4_accent_sacred', 's5_ratings', 's6_register_survival', 's7_us_survival', 's8_preference_proxies', 's9_patterns', 's10_models', 's11_clusters', 's12_candidates', 's13_checks', 's14_rating']
only = sys.argv[1:]
os.makedirs('outputs/study/logs', exist_ok=True)
for step in [s for s in STEPS if not only or s.split('_')[0] in only] + ['build_report'] + ([] if only and 's15' not in only else ['s15_verify']):   # s15 last: it checks the finished numbers
    t = time.time()
    with open(f'outputs/study/logs/{step}.log', 'w', encoding='utf-8') as log:
        code = subprocess.call([sys.executable, f'scripts/study/{step}.py'], stdout=log, stderr=log, env={**os.environ, 'PYTHONUTF8': '1'})
    print(step, 'ok' if code == 0 else f'FAILED (see outputs/study/logs/{step}.log)', round(time.time() - t), 's', flush=True)
    if code:
        sys.exit(code)
if not os.path.exists('outputs/study/rating_sheet.html'):   # never overwrite a sheet someone may be filling in
    subprocess.call([sys.executable, 'scripts/study/make_rating_sheet.py'])
