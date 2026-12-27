"""Embed a CSV/parquet into BrandLex_Viz.html (replaces the /*__DATA__*/null placeholder) -> standalone dashboard HTML.
Usage: python scripts/viz.py <data.csv|.parquet> [out.html] [max_rows]   Colab: from viz import viz; viz(df)"""
import sys, os, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); TPL = os.path.join(HERE, '..', 'tools', 'BrandLex_Viz_offline.html')  # libraries inlined (no CDN); original template kept as BrandLex_Viz.html
def build(df, out, n=50000, tpl=TPL):
    h = open(tpl, encoding='utf-8').read(); assert '/*__DATA__*/null' in h
    open(out, 'w', encoding='utf-8').write(h.replace('/*__DATA__*/null', df.head(n).to_json(orient='records', date_format='iso', force_ascii=False).replace('</', '<\\/')))
    return out
def viz(df, path=None, n=50000):  # Colab helper
    from IPython.display import HTML, display
    p = path or '/content/drive/MyDrive/BrandLex_persist/BrandLex_Viz.html'; h = open(p, encoding='utf-8').read()
    display(HTML(h.replace('/*__DATA__*/null', df.head(n).to_json(orient='records', date_format='iso').replace('</', '<\\/'))))
if __name__ == '__main__':
    src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(os.path.basename(src))[0] + '_viz.html'
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 50000
    df = pd.read_parquet(src) if src.endswith('.parquet') else pd.read_csv(src, keep_default_na=False)
    print(build(df, out, n), len(df))
