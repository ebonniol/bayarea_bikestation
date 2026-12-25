from eda import sql, one, table, note, chart, rates, section, db
import holidays

section('overview','Executive summary and network overview')
n,trips,zeros,silent,active,first,last = one("""select count(*),sum(a),countif(x=0),
 countif(n=0),countif(n=0 and x>0),min(hour_start),max(hour_start) from h""")
note(f'{trips:,} recorded trips across 70 stations generated {2*trips:,} endpoints from {first} through {last}. '
     f'{zeros:,} of {n:,} eligible station-hours ({zeros/n:.1%}) had no recorded activity. '
     f'{active:,} of {silent:,} hours without telemetry still had trips. Neither source establishes latent demand.')
note('The 78-column Phase 2 grid supplies installed station-hours including partial edges and silent periods. '
     'Rates divide endpoint counts by eligible labels. Inbound and outbound mean arrivals and departures per station-hour. '
     'The dashboard contains expanded tables. Charts and maps require internet access for libraries and tiles.')
weekday,weekend=one("select avg(x) filter(kind='Weekday'),avg(x) filter(kind='Weekend') from h")
sf,empty,full=one("""select sum(x) filter(city='San Francisco')/sum(x),
 (select sum(empty_count)/sum(observations) from u),(select sum(full_count)/sum(observations) from u) from h""")
note(f'Weekdays averaged {weekday:.2f} endpoints per station-hour, {weekday/weekend:.1f} times the weekend rate. '
     f'San Francisco contributed {sf:.1%} of recorded activity. Empty and full polls accounted for {empty:.2%} and {full:.2%}. '
     'Evaluate peak periods and smaller cities separately so network averages do not hide local constraints.')
section('time','Temporal demand')
us = holidays.US(years=range(2013,2016),observed=True)
sql('create table holiday(day date primary key)')
db.executemany('insert into holiday values (?)',[(d,) for d in us])
for label,key in [('Day of week','dow'),('Day type','kind'),('Season','season'),('Year','year(local_date)'),
                  ('Calendar month','month(local_date)'),('Hour','hr'),
                  ('US holidays including observed dates',"kind||if(local_date in (select day from holiday),' holiday',' other')")]:
    table(label,f'select {key} as period,{rates},median(x) p50,stddev(x) sd,quantile_cont(x,.95) p95,avg((x=0)::int) zero_share from h group by 1 order by 1',label not in ('Hour','Calendar month'))
peak = one('select hr,avg(x) from h group by hr order by 2 desc limit 1')
note(f'Peak activity occurs at {peak[0]:02}:00 with {peak[1]:.2f} endpoints per station-hour. '
     'Monday is day 1. Seasons start in December, March, June and September. Federal holidays are calendar proxies for work schedules.')
chart('Recorded endpoints by local hour','select hr,avg(a) arrivals,avg(d) departures from h group by hr order by hr','trips / station-hour')
chart('Workweek and weekend',"select hr,avg(x) filter(kind='Weekday') weekday,avg(x) filter(kind='Weekend') weekend from h group by hr order by hr",'ends / station-hour')
for v,title in [('a','Arrivals'),('d','Departures'),('x','All endpoints')]:
    chart(title+' by hour and weekday',f'select hr,dow,avg({v}) from h group by all order by 2,1','per hour','heat')
for grain in ['day','month']:
    chart('Network activity by '+grain,f"""select date_trunc('{grain}',local_date) period,avg(x) all_hours,
    avg(x) filter(n>0) reporting_hours from h group by 1 order by 1""",'ends / station-hour')
    chart('Recorded network totals by '+grain,f"""select date_trunc('{grain}',local_date) period,
    sum(a) arrivals,sum(d) departures,sum(x) endpoints from h group by 1 order by 1""",'count')
    table('Network totals by '+grain,f"select date_trunc('{grain}',local_date) period,{rates} from h group by 1 order by 1",False)
chart('Station-hour count distribution · last bin includes 10+',"""select least(x,10) endpoints,
 100*count(*)/sum(count(*)) over() pct from h group by 1 order by 1""",'% of hours','bar')
chart('Departure timing within each rider group',"""with counts as (select hour(departed_at) hr,
 countif(subscription_type='Subscriber') sub,countif(subscription_type='Customer') cust from t group by 1)
 select hr,100*sub/sum(sub) over() subscriber,100*cust/sum(cust) over() customer from counts order by hr""",'% of group')
table('Rider groups','select subscription_type,count(*) trips,median(duration_seconds)/60 median_minutes from t group by 1')
table('Possible clock transitions','select clock_status,count(*) as hours,sum(n) readings,sum(a) arrivals,sum(d) departures,avg(x) rate from h group by 1')
ordinary,overall = one("select avg(x) filter(clock_status='ordinary'),avg(x) from h")
note(f'Excluding possible spring gaps and autumn folds changes the mean from {overall:.6f} to {ordinary:.6f}. '
     'Main profiles retain local labels. Offsets and repeated physical hours cannot be recovered.')
sql("""create table daily as select station_id,local_date,city,sum(x) as ends,sum(net) flow,
 sum(n) polls,count(*) as hours from h group by all""")
table('Quietest complete network days',"""select local_date,sum(ends) endpoints,sum(polls) readings,
 count(*) stations from daily where hours=24 group by 1 order by 2,1 limit 6""")
table('Longest station silences and closest station activity',"""
 with runs as (select station_id,local_date, polls,local_date-row_number() over
 (partition by station_id order by local_date)::int block_id from daily where hours=24 and ends=0),
 spans as (select station_id,min(local_date) since,max(local_date) until_day,count(*) days_idle,sum(polls) readings
 from runs group by station_id,block_id order by 4 desc,1,2 limit 8),
 near as (select a.station_id,b.station_id neighbor from s a,s b where a.station_id<>b.station_id
 qualify row_number() over(partition by a.station_id order by
 (a.latitude-b.latitude)^2+(.79*(a.longitude-b.longitude))^2)=1)
 select p.*,neighbor,sum(ends) nearby_ends from spans p join near using(station_id)
 join daily b on b.station_id=neighbor and b.local_date between since and until_day group by all order by days_idle desc""")
table('Longest network-wide zero runs',"""with quiet as (
 select hour_start,sum(n) polls,count(*) stations from h group by 1 having sum(x)=0),
 runs as (select *,hour_start-row_number() over(order by hour_start)*interval 1 hour block_id from quiet)
 select min(hour_start) first_label,max(hour_start) last_label,count(*) labels,
 sum(polls) readings,sum(stations) eligible_hours from runs group by block_id order by 3 desc,1 limit 5""")
note('Network totals include partial first and last months. Compare rates for changes in station exposure. '
     'Station 83 recorded no endpoints for 26 days while its neighbor recorded 42. Continued polling alone cannot confirm service.')
note('Silence runs use complete 24-label days and approximate nearest neighbors with longitude scaled by 0.79. '
     'Active neighbors or continued polling warrant feed and closure checks before labeling these periods as true zeros.')
