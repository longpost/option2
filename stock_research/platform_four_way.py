import json,collections
from pathlib import Path
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view
from platform_recheck import screen as original, tests as original_tests
from qa_scan import candle, tests as candle_tests
ASOF="2026-12-04"

def mirror(a):
    # Reciprocal transformation preserves positive prices and reverses highs/lows.
    b=a.copy();b[:,0]=1/a[:,0];b[:,1]=1/a[:,2];b[:,2]=1/a[:,1];b[:,3]=1/a[:,3]
    return b

def outside_up(a,dates,t):
    x,_=original(mirror(a),dates,t)
    if not x:return None
    # Original output rounds prices to cents, so normalize before calling instead.
    return x

def mirrored(a,dates,t):
    scale=float(np.median(a[:,3])**2)
    b=mirror(a);b[:,:4]*=scale
    x,_=original(b,dates,t)
    if not x:return None
    rail=scale/x["upper"]; upper=scale/x["lower"]
    return dict(ticker=t,kind="B1",upper=round(upper,4),lower=round(rail,4),rail=round(rail,4),close=float(a[-1,3]),distance_pct=round((1-a[-1,3]/rail)*100,3),platform_start=x["platform_start"],platform_end=x["platform_end"],platform_days=x["platform_days"],breakout=x["breakout"],first_touch=x["first_touch"],stage=x["stage"],score=x["score"],recent_ohlc=a[-12:,:4].round(4).tolist(),recent_dates=dates[-12:])

def leg(h,l,c,u,d,start,side):
    width=u-d
    if side=="upper":
        near=(u-h)/width; close=(u-c)/width; opposite=(l-d)/width
        pricegap=(u-c[-1])/u
    else:
        near=(l-d)/width; close=(c-d)/width; opposite=(u-h)/width
        pricegap=(c[-1]-d)/d
    if not 0<=pricegap<=.04 or not 0<=close[-1]<=.25:return None
    # Start only at the most recent visit to opposite side, not a later local pivot.
    visits=np.flatnonzero(opposite[start:-1]<=.20)
    if not len(visits):return None
    dep=start+int(visits[-1])
    if dep>=len(c)-2:return None
    g=near[dep+1:];cg=close[dep+1:]
    if np.min(g)<-.05 or np.min(cg)<0:return None
    if g[-1]>.20:return None
    # Require travel through the interior; earlier near-touch followed by exit disqualifies.
    if g[0]<.45:return None
    q=np.flatnonzero(g<=.20)
    if not len(q):return None
    f=int(q[0])
    if f<len(g)-6 or np.any(g[f:]>.20):return None
    if np.any(g[f:-1]<=0):return None
    if g[-1]>np.min(g[f:])+.05 or cg[-1]>np.min(cg[f:])+.05:return None
    return dep,dep+1+f

def internal_reference(a,dates,t):
    o,h,l,c,v=a.T;n=len(c);hits={}
    ph=np.flatnonzero(h[3:-3]>=sliding_window_view(h,7).max(axis=1))+3
    pl=np.flatnonzero(l[3:-3]<=sliding_window_view(l,7).min(axis=1))+3
    # Fit the platform before the current traverse, then keep its rails fixed.
    for end in range(max(60,n-65),n-3):
        for days in [60,75,90,105,120,150,180,210,240]:
            s=end-days
            if s<0:continue
            hp=ph[(ph>=s)&(ph<end-3)];lp=pl[(pl>=s)&(pl<end-3)]
            if len(hp)<2 or len(lp)<2:continue
            for ai in hp:
                H=hp[np.abs(h[hp]/h[ai]-1)<=.02]
                if len(H)<2 or H[-1]-H[0]<max(12,days*.25):continue
                u=float(np.median(h[H]))
                for bi in lp:
                    L=lp[np.abs(l[lp]/l[bi]-1)<=.02]
                    if len(L)<2 or L[-1]-L[0]<max(12,days*.25):continue
                    d=float(np.median(l[L]));w=u-d
                    if d<=0 or not .04<=w/d<=.40:continue
                    if not d<=c[-1]<=u:continue
                    if min((u-c[-1])/u,(c[-1]-d)/d)>.04:continue
                    if np.mean((c[s:end]>=d-.10*w)&(c[s:end]<=u+.10*w))<.95:continue
                    if max(h[s:])>u+.12*w or min(l[s:])<d-.12*w:continue
                    if np.any(c[end:]>u) or np.any(c[end:]<d):continue
                    ev=sorted([(i,1) for i in H]+[(i,0) for i in L])
                    alt=sum(x[1]!=y[1] for x,y in zip(ev,ev[1:]))
                    if alt<3:continue
                    if abs(np.median(c[s:s+15])-np.median(c[end-15:end]))>.65*w:continue
                    for side,kind,rail in [("upper","B2",u),("lower","A2",d)]:
                        r=leg(h,l,c,u,d,end-1,side)
                        if not r:continue
                        dep,f=r;score=2*(len(H)+len(L))+alt
                        x=dict(ticker=t,kind=kind,upper=round(u,4),lower=round(d,4),rail=round(rail,4),close=float(c[-1]),distance_pct=round(abs(c[-1]/rail-1)*100,3),platform_start=dates[s],platform_end=dates[end-1],platform_days=days,upper_tests=[dates[i] for i in H],lower_tests=[dates[i] for i in L],departure=dates[dep],first_near=dates[f],score=score,recent_ohlc=a[-12:,:4].round(4).tolist(),recent_dates=dates[-12:])
                        if kind not in hits or score>hits[kind]["score"]:hits[kind]=x
    return list(hits.values())

def internal(a,dates,t):
    o,h,l,c,v=a.T;n=len(c);hits={}
    ph=np.flatnonzero(h[3:-3]>=sliding_window_view(h,7).max(axis=1))+3
    pl=np.flatnonzero(l[3:-3]<=sliding_window_view(l,7).min(axis=1))+3
    # Fit the platform before the current traverse, then keep its rails fixed.
    for end in range(max(60,n-65),n-3):
        for days in [60,75,90,105,120,150,180,210,240]:
            s=end-days
            if s<0:continue
            hp=ph[(ph>=s)&(ph<end-3)];lp=pl[(pl>=s)&(pl<end-3)]
            if len(hp)<2 or len(lp)<2:continue
            maxh=float(np.max(h[s:]));minl=float(np.min(l[s:]));maxc=float(np.max(c[end:]));minc=float(np.min(c[end:]));last=c[-1]
            # Necessary conditions derived from the original width and containment rules.
            highs=[];lows=[];seenH=set();seenL=set()
            for ai in hp:
                H=hp[np.abs(h[hp]/h[ai]-1)<=.02]
                if len(H)<2 or H[-1]-H[0]<max(12,days*.25):continue
                key=tuple(H)
                if key in seenH:continue
                seenH.add(key)
                u=float(np.median(h[H]))
                if u<maxc or u<last:continue
                highs.append((H,u))
            if not highs:continue
            for bi in lp:
                L=lp[np.abs(l[lp]/l[bi]-1)<=.02]
                if len(L)<2 or L[-1]-L[0]<max(12,days*.25):continue
                key=tuple(L)
                if key in seenL:continue
                seenL.add(key)
                d=float(np.median(l[L]))
                if d>minc or d>last:continue
                lows.append((L,d))
            for H,u in highs:
                for L,d in lows:
                    w=u-d
                    if d<=0 or not .04<=w/d<=.40:continue
                    if not d<=c[-1]<=u:continue
                    if min((u-c[-1])/u,(c[-1]-d)/d)>.04:continue
                    if maxh>u+.12*w or minl<d-.12*w:continue
                    if np.mean((c[s:end]>=d-.10*w)&(c[s:end]<=u+.10*w))<.95:continue
                    if maxc>u or minc<d:continue
                    ev=sorted([(i,1) for i in H]+[(i,0) for i in L])
                    alt=sum(x[1]!=y[1] for x,y in zip(ev,ev[1:]))
                    if alt<3:continue
                    if abs(np.median(c[s:s+15])-np.median(c[end-15:end]))>.65*w:continue
                    for side,kind,rail in [("upper","B2",u),("lower","A2",d)]:
                        r=leg(h,l,c,u,d,end-1,side)
                        if not r:continue
                        dep,f=r;score=2*(len(H)+len(L))+alt
                        x=dict(ticker=t,kind=kind,upper=round(u,4),lower=round(d,4),rail=round(rail,4),close=float(c[-1]),distance_pct=round(abs(c[-1]/rail-1)*100,3),platform_start=dates[s],platform_end=dates[end-1],platform_days=days,upper_tests=[dates[i] for i in H],lower_tests=[dates[i] for i in L],departure=dates[dep],first_near=dates[f],score=score,recent_ohlc=a[-12:,:4].round(4).tolist(),recent_dates=dates[-12:])
                        if kind not in hits or score>hits[kind]["score"]:hits[kind]=x
    return list(hits.values())

def tests():
    original_tests();candle_tests()
    a=np.array([[10.,12,9,11,100],[11,13,10,12,100]])
    assert np.allclose(mirror(mirror(a)),a)
    assert np.all(mirror(a)[:,1]>=mirror(a)[:,2])
    c=np.array([91,94,96,98,99.]);h=c+.2;l=c-.2
    assert leg(h,l,c,100,90,0,"upper") is not None
    c=np.array([99,96,94,92,91.]);h=c+.2;l=c-.2
    assert leg(h,l,c,100,90,0,"lower") is not None
    c=np.array([91,94,99,95,99.]);h=c+.2;l=c-.2
    assert leg(h,l,c,100,90,0,"upper") is None
    c=np.array([91,94,96,101,99.]);h=c+.2;l=c-.2
    assert leg(h,l,c,100,90,0,"upper") is None
    print("NEW_TESTS_PASS 6",flush=True)

def main():
    tests();out=dict(asof=ASOF,valid=0,errors=[],A1=[],A2=[],B1=[],B2=[],C1=[],C2=[])
    for f in sorted(Path("ohlcv_cache").glob("*.parquet")):
        try:
            df=pd.read_parquet(f).sort_index();df.columns=[str(x).lower() for x in df.columns]
            df=df[["open","high","low","close","volume"]].dropna()
            dates=df.index.strftime("%Y-%m-%d").tolist();a=df.to_numpy(float)
            if len(a)<245 or dates[-1]!=ASOF:raise ValueError("short or stale")
            if not np.isfinite(a).all() or np.min(a[:,:4])<=0 or np.any(a[:,1]+1e-6<np.maximum(a[:,0],a[:,3])) or np.any(a[:,2]-1e-6>np.minimum(a[:,0],a[:,3])):raise ValueError("invalid OHLC")
            out["valid"]+=1
            p,_=original(a,dates,f.stem)
            if p:out["A1"].append(p)
            p=mirrored(a,dates,f.stem)
            if p:out["B1"].append(p)
            for p in internal(a,dates,f.stem):out[p["kind"]].append(p)
            if not (np.any(a[:,1]<np.maximum(a[:,0],a[:,3])) or np.any(a[:,2]>np.minimum(a[:,0],a[:,3]))):
                for p in candle(a,dates,f.stem):out["C1" if p["side"]=="upper" else "C2"].append(p)
        except Exception as e:out["errors"].append([f.stem,str(e)])
        if (out["valid"]+len(out["errors"]))%100==0:print("PROGRESS",out["valid"],flush=True)
    Path("four_way_results.json").write_text(json.dumps(out,indent=2))
    print("FOUR_WAY_RESULT",json.dumps(out),flush=True)
    assert out["valid"]>0
if __name__=="__main__":main()
