from cleaning import check, raw, save, sql, unique

sql(fr"""create table stations as select id::integer station_id,
 regexp_replace(trim(name), '\s+', ' ', 'g') station_name,
 regexp_replace(trim(city), '\s+', ' ', 'g') city,
 lat::double latitude, "long"::double longitude, dock_count::integer dock_count,
 strptime(installation_date,'%m/%d/%Y')::date installation_date from {raw('station')}""")
unique("stations", "station_id")
check("""select count(*)=70 and sum(dock_count)=1236 and countif(
 latitude between -90 and 90 and longitude between -180 and 180 and dock_count>0
 and station_name<>'' and city<>'' and installation_date is not null)=70 from stations""")
print(sql("select city,count(*),sum(dock_count) from stations group by city order by city").fetchall())
save("stations_clean", "select * from stations order by station_id")
