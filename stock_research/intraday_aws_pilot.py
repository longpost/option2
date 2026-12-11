import os,sys,json,time,sqlite3,threading,math,logging
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
import yfinance as yf
import exchange_calendars as xc
logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s")
ET=ZoneInfo("America/New_York")
ROOT="/opt/stock-intraday"
SEED=[{"ticker":"ADP","kind":"A1","rail":310.98,"up":False,"prior":False,"close":316.38,"origin":"2026-09-01","asof":"2026-12-10"},{"ticker":"AEE","kind":"A1","rail":108.42,"up":False,"prior":False,"close":109.12,"origin":"2026-08-11","asof":"2026-12-10"},{"ticker":"AHR","kind":"A1","rail":59.54,"up":False,"prior":False,"close":61.31,"origin":"2026-02-03","asof":"2026-12-10"},{"ticker":"BSY","kind":"A1","rail":40.08,"up":False,"prior":False,"close":40.72,"origin":"2025-12-30","asof":"2026-12-10"},{"ticker":"CHH","kind":"A1","rail":121.25,"up":False,"prior":False,"close":121.48,"origin":"2026-01-30","asof":"2026-12-10"},{"ticker":"CLX","kind":"A1","rail":108.84,"up":False,"prior":False,"close":112.37,"origin":"2026-03-11","asof":"2026-12-10"},{"ticker":"CMCSA","kind":"A1","rail":26.19,"up":False,"prior":True,"close":26.28,"origin":"2026-05-05","asof":"2026-12-10"},{"ticker":"CR","kind":"A1","rail":213.1,"up":False,"prior":False,"close":215.37,"origin":"2026-09-02","asof":"2026-12-10"},{"ticker":"CSL","kind":"A1","rail":393.47,"up":False,"prior":False,"close":401.03,"origin":"2026-04-23","asof":"2026-12-10"},{"ticker":"CUBE","kind":"A1","rail":42.08,"up":False,"prior":False,"close":43.69,"origin":"2026-03-27","asof":"2026-12-10"},{"ticker":"DUK","kind":"A1","rail":126.38,"up":False,"prior":False,"close":129.09,"origin":"2025-11-19","asof":"2026-12-10"},{"ticker":"ELAN","kind":"A1","rail":27.39,"up":False,"prior":True,"close":28.03,"origin":"2026-02-05","asof":"2026-12-10"},{"ticker":"ENSG","kind":"A1","rail":185.88,"up":False,"prior":False,"close":192.82,"origin":"2026-05-01","asof":"2026-12-10"},{"ticker":"EVRG","kind":"A1","rail":83.2,"up":False,"prior":False,"close":83.56,"origin":"2026-08-05","asof":"2026-12-10"},{"ticker":"FOX","kind":"A1","rail":61.28,"up":False,"prior":True,"close":63.46,"origin":"2026-05-04","asof":"2026-12-10"},{"ticker":"FOXA","kind":"A1","rail":68.81,"up":False,"prior":True,"close":70.79,"origin":"2026-05-05","asof":"2026-12-10"},{"ticker":"FTV","kind":"A1","rail":62.79,"up":False,"prior":False,"close":63.95,"origin":"2025-11-12","asof":"2026-12-10"},{"ticker":"GEHC","kind":"A1","rail":75.74,"up":False,"prior":False,"close":77.84,"origin":"2026-03-30","asof":"2026-12-10"},{"ticker":"HZN","kind":"A1","rail":74.61,"up":False,"prior":False,"close":77.15,"origin":"2025-10-31","asof":"2026-12-10"},{"ticker":"ITT","kind":"A1","rail":218.41,"up":False,"prior":False,"close":221.07,"origin":"2026-08-13","asof":"2026-12-10"},{"ticker":"KDP","kind":"A1","rail":32.92,"up":False,"prior":True,"close":33.09,"origin":"2026-01-28","asof":"2026-12-10"},{"ticker":"KNSL","kind":"A1","rail":392.61,"up":False,"prior":False,"close":401.19,"origin":"2026-07-20","asof":"2026-12-10"},{"ticker":"LYV","kind":"A1","rail":188,"up":False,"prior":False,"close":193.38,"origin":"2026-06-15","asof":"2026-12-10"},{"ticker":"RGA","kind":"A1","rail":249.1,"up":False,"prior":True,"close":250.28,"origin":"2026-07-15","asof":"2026-12-10"},{"ticker":"RLI","kind":"A1","rail":62.56,"up":False,"prior":False,"close":64.66,"origin":"2026-06-25","asof":"2026-12-10"},{"ticker":"ROIV","kind":"A1","rail":42.37,"up":False,"prior":False,"close":43.25,"origin":"2026-06-30","asof":"2026-12-10"},{"ticker":"SO","kind":"A1","rail":93,"up":False,"prior":False,"close":93.93,"origin":"2026-08-11","asof":"2026-12-10"},{"ticker":"SOLS","kind":"A1","rail":66.64,"up":False,"prior":False,"close":67.43,"origin":"2026-07-24","asof":"2026-12-10"},{"ticker":"THG","kind":"A1","rail":233.39,"up":False,"prior":False,"close":235.61,"origin":"2026-07-16","asof":"2026-12-10"},{"ticker":"TKO","kind":"A1","rail":201.86,"up":False,"prior":True,"close":208.36,"origin":"2026-07-08","asof":"2026-12-10"},{"ticker":"VFC","kind":"A1","rail":17.36,"up":False,"prior":False,"close":17.97,"origin":"2026-06-23","asof":"2026-12-10"},{"ticker":"VRSN","kind":"A1","rail":313.48,"up":False,"prior":False,"close":321.97,"origin":"2026-09-01","asof":"2026-12-10"},{"ticker":"WEC","kind":"A1","rail":114.51,"up":False,"prior":False,"close":117.49,"origin":"2025-11-19","asof":"2026-12-10"},{"ticker":"WELL","kind":"A1","rail":241.12,"up":False,"prior":False,"close":250.76,"origin":"2026-08-14","asof":"2026-12-10"},{"ticker":"WMT","kind":"A1","rail":120.6,"up":False,"prior":False,"close":124.62,"origin":"2026-06-02","asof":"2026-12-10"},{"ticker":"WWD","kind":"A1","rail":341.63,"up":False,"prior":False,"close":351.87,"origin":"2026-09-02","asof":"2026-12-10"},{"ticker":"YUM","kind":"A1","rail":162.21,"up":False,"prior":False,"close":167.96,"origin":"2025-12-10","asof":"2026-12-10"},{"ticker":"AIG","kind":"A2","rail":73.6223,"up":False,"prior":False,"close":75.69000244140625,"origin":"2026-06-16","asof":"2026-12-10"},{"ticker":"CNO","kind":"A2","rail":51.0047,"up":False,"prior":False,"close":52.099998474121094,"origin":"2026-06-29","asof":"2026-12-10"},{"ticker":"IEX","kind":"A2","rail":219.5106,"up":False,"prior":True,"close":223.52999877929688,"origin":"2026-07-09","asof":"2026-12-10"},{"ticker":"TFC","kind":"A2","rail":41.8198,"up":False,"prior":False,"close":42.93000030517578,"origin":"2025-10-20","asof":"2026-12-10"},{"ticker":"VLY","kind":"A2","rail":12.33,"up":False,"prior":False,"close":12.470000267028809,"origin":"2026-04-08","asof":"2026-12-10"},{"ticker":"CASY","kind":"B1","rail":761.4546,"up":True,"prior":False,"close":741.3200073242188,"origin":"2026-04-29","asof":"2026-12-10"},{"ticker":"CNC","kind":"C2","rail":61.02,"up":False,"prior":False,"close":61.85,"origin":"2026-12-09","asof":"2026-12-10"},{"ticker":"CUZ","kind":"C2","rail":28.99,"up":False,"prior":False,"close":29.11,"origin":"2026-12-09","asof":"2026-12-10"},{"ticker":"CYTK","kind":"C2","rail":52.02,"up":False,"prior":False,"close":52.32,"origin":"2026-12-08","asof":"2026-12-10"},{"ticker":"EW","kind":"C2","rail":104.12,"up":False,"prior":False,"close":105.06,"origin":"2026-12-04","asof":"2026-12-10"},{"ticker":"FFIN","kind":"C2","rail":26.74,"up":False,"prior":False,"close":26.85,"origin":"2026-12-09","asof":"2026-12-10"},{"ticker":"FTNT","kind":"C2","rail":169.88,"up":False,"prior":False,"close":171.39,"origin":"2026-12-08","asof":"2026-12-10"},{"ticker":"OPCH","kind":"C1","rail":31.58,"up":True,"prior":False,"close":31.54,"origin":"2026-12-08","asof":"2026-12-10"},{"ticker":"SNPS","kind":"C2","rail":437.24,"up":False,"prior":False,"close":442.37,"origin":"2026-12-09","asof":"2026-12-10"}]
CAL=xc.get_calendar("XNYS")
DB=sqlite3.connect(ROOT+"/events.sqlite",check_same_thread=False)
DB.execute("PRAGMA journal_mode=WAL")
DB.execute("CREATE TABLE IF NOT EXISTS events (ticker TEXT,kind TEXT,origin TEXT,rail REAL,stage TEXT,ts TEXT,price REAL,source TEXT,PRIMARY KEY(ticker,kind,origin,rail,stage))")
DB.commit()
LOCK=threading.Lock()
SEEN={}
BY={}
for r in SEED:
    BY.setdefault(r["ticker"],[]).append(r)
def session():
    now=datetime.now(ET)
    day=now.date().isoformat()
    if not CAL.is_session(day): return None
    return day if CAL.session_open(day).timestamp() <= now.timestamp() <= CAL.session_close(day).timestamp()+120 else None
def process(ticker,ts,high,low,source):
    if not all(math.isfinite(v) and v>0 for v in (high,low)) or high<low:return
    d=datetime.fromtimestamp(ts,ET)
    if d.date().isoformat()!="2026-12-11" or not CAL.is_session(d.date().isoformat()):return
    day=d.date().isoformat()
    if not CAL.session_open(day).timestamp() <= ts < CAL.session_close(day).timestamp():return
    if ts>time.time()+5:return
    for r in BY.get(ticker,[]):
        if r["prior"]:continue
        edge=r["rail"]; p=high if r["up"] else low
        gap=(edge-p)/edge if r["up"] else (p-edge)/edge
        stages=[s for s,ok in [("near_2pct",gap<=.02),("near_halfpct",gap<=.005),("reached_or_crossed",gap<=0),("crossed",gap<0)] if ok]
        with LOCK:
            SEEN[ticker]=max(ts,SEEN.get(ticker,0))
            for s in stages:
                cur=DB.execute("INSERT OR IGNORE INTO events VALUES (?,?,?,?,?,?,?,?)",(ticker,r["kind"],r["origin"],edge,s,datetime.fromtimestamp(ts,timezone.utc).isoformat(),p,source))
                if cur.rowcount:logging.info("PILOT_EVENT %s",json.dumps(dict(ticker=ticker,kind=r["kind"],rail=edge,stage=s,price=p,ts=ts,source=source)))
                else: DB.execute("UPDATE events SET ts=?,price=?,source=? WHERE ticker=? AND kind=? AND origin=? AND rail=? AND stage=? AND ts>?",(datetime.fromtimestamp(ts,timezone.utc).isoformat(),p,source,ticker,r["kind"],r["origin"],edge,s,datetime.fromtimestamp(ts,timezone.utc).isoformat()))
            DB.commit()
def on_message(msg):
    try:
        t=msg.get("id")
        if t not in BY or "price" not in msg:return
        ts=float(msg["time"])
        if ts>1e12:ts/=1000
        p=float(msg["price"])
        process(t,ts,p,p,"yahoo_websocket")
    except Exception as e:logging.warning("tick error %s",e)
def websocket():
    while True:
        if session()!="2026-12-11":time.sleep(30);continue
        try:
            with yf.WebSocket(verbose=False) as ws:
                ws.subscribe(list(BY))
                logging.info("Subscribed %s pilot symbols",len(BY))
                ws.listen(on_message)
        except Exception as e:logging.warning("WS reconnect %s",e);time.sleep(15)
def minutes():
    names=list(BY)
    while True:
        if session()!="2026-12-11":time.sleep(30);continue
        start=time.monotonic()
        for i in range(0,len(names),20):
            batch=names[i:i+20]
            try:
                data=yf.download(batch,period="1d",interval="1m",auto_adjust=False,group_by="ticker",threads=4,progress=False,timeout=12)
                for t in batch:
                    if t not in data.columns.get_level_values(0):continue
                    df=data[t].dropna(subset=["High","Low"])
                    for ts,b in df.iterrows():
                        if ts.tzinfo is None:continue
                        epoch=ts.timestamp()
                        process(t,epoch,float(b.High),float(b.Low),"yahoo_1m")
                logging.info("minute batch %d returned %d",i,len(data))
            except Exception as e:logging.warning("minute fetch %s",e)
        with LOCK:
            fresh=sum(time.time()-ts<=180 for ts in SEEN.values())
            logging.info("PILOT_HEALTH symbols=%d fresh=%d total_seen=%d events=%d",len(BY),fresh,len(SEEN),DB.execute("SELECT count(*) FROM events").fetchone()[0])
        time.sleep(max(5,60-(time.monotonic()-start)))
if __name__=="__main__":
    logging.info("PILOT_START seed=2026-12-10 only target session=2026-12-11 rails=%d symbols=%d previously crossed=%d",len(SEED),len(BY),sum(r["prior"] for r in SEED))
    threading.Thread(target=websocket,daemon=True).start()
    minutes()
