#!/usr/bin/env python3
"""Opt-in Colab rebuild + sector generation. Original archive is never overwritten."""
import argparse, json, shutil, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def call(args,cwd=ROOT):
    print("+", " ".join(map(str,args)),flush=True)
    subprocess.run([str(x) for x in args],cwd=cwd,check=True)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,default=ROOT/"runtime/brandkit")
    p.add_argument("--coined",type=int,default=25000)
    p.add_argument("--briefs",nargs="*",default=None)
    p.add_argument("--install",action="store_true",help="Install brandkit dependencies in current Python environment")
    p.add_argument("--rebuild",action="store_true",help="Re-download/retrain instead of reusing a completed build")
    a=p.parse_args(); cfg=json.loads((ROOT/"config/discovery.json").read_text())
    work=a.work.resolve()
    if not work.exists(): shutil.copytree(ROOT/"legacy/brandkit",work)
    if a.install: call([sys.executable,"-m","pip","install","-r",work/"requirements.txt"])
    marker=work/".build_complete"
    if a.rebuild or not marker.exists():
        call([sys.executable,"run_all.py"],work)
        marker.write_text("Pipeline exited successfully. Inspect results before using.\n")
    extra=[work/"out/brandable_words.csv",work/"out/brandable_coined.csv"]
    for i,(brief,seeds) in enumerate(cfg["briefs"].items()):
        if a.briefs and brief not in a.briefs: continue
        out=work/"out"/f"generated_{brief}.csv"
        if a.rebuild or not out.exists():
            temp=out.with_suffix(".partial.csv")
            call([sys.executable,"generate.py","--seeds",*seeds,"--coined",str(a.coined),"--max-letters",str(cfg["max_letters"]),"--seed",str(cfg["seed"]+i),"--top","20","--out",temp],work)
            temp.replace(out)
        extra.append(out)
    call([sys.executable,ROOT/"scripts/shortlist.py","--extra",*extra,"--out",ROOT/"outputs/expanded"])
if __name__=="__main__": main()
