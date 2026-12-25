"""Phase 3 integration checks. Run directly or through 03_run_eda.py."""
import re
import sys
from pathlib import Path

def validate(eda):
    checks = {
        'grain':"""select count(*)=1208880 and count(distinct(station_id,hour_start))=count(*)
         and sum(a)=669959 and sum(d)=669959 and sum(net)=0 and countif(x=0)=811285
         and count(x)=count(*) and min(least(a,d))>=0 from h""",
        'locations':"""select count(*)=70 and count(distinct station_id)=70 and
         countif(latitude between 37 and 38 and longitude between -123 and -121 and dock_count>0)=70 from s""",
        'station coverage':"""select count(*)=70 and sum(hours)=1208880 and sum(readings)=71984434
         and bool_and(balance=flow and balance=arrivals-departures and reporting<=eligible and
         empty_pct between 0 and 100 and full_pct between 0 and 100 and utilization between 0 and 100)
         from geo join inv using(station_id)""",
        'hourly endpoints':"""with events as (
          select origin station_id,date_trunc('hour',departed_at) hour_start,0 arrival from t
          union all select destination,date_trunc('hour',arrived_at),1 from t),
          actual as (select station_id,hour_start,sum(arrival) incoming,count(*)-sum(arrival) outgoing
          from events group by all)
          select count(*)=0 from actual full join h using(station_id,hour_start)
          where a is distinct from coalesce(incoming,0) or d is distinct from coalesce(outgoing,0)""",
        'OD':"""select sum(trips)=(select count(*) from t) and min(km)>=0 and
         countif(origin=destination and km<>0)=0 from pairs""",
        'weather':"""select count(*)=3660 and count(distinct(weather_zip,local_date))=count(*)
          and sum(exposure)=(select count(*) from h where local_date>(select min(local_date) from h))
          and countif(rain='Trace')=143 and countif(rain='Unknown')=1
          and bool_and(abs(activity-inbound-outbound)<1e-8) from climate""",
        'nulls':"""select count(*)=0 from g where (observations=0)<>(empty_share is null)
         or (observations=0)<>(full_share is null) or snapshot_usable<>(opening_bikes is not null)
         or (snapshot_usable and (snapshot_age_s not between 0 and 120 or clock_status<>'ordinary'))""",
        'alignment':"""select count(*)=1201667 and count(residual)=count(*) and
         bool_and(b.closing=c.opening_bikes and b.residual=c.opening_bikes-o.opening_bikes-o.arrivals+o.departures
         and o.snapshot_usable and c.snapshot_usable)
         from balance_test b join g o using(station_id,hour_start)
         join g c on c.station_id=b.station_id and c.hour_start=b.hour_start+interval 1 hour""",
        'lag denominators':"""select bool_and(paired=1208880-70*lag_hours and
          abs(arrivals)<=1 and abs(departures)<=1) from lag_test"""
    }
    for name,q in checks.items():
        if eda.one(q)!=(True,):
            raise AssertionError(name)
    page=(eda.OUT/'eda_dashboard.html').read_text(encoding='utf8')
    md=(eda.OUT/'exploratory_data_analysis.md').read_text(encoding='utf8')
    if page.count('Plotly.newPlot(')!=eda.figures or eda.figures<35:
        raise AssertionError('Chart count')
    for href in re.findall(r'href="([^"]+)"',page)+re.findall(r'\]\(([^)]+)\)',md):
        file,_,anchor=href.partition('#')
        if file and not (eda.OUT/file).is_file():
            raise AssertionError(file)
        if anchor and f'id="{anchor}"' not in page:
            raise AssertionError(anchor)
    for name in ['station_inventory','station_demand','origin_destination']:
        html=(eda.OUT/(name+'_map.html')).read_text(encoding='utf8')
        if not all(token in html for token in ['L.map(', 'L.circleMarker(', 'L.control.layers(', 'World_Imagery']):
            raise AssertionError(name)
    print(f'Passed {len(checks)} data checks plus charts, links and three map checks.')

def test_pipeline():
    import runpy
    src=Path(__file__).resolve().parents[1]/'src'
    sys.path.insert(0,str(src))
    runpy.run_path(str(src/'03_run_eda.py'),run_name='__main__')

if __name__=='__main__':
    test_pipeline()
