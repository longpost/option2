import ast,json,sqlite3,subprocess,datetime,boto3,re
from botocore.config import Config
ROOT="/opt/stock-intraday"
BUCKET="stock-intraday-dashboard-v2-snapshot-vyms2xfdki1h"
tree=ast.parse(open(ROOT+"/pilot.py").read())
seed=next(ast.literal_eval(x.value) for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="SEED" for t in x.targets))
with sqlite3.connect("file:"+ROOT+"/events.sqlite?mode=ro",uri=True,timeout=5) as db:
    db.row_factory=sqlite3.Row
    rows=[dict(x) for x in db.execute("select * from events order by ts desc")]
counts={}
for row in rows: counts[row["stage"]]=counts.get(row["stage"],0)+1
svc=subprocess.run(["systemctl","is-active","stock-intraday"],capture_output=True,text=True).stdout.strip()
health=""
# Health from journal if accessible, otherwise optional.
p=subprocess.run(["journalctl","-u","stock-intraday","-n","200","--no-pager","-o","cat"],capture_output=True,text=True)
for line in reversed(p.stdout.splitlines()):
    if "PILOT_HEALTH " in line:
        health=line.split("PILOT_HEALTH ",1)[1];break
data={"generated":datetime.datetime.now(datetime.timezone.utc).isoformat(),"session":"2026-12-11","pool":len(seed),"eligible":sum(not x["prior"] for x in seed),"events":rows,"counts":counts,"service":svc,"health":health}
s3=boto3.client("s3",region_name="us-east-1",config=Config(connect_timeout=4,read_timeout=10,retries={"total_max_attempts":3,"mode":"standard"}))
s3.put_object(Bucket=BUCKET,Key="latest.json",Body=json.dumps(data).encode(),ContentType="application/json",CacheControl="no-store",ServerSideEncryption="AES256")
print(json.dumps({k:v for k,v in data.items() if k!="events"}))
