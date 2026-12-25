const el=id=>document.getElementById(id), value=id=>el(id).value;
const colors=['#067970','#c85425','#4065a0','#9e7321','#8c4368'];
const axes=['day','model','scenario','city','station'];
const hours=Array.from({length:24},(_,i)=>i);
const line=(name,y,x=hours)=>({name,x,y,mode:'lines+markers',marker:{size:4}});
const bar=(name,y,x)=>({name,x,y,type:'bar'});
function graph(id,data,title,unit,x='Hour starting',options={}){
  return Plotly.react(id,data,{title:{text:title,x:.02,font:{size:16}},height:415,
    margin:{t:108,l:65,r:24,b:65},font:{family:'Segoe UI, sans-serif',color:'#193849'},
    colorway:colors,xaxis:{title:{text:x},automargin:true},yaxis:{title:{text:unit},automargin:true},
    legend:{orientation:'h',y:1.04},hovermode:'x unified',...options},{responsive:true,displaylogo:false});
}
let all;
function choose(id,options,preferred){
  const old=value(id);
  el(id).replaceChildren(...options.map(([k,label])=>new Option(label,k)));
  for(const key of [preferred,old])if(options.some(x=>x[0]==key)){el(id).value=key;break;}
}
function select(level=0){
  let rows=all;
  for(let i=0;i<4;i++){
    const id=axes[i], opts=[...new Set(rows.map(a=>a[0][id]))].sort();
    if(i>=level)choose(id,opts.map(x=>[x,x]),level===0?['','hurdle','baseline','San Francisco'][i]:null);
    rows=rows.filter(a=>a[0][id]===value(id));
  }
  if(level<=4)choose('station',rows.map(([s])=>[s.station_id,s.station_name]));
  show(rows);
}
function show(rows){
  const [s,p,c]=rows.find(r=>r[0].station_id==value('station'));
  const feasible=s.feasible?s.feasible_set.split(' ').map(Number):[];
  const range=feasible.length?feasible.join(', '):'infeasible';
  const need=s.feasible?'Minimum delivery '+s.min_delivery+' · minimum pickup '+s.min_pickup:'No day-start solution';
  const pct=x=>(x*100).toFixed(1)+'%';
  el('note').textContent=s.station_name+' · Opening '+s.initial+' / '+s.capacity+' · Acceptable starts: '+range+
    ' · '+need+' · City allocation '+s.internal+' · P(empty) '+pct(c[s.initial][5]);
  graph('map',[{type:'scatter',mode:'markers',x:rows.map(([a])=>a.longitude),y:rows.map(([a])=>a.latitude),
    text:rows.map(([a,_,curve])=>a.station_name+'<br>Opening '+a.initial+'/'+a.capacity+' · empty '+pct(curve[a.initial][5])+
      '<br>Feasible: '+(a.feasible_set||'none')+'<br>Pickup '+(a.min_pickup??'—')+' · delivery '+(a.min_delivery??'—')),
    hovertemplate:'%{text}<extra></extra>',marker:{size:rows.map(([a])=>a.station_id===s.station_id?19:12),
      symbol:rows.map(([a])=>a.feasible?'circle':'x'),color:rows.map(([a])=>!a.feasible?'#ae3935':a.min_delivery?'#cf7726':a.min_pickup?'#405ba0':'#00796a'),
      line:{width:1,color:'white'}}}],'Orange delivery · blue pickup · teal within set','Latitude','Longitude',
      {hovermode:'closest',yaxis:{scaleanchor:'x',scaleratio:1.26,title:{text:'Latitude'}}});
  el('map').removeAllListeners('plotly_click');
  el('map').on('plotly_click',e=>{el('station').value=rows[e.points[0].pointIndex][0].station_id;select(5)});
  const col=(j,policy='initial')=>p.filter(a=>a[0]===policy).map(a=>a[j]);
  graph('path',[{x:hours,y:col(3),mode:'lines',line:{width:0},showlegend:false,hoverinfo:'skip'},
    {x:hours,y:col(4),name:'90% band',mode:'lines',fill:'tonexty',fillcolor:'rgba(8,119,113,.16)',line:{width:0}},
    line('Initial',col(2)),line('Internal',col(2,'internal')),line('Observed',col(5)),line('Capacity',col(6))],
    'Stock at the following boundary','Bikes');
  const xs=c.map(a=>a[0]), shapes=feasible.map(v=>({type:'rect',x0:v-.49,x1:v+.49,y0:0,y1:1,yref:'paper',
    fillcolor:'rgba(8,119,113,.12)',layer:'below',line:{width:0}}));
  graph('loss',[line('Rentals',c.map(a=>a[1]),xs),line('Returns',c.map(a=>a[2]),xs)],'Expected missed requests','Requests','Opening bikes',{shapes});
  graph('risk',[line('All rentals served',c.map(a=>1-a[3]),xs),line('All returns accepted',c.map(a=>1-a[4]),xs)],
    'Daily service probability','Probability','Opening bikes',{shapes:[...shapes,...threshold.map((t,i)=>({type:'line',x0:0,x1:1,xref:'paper',y0:t,y1:t,line:{color:colors[i],dash:'dot'}}))]});
  const city=cities.find(a=>axes.slice(0,4).every(k=>a[k]===value(k)));
  el('cityline').textContent=city.city+' · '+(city.complete_city?'Complete city':'Partial city')+' · Mandatory deliveries '+city.mandatory_delivery+
    ' · mandatory pickups '+city.mandatory_pickup+' · available '+city.available_pickup+' · infeasible '+city.infeasible+
    ' · external add / remove bounds '+(city.external_add??'unknown')+' / '+(city.external_remove??'unknown')+' · illustrative internal transfers '+city.transferred;
  const group=cities.filter(a=>axes.slice(0,3).every(k=>a[k]===value(k)));
  graph('cityplot',['mandatory_delivery','mandatory_pickup','infeasible'].map(k=>bar(k.replaceAll('_',' '),group.map(a=>a[k]),group.map(a=>a.city))),
    'Selected day and scenario','Bikes or station count','City');
}
async function start(){
  const raw=Uint8Array.from(atob(packed),x=>x.charCodeAt(0));
  all=Object.values(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).json());
  axes.forEach((id,i)=>el(id).onchange=()=>select(i+1));
  select();
  const labels=performanceRows.map(a=>a.model+' '+a.method);
  graph('modelplot',[bar('MAE',performanceRows.map(a=>a.mae),labels),bar('Bias',performanceRows.map(a=>a.bias),labels)],'Closing stock discrepancy','Bikes','');
  graph('stressplot',[...new Set(cmp.map(a=>a.model))].map(m=>{
    const g=cmp.filter(a=>a.model===m);return bar(m,g.map(a=>a.delta_loss),g.map(a=>a.scenario));
  }),'Additional missed requests versus matched baseline','Requests','',{height:460});
  document.body.dataset.ready='true';
}
start().catch(e=>{el('note').textContent=e.message;console.error(e)});
