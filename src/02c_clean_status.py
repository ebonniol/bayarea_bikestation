from cleaning import check, load, raw, save, sql

load("stations_clean", "s")
load("hourly_trip_flows", "f")
# One CSV pass. Sorting by station/time makes repeated instants adjacent.
sql(f"""create table parsed as select station_id::int station_id,bikes_available::smallint bikes,
 docks_available::smallint docks,replace(time,'/','-')::timestamp ts from {raw('status')}""")
sql("set threads=2")
check("select count(*)=71984434 and count(station_id)=count(*) from parsed")
ids = [r[0] for r in sql("select distinct station_id from parsed order by 1").fetchall()]
# Bound window sort memory without cutting any station's history.
for i in range(0, len(ids), 5):
    batch = ",".join(map(str, ids[i:i+5]))
    command = "insert into observations" if i else "create table observations as"
    sql(f"""{command} with intervals as (
    select *,date_diff('second',lag(ts) over
    (partition by station_id order by ts),ts) gap_s from parsed where station_id in ({batch}))
 select station_id,date_trunc('hour',ts) hour_start,count(*) observations,
 countif(ts is null or bikes is null or docks is null or bikes<0 or docks<0) invalid_rows,
 countif(gap_s=0) repeated_times,countif(gap_s>120) gaps_over_120s,max(gap_s) max_gap_s,
 min(ts) first_at,max(ts) last_at,arg_min(bikes,ts) first_bikes,arg_max(bikes,ts) last_bikes,
 arg_min(docks,ts) first_docks,arg_max(docks,ts) last_docks,
 min(bikes) min_bikes,max(bikes) max_bikes,avg(bikes) avg_bikes,
 min(docks) min_docks,max(docks) max_docks,avg(docks) avg_docks,
 min(bikes+docks) min_capacity,max(bikes+docks) max_capacity,avg(bikes+docks) avg_capacity,
 countif(bikes=0) empty_count,countif(docks=0) full_count,
 countif(bikes+docks<>dock_count) mismatch_count
 from intervals left join s using(station_id) group by 1,2""")
sql("drop table parsed")
check("""select sum(observations)=71984434 and sum(invalid_rows+repeated_times)=0
 and countif(installation_date is null or hour_start::date<installation_date)=0
 from observations left join s using(station_id)""")
sql("""create table grid as
 with bounds as (select min(hour_start) lo,max(hour_start) hi from
 (select hour_start from observations union all select hour_start from f))
 select station_id,unnest(generate_series(greatest(lo,installation_date::timestamp),hi,interval 1 hour)) hour_start
 from s cross join bounds""")

# Only an exact boundary reading can supersede the preceding hour's last reading.
save("hourly_station_status", """
 with candidates as (
 select g.*,o.* exclude(station_id,hour_start,invalid_rows,repeated_times,observations),
 coalesce(observations,0) observations,
 case when first_at=hour_start then first_at else lag(last_at ignore nulls) over w end snapshot_at,
 case when first_at=hour_start then first_bikes else lag(last_bikes ignore nulls) over w end candidate_bikes,
 case when first_at=hour_start then first_docks else lag(last_docks ignore nulls) over w end candidate_docks
 from grid g left join observations o using(station_id,hour_start)
 window w as (partition by station_id order by hour_start)),
 ages as (select *,date_diff('second',snapshot_at,hour_start) snapshot_age_s,
 clock_flag(hour_start) clock_status from candidates),
 flags as (select *,coalesce(snapshot_age_s<=120 and clock_status='ordinary'
 and clock_flag(snapshot_at)='ordinary',false) snapshot_usable from ages)
 select * exclude(candidate_bikes,candidate_docks),
 case when snapshot_usable then candidate_bikes end opening_bikes,
 case when snapshot_usable then candidate_docks end opening_docks,
 empty_count/nullif(observations,0) empty_share,full_count/nullif(observations,0) full_share,
 mismatch_count>0 capacity_mismatch,observations/60.0 reporting_ratio
 from flags order by station_id,hour_start""")

