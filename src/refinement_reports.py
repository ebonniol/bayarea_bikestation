"""Publish lightweight Phase 5.1 summaries from frozen results."""
import json
from html import escape
import duckdb
import pandas as pd
from inventory_inputs import OUT
from inventory_report import md

folder=OUT/"inventory_refinement"
docs=OUT/"reports"
meta=json.loads((folder/"run.json").read_text())
for stage in ("pilot","smoke"):
    run=json.loads((OUT/("inventory_refinement_"+stage)/"run.json").read_text())
    meta[stage]={k:run[k] for k in ("seconds","peak_MiB")}
db=duckdb.connect()
for name in meta["tables"]:
    db.read_parquet(str(folder/(name+".parquet"))).create_view(name)


def save(name,content):
    (docs/("inventory_"+name)).write_text(content,encoding="utf8")


def query(sql,name=None):
    df=db.sql(sql).df()
    if name:
        df.to_csv(docs/("inventory_"+name+".csv"),index=False,float_format="%.8g")
    return df


metrics="""count(*) station_days,avg(changed::int) changed_share,avg(flip::int) flip_share,
avg(choice_changed::int) choice_changed,avg(boundary) mean_boundary,max(boundary) max_boundary,
avg(abs(delta_min_delivery)) delivery_mae,avg(abs(delta_min_pickup)) pickup_mae,
sum(delta_min_delivery) delivery_delta,sum(delta_min_pickup) pickup_delta,
avg(gap_mean_loss) loss_gap,avg(gap_p_miss_rental) rental_probability_gap,
avg(gap_p_miss_return) return_probability_gap,avg(gap_p95_loss) tail_gap,avg(max_se) mean_max_se"""
conv=query(f"""select model,draws,{metrics},sum(seconds)/70 curve_seconds
from simulation_stability where draws>128 group by all order by 1,2""","convergence_refinement")
by_station=query(f"""select model,city,station_id,{metrics} from original_comparison
group by all order by model,changed_share desc,station_id""","target_stability")
original=query(f"select model,{metrics} from original_comparison group by all order by model")
service=query("""select model,criterion,sum(stations) eligible,sum(infeasible) infeasible,
sum(mandatory_delivery) deliveries,sum(mandatory_pickup) pickups,sum(available_pickup) supply,
countif(exact_bound) exact_days,sum(external_add) additions,sum(external_remove) removals
from optimization_city_balance group by all order by model,criterion""","service_threshold_comparison")
perf=query("""with totals as (select model,role,policy,sum(miss_rental) rentals_missed,
sum(miss_return) returns_missed,sum(miss_rental+miss_return) failures,
1-sum(miss_rental)/sum(requests_rental) rental_rate,1-sum(miss_return)/sum(requests_return) return_rate,
avg(p_failure) p_failure,avg(p_miss_rental) p_rental,avg(p_miss_return) p_return,
avg(p95_loss) mean_p95,sum(greatest(0,movement)) deliveries,sum(greatest(0,-movement)) pickups,
avg(close_23) closing from optimization_evaluation group by all),
balance as (select model,role,policy,countif(net<>0) imbalanced_city_days from
(select model,role,policy,city,day,sum(movement) net from optimization_evaluation group by all)
group by all)
select *,1-failures/max(failures) filter(policy='initial') over(partition by model,role) reduction
from totals join balance using(model,role,policy) order by model,role,policy""","independent_evaluation")
city=query("""select city,countif(exact_bound) exact_days,sum(infeasible) infeasible,
sum(mandatory_delivery) delivery,sum(mandatory_pickup) pickup,sum(transferred) transferred,
sum(external_add) external_min from optimization_city_balance where model='hurdle'
and criterion='separate_90' group by all order by city""")
limits=query("""select model,draws,count(distinct day) days_used,countif(unresolved) flagged,
count(distinct day) filter(not batch_converged) failed_days from optimization_stations
where eligible group by all order by 1,2""")
examples=query("""with x as (select station_id,day,station_name,feasible,initial,
max(miss_rental)-min(miss_rental) rental_span,max(miss_return)-min(miss_return) return_span,
max(mean_loss)-min(mean_loss) span,arg_min(opening,mean_loss) best,max(opening) cap
from optimization_inventory_candidates join optimization_stations using(station_id,day,model,scenario)
where model='hurdle' group by all)
select * from x order by day,station_id""")
save("refinement_metadata.json",json.dumps(meta,indent=2))
schema=["# Inventory optimization schema","Parquet types and row counts. See [field conventions](inventory_optimization_handoff.md)."]
for name,table in meta["tables"].items():
    schema.extend([f"\n## {name} ({table['rows']:,} rows)", "|Field|Type|","|---|---|",
                   *[f"|{k}|{v}|" for k,v in table["fields"].items()]])
save("optimization_schema.md","\n\n".join(schema[:2])+"\n\n"+"\n".join(schema[2:]))
h=perf[perf.model=="hurdle"]
ref=h[(h.policy=="old_internal")&(h.role=="evaluation")].iloc[0]
top=by_station[by_station.model=="hurdle"].head(5)
save("refinement_report.md",f"""# Inventory refinement and optimization readiness

[Standalone analysis](inventory_optimization_readiness.html) · [Interface](inventory_optimization_handoff.md) · [Types and counts](inventory_optimization_schema.md)

## 1. Stability of original targets

The first 128 planning draws reproduced every baseline feasible set and heuristic target. Against the final adaptive sample, {original.changed_share.iloc[0]:.1%} of hurdle sets changed and {original.flip_share.iloc[0]:.1%} switched feasibility. Exact boundaries remain uncertain. Below, MAE and signed quantity changes use only pairs with two nonempty sets. Boundary is the larger absolute endpoint change in bikes. Gaps average absolute candidate differences within stations.

{md(original)}

## 2. Sensitive stations

Weekends account for 16 of the 18 network days that failed the stop test, compared with two of 43 eligible weekdays. The weekend bank has only 51 historical dates versus 129 weekdays. This association does not establish a cause.

These hurdle stations had the largest shares of changed sets. Near a probability cutoff even a one-bike shift can change the recommended move. The four-date pilot covered every city, all station sizes and activity levels, July 4, two weekdays including August 25 (highest original expected hurdle rentals), and August 9. It included 447 feasible and 113 infeasible final station-model-days.

{md(top[['station_id','city','changed_share','flip_share','mean_boundary','max_boundary']])}

## 3. Computational practicality

Smoke took {meta['smoke']['seconds']:.1f} s and the forced four-level pilot {meta['pilot']['seconds']:.1f} s. The full batch took {meta['seconds']:.1f} s with peak process working set {meta['peak_MiB']:.0f} MiB. Both models share one count per network day. The table counts flagged stations separately from network stop decisions. Reaching the cap without passing remains unresolved.

{md(limits)}

Successive nested comparisons below only include days reaching each level. The sample composition changes. The pilot compared the same dates at every level. Increasing draws reduces simulation noise conditional on 180 days of history. It cannot resolve limited historical diversity.

{md(conv[['model','draws','station_days','changed_share','flip_share','loss_gap','tail_gap','mean_max_se']])}

## 4. Frozen policy evaluation

Original internal moves reduced combined simulated failures by {ref.reduction:.2%} on new draws versus the prior 28.6% estimate. The refined allocation avoided fewer than one additional expected failure across the period. There is no material performance advantage demonstrated here. Compare this with the planning and replay rows below. Replay uses recorded completions, which censor demand. Evaluation resamples the same historical library and cannot establish real-world benefits. The CSV includes Poisson history, failure probabilities, mean station-day P95, closing inventory, movement and city balance.

{md(h[['role','policy','failures','reduction','rental_rate','return_rate','imbalanced_city_days']])}

## 5. Objective sensitivity

Separate thresholds require each endpoint to pass independently. Joint 90 requires a day without either failure. Weighted uses 95% fulfillment for each endpoint. Loss cap allows one expected failure per endpoint. Soft keeps every opening. Stricter cutoffs can shrink summed deliveries by dropping infeasible rows from that subtotal even with unchanged underlying demand. External minima cover only complete cities with contiguous feasible sets.

{md(service[service.model=='hurdle'])}

## 6. Flexible station service

All 4,270 eligible station-days per model retain the full integer domain including service-infeasible stations. All 1,135 primary hard-service failures occurred in San Francisco, out of 2,135 eligible San Francisco station-days. A weighted 95% fulfillment rule leaves 418 infeasible station-days network-wide, while a joint 90% clean-day requirement leaves 1,339. Soft penalties preserve all choices. A null external bound means the hard-service interval calculation is unavailable. No depot quantity follows from that null.

{md(city)}

## 7. Handoff readiness

Ready for a constrained allocation prototype using exact discrete curves. The 70 stale July 8 starts are explicitly ineligible per model. The export does not supply route travel times, vehicle loads, depot policy or a validated execution window. Approve trade-off weights, service criteria, handling of unstable recommendations and permitted external stock before operational use.

## 8. Unresolved limitations

Independent endpoints can violate network bicycle conservation. Original negative implied transit shares were 24.45% for hurdle and 24.95% for Poisson history. No artificial balancing or blocked-return removal was applied. Internal operator movements conserve stock exactly within each city. Midnight allocations are instantaneous benchmarks. Validate earlier forecasts or timed operations before claiming overnight execution.
""")

def plot(title,x,lines,unit):
    maximum=max(0.01,max(max(y) for y in lines.values()))
    out=f'<section><h3>{escape(title)}</h3><svg viewBox="0 0 460 215" role="img" aria-label="{escape(title)}">'
    for j in range(5):
        y=174-j*38
        out+=f'<path d="M56 {y}h385" stroke="#d3dfe4"/><text x="50" y="{y+4}" text-anchor="end">{maximum*j/4:.2f}</text>'
    for i,v in enumerate(x):
        if i%max(1,len(x)//6)==0 or i==len(x)-1:
            out+=f'<text x="{56+i*385/(len(x)-1)}" y="195" text-anchor="middle">{v}</text>'
    legend=""
    for (name,values),color in zip(lines.items(),["#00695c","#b5421a","#343c90"]):
        points=" ".join(f"{56+i*385/(len(x)-1)},{174-152*v/maximum}" for i,v in enumerate(values))
        out+=f'<polyline points="{points}" stroke="{color}" stroke-width="3" fill="none"/>'
        legend+=f'<b style="color:{color}">{name} &nbsp; </b>'
    return out+"</svg>"+legend+"<p>"+unit+"</p></section>"


html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Inventory | Optimization readiness</title><style>
body{max-width:1100px;margin:auto;padding:3%;font:16px/1.5 system-ui;color:#153547;background:#f2f6f7}
h2{margin-top:2em}section,article{background:white;border-radius:12px;padding:16px;overflow:auto}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,395px),1fr));gap:16px}
svg{width:100%;font-size:12px;fill:#415565}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{padding:8px;text-align:right;border-bottom:1px solid #d5e0e6}td:first-child,th:first-child{text-align:left}
p{color:#425b6a}h1{line-height:1.15}</style><body><b>BAY AREA / 05.1 / JUL–AUG 2015</b>
<h1>Which inventory decisions hold up?</h1><p>61 eligible dates · 70 stations · baseline demand. Curves compare successive planning prefixes. Later levels include only days still being refined.</p><main>"""
for name,title,unit in [("loss_gap","Mean candidate loss change","Failures per station-day"),
        ("changed_share","Changed 90% sets","Share of station-days"),("flip_share","Feasibility switches","Share of station-days"),
        ("mean_boundary","Boundary shift","Bikes, both sets nonempty")]:
    html+=plot(title,sorted(conv.draws.unique()),{m:g[name].values for m,g in conv.groupby("model")},
               "Planning draws vs previous level · "+unit)
html+="</main><h2>Frozen moves on new draws</h2><p>Combined failures and reduction from the historical start. Ideal moves may require external inventory.</p><article>"
html+=perf[["model","role","policy","failures","reduction","rental_rate","return_rate"]].round(4).to_html(index=False,border=0)
html+="</article><h2>City requirements · hurdle</h2><p>San Francisco has station-days without a feasible start. Blank bounds cannot establish external need. Deliveries and pickups sum only feasible rows.</p><article>"
html+=city.to_html(index=False,border=0,na_rep="Unknown")+"</article><h2>Service at each opening · hurdle</h2><p>Expected failures vs opening bikes. Inventory cannot be optimized independently of stock elsewhere.</p><main>"
for label,row in [("Rental pressure",examples.nlargest(1,"rental_span")),
                  ("Return pressure",examples.nlargest(1,"return_span")),
                  ("Interior minimum",examples.query("best>0 and best<cap and feasible").nlargest(1,"span")),
                  ("No feasible start",examples[~examples.feasible].nlargest(1,"span")),
                  ("Little gain",examples.nsmallest(1,"span"))]:
    a=row.iloc[0]
    df=query(f"""select * from optimization_inventory_candidates where model='hurdle'
        and day='{a.day.date()}' and station_id={a.station_id} order by opening""")
    html+=plot(label+" · "+a.station_name,df.opening.values,{"Rental":df.miss_rental.values,
        "Return":df.miss_return.values,"Total":df.mean_loss.values},
        f"{a.day.date()} · Station {a.station_id} · initial {a.initial} · "+("feasible" if a.feasible else "infeasible"))
save("optimization_readiness.html",html+"</main><p>Conditional simulation only. No travel or overnight execution assumed.</p></body></html>")
