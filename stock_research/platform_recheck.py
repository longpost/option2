import json,collections
from pathlib import Path
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view
ASOF="2026-11-27"

def retest(h,l,c,u,b):
    if np.min(c[b+2:])<u*.99 or np.min(l[b+2:])<u*.985:return None,"break_failed"
    # Establish a real excursion, then inspect the complete remaining path.
    away=np.flatnonzero((h[b+1:]>=u*1.04)&(l[b+1:]>u*1.02))
    if not len(away):return None,"no_departure"
    dep=b+1+int(away[0])
    if dep>=len(c)-1:return None,"no_pullback"
    # No earlier distinct return followed by a new advance, even before a later peak.
    g=l[dep+1:]/u-1; cg=c[dep+1:]/u-1
    if not 0<=cg[-1]<=.04:return None,"not_near"
    touches=np.flatnonzero(g<=.015)
    if len(touches):
        f=int(touches[0])
        if np.any(g[f:]>.025) or cg[-1]>np.min(cg[f:])+.015:return None,"rebound_or_second"
        if f<len(g)-6:return None,"old_touch"
        first=dep+1+f
    else:
        first=None
        if g[-1]>np.min(g)+.007 or cg[-1]>np.min(cg)+.007:return None,"not_approaching"
    peak=dep+int(np.argmax(h[dep:]))
    if peak>=len(c)-1 or h[peak]<=c[-1]*1.015:return None,"no_pullback"
    return (dep,first,peak),"match"

def screen(a,dates,t):
    o,h,l,c,v=a.T;n=len(c);hits=[];stages=set()
    ph=np.flatnonzero(h[3:-3]>=sliding_window_view(h,7).max(axis=1))+3
    pl=np.flatnonzero(l[3:-3]<=sliding_window_view(l,7).min(axis=1))+3
    # Find actual breakout dates first, then reconstruct preceding resistance.
    for b in range(max(65,n-85),n-2):
        if c[b]<=c[b-1]:continue
        for anchor in ph[(ph<b-3)&(ph>=b-240)]:
            u0=h[anchor]
            if not 0<=c[-1]/u0-1<=.065:continue
            if min(c[b:b+2])<u0*1.005:continue
            for days in [60,75,90,105,120,150,180,210,240]:
                s=b-days
                if s<0 or anchor<s:continue
                hp=ph[(ph>=s)&(ph<b-2)]
                hp=hp[np.abs(h[hp]/u0-1)<=.02]
                if len(hp)<2 or hp[-1]-hp[0]<max(12,days*.25):continue
                u=float(np.median(h[hp]))
                if not 0<=c[-1]/u-1<=.04:continue
                if min(c[b:b+2])<u*1.015 or c[b-1]>u*1.015:continue
                stages.add("resistance")
                w=c[s:b];wh=h[s:b];wl=l[s:b]
                if np.mean(w<=u*1.015)<.95 or max(wh)>u*1.04:continue
                lp=pl[(pl>=s)&(pl<b-2)]
                if len(lp)<2:continue
                d=float(np.quantile(l[lp],.25));width=u-d
                if not .04<=width/d<=.40:continue
                # Require actual oscillations, not a single rising trend.
                low=lp[l[lp]<=u-.45*width]
                if not len(low):continue
                if not any(hp[0]<x<hp[-1] for x in low):continue
                if abs(np.median(w[:15])-np.median(w[-15:]))>.65*width:continue
                stages.add("platform")
                r,reason=retest(h,l,c,u,b)
                stages.add(reason)
                if r is None:continue
                dep,first,peak=r
                hits.append(dict(ticker=t,upper=round(u,2),lower=round(d,2),close=round(c[-1],2),distance_pct=round((c[-1]/u-1)*100,2),platform_start=dates[s],platform_end=dates[b-1],platform_days=days,upper_tests=[dates[x] for x in hp],upper_test_prices=h[hp].round(2).tolist(),breakout=dates[b],departure=dates[dep],peak_date=dates[peak],peak=round(h[peak],2),first_touch=dates[first] if first is not None else None,stage="first_touch" if first is not None else "approaching",recent_ohlc=a[-12:,:4].round(2).tolist(),recent_dates=dates[-12:],score=len(hp)*2+len(low)))
    return (max(hits,key=lambda x:(x["score"],x["platform_days"])) if hits else None),stages

def tests():
    c=np.array([102,104,108,106,104,103.]);h=c+.5;l=c-.5
    assert retest(h,l,c,100,0)[0] is not None
    c=np.array([102,105,108,101,107,103.]);h=c+.5;l=c-.5
    assert retest(h,l,c,100,0)[0] is None
    c=np.array([102,105,108,98,104,103.]);h=c+.5;l=c-.5
    assert retest(h,l,c,100,0)[0] is None
    print("PLATFORM_TESTS_PASS 3",flush=True)
def main():
    tests();counts=collections.Counter();hits=[];errors=[];valid=0
    for f in sorted(Path("ohlcv_cache").glob("*.parquet")):
        try:
            df=pd.read_parquet(f).sort_index();df.columns=[str(x).lower() for x in df.columns]
            df=df[["open","high","low","close","volume"]].dropna()
            dates=df.index.strftime("%Y-%m-%d").tolist()
            if len(df)<245 or dates[-1]!=ASOF:raise ValueError("stale or short")
            a=df.to_numpy(float)
            if not np.isfinite(a).all() or np.any(a[:,1]+1e-6<np.maximum(a[:,0],a[:,3])) or np.any(a[:,2]-1e-6>np.minimum(a[:,0],a[:,3])):raise ValueError("invalid OHLC")
            x,stages=screen(a,dates,f.stem);valid+=1
            counts.update(stages)
            if x:hits.append(x)
        except Exception as e:errors.append([f.stem,str(e)])
        if (valid+len(errors))%100==0:print("PROGRESS",valid,dict(counts),flush=True)
    result=dict(asof=ASOF,valid=valid,errors=errors,stage_counts=dict(counts),matches=hits)
    Path("platform_recheck_results.json").write_text(json.dumps(result,indent=2))
    print("PLATFORM_RECHECK_RESULT",json.dumps(result),flush=True)
    assert valid>0
if __name__=="__main__":main()
