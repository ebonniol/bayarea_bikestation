from cleaning import check, load, raw, save, sql, unique

load("stations_clean", "s")
sql(f"""create table trips as
 with parsed as (select id::integer trip_id,duration::integer duration_seconds,
 strptime(start_date,'%m/%d/%Y %H:%M') departed_at,
 strptime(end_date,'%m/%d/%Y %H:%M') arrived_at,
 start_station_id::integer origin,end_station_id::integer destination,
 start_station_name,end_station_name,bike_id::integer bike_id,subscription_type,zip_code
 from {raw('trip')})
 select p.*,a.station_name canonical_origin,b.station_name canonical_destination,
 start_station_name<>a.station_name origin_alias,end_station_name<>b.station_name destination_alias,
 origin=destination round_trip,duration_seconds>86400 long_trip,
 abs(epoch(arrived_at-departed_at)-duration_seconds)>=60 duration_mismatch,
 clock_flag(departed_at) departure_clock,clock_flag(arrived_at) arrival_clock
 from parsed p left join s a on origin=a.station_id left join s b on destination=b.station_id""")
unique("trips", "trip_id")
check("""select count(*)=669959 and countif(canonical_origin is not null and
 canonical_destination is not null and duration_seconds>0 and arrived_at>=departed_at)=count(*) from trips""")
save("trips_clean", "select * from trips order by trip_id")
sql("""create table flows as
 with departures as (select origin station_id,date_trunc('hour',departed_at) hour_start,
 count(*) departures from trips group by 1,2),
 arrivals as (select destination station_id,date_trunc('hour',arrived_at) hour_start,
 count(*) arrivals from trips group by 1,2)
 select station_id,hour_start,coalesce(arrivals,0) arrivals,coalesce(departures,0) departures
 from departures full join arrivals using(station_id,hour_start)""")
check("""select sum(arrivals)=sum(departures) and sum(arrivals)=(select count(*) from trips) from flows""")
save("hourly_trip_flows", "select * from flows order by station_id,hour_start")
