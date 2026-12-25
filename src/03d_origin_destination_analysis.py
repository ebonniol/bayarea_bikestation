import os
from folium.plugins import PolyLineTextPath
from eda import sql, rows, one, table, note, chart, section, fm, basemap, save_map

section('routes','Origin and destination')
top=int(os.getenv('EDA_TOP_N','8'))
if top<1:
    raise ValueError('EDA_TOP_N must be positive')
sql("""create table pairs as with counts as (
 select origin,destination,if(isodow(departed_at)>5,'Weekend','Weekday') kind,
 case when hour(departed_at) between 7 and 9 then 'Morning'
 when hour(departed_at) between 16 and 18 then 'Evening' else 'Other' end period,
 count(*) trips from t group by all)
 select counts.*,a.city src,b.city dst,a.station_name start_name,b.station_name end_name,
 a.latitude y1,a.longitude x1,b.latitude y2,b.longitude x2,
 12742*asin(sqrt(sin(radians(y2-y1)/2)^2+cos(radians(y1))*cos(radians(y2))*sin(radians(x2-x1)/2)^2)) km
 from counts join s a on origin=a.station_id join s b on destination=b.station_id""")
cross,loops,km = one('select sum(trips) filter(src<>dst),sum(trips) filter(origin=destination),weighted_avg(km,trips) from pairs')
note(f'{cross:,} trips crossed city boundaries and {loops:,} returned to their origin. '
     f'The trip-weighted mean great-circle separation was {km:.2f} km including loops (Earth radius 6,371 km). '
     'These lines show endpoint geography only. Actual routes and distances are unknown. Periods follow departure time.')
table('City movements','select src,dst,sum(trips) trips from pairs group by 1,2 order by 3 desc')
table('Movement patterns','''select kind,period,sum(trips) trips,sum(if(src=dst,trips,0)) within_city,
 sum(if(origin=destination,trips,0)) loops,weighted_avg(km,trips) mean_km from pairs group by all order by 1,2''')
table('Trip duration including flagged records',"""select subscription_type,median(duration_seconds)/60 median_min,
 quantile_cont(duration_seconds,.95)/60 p95_min,quantile_cont(duration_seconds,.99)/60 p99_min,
 max(duration_seconds)/3600 max_hrs,countif(long_trip) over_day,countif(duration_mismatch) flagged from t group by 1""")
chart('Directed trips · station IDs','select destination::varchar||\' ·\' as destination_id,origin::varchar||\' ·\' as origin_id,sum(trips) from pairs group by origin,destination order by destination,origin','trips','heat',650)
q="""select start_name||' → '||end_name route,sum(trips) trips,
 sum(if(period='Morning',trips,0)) morning,sum(if(period='Evening',trips,0)) evening,
 sum(if(kind='Weekend',trips,0)) weekend,km from pairs group by all order by 2 desc,1 limit 12"""
table('Leading directed pairs',q)
chart('Most frequent pairs · departure windows',f"select split_part(route,' → ',1)[1:12]||' → '||split_part(route,' → ',2)[1:16]||' #'||row_number() over() route_label,trips,morning,evening from ({q})",'trips','bar',650)
m=basemap()
for city, in rows('select distinct src from pairs order by 1'):
    for period in ['All','Morning','Evening']:
        cond='' if period=='All' else f"and period='{period}'"
        layer=fm.FeatureGroup(city+' · '+period,show=period=='All').add_to(m)
        for start,end,y,x,v,u,n in rows(f"""select start_name,end_name,y1,x1,y2,x2,sum(trips)
          from pairs where src='{city}' and origin<>destination {cond}
          group by all order by 7 desc,1,2 limit {top}"""):
            color={'All':'#244577','Morning':'#00796a','Evening':'#b94919'}[period]
            line=fm.PolyLine([(y,x),(v,u)],color=color,weight=2+n**.5/11,
                tooltip=f'{start} → {end} · {period} · {n:,} trips').add_to(layer)
            PolyLineTextPath(line,'     ►     ',repeat=True,offset=3,attributes={'fill':color}).add_to(layer)
            fm.CircleMarker([y,x],radius=3,tooltip=start,color=color).add_to(layer)
save_map(m,'origin_destination_map.html','Directed station flows',
 f'Top {top} non-loop pairs per origin city and period. Wider lines carry more trips. Straight connections only, not routes. '
 'Blue all hours · teal 07–09 · rust 16–18. Isolate a layer to inspect overlapping directions.')
