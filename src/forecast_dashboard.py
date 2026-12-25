"""Offline analytical viewer with compressed test profiles and bundled Plotly."""
import base64
import gzip
import json
from plotly.offline import get_plotlyjs
import pandas as pd
import numpy as np


def dashboard(report,spec,tables,test,forecast):
    selected,baseline=spec["model"],spec["baseline"]
    models=list(dict.fromkeys([selected,baseline,"weekly_mean","naive"]))
    comp=tables["model_comparison"]
    def html(df):
        return df.round(4).to_html(index=False,border=0,na_rep="—")
    def target_rows(frame,period):
        return frame[(frame.period==period)&(frame.model==selected)]
    def pivot(df,key):
        return df.pivot(index=key,columns="target",values="mae").reset_index()
    def metrics(df):
        return html(df[["model","target","mae","peak_mae","macro_city","macro_station_id","bias","rmse","wape"]])
    selected_test=target_rows(comp,"test")
    ma=selected_test[selected_test.target!="net"].mae.mean()
    ref=comp[(comp.period=="test")&(comp.model==baseline)&(comp.target!="net")].mae.mean()
    cities=pivot(target_rows(tables["forecast_cities"],"test"),"level")
    stations=pivot(target_rows(tables["forecast_stations"],"test"),"level")
    stations=stations.merge(test.drop_duplicates("station_id")[["station_id","station_name","city","latitude","longitude","activity"]],
                            left_on="level",right_on="station_id")
    stations["error"]=stations[["arrivals","departures"]].mean(axis=1)
    profiles={}
    for sid,part in test.groupby("station_id"):
        sub=forecast.loc[part.index]
        values=[part.arrivals,part.departures]
        for name in models:
            values.extend([part["arrivals_"+name],part["departures_"+name]])
        for t in ["arrivals","departures"]:
            values.extend([sub[t+"_lo80"],sub[t+"_hi80"],sub[t+"_lo95"],sub[t+"_hi95"]])
        profiles[str(sid)]=[v.round(3).tolist() for v in values]
    payload=base64.b64encode(gzip.compress(json.dumps(profiles,separators=(",",":")).encode(),mtime=0)).decode()
    cal=tables["forecast_uncertainty"]
    cal=cal[cal.fold.eq("test")&cal.dimension.isin(["network","peak","city"])]
    train=tables["forecast_training"]
    timing=train.groupby("model")[["fit_s","predict_s"]].sum().reset_index()
    folds=tables["forecast_folds"]
    folds=folds[(folds.period=="validation")&(folds.target!="net")]
    foldtable=folds.pivot_table(index="model",columns="level",values="mae")
    importance=tables["forecast_importance"]
    perm=importance[(importance.statistic=="permuted_mae_increase")&(importance.model.isin([selected] if selected in ["calendar","history","context","deep","hurdle"] else ["context"]))]
    perm=perm.groupby("feature").value.mean().sort_values(ascending=False).head(12)
    zero=tables["forecast_zeros"]
    zero=zero[zero.model==selected]
    zero=zero.assign(a=zero.n*zero.observed_zero,b=zero.n*zero.implied_zero).groupby("lower")[["a","b","n"]].sum()
    groups=target_rows(tables["forecast_groups"],"test")
    hist={}
    for t in ["arrivals","departures"]:
        residual=test[t+"_"+selected]-test[t]
        hist[t]=np.bincount(np.clip(np.rint(residual),-6,6).astype(int)+6).tolist()
    page=f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bay Area · Day-ahead evaluation</title>
<style>
body{{font:16px/1.5 'Segoe UI',sans-serif;color:#193849;margin:auto;max-width:1130px;padding:3vw;background:#fcfcfa}}
h1,h2{{font:normal 46px/1.1 Georgia;margin:24px 0}}h2{{font-size:30px;border-top:1px solid #b9cfcd;padding-top:24px;margin-top:45px}}
header{{border-top:6px solid #087771;color:#087771;letter-spacing:2px;padding-top:16px}}
nav a,a{{color:#006963;margin-right:15px}}p{{max-width:87ch}}summary{{cursor:pointer;padding:9px}}
table{{border-collapse:collapse;font-size:14px;min-width:70%}}th,td{{padding:7px 10px;text-align:right;border-bottom:1px solid #d5e0df}}
th{{background:#174557;color:white}}td:first-child{{text-align:left}}details,.scroll{{overflow:auto;margin:12px 0}}
select,input{{font:inherit;color:#123e50;padding:7px;border:1px solid #9db8b5;background:white;max-width:290px}}
label{{display:inline-grid;gap:4px;margin:6px 12px 8px 0;font-size:14px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(445px,100%),1fr));gap:18px}}
.grid>div{{min-width:0}}#stat{{color:#096762;font-weight:600}}small{{color:#486575}}
</style><header>BAY AREA / HISTORICAL BACKTEST / {'SMOKE TEST ONLY' if spec['smoke'] else '2015'}</header>
<h1>Forecasting tomorrow’s station flows</h1>
<nav><a href="#models">Models</a><a href="#day">Daily explorer</a><a href="#place">Geography</a><a href="#errors">Diagnostics</a><a href="#stress">Stress test</a><a href="forecasting_report.md">Methodology</a></nav>
<p><b>{selected}</b> averaged <b>{ma:.3f}</b> absolute errors in bikes per target and station-hour, a {100*(ref-ma)/ref:.2f}% reduction versus {baseline} on {len(test):,} July–August labels across {len(stations)} stations.</p>
<p>Day-end net-flow MAE was {selected_test[selected_test.target=="net"].daily_mae.iloc[0]:.2f} bikes per station-day. Compare net errors across models before using the endpoint winner for stock planning.</p>
<p>One frozen information set per local day, issued {spec['advance']} hours before midnight. Forecasts describe completed trips. Unserved customers are unknown. No realized weather or future inventory enters the models.</p>
<div class="scroll">{metrics(selected_test)}</div>
<small>Macro columns are equal-weight MAE. Bias is predicted minus recorded. WAPE is a fraction.</small>
<h2 id="models">Model comparison</h2><details><summary>July and August reference models</summary>{metrics(comp[comp.period=="test"])}</details>
<p>January–June expanding validation. Compare matched targets and peak hours. Calendar, history and context isolate feature groups at fixed tree settings.</p>
<div class="scroll">{html(tables["model_ranking"])}</div>
<details><summary>Each target and specification</summary>{metrics(comp[comp.period=="validation"])}</details>
<details><summary>Monthly endpoint MAE</summary>{html(foldtable.reset_index())}</details>
<details><summary>Total fitting and prediction seconds, including final refits</summary>{html(timing)}</details>
<h2 id="day">A station through the day</h2>
<label>City<select id="city"></select></label><label>Station<select id="station"></select></label>
<label>Date<input type="date" id="date" min="2015-07-01" max="2015-08-31" value="2015-07-01"></label>
<label>Model<select id="model"></select></label><label>Target<select id="target"><option>arrivals</option><option>departures</option><option>net</option></select></label>
<p id="stat">Loading profiles…</p><div id="trace"></div><div class="grid"><div id="res"></div><div id="cum"></div></div>
<small>Intervals apply only to the selected model’s marginal arrival and departure counts. Net flow is arrivals minus departures. Positive means accumulation.</small>
<h2 id="place">Where errors concentrate</h2><p>Station coordinates in degrees. Color indicates mean endpoint MAE. Hover for activity tier and click to load a station above.</p>
<div id="map"></div><div class="scroll">{html(cities)}</div>
<details><summary>Station rankings by absolute error</summary>{html(stations.sort_values("error",ascending=False)[["city","station_name","activity","arrivals","departures","net"]])}</details>
<h2 id="errors">Forecast diagnostics</h2>
<div class="grid"><div id="hourly"></div><div id="hist"></div><div id="zero"></div><div id="features"></div></div>
<small>Zero frequencies use validation mean bins. Tree permutation effects use June validation, with context as the reference if the selected model lacks permutation scores. Residual bins include tails at ±6.</small>
<details><summary>Hourly signed residuals and mean absolute errors</summary>{html(groups[groups.dimension=="hour"][["target","level","bias","mae","actual","predicted"]])}</details>
<h3>Day type and residual bias · 0 weekdays, 1 weekends</h3>{html(groups[groups.dimension=="weekend"][["target","level","mae","bias","peak_mae"]])}
<h3>Marginal uncertainty · July and August</h3><div id="coverage"></div>
<details><summary>City and commute coverage, width and scores</summary>{html(cal)}</details>
<h2 id="stress">Hypothetical unserved demand</h2><p>Adjust departures for the station, date and model in the explorer. This assumption is separate from predictive intervals. It does not estimate lost trips or simulate fulfillment.</p>
<label>Rental uplift<input type="range" min="0" max="100" step="5" value="20" id="uplift"></label><b id="pct"></b><div id="scenario"></div>
<a href="#day">Return to the explorer</a><p>Bundled charts and historical data. No external tile service or live feeds.</p>
<script>{get_plotlyjs()}</script><script>
const stations={stations.to_json(orient='records')}, models={json.dumps(models)}, hist={json.dumps(hist)},
hours={groups[groups.dimension=="hour"].to_json(orient='records')}, coverage={cal[cal.dimension=="network"].to_json(orient='records')},
zeroX={json.dumps(zero.index.tolist())},zeroY={json.dumps([(zero.a/zero.n).tolist(),(zero.b/zero.n).tolist()])},
permX={json.dumps(perm.index.tolist())},permY={json.dumps(perm.tolist())},blob='{payload}';
"""
    js=(ROOT_JS()).read_text(encoding="utf8")
    (report/"forecasting_dashboard.html").write_text(page+js+"</script></html>",encoding="utf8")


def ROOT_JS():
    from pathlib import Path
    return Path(__file__).with_name("forecast_view.js")
