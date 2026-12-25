from eda import sql, rows, one, table, note, chart, section, fm, basemap, save_map

section('stock','Inventory and service availability')
sql("""create table stock as select station_id,hour_start,observations,empty_count,full_count,
 mismatch_count,avg_bikes,avg_docks,avg_capacity,opening_bikes,opening_docks,snapshot_age_s,
 lead(opening_bikes) over win closing,lead(opening_docks) over win close_docks,
 lead(hour_start) over win next_time,lead(snapshot_age_s) over win next_age
 from u window win as(partition by station_id order by hour_start)""")
sql("""create table balance_test as select stock.*,net,closing-opening_bikes-net residual,
 opening_bikes+opening_docks<>closing+close_docks changed
 from stock join h using(station_id,hour_start) where next_time=hour_start+interval 1 hour
 and opening_bikes is not null and closing is not null""")
exposure="""sum(observations) readings,100*sum(empty_count)/sum(observations) empty_pct,
 100*sum(full_count)/sum(observations) full_pct,100*sum(mismatch_count)/sum(observations) mismatch_pct,
 weighted_avg(avg_bikes,observations) bikes,weighted_avg(avg_docks,observations) docks,
 100*sum(avg_bikes*observations)/sum(avg_capacity*observations) utilization"""
sql(f"""create table inv as select * from s join (select station_id,{exposure},count(*) eligible,
 countif(observations>0) reporting,count(opening_bikes) usable,sum(net) flow
 from stock join h using(station_id,hour_start) group by 1) using(station_id)""")
n,e,f,mismatch,b,d,util = one(f'select {exposure} from stock')
note(f'{n:,} polls averaged {b:.2f} bikes and {d:.2f} available docks. {e:.3f}% showed no bikes and '
     f'{f:.3f}% no docks. Effective slots differed from listed capacity in {mismatch:.2f}% of readings. '
     'Utilization divides summed bikes by summed effective slots. Exposure is poll-weighted and cannot identify lost trips.')
table('City exposure',f'select city,{exposure} from stock join s using(station_id) group by 1 order by 1')
table('Station exposure','select * from inv order by empty_pct desc',False)
table('Capacity and coverage',"""select countif(min_capacity<dock_count) below_hours,countif(max_capacity>dock_count) above_hours,
 countif(min_capacity<>max_capacity) changing_hours,countif(observations=0) silent,
 countif(snapshot_age_s>120) stale,median(snapshot_age_s) median_age_s,countif(not snapshot_usable) unavailable from g""")
chart('Exposure by local hour',f'select hr,empty_pct,full_pct from (select hour(hour_start) hr,{exposure} from stock group by 1) order by hr','% polls')
for field in ['empty_pct','full_pct','mismatch_pct']:
    chart('Highest shares · '+field.split('_')[0],f'select station_name,{field} from inv order by 2 desc limit 10','% polls','bar',510)
for field in ['empty_pct','full_pct','readings']:
    sid,name,share = one(f'select station_id,station_name,{field} from inv order by {field} desc,station_id limit 1')
    note(f'{name} ranks first for {field.replace("_"," ")} ({share:,.3f}).')
    chart(name+' · '+field.split('_')[0]+' leader',f"""select hour(hour_start) hr,avg(opening_bikes) opening,
     avg(closing) closing,avg(opening_docks) free_docks from balance_test where station_id={sid} group by 1 order by 1""",'units')
chart('Hourly inventory · lower edges, 10-point bins',"""select floor(10*avg_bikes/avg_capacity)*10 utilization_pct,
 count(*) frequency from stock where avg_capacity>0 group by 1 order by 1""",'hours','bar')
chart('Daily customer balance · complete days','select flow,count(*) frequency from daily where hours=24 group by 1 order by 1','station-days','bar')
chart('Observed change minus customer balance','select residual,count(*) frequency from balance_test group by 1 order by 1','hours','bar')
table('Balance sensitivity',"""select changed,if(greatest(snapshot_age_s,next_age)<=60,'≤60 s','61–120 s') max_age,
 count(*) paired,avg(opening_bikes) opening,avg(closing) closing_mean,avg(abs(residual)) mean_abs,
 avg((residual<>0)::int) nonzero_share from balance_test group by all order by 1,2""")
paired,nonzero=one('select count(*),countif(residual<>0) from balance_test')
note(f'{nonzero:,} of {paired:,} adjacent usable opening pairs ({nonzero/paired:.1%}) had a nonzero residual. '
     'For [t,t+1), use next opening minus current opening minus net flow. Both snapshots must be ordinary and ≤120 seconds old. '
     'Missing boundaries exclude the hour. Minute-rounded trips, polling offsets, capacity changes, maintenance, unlogged moves '
     'and operator transfers may all contribute. Transfers cannot be isolated.')
table('Repeated exposure and hypothetical one-unit buffer',"""select
 countif(empty_count=observations and observations>=55) nearly_sampled_empty_hours,
 countif(full_count=observations and observations>=55) nearly_sampled_full_hours,
 countif(opening_bikes=0 and opening_docks>0) add_one_cases,
 countif(opening_docks=0 and opening_bikes>0) remove_one_cases from stock""")
table('Longest consecutive labels with ≥55 polls all at the limit',"""
 with flags as (select station_id,hour_start,if(empty_count=observations,'Empty','Full') state_label
 from stock where observations>=55 and (empty_count=observations or full_count=observations)),
 runs as (select *,hour_start-row_number() over(partition by station_id,state_label order by hour_start)*interval 1 hour block_id from flags)
 select state_label,max(length_h) labels from (select state_label,station_id,block_id,count(*) length_h from runs group by all) group by 1""")
note('Consecutive heavily sampled hours indicate persistence without proving continuous duration. '
     'The hypothetical buffer adds one bike at empty usable openings or frees one dock at full openings with positive capacity. '
     'Each case is independent. Repeated states can double count needs. Neither this screen nor customer balance defines an optimal move.')
m=basemap()
for i,(field,label) in enumerate([('empty_pct','Empty'),('full_pct','Full'),('utilization','Utilization'),('flow','Net flow'),('mismatch_pct','Capacity mismatch')]):
    layer=fm.FeatureGroup(label,show=i==0).add_to(m)
    for name,y,x,v,n,r,total,k,scale in rows(f'select station_name,latitude,longitude,{field},readings,reporting,eligible,usable,max(abs({field})) over() from inv'):
        color='#bd4826' if v<0 else '#00756e'
        popup=f'{name} · {label} {v:,.2f}'+(' bikes' if i==3 else '%')+f'<br>{n:,} polls · {r:,}/{total:,} hours reporting<br>{k:,} usable openings'
        fm.CircleMarker([y,x],radius=3+15*(abs(v)/scale)**.5,color=color,fill=True,
                        fill_opacity=.65,tooltip=popup,popup=popup).add_to(layer)
save_map(m,'station_inventory_map.html','Inventory exposure',
 'Select one layer at a time. Radius increases with magnitude relative to each layer maximum. Teal ≥0, rust depletion. '
 'Shares use polls, utilization uses effective slots, net = arrivals − departures.')
