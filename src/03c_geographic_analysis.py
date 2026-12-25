from eda import sql, rows, one, table, note, chart, rates, section, fm, basemap, save_map

section('space','Geographic demand')
sql(f"""create table geo as with stats as (select station_id,{rates},stddev(x) sd,sum(net) balance,
 avg(x) filter(hr between 7 and 9) am,avg(x) filter(hr between 16 and 18) pm,
 sum(net) filter(hr between 7 and 9) am_net,sum(net) filter(hr between 16 and 18) pm_net
 from h group by 1), patterns as (select station_id,avg(ends) daily_mean,
 countif(flow>0) gain_days,countif(flow<0) loss_days from daily where hours=24 group by 1)
 select *,activity/dock_count turnover from stats join s using(station_id) join patterns using(station_id)""")
cities = table('City exposure and flows',f'select city,{rates},100*sum(x)/sum(sum(x)) over() pct from h group by 1 order by activity desc')
table('Station profiles · daily means use complete days','select * from geo order by activity desc',False)
top = one('select sum(arrivals+departures)/(select sum(x) from h) from (select * from geo order by arrivals+departures desc limit 10)')[0]
note(f'{cities[0][0]} accounts for {cities[0][-1]:.1f}% of endpoints. The busiest ten stations account for {top:.1%}. '
     'Net customer bicycle flow equals arrivals minus departures. Positive means accumulation and negative means depletion. '
     'Morning covers 07–09 and evening 16–18 inclusive. Turnover counts endpoints per listed dock per hour.')
table('Strongest cumulative imbalances','select station_name,balance,gain_days,loss_days,am_net,pm_net,turnover from geo order by abs(balance) desc limit 10')
chart('Station variability · sorted by mean','select station_id::varchar||\' ·\' station,activity,sd from geo order by activity desc','ends / hour','bar',460)
chart('Commute windows · 12 busiest stations','select station_name,am morning,pm evening from geo order by activity desc limit 12','ends / hour','bar',520)
leader,gain,morning,evening=one('select station_name,balance,am_net,pm_net from geo order by balance desc limit 1')
note(f'{leader} gained {gain:,} bikes in cumulative customer flows, yet the morning balance was {morning:+,} '
     f'and the evening balance was {evening:+,}. A daily total hides the reversal and cannot specify a transfer schedule.')
m=basemap()
layers={c[0]:fm.FeatureGroup(c[0]).add_to(m) for c in cities}
periods=[fm.FeatureGroup(p,show=False).add_to(m) for p in ['Morning','Evening','Per dock']]
for name,city,lat,lon,cap,hours,a,d,x,y,z,b,c,e,t in rows("""select station_name,city,latitude,longitude,dock_count,
 hours,arrivals,departures,activity,am,pm,balance,am_net,pm_net,turnover from geo"""):
    for layer,v,net in zip([layers[city]]+periods,[x,y,z,t*18],[b,c,e,b]):
        color='#00786d' if net>0 else '#c14a20' if net<0 else '#647484'
        fm.CircleMarker([lat,lon],radius=3+5*v**.5,color=color,fill=True,fill_opacity=.68,
            tooltip=f'{name} · {layer.layer_name} · net {net:+,}',
            popup=f'{name} | {cap} docks<br>{hours:,} hours · {a:,} arrivals · {d:,} departures<br>'
                  f'Ends/h {x:.2f} · AM {y:.2f} · PM {z:.2f}<br>Net {b:+,} · AM {c:+,} · PM {e:+,}<br>Per dock-hour {t:.3f}').add_to(layer)
save_map(m,'station_demand_map.html','Station demand',
 f'70 stations · {one("select sum(x) from h")[0]:,} endpoints<br><b style="color:#00786d">Teal gain</b> / <b style="color:#c14a20">Rust loss</b> / gray balanced. '
 'Radius grows with ends/hour (per dock layer scaled ×18). Switch off city layers for network windows 07–09 or 16–18.')
