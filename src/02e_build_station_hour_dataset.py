from cleaning import FILES, check, load, one, save, sql, unique

for filename, alias, keys in [
    ("stations_clean", "s", "station_id"), ("hourly_trip_flows", "f", "station_id,hour_start"),
    ("hourly_station_status", "h", "station_id,hour_start"), ("weather_clean", "w", "weather_zip,local_date")
]:
    load(filename, alias)
    unique(alias, keys)
path = (FILES / "station_weather_crosswalk.csv").as_posix().replace("'", "''")
sql(f"""create view x as select * exclude(city) from read_csv('{path}',types={{'weather_zip':'VARCHAR'}})""")
unique("x", "station_id")
n = one("select count(*) from h")
check("select sum(observations)=71984434 from h")
# The dense status table already includes every eligible hour, including silent hours.
sql("""create view base as select *,hour_start::date local_date,hour(hour_start) hour_of_day,
 hour_start=min(hour_start) over () or hour_start=max(hour_start) over () as study_edge
 from h""")
source = "base"
for alias, keys in [("s","station_id"), ("f","station_id,hour_start"),
                    ("x","station_id"), ("w","weather_zip,local_date")]:
    target = "joined_" + alias
    sql(f"create view {target} as select * from {source} left join {alias} using({keys})")
    check(f"select count(*)={n} from {target}")
    print(f"{source} + {alias}: {n:,} -> {n:,}")
    source = target
check("""select count(station_name)=count(*) and count(weather_zip)=count(*)
 and sum(arrivals)=669959 and sum(departures)=669959 from joined_w""")
# Zero always denotes an empty event count in the extract. Coverage remains unverified.
save("station_hour", """
 select * replace(coalesce(arrivals,0) as arrivals,coalesce(departures,0) as departures),
 arrivals is not null as has_trip_records,observations=0 as status_missing,
 range_warning is null as weather_row_missing,
 local_date=installation_date installation_day, true as trip_coverage_unknown
 from joined_w order by station_id,hour_start""")
