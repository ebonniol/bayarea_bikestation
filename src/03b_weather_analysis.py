from eda import sql, rows, table, note, chart, section

section('weather','Weather sensitivity')
sql("""create table climate as
with days as (select weather_zip,local_date,city,season,kind,count(*) exposure,
 avg(a) inbound,avg(d) outbound,avg(x) activity,avg(x) filter(n>0) reporting_rate
 from h group by all having count(distinct hr)=24)
select *,case when trace_precipitation then 'Trace' when precipitation_inches=0 then 'Dry'
 when precipitation_inches>0 then 'Wet' else 'Unknown' end rain
 from days join w using(weather_zip,local_date)""")
note('Each complete 24-label ZIP-day receives equal weight after dividing trips by eligible station-hours. '
     'The city-to-ZIP crosswalk is provisional. Weather describes whole days, including in hourly profiles. '
     'Trace assumes T denotes trace. Blank events remain unknown. No causal inference or significance tests.')
summary = 'count(*) zip_days,avg(inbound) arrivals,avg(outbound) departures,avg(activity) ends_per_hour,avg(reporting_rate) reporting_only'
table('Precipitation groups',f'select rain,{summary} from climate group by 1 order by 1')
for key in ['city','season','kind']:
    table('Precipitation by '+key,f'select {key},rain,{summary} from climate group by 1,2 order by 1,2',key=='city')
sql("""create table matched as with groupset as (
 select city,kind,date_trunc('month',local_date) ym,rain,count(*) days_n,avg(activity) rate
 from climate group by all)
 select a.city,a.rain,a.days_n,a.rate,b.rate baseline from groupset a join groupset b using(city,kind,ym)
 where b.rain='Dry' and a.rain in ('Trace','Wet')""")
for rain,k,day_n,rate,base in table('Matched calendar comparisons',"""select rain,count(*) strata,sum(days_n) zip_days,
 weighted_avg(rate,days_n) observed,weighted_avg(baseline,days_n) dry_reference from matched group by 1 order by 1"""):
    note(f'{rain} days averaged {rate:.3f} versus {base:.3f} endpoints per station-hour on dry days '
         f'({rate-base:+.3f}, {rate/base-1:+.1%}) across {day_n:,} matched ZIP-days. '
         'Dry means use the same city, year-month and day type, weighted by comparison-day counts. Unmatched strata are excluded.')
for field,width,label in [('mean_temperature_f',5,'Temperature °F'),('mean_wind_speed_mph',3,'Wind mph'),
    ('mean_humidity',10,'Humidity %'),('max_gust_speed_mph',10,'Gust mph'),
    ('mean_visibility_miles',2,'Visibility miles'),('cloud_cover',2,'Cloud cover'),
    ('precipitation_inches',.25,'Measurable precipitation inches'),('events',None,'Reported events')]:
    key = f'floor({field}/{width})*{width}' if width else "coalesce(events,'Unknown')"
    condition = "rain='Wet'" if field=='precipitation_inches' else (field+' is not null' if width else 'true')
    q = f'select {key} as bucket,{summary} from climate where {condition} group by 1 order by 1'
    table(label,q,False)
    chart(label+(f' · lower edge, width {width}' if width else ''),f'select bucket,arrivals,departures from ({q}) order by 1','per station-hour','bar')
note('Bin tables show ZIP-day counts. Individual bins omit missing measurements. The first positive rain bin excludes zero. Sparse extremes can be unstable.')
# Center each valid pair inside its own comparison group.
within = []
for field in ['mean_temperature_f','mean_wind_speed_mph','mean_humidity','max_gust_speed_mph',
              'mean_visibility_miles','cloud_cover']:
    within.append(f"""select '{field}' measure_name,count(*) zip_days,corr(v,activity) pooled,
        corr(v-local_v,activity-local_y) centered from (
        select {field} v,activity,avg({field}) over win local_v,avg(activity) over win local_y,
        count(*) over win group_n from climate where {field} is not null
        window win as(partition by city,kind,date_trunc('month',local_date))) where group_n>=2""")
comparisons = table('Pearson correlations within city, year-month and day type',' union all '.join(within))
for field,days,raw,centered in comparisons[:2]:
    note(f'{field.replace("_"," ")} shows a pooled correlation of {raw:.3f} versus {centered:.3f} '
         f'after subtracting group means from both variables ({days:,} ZIP-days, groups of at least two).')
note('Missing gusts cluster in 94063 and 94301. Dropping incomplete days would change the geographic mix. '
     'Use a missingness indicator and compare models with and without gust forecasts if available.')
def profiles(key,source):
    return 'select '+key+','+','.join(f"avg(activity) filter(rain='{r}') as {r}" for r in ['Dry','Trace','Wet'])+' from '+source+' group by 1 order by 1'
chart('Rain groups by city',profiles('city','climate'),'ends / station-hour','bar')
chart('Local hour by daily precipitation',profiles('hr',"""(select hr,weather_zip,local_date,rain,avg(x) activity
 from h join climate using(weather_zip,local_date) group by all)"""),'ends / station-hour')
fields = [r[0] for r in rows('describe w')][2:]
missing = ' union all '.join(f"select '{f}' measurement,100*countif({f} is null)/count(*) pct from w" for f in fields)
chart('Missing values · all ZIP-days',missing+' order by 2 desc','% missing','bar',520)
table('Weather quality by ZIP',"""select weather_zip,count(*) zip_days,countif(events is null) blank_events,
 countif(max_gust_speed_mph is null) missing_gust,countif(trace_precipitation) trace_days,
 countif(precipitation_raw is null) missing_rain,countif(invalid_direction) invalid_direction,
 countif(range_warning) warnings from w group by 1 order by 1""")
