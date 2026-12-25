"""Rebuild the narrative from the same tables used for evaluation."""
import pandas as pd
import numpy as np
from forecast_features import TARGETS,FEATURES,CAL,GEO


def registry():
    operations={"hour":"Expanding station × hour mean","type":"Expanding station × hour × weekend mean",
        "week":"Expanding station × hour × weekday mean","lag1":"One nominal day earlier",
        "lag7":"Seven nominal days earlier","lag14":"Fourteen nominal days earlier",
        "rolling":"Same hour mean over previous 28 labels","sd":"28-label population SD",
        "zero":"Expanding same-hour zero fraction","total":"Last eligible calendar day sum",
        "city":"Expanding city-hour mean of daily station means"}
    rows=[]
    for col in FEATURES:
        static=col in ["latitude","longitude","dock_count","station_id","city_code"]
        if col in CAL or static:
            src="city" if col=="city_code" else col if static else "hour_start"
            rule={"city_code":"Alphabetical registry index","holiday":"Federal statutory date",
                  "observed":"Federal calendar including observance","am":"07–09","pm":"16–18",
                  "dow":"Monday=0","season":"DJF MAM JJA SON","weekend":"Saturday or Sunday"}.get(col,
                  "Registry value" if static else "Local component or unit circle (24 h, 7 d)")
            avail="Registry assumed known" if static else "Calendar"
            risk="Metadata revisions" if static else "Clock ambiguity"
            missing="Required"
            why="Spatial heterogeneity" if static else "Recurring schedule"
        else:
            avail="Completed day before cutoff"
            risk="Must exclude issue day"
            why="Historical level or variability"
            missing="Zero if no prior history"
            if col=="prior_util":
                src="avg_bikes / avg_capacity"
                rule="Prior ordinary station-hour mean fraction"
                missing="-1"
            elif col=="imbalance":
                src="arrivals, departures"
                rule="Rolling inbound minus outbound"
            else:
                src,key=col.split("_")
                rule=operations[key]
                if key.startswith("lag"):
                    missing="week → type → hour → 0"
                if key=="zero":
                    missing="-1"
                if key in ("week","type"):
                    missing="type → hour → 0" if key=="week" else "hour → 0"
        compatible="Tree"
        if col in ["station_id","hour","weekend","dow","month","observed"]:
            compatible+=" + GLM"
        if col.endswith(("_week","_type","_rolling")):
            compatible+=" + historical GLM (own target)"
        rows.append([col,"station_hour",src,rule,"station-hour",avail,missing,risk,compatible,why])
    for name in ["realized_weather","target_hour_stock","realized_rider_mix","closure_flags","inventory_residual"]:
        rows.append([name,"historical only",name,"excluded","diagnostic","after issue","none","future leakage","none","Unavailable"])
    return pd.DataFrame(rows,columns="feature dataset field transformation grain available missing risk models rationale".split())


def md(df):
    def val(v):
        if pd.isna(v):
            return "—"
        return f"{v:.4f}" if isinstance(v,float) else str(v)
    return "\n".join("| "+" | ".join(map(val,row))+" |" for row in
                    [df.columns,["---"]*len(df.columns),*df.itertuples(index=False,name=None)])


def document(report,spec,tables,test):
    registry().to_csv(report/"feature_registry.csv",index=False)
    m,b=spec["model"],spec["baseline"]
    comp=tables["model_comparison"]
    def selected(name):
        df=tables[name]
        return df[(df.period=="test")&(df.model==m)]
    def results(period):
        sub=comp[(comp.period==period)&(comp.target!="net")].groupby("model").mae.mean()
        diff=sub[b]-sub[m]
        return f"{period} mean endpoint MAE {sub[m]:.4f} versus {sub[b]:.4f} for {b}, a reduction of {diff:.4f} ({diff/sub[b]:.2%})"
    def matrix(df,key):
        return df.pivot(index=key,columns="target",values="mae").reset_index()
    stations=matrix(selected("forecast_stations"),"level")
    stations["name"]=stations.level.map(test.drop_duplicates("station_id").set_index("station_id").station_name)
    stations["mean"]=stations[TARGETS].mean(axis=1)
    groups=selected("forecast_groups")
    folds=tables["forecast_folds"]
    folds=folds[(folds.period=="validation")&folds.model.isin([m,b])&(folds.target!="net")]
    foldtable=folds.pivot_table(index="level",columns="model",values="mae")
    importance=tables["forecast_importance"]
    ref=m if m in ["history","calendar","context","deep","hurdle"] else "context"
    perm=importance[(importance.statistic=="permuted_mae_increase")&(importance.model==ref)].groupby("feature").value.mean().sort_values(ascending=False)
    cal=tables["forecast_uncertainty"]
    sens=tables["forecast_sensitivity"]
    z=tables["forecast_zeros"].copy()
    for col in ["observed_zero","implied_zero","brier","coverage80","interval_score80"]:
        z[col]*=z.n
    zz=z.groupby("model")[["observed_zero","implied_zero","brier","coverage80","interval_score80","n"]].sum()
    zz=zz.iloc[:,:5].div(zz.n,axis=0)
    train=tables["forecast_training"]
    timing=train.groupby("model")[["fit_s","predict_s"]].sum()
    net=selected("model_comparison").query("target=='net'").iloc[0]
    scores=tables["model_ranking"].set_index("model").mae
    cities=tables["forecast_cities"]
    basecities=cities[(cities.model==b)&(cities.period=="test")&(cities.target!="net")].groupby("level").mae.mean()
    citytable=matrix(selected("forecast_cities"),"level")
    citytable["gain_vs_base"]=citytable.level.map(basecities)-citytable[TARGETS].mean(axis=1)
    base_net=comp[(comp.period=="test")&(comp.model==b)&(comp.target=="net")].iloc[0]
    absolute=sum((test[t+"_"+m]-test[t]).abs() for t in TARGETS)/2
    examples=test.assign(error=absolute).groupby(["station_name","day"]).error.mean().sort_values()
    rows=selected("model_comparison")
    text=f"""# Day-ahead station demand · {'SMOKE TEST ONLY' if spec['smoke'] else '2015 historical backtest'}

[Offline dashboard](forecasting_dashboard.html) · [Feature registry](feature_registry.csv) · [Metadata](model_metadata.json) · [Output dictionary](forecast_schema.md)

## Decision

Use **{m}** for both completed-trip endpoints. The {results('validation')}. On the reserved dates, the {results('test')}.
The comparison uses {len(test):,} test labels and {test.station_id.nunique()} historical stations. Expected arrivals minus expected departures defines customer net flow. Trips can cross hours. No network balancing or invented lost trips enter the targets.

{md(rows[['target','mae','rmse','deviance','wape','bias','actual','predicted','peak_mae','macro_city','macro_station_id','activity_weighted_mae']])}

Net direction accuracy on nonzero observed labels was {net.direction:.1%}. Mean absolute cumulative error at the end of a station-day was {net.daily_mae:.3f} bikes with signed bias {net.daily_bias:+.3f}. The reference model's corresponding end-of-day MAE was {base_net.daily_mae:.3f}. Across all station-hours the selected model predicted {net.predicted:+,.1f} net bikes versus {net.actual:+,.0f} recorded. This drift can accumulate in an inventory simulation. Compare both specifications before making operational decisions.

## Design and selection

Local America/Los_Angeles nominal hours. Issue {spec['advance']} hours before target midnight, predicting hour starts at leads {spec['advance']}–{spec['advance']+23}. Prior completed labels are assumed available immediately. No ingestion timestamps exist. Earlier origins conservatively omit the entire partial day. Calendar and registered metadata are assumed available, with no verified history of capacity revisions. Ordinary training labels begin at the first eligible station hour. Spring gaps and fall folds remain in the output as diagnostics only. A 24-label day need not span 24 elapsed hours.

Train through December 2014, expand monthly January–June 2015, then refit through June for July–August. Earlier issue times also truncate fitting at the first issue. No within-fold parameter updates. Past means and lags update daily from completed history. Phase 3 examined all dates descriptively. The test period was reserved from fitting and selection, with previous completed test days used only for history. Smoke mode instead uses five stations and one June validation fold.

The fixed joint ranking weights average endpoint MAE 55%, peak MAE 15%, macro city MAE 10%, macro station MAE 5% and net MAE 15% using ranks. Prefer the earlier simpler specification on ties. Require an advanced winner to beat the lowest endpoint-MAE baseline overall and in a majority of months. Joint selection avoids two distinct operational specifications. Review calibration and timing separately. Scores are descriptive without significance claims.

{md(tables['model_ranking'])}

{md(foldtable.reset_index())}

The chosen specification beat the reference in {int((foldtable[m]<foldtable[b]).sum())} of {len(foldtable)} months. [All folds](forecast_folds.csv) · [Full metrics](model_comparison.csv)

## Candidates and computational cost

Weekly mean uses prior same station, weekday and hour, backing off to same day type, station-hour then zero. Naive uses the ordinary prior week else this hierarchy. For count regression use categorical station, hour × weekend, weekday, month and observed holiday with log link and penalty 5 times squared coefficient norm. The history variant adds log(0.15 + mean) for day type, weekly and 28-day hour means. Negative binomial NB2 estimates alpha from training Poisson residual excess variance divided by summed squared means, floored at 0.00001, then refits. All reported fits required successful L-BFGS termination. The initial 100-step pilot failed convergence. The full protocol uses 300 steps maximum and relative objective tolerance 1e-6.

LightGBM Poisson uses 31 leaves for calendar, history and context, then 63 for deep with context. The latter adds coordinates, dock count and past utilization to history. Four fixed Poisson configurations, {spec['rounds']} rounds, learning rate 0.12, four threads, seed 409. Station and city are categorical. The hurdle diagnostic tests conditional zero mismatch using a 31-leaf binary model times one plus the Poisson estimate of excess above one among positive outcomes. No arbitrary zero threshold.

{md(timing.reset_index())}

Seconds sum both endpoints, validation and final fits. Timings exclude shared preparation and permutation. [Iterations, training sizes and NB dispersion](forecast_training.csv). See metadata for process memory and runtime.

## Interpretation

Adding histories changed validation MAE by {scores.history-scores.calendar:+.4f} for trees and {scores.poisson_history-scores.poisson:+.4f} for regression. Adding geography and past utilization changed tree MAE by {scores.context-scores.history:+.4f}. Negative differences favor the added group. The station calendar tree can learn interactions without a historical encoding.

June permutation increases for {ref} averaged over targets. Correlated inputs can mask each other. These are predictive diagnostics, with no causal interpretation. [All split gains and permutation scores](forecast_importance.csv)

{md(perm.reindex(list(dict.fromkeys(list(perm.index[:8])+[k for k in perm.index if k.endswith(('lag1','lag7'))]+list(perm.index[-3:])))).reset_index())}

## Geography and time

Positive gains mean lower endpoint MAE than the baseline. Compare WAPE alongside raw errors because low-volume locations have many zeros. Activity tiers are equal station thirds ranked by pre-January mean endpoints, ties by station ID.

{md(citytable)}

{md(groups[groups.dimension=='activity'][['level','target','mae','wape','bias','peak_mae']])}

Largest station errors, in bikes per hour

{md(stations.nlargest(6,'mean'))}

Strong and weak station-days by mean endpoint error, including zero-activity days

{md(pd.concat([examples.head(2),examples.tail(2)]).reset_index())}

[Stations](forecast_stations.csv) · [Cities](forecast_cities.csv) · [Hours, lead, day type, holiday, commute and observed positivity](forecast_groups.csv)

### Calendar risks

{md(groups[(groups.dimension=='holiday')&(groups.target!='net')][['level','target','n','actual','predicted','bias','peak_mae']])}

The holiday group includes observed federal dates. Its small number of calendar days limits generalization. Avoid interpreting each station-hour as an independent holiday.

## Zeros and uncertainty

Conditional diagnostics stratify validation labels by target, fold and expected-count bin. Observed rates and variance in [the bin table](forecast_zeros.csv) separate heterogeneity from pooled zero counts. Implied zeros use Poisson reference probabilities for mean-only models, fitted NB2 for nb2 and the classifier for hurdle. Brier is mean squared zero-probability error. Lower Brier and interval score are better. The 80% reference intervals use the same distributions, with shifted Poisson positive counts for the hurdle model.

{md(zz.reset_index())}

The hurdle classifier addresses the shortfall in predicted zeros from the history Poisson regression. The reference table evaluates that classifier directly. The exported bounds and zero probabilities instead use a common mean-based dispersion model, so they need not match the classifier probabilities.

For the chosen mean, fit NB2 moment dispersion separately in expected-count bins with lower edges 0, .05, .25, .5, 1, 2, 5 and 10 using earlier ordinary validation folds only. Clip alpha to [0,5]. Use Poisson for fewer than 100 examples or alpha ≤0.0001. July and August share one calibration from validation only. Central discrete intervals can overcover. Interval score adds width and outside distance divided by tail probability.

{md(cal[(cal.fold=='test')&cal.dimension.isin(['network','peak','activity'])])}

{md(tables['forecast_dependence'])}

The central intervals are conservative for sparse discrete counts. Do not equate their nominal levels with achieved service probabilities. The correlations compare simultaneous arrival and departure errors, adjacent hourly errors and simultaneous station errors. The example samples a whole ordinary validation day of the same day type, preserving paired spatial and temporal patterns before rounding and clipping at zero. These transformations can change marginal means. Neither the draw nor the marginal bounds establish joint calibration.

## Sensitivity

{md(sens[sens.target!='net'])}

Seven consecutive calendar dates with no endpoints flag suspected inactivity retrospectively. Missing polls and hours containing a trip over 24 hours or with a timestamp discrepancy ≥60 seconds are separate diagnostics. Restricted removes their union plus DST. Excluded counts use all nominal labels as denominator. No exclusions beyond DST enter primary scoring. Missing subgroup scores indicate no eligible examples.

Inventory changes use adjacent ordinary usable openings at most 120 seconds old with equal boundary slot totals. Subtract customer net flow from inventory change. Maintenance, capacity changes within the hour, timing and unrecorded transfers remain unresolved. No operator decisions are identified.

## Weather and downstream use

The [NCAR quarter-degree GFS archive](https://gdex.ucar.edu/datasets/d084001/) begins January 15, 2015. No archive covering training and evaluation with verified pre-issue availability was obtained. Realized daily weather is excluded. No oracle comparison was used.

Use the historical forecasts for bounded inventory experiments by city. Initialize only from fresh usable openings within planning capacity. Exclude and count invalid starts until a fallback is approved. Obtain dated capacities, service logs and travel inputs before optimization. A later intercity option can reuse pooled station outputs. No fleet, cost, service or routing assumptions are inferred.
"""
    (report/"forecasting_report.md").write_text(text,encoding="utf8")
    (report/"forecast_schema.md").write_text(SCHEMA,encoding="utf8")


SCHEMA="""# Phase 4 output dictionary and reproduction

Install requirements.txt in a virtual environment. From the repository root run python src/04_run_forecasting.py. Use --smoke for isolated exploratory outputs under outputs/smoke or --advance 6 for the prior evening. For optional offline UI testing install playwright==1.51.0 with Chrome available and run python tests/check_forecast_browser.py. Run python tests/test_forecasting.py and python src/check_file_accessibility.py. For VS Code terminal previews use python src/check_file_accessibility.py --preview outputs/forecasts/test.parquet. The dashboard bundles Plotly and requires a modern browser with gzip DecompressionStream. It rounds chart profiles to three decimals.

## Files in outputs/forecasts

- validation.parquet and test.parquet contain the selected backtest. The key is station_id and stamp (local target hour). station_name, city, latitude, longitude and dock_count come from the historical registry. origin is issue time. horizon is nominal hours to label start. day is target midnight. hour is 0–23. dow is Monday zero. observed is the federal holiday indicator including observed dates. weekend is Saturday or Sunday. activity is the initial training tier. fold is validation month or test. ordinary and quality_flag identify clock eligibility. model_id, model_version and forecast_type identify the specification. predicted_arrivals and predicted_departures are fractional expected completed trips. predicted_net_flow is their signed difference.
- uncertainty.parquet holds keyed marginal distributions also attached to the predictions. Each endpoint prefix has lo80, hi80, lo95, hi95 in bikes, alpha for variance μ + αμ² and zero for P(count=0). Use Poisson at negligible alpha. No net interval is implied.
- Local caches under outputs/models contain actual outcomes and per-model means for evaluation only. Never feed these files into the feature builder. The two-stage prediction uses P(positive) × (1 + expected excess count). The hurdle gain_share statistic covers classification, positive_gain_share covers June positive-count regression and June permutation scores perturb both stages together.
- actuals.parquet holds recorded arrivals and departures separately. Join on station_id and stamp only for evaluation. operational_example.parquet is a historical first test day, never a current network forecast.
- latent_examples.parquet applies illustrative 20% changes to the first day via forecast_scenarios.stress. Baseline is unchanged. Rentals and returns affect only departures or arrivals. Peak uses both at 07–09 and 16–18. Station uses the lowest ID. Constraint applies the change to that station at selected hours as a hypothetical exposure assumption. Uplift columns are fractions. All parameters can be changed. Fulfilled and unfulfilled counts require later inventory simulation.
- block_draw.parquet contains an integer statistical draw with source_day and seed. planning_example.parquet shows separate hypothetical reductions of 10% rounded down to integer remaining docks, one further dock at the lowest ID and one temporary loss at its midnight, plus an illustrative +1 unexplained inventory shock. Call planning_inputs without overrides for registered capacity and zero shocks. Signed shocks are assumptions, never historical operator actions.

## Evaluation tables

Observation-weighted errors are per station-hour. Macro columns equally weight group MAEs. Activity weights are absolute observed counts. WAPE is summed absolute error over total observed, blank at zero. Bias is prediction minus observation. Poisson deviance uses a 1e-9 floor on the predicted mean. Net direction excludes actual ties. Peak includes 07–09 and 16–18. n is eligible sample size. Error and interval units are bikes. Day-end cumulative errors use the sum over evaluated labels per station-day. Missing metrics are undefined or inapplicable.

Track Phase 4 source, tests, small summary CSVs, Markdown, configuration and model_metadata.json. Regenerate forecasts, local model caches, bundled dashboard and smoke outputs locally. No fitted estimator is needed to read the historical forecast files. Refit with the runner to reproduce them.
"""
