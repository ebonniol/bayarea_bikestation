"""Phase 5 metrics and documentation from published tables only."""
import json
import duckdb
import pandas as pd
import numpy as np
from inventory_evaluation import aggregate


def md(df):
    def fmt(x):
        if pd.isna(x):
            return "—"
        return f"{x:,.4f}" if isinstance(x,float) else str(x)
    return "\n".join("| "+" | ".join(map(fmt,row))+" |" for row in
        [df.columns,["---"]*len(df.columns),*df.itertuples(index=False,name=None)])


def reports(folder,docs,meta):
    from inventory_dictionary import dictionary
    from inventory_dashboard import dashboard
    def write(name,text):
        (docs/(name+".md")).write_text(text,encoding="utf8")
    def csv(name,df):
        df.to_csv(docs/(name+".csv"),index=False,float_format="%.8g")
    with duckdb.connect(config={"threads":4}) as db:
        for name in meta["tables"]:
            db.read_parquet(str(folder/(name+".parquet"))).create_view(name)
        def query(text):
            return db.sql(text).df()
        audit=query("""select period,reason,count(*) station_days,sum(silent_hours) silent_hours,
         sum(suspected_idle::int) idle_days,countif(effective<>dock_count) opening_mismatches,
         max(snapshot_age_s) max_age_s,sum(polls) polls,sum(empty_polls) empty_polls,sum(full_polls) full_polls
         from opening_audit where selected group by all order by 1,2""")
        csv("inventory_coverage",audit)
        write("inventory_simulation_dictionary",dictionary(meta))
        write("inventory_scenario_config",CONFIG+"\n\n```json\n"+json.dumps(meta["configuration"],indent=2)+"\n```\n")
        if "inventory_validation" not in meta["tables"]:
            write("inventory_simulation_report","No eligible opening or prior residual block in this selection.\n"+md(audit))
            return
        val=query("from inventory_validation")
        keys=["period","model","method","scenario","policy"]
        base=val[val.scenario=="baseline"]
        metrics=aggregate(base,keys)
        csv("inventory_model_comparison",metrics)
        csv("inventory_city_metrics",aggregate(base,keys+["city"]))
        csv("inventory_station_metrics",aggregate(base,keys+["city","station_id"]))
        csv("inventory_date_metrics",aggregate(base,keys+["day"]))
        if "convergence" not in meta["tables"]:
            write("inventory_simulation_report","Selected dates lack enough prior residual blocks. Deterministic results only.\n"+md(metrics))
            return
        conv=query("""select model,draws,sum(station_days) station_days,
             weighted_avg(mean_loss,station_days) mean_loss,weighted_avg(mean_abs_gap_to_full,station_days) gap,
             weighted_avg(daily_mean_mcse,station_days) mcse,weighted_avg(stockout_probability,station_days) p_empty,
             sum(seconds_full_batch) full_batch_seconds from convergence group by all order by 1,2""")
        csv("inventory_convergence",conv)
        coverage=query("""select model,scenario,reason,count(*) station_days,sum(removal_required) pre_removals
             from scenario_coverage group by all order by 1,2,3""")
        csv("inventory_scenario_coverage",coverage)
        stress=val[(val.method=="mc")&(val.policy=="initial")]
        if meta["mode"]=="historical":
            stress=stress[stress.day.isin(pd.to_datetime(meta["configuration"]["stress_dates"]))]
        comparison=aggregate(stress,keys)
        ref=stress[stress.scenario=="baseline"].set_index(["model","day","station_id"])
        for i,row in comparison.iterrows():
            subset=stress[(stress.model==row.model)&(stress.scenario==row.scenario)]
            matched=ref.reindex(pd.MultiIndex.from_frame(subset[["model","day","station_id"]]))
            loss=matched.miss_rental+matched.miss_return
            comparison.loc[i,"matched_n"]=loss.count()
            comparison.loc[i,"matched_initial_loss"]=loss.sum()
            comparison.loc[i,"delta_loss"]=(subset.miss_rental+subset.miss_return).to_numpy()[loss.notna()].sum()-loss.sum()
        csv("inventory_scenario_comparison",comparison)
        city=query("""select * from city_inventory_balance where scenario='baseline' and threshold_id=0
                    order by day,city,model""")
        csv("redistribution_example",city[city.day==city.day.min()])
        threshold=query("""select model,rental_threshold,return_threshold,count(*) station_days,
          countif(not feasible) infeasible,countif(no_move) no_move,countif(feasible and not no_move) intervention,
          sum(min_delivery) required_in,sum(min_pickup) required_out,sum(max_pickup) supply
          from inventory_targets where scenario='baseline' group by all order by 1,2,3""")
        csv("inventory_thresholds",threshold)
        alloc=query("""select model,city,count(*) city_days,countif(exact_bound) exact_days,sum(infeasible) infeasible,
          sum(mandatory_delivery) required_in,sum(mandatory_pickup) required_out,sum(extra_supply) extra_supply,
          sum(external_add) external_in,sum(external_remove) external_out,sum(transferred) transfers,
          sum(unmet_delivery) unmet_in,sum(unmet_pickup) unmet_out,sum(outside_set) outside_set
          from city_inventory_balance where scenario='baseline' and threshold_id=0 group by all order by 1,2""")
        csv("inventory_redistribution",alloc)
        distribution=query("""select model,endpoint,stage,weighted_avg(mean,n) mean_events,
          weighted_avg(variance+mean*mean,n)-weighted_avg(mean,n)^2 var_events,
          weighted_avg(bias,n) bias_events,weighted_avg(change,n) mean_change,
          weighted_avg(negative_share,n) negative_share from draw_diagnostics
          where scenario='baseline' group by all order by 1,2,3""")
        csv("inventory_draws",distribution)
        ledger=query("""select model,method,policy,count(*) day_hours,
          avg(p_negative) negative_share,max(unresolved_gap) max_mean_gap,
          avg(requested_cumulative) filter(hour=23) mean_requested_net,
          avg(served_cumulative) filter(hour=23) mean_served_net
          from accounting where scenario='baseline' and city='Network' and complete and policy='initial'
          and day>='2015-07-01' group by all order by 1,2""")
        if ledger.empty:
            ledger=query("""select model,method,policy,complete,count(*) day_hours,
              avg(p_negative) negative_share,max(unresolved_gap) max_mean_gap,
              avg(requested_cumulative) filter(hour=23) mean_requested_net,
              avg(served_cumulative) filter(hour=23) mean_served_net
              from accounting where city='Network' and scenario='baseline' and policy='initial'
              group by all order by 1,2""")
        csv("inventory_accounting",ledger)
        envelope=query("""select t.model,count(*) station_days,countif(envelope_feasible) envelope_ok,
          countif(dep) departures_first_ok,countif(arr) arrivals_first_ok,countif(dep and arr) both_ok
          from inventory_targets t join (select model,station_id,day,bool_or(safe_departures) dep,
          bool_or(safe_arrivals) arr from opening_inventory_candidates where scenario='baseline'
          group by all) c using(model,station_id,day) where scenario='baseline' and threshold_id=0 group by 1""")
        trips=query("""select count(distinct day0) dates_with_crossings,sum(crossing) crossing_trips,
           sum(flagged) flagged from transit_proxy where day0>='2015-07-01'""")
        view=metrics[(metrics.period=="test")&(metrics.policy=="initial")&(metrics.method!="policy_replay")]
        policy=metrics[metrics.method.isin(["mc","policy_replay"])]
        write("inventory_simulation_report",f"""# Inventory readiness | {meta['mode']} run

[Offline explorer](inventory_simulation_dashboard.html) · [Data dictionary](inventory_simulation_dictionary.md) · [Assumptions](inventory_scenario_config.md)

## Study design

The historical run reuses the known July–August 2015 test period. It is an operational backtest, not a new holdout. January–June provides earlier deterministic comparisons and the model-specific residual bank. No model was refit. At midnight each station resets to an eligible historical opening. All later historical readings are reserved for evaluation. Customer events are endpoint requests. Simulated failures cannot measure historical lost rides.

{md(audit)}

Opening eligibility requires an ordinary day and a nonnegative usable boundary snapshot at most 120 seconds old, with positive effective capacity and bikes within registered capacity. Unusable openings are excluded without substitution. Seven consecutive zero-activity dates trigger review only. The March clock gap excludes the entire affected day. The last label of August has no September boundary. Missing comparison snapshots stay missing.

## Historical and forecast inventory

{md(view[['model','method','station_days','mae','rmse','bias','end_mae','max_error','coverage90','miss_rental','miss_return']])}

All errors compare simulated active closing stock to the next usable opening, including midnight across days. Historical replay uses cleaned endpoint minutes. At identical station minutes rentals precede returns. There are {meta['tied_endpoints']:,} endpoints beyond the first in tied station-minutes across the input period. Poll alignment, capacity changes, maintenance and unrecorded actions can contribute to discrepancies. No cause is assigned to residuals. The fractional simulations process all requests on one side before the other, explicitly accounting for both unmet quantities.

## Day-start comparisons

{md(policy[['model','method','policy','miss_rental','miss_return','rate_rental','rate_return','p_empty','p_full','p_miss_rental','p_miss_return','operator_add','operator_remove']])}

The mc rows evaluate opening choices on the same simulated draws used to construct the target sets. These are in-sample scenario comparisons. Policy replay freezes each allocation first, then applies historical completed trips in timestamp order. No customer substitution or induced trips are assumed. Observed poll counts in the coverage table measure availability separately. Empty/full hours elsewhere are counts of hourly endpoints, never exact durations.

## Opening requirements

For fixed K, include zero in cumulative net C. The integer envelope runs from ceil(−min C) to floor(K−max C). It ignores intermediate peaks. Enumerating all starts under both fractional orders tests the approximation. The last column counts station-days with some feasible start in each order, which may differ.

{md(envelope)}

{md(threshold)}

Each threshold concerns the probability of avoiding any missed request of that type all day. These illustrative thresholds do not represent established service commitments. An empty set flags a potential need for intraday intervention. The full integer sets and loss curves remain available, including infeasible cases.

{md(alloc)}

Bounds apply only on complete city-days with every set feasible and contiguous. External columns sum those days only. Mandatory quantities sum defined station minima. No exact bound can be inferred for other days. Internal movements conserve existing city stock. The separate ideal benchmark may require external stock and can include fallback compromises. Transfers are positive opening changes counted once, not van loads, route feasibility or gross depot needs.

## Paired uncertainty

The bank contains {len(meta['library'])} ordinary dates before July. A draw samples the same weekday/weekend-compatible validation date across stations, hours, endpoints and models. Earlier selected dates restrict history to strictly earlier complete days. Sampling with replacement preserves paired historical errors before nonnegative clipping and nearest-even rounding. Randomly interleaving requests without replacement is equivalent to independent uniform event times. It does not reconstruct customer timing.

{md(distribution)}

Mean change is relative to forecast requests per station-hour. Raw negative values, clipping and rounding can change both moments. No bias correction is applied. These empirical blocks and marginal 5th–95th stock quantiles do not establish joint calibration. Comparisons with observed stock also reflect unmodeled historical actions.

{md(conv)}

A preliminary June 3 and 6 pilot compared 16–256 draws. At 128 the mean absolute station-day loss differences from 256 were 0.068 and 0.078 for hurdle and Poisson. This motivated 128 as a runtime compromise. The table compares nested prefixes to the configured count. MCSE describes a daily spatial average. Individual tail risks are less precise. Full-batch runtime repeats across prefixes.

## Flow accounting

{md(ledger)}

Recorded rides crossing midnight provide a retrospective transit proxy based on departure before midnight and arrival at or after midnight, grouped by origin city. July–August has {int(trips.crossing_trips.iloc[0])} crossing trip-boundary pairs, including {int(trips.flagged.iloc[0])} long or timing-flagged cases. The proxy uses information unavailable at issue, never in planning. Partial networks use a zero-relative balance only. Independent fulfilled rentals add to the ledger and accepted returns subtract. Negative balances expose unexplained requirements. Blocked returns remain unresolved rather than being rerouted or erased. City boundary travel and independently generated arrivals preclude a physical network conservation claim.

## Sensitivities and next decisions

[Matched scenario comparisons](inventory_scenario_comparison.csv) · [Eligibility and unresolved removals](inventory_scenario_coverage.csv) · [City metrics](inventory_city_metrics.csv) · [Station metrics](inventory_station_metrics.csv)

Stress comparisons use matched baseline rows on designated dates only. A forced residual date tests one realization, with random ordering variation only. Temporary outages retain displaced bicycles separately on site. Closures have no customer substitution. Any pre-opening removal remains unresolved unless a separate hypothetical opening is explicitly supplied.

Midnight allocations are instantaneous thought experiments. An overnight plan requires independently validated earlier issuance or explicitly timed completion and stock changes. Before Phase 6, decide service probabilities, trade-offs for infeasible stations, physical transit and boundary reconciliation, starting-stock policy, capacity history and operational timing. No vehicles, routes, depots or costs are selected.
""")
        dashboard(db,docs,meta,metrics,comparison,city)


CONFIG="""# Simulation assumptions

The JSON below records the effective settings. Use python src/05_run_inventory_pipeline.py --help for selection options. Default full output is outputs/inventory and outputs/reports. Smoke and selected runs are isolated. Pass --config with a copy of config/inventory.json for alternate assumptions. A chosen --date or --start and --end may be combined with repeated --city, --station or --model flags. --seed and --simulations change the common random draws. Use dedicated --output roots.

All uplifts, reduced capacities, alternative openings and thresholds are hypothetical. Rental and return settings are fractional increments applied to expected counts before residual addition. Hours are inclusive labels. Stations and cities restrict demand changes. Cuts are dock counts after floor of proportional reduction. Outages use [start, exclusive end, docks]. An excess opening is infeasible, and the required removal is reported. The separate closure_empty scenario assumes the station already cleared. No physical pickup is implied. During outages, unavailable bikes are held in place until the next capacity change. Uniform and earlier-valid-midnight-average modes round to nearest even. Manual overrides replace only supplied stations.

Threshold pairs give separate rental and return no-failure probabilities. The first pair drives policy comparisons. Choose nearest feasible start, then smaller expected total misses and lower count. Without a feasible set prefer least hold risk, fewest misses, shortest adjustment and lower count. For internal allocation, adjust the ideal choices toward conserved supply in station ID order within intervals, then toward original openings if necessary. Outside-set counts expose unresolved service requirements. City bounds are max(0, sum of lower bounds minus stock) and max(0, stock minus sum of upper bounds). No stock is borrowed to make internal assignments balance.

Scenario names distinguish random baseline, ordering controls and stress tests. Residual block overrides must match day type and precede the evaluated day. Historical runs apply stress on listed dates. Selected and smoke runs attempt them on the selection. Missing blocks, clock days and invalid starts are explicit exclusions.
"""
