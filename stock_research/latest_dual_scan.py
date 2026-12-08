import json,collections
from pathlib import Path
import numpy as np
import pandas as pd
import yfinance as yf
from strict_platform_scan import BASE
from scan_midcap import universe
from platform_recheck import screen as platform, tests as platform_tests
from qa_scan import candle, tests as candle_tests
from platform_four_way import mirrored, internal, tests as six_tests
ASOF="2026-12-07"
def main():
    six_tests()
    names=sorted({str(t).replace(".","-") for t in set(pd.read_csv(BASE+"/manifest.csv")["ticker"].astype(str))|set(universe())})
    cache=Path("ohlcv_cache");cache.mkdir(exist_ok=True)
    out=dict(asof=ASOF,universe=len(names),platform=[],candle=[],A2=[],B1=[],B2=[],failed=[],valid_platform=0,valid_candle=0)
    stages=collections.Counter()
    for k in range(0,len(names),40):
        batch=names[k:k+40]
        try:
            data=yf.download(batch,start="2025-09-01",end="2026-12-08",auto_adjust=True,group_by="ticker",threads=True,progress=False,timeout=25)
        except Exception as e:
            out["failed"].extend([[t,str(e)] for t in batch]);continue
        for t in batch:
            try:
                df=data[t].dropna(subset=["Open","High","Low","Close","Volume"]).sort_index()
                df=df[~df.index.duplicated()].loc[:ASOF]
                if len(df)<245 or str(df.index[-1])[:10]!=ASOF:raise ValueError("short or stale history")
                a=df[["Open","High","Low","Close","Volume"]].to_numpy(float)
                dates=df.index.strftime("%Y-%m-%d").tolist()
                df.to_parquet(cache/(t+".parquet"))
                if not np.isfinite(a).all() or np.any(a[:,1]+1e-6<np.maximum(a[:,0],a[:,3])) or np.any(a[:,2]-1e-6>np.minimum(a[:,0],a[:,3])):raise ValueError("invalid OHLC")
                p,s=platform(a,dates,t);stages.update(s);out["valid_platform"]+=1
                if p:out["platform"].append(p)
                m=mirrored(a,dates,t)
                if m:out["B1"].append(m)
                for m in internal(a,dates,t):out[m["kind"]].append(m)
                if np.any(a[:,1]<np.maximum(a[:,0],a[:,3])) or np.any(a[:,2]>np.minimum(a[:,0],a[:,3])):raise ValueError("candle strict OHLC check")
                out["candle"].extend(candle(a,dates,t));out["valid_candle"]+=1
            except Exception as e:out["failed"].append([t,str(e)])
        print("PROGRESS",k+len(batch),len(names),flush=True)
    out["platform_stages"]=dict(stages)
    Path("latest_dual_results.json").write_text(json.dumps(out,indent=2))
    print("LATEST_DUAL_RESULT",json.dumps(out),flush=True)
    assert out["valid_platform"]>0 and out["valid_candle"]>0
if __name__=="__main__":main()
