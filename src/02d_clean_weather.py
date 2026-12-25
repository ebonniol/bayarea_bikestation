from cleaning import check, load, raw, save, sql, unique

load("stations_clean", "s")
sql(f"""create table weather as
 with parsed as (select zip_code weather_zip,strptime(date,'%m/%d/%Y')::date local_date,
 columns(* exclude(zip_code,date,events,precipitation_inches,wind_dir_degrees))::double,
 events,precipitation_inches precipitation_raw,wind_dir_degrees::double wind_raw
 from {raw('weather')})
 select * rename(max_wind_Speed_mph as max_wind_speed_mph),
 precipitation_raw='T' trace_precipitation,
 nullif(precipitation_raw,'T')::double precipitation_inches,
 wind_raw not between 0 and 360 invalid_direction,
 case when wind_raw between 0 and 360 then wind_raw end wind_dir_degrees
 from parsed""")
unique("weather", "weather_zip,local_date")
checks = ["min_humidity<0", "max_humidity>100", "precipitation_inches<0",
          "min_visibility_miles<0", "min_sea_level_pressure_inches<=0",
          "cloud_cover not between 0 and 8", "mean_wind_speed_mph<0",
          "mean_wind_speed_mph>max_wind_speed_mph", "max_gust_speed_mph<0"]
for field in ("temperature_f", "dew_point_f", "humidity", "visibility_miles", "sea_level_pressure_inches"):
    checks.extend([f"min_{field}>mean_{field}", f"mean_{field}>max_{field}"])
sql(f"alter table weather add column range_warning boolean")
sql("update weather set range_warning=coalesce(" + " or ".join(checks) + ",false)")
save("weather_clean", "select * from weather order by weather_zip,local_date")
sql("""create table mapping as select station_id,city,weather_zip,true provisional_mapping
 from s left join (values ('San Francisco','94107'),('Redwood City','94063'),
 ('Palo Alto','94301'),('Mountain View','94041'),('San Jose','95113'))
 as lookup(city,weather_zip) using(city)""")
unique("mapping", "station_id")
check("""select count(*)=70 and countif(weather_zip in (select weather_zip from weather))=70 from mapping""")
save("station_weather_crosswalk", "select * from mapping order by station_id", csv=True)
