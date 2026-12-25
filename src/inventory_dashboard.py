"""Build a network-free explorer. Only selected days and summary paths are embedded."""
from pathlib import Path
import base64
import gzip
import json
import pandas as pd
from plotly.offline import get_plotlyjs


def dashboard(db,docs,meta,metrics,comparison,city):
    dates=db.sql("select distinct day from inventory_targets where scenario='baseline' order by day").df().day
    samples=dates if len(dates)<=8 else dates.iloc[::14]
    chosen=pd.DataFrame({"day":pd.concat([samples,dates[dates.isin(pd.to_datetime(meta["configuration"]["stress_dates"]))]]).drop_duplicates()})
    db.register("chosen",chosen)
    payload={}
    keys="day,model,scenario,station_id"
    def collect(table,fields,where,sort):
        df=db.sql(f"select {keys},{fields} from {table} join chosen using(day) {where} order by {keys},{sort}").df()
        df["day"]=df.day.dt.strftime("%Y-%m-%d")
        return df
    info=collect("inventory_targets","station_name,city,latitude,longitude,initial,capacity,feasible_set,internal,target,min_delivery,min_pickup,feasible","where threshold_id=0","city")
    for row in json.loads(info.to_json(orient="records")):
        key="|".join(str(row[k]) for k in ["day","model","scenario","station_id"])
        payload[key]=[row,[],[]]
    for slot,table,fields,where,sort in [
        (1,"stochastic_inventory_summary","policy,hour,end_stock,p05,p95,observed_end,capacity","where policy in ('initial','internal')","policy,hour"),
        (2,"opening_inventory_candidates","opening,miss_rental,miss_return,p_miss_rental,p_miss_return,p_empty,p_full","","opening")]:
        df=collect(table,fields,where,sort)
        for k,g in df.groupby(["day","model","scenario","station_id"],sort=False):
            payload["|".join(map(str,k))][slot]=json.loads(g.iloc[:,4:].to_json(orient="values",double_precision=4))
    small=db.sql("""select day,city,model,scenario,mandatory_delivery,mandatory_pickup,
       available_pickup,infeasible,external_add,external_remove,transferred,outside_set,complete_city
       from city_inventory_balance join chosen using(day) where threshold_id=0""").df()
    small["day"]=small.day.dt.strftime("%Y-%m-%d")
    data=base64.b64encode(gzip.compress(json.dumps(payload,separators=(",",":"),allow_nan=False).encode(),mtime=0)).decode()
    def html(df):
        return df.round(3).to_html(index=False,na_rep="—",border=0)
    perf=metrics[(metrics.policy=="initial")&(metrics.method!="policy_replay")]
    if "test" in set(perf.period):
        perf=perf[perf.period=="test"]
    summary=perf[["model","method","mae","bias","miss_rental","miss_return","rate_rental","rate_return"]]
    cmp=comparison[["model","scenario","station_days","miss_rental","miss_return","matched_n","delta_loss"]]
    page=f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bay Area · Station inventory</title>
<style>
*{{box-sizing:border-box}}body{{margin:auto;max-width:1180px;padding:3vw;color:#193849;background:#fcfcfa;font:16px/1.55 'Segoe UI',sans-serif}}
header{{border-top:6px solid #087771;padding-top:18px;color:#087771;letter-spacing:2px}}
h1,h2{{font:normal clamp(30px,4vw,48px)/1.1 Georgia;margin:20px 0}}h2{{border-top:1px solid #aac3c4;font-size:30px;padding-top:24px;margin-top:40px}}
a{{color:#006963;margin-right:18px}}p{{max-width:90ch}}label{{display:inline-grid;gap:4px;margin:6px 12px 8px 0;font-size:14px}}
select{{font:inherit;background:white;padding:8px;max-width:260px;border:1px solid #94b5af;color:inherit}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(445px,100%),1fr));gap:18px}}
.grid>div{{min-width:0}}.scroll{{overflow:auto}}td,th{{text-align:right;padding:8px 11px;border-bottom:1px solid #ccdada;white-space:nowrap}}
td:first-child{{text-align:left}}th{{background:#174557;color:white}}table{{border-collapse:collapse;font-size:14px}}
#note,#cityline{{border-left:4px solid #00776f;background:#eef5f2;padding:12px 16px;max-width:none}}
small{{color:#486575}}summary{{cursor:pointer}}
</style><header>BAY AREA / 2015 / {meta['mode'].upper()}</header><h1>How many bikes should be here at midnight?</h1>
<nav><a href="#place">Stations</a><a href="#service">Opening choices</a><a href="#compare">Model comparison</a><a href="#stress">Stress tests</a><a href="inventory_simulation_report.md">Methods</a></nav>
<p>Explore {len(chosen)} sampled days from this historical run. The two demand forecasts are frozen. Opening changes are instantaneous hypothetical allocations. A blocked request is a simulation result, not a measured lost trip.</p>
<h2 id="place">Station inventory and risk</h2>
<label>Local day<select id="day"></select></label><label>Forecast<select id="model"></select></label>
<label>Scenario<select id="scenario"></select></label><label>City<select id="city"></select></label><label>Station<select id="station"></select></label>
<p id="note">Loading the offline data…</p>
<div class="grid"><div id="map"></div><div id="path"></div></div>
<small>Click a station or hover for details. Positions are registry coordinates without street tiles. Red crosses mark infeasible targets. The band is the initial policy’s 5th–95th percentile. Recorded values are next-boundary snapshots. Missing readings leave gaps.</small>
<p id="cityline"></p>
<h2 id="service">Opening service curves</h2>
<p>Each point uses the same {meta['configuration']['simulations']} draws. Day-long service probability means no missed requests of that type. Green shading indicates eligible integers. Dotted lines show the illustrative rental and return thresholds.</p>
<div class="grid"><div id="loss"></div><div id="risk"></div></div>
<h2 id="compare">Forecasts and historical replay</h2><p>Stock errors compare mean closing inventory to available readings. Totals count simulated failures across eligible station-days. Cumulative stock discrepancy includes constraints.</p>
<div class="grid"><div id="modelplot"></div><div id="cityplot"></div></div><div class="scroll">{html(summary)}</div>
<h2 id="stress">Sensitivity to assumptions</h2>
<p>Compare changes in total simulated unserved requests against matched baseline rows. Capacity-infeasible openings are excluded. Hypothetical increases do not estimate true latent demand.</p>
<div id="stressplot"></div><details><summary>Scenario totals and matched counts</summary><div class="scroll">{html(cmp)}</div></details>
<p><a href="#place">Back to selectors</a>Offline Plotly · data rounded for display</p>
<script>{get_plotlyjs()}</script><script>
const packed='{data}',cities={small.to_json(orient='records')},cmp={cmp.to_json(orient='records')},
performanceRows={summary.to_json(orient='records')},threshold={json.dumps(meta['configuration']['thresholds'][0])};
"""
    page+=Path(__file__).with_name("inventory_view.js").read_text(encoding="utf8")
    (docs/"inventory_simulation_dashboard.html").write_text(page+"</script></html>",encoding="utf8")
