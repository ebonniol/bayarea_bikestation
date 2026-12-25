from eda import sql, rows, one, table, note, chart, section, link

section('stats','Statistical relationships')
for col in ['a','d','x']:
    sql(f"""create table dist_{col} as select '{dict(a='Arrivals',d='Departures',x='Endpoints')[col]}' metric,
     avg({col}) mean_count,median({col}) p50,stddev({col}) sd,quantile_cont({col},.9) p90,
     quantile_cont({col},.99) p99,max({col}) peak,skewness({col}) skew,
     avg(({col}=0)::int) zero_share,exp(-avg({col})) poisson_zero,var_samp({col})/avg({col}) dispersion from h""")
stats=table('Station-hour counts','select * from dist_a union all select * from dist_d union all select * from dist_x')
note(f'Arrival and departure variance-to-mean ratios are {stats[0][-1]:.2f} and {stats[1][-1]:.2f}. '
     'The pooled Poisson benchmark uses exp(−mean). Heterogeneity can create apparent excess zeros. '
     'Check conditional dispersion within stations and schedules before considering hurdle models.')
table('Extreme counts retained for review','select station_id,hour_start,a arrivals,d departures,n readings from h order by x desc,1,2 limit 8')
table('Quarterly distribution shifts',"""select date_trunc('quarter',local_date) quarter_start,count(*) eligible,
 avg(a) arrivals,avg(d) departures,avg((x=0)::int) zero_share,quantile_cont(x,.95) p95 from h group by 1 order by 1""")
sql("""create table lag_test as """+' union all '.join(f"""select {lag} lag_hours,count(*) paired,
 corr(a,prior_a) arrivals,corr(d,prior_d) departures,
 corr(a-am,prior_a-am) arrivals_centered,corr(d-dm,prior_d-dm) departures_centered
 from (select *,lag(a,{lag}) over win prior_a,lag(d,{lag}) over win prior_d,
 lag(hour_start,{lag}) over win prior_time,avg(a) over(partition by station_id) am,
 avg(d) over(partition by station_id) dm from h window win as(partition by station_id order by hour_start))
 where hour_start=prior_time+interval {lag} hour""" for lag in (1,2,24,48,168)))
lags=table('Within-station lag pairs · centered columns subtract station means','select * from lag_test order by 1')
chart('Autocorrelation after station centering','select lag_hours,arrivals_centered,departures_centered from lag_test order by 1','Pearson r','bar')
note(f'At a one-week lag the station-centered correlations reach {lags[-1][-2]:.3f} for arrivals and {lags[-1][-1]:.3f} for departures. '
     'These descriptive correlations retain shared calendar cycles. Full-history centering is for diagnosis only.')
def correlation(source,left,right):
    return f"""select '{left}' as field_name,'{right}' compared_with,count(*) paired,corr(l,r) pearson,
      corr(lrank,rrank) spearman from (select {left} l,{right} r,
      rank() over(order by {left})+(count(*) over(partition by {left})-1)/2 lrank,
      rank() over(order by {right})+(count(*) over(partition by {right})-1)/2 rrank
      from {source} where {left} is not null and {right} is not null)"""
table('Station-hours · pairwise complete, average ranks',' union all '.join(correlation('h',v,'a') for v in ['d','hr','dow']))
weather=['mean_temperature_f','mean_humidity','mean_wind_speed_mph','max_gust_speed_mph',
         'mean_visibility_miles','cloud_cover','precipitation_inches','mean_dew_point_f','mean_sea_level_pressure_inches']
sql('create table associations as '+' union all '.join(correlation('climate',v,target)
    for v in weather for target in ['activity',v.replace('mean_','max_')] if target!=v))
table('ZIP-day correlations · pairwise complete','select * from associations order by 1,2')
note('Hour and weekday are cyclic, so pooled linear coefficients miss peaks. Weather correlations mix cities and seasons. '
     'Numeric precipitation omits traces. Strongly correlated daily summaries should compete in chronological validation.')
table('All grid variables · missingness and distribution','summarize g',False)
table('Weather distributions at source grain','summarize w',False)
section('quality','Data quality and limitations')
note('Phase 2 left service dates, trip feed continuity, clock conventions and weather sites unresolved. '
     'Validate long zero runs against operations logs, check trip aliases by ID and review extreme durations before filtering. '
     'Preserve unknown event codes and investigate gust missingness by ZIP before any fold-specific imputation. '
     'Raw wind direction and range warnings need provider review. No synthetic observations or forecasts are included.')
link('data_dictionary.md','Phase 2 definitions')
link('data_cleaning_report.md','Phase 2 reconciliation')
section('next','Implications for forecasting and redistribution')
table('Preliminary feature assessment · missing counts at source grain',f"""
 select * from (values
 ('station_id','Candidate forecasting feature','Local baseline','Top ten concentrate activity',0,'City and coordinates','Registry','Low if dated','Pool sparse stations'),
 ('hour_of_day, local_date','Candidate forecasting feature','Commute timing','17 h peak',0,'Day and season','Calendar','Low','Test cyclic terms and interactions'),
 ('arrivals, departures','Prediction target','Trip endpoints','Overdispersed',0,'Sum defines activity','After hour','High','Forecast separately'),
 ('opening_bikes, opening_docks','Inventory simulation input','Initial state','Boundary gaps',(select countif(opening_bikes is null) from g),'Effective capacity','At boundary','High day ahead','Verify freshness'),
 ('dock_count','Optimization input','Slot constraint','4.73% poll mismatch',0,'Effective capacity','Registry','Revision risk','Validate dated bounds'),
 ('empty_share, full_share','Evaluation-only variable','Service exposure','Rare limits',(select countif(n=0) from h),'Poll counts','After hour','High','Compare simulation to observed shares'),
 ('precipitation_inches','Potential leakage variable','Weather context','Lower wet activity',(select countif(precipitation_inches is null) from w),'Trace flag','After day','High','Use archived forecasts only'),
 ('max_gust_speed_mph','Potentially redundant or low-value variable','Wind extremes','Uneven coverage',(select countif(max_gust_speed_mph is null) from w),'Wind speed','After day','High','Check forecast coverage'),
 ('mean_temperature_f','Potential leakage variable','Seasonal context','See ZIP-day correlations',(select countif(mean_temperature_f is null) from w),'Daily maximum','After day','High','Use forecast analog'),
 ('avg_bikes, last_bikes','Potential leakage variable','Realized stock','Tracks available supply',(select countif(n=0) from h),'Opening inventory','After hour','High','Exclude from advance inputs')
 ) as assessment(field_name,classification,relevance,evidence,missing,redundancy,availability,leakage,treatment)""")
note('For Phase 4, agree on a local day-ahead cutoff and rolling chronological folds with a final untouched period. '
     'Compare station-hour-of-week baselines, Poisson or negative binomial counts and nonlinear boosted trees. '
     'Test station × hour × day type, holiday flags, cutoff-safe weekly lags and past-only rolling means. '
     'Score MAE, count deviance and peak errors by station and city. Compare weather-free forecasts to archived issue-time forecasts only. '
     'Exclude same-hour stock, realized rider mix, future reporting flags and realized weather. Correlation alone cannot select inputs.')
note('Before redistribution planning, validate dated capacities, initial stocks, travel times and operator logs. '
     'Simulate bounded inventory and within-hour ordering under uncertainty before specifying vehicles or costs. '
     'Confirm forecast cutoff, closure handling and weather archive availability before Phase 4.')
note('Reproduce with requirements.txt installed in a virtual environment and run python src/03_run_eda.py. '
     'EDA_TOP_N controls mapped links per city and period (default 8).')
