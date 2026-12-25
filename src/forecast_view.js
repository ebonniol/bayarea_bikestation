const el=id=>document.getElementById(id);
const options=(id,items)=>el(id).replaceChildren(...items.map(([v,label])=>new Option(label,v)));
const seq=n=>Array.from({length:n},(_,i)=>i);
const times=seq(24), colors=['#077770','#ce4f2c','#334e9a','#b37e25'];
function plot(id,data,title,unit,x='Local hour',extra={}){
  return Plotly.react(id,data,{
    title:{text:title,x:0.03,font:{size:16}},height:330,margin:{t:82,l:58,r:22,b:55},
    font:{family:'Segoe UI, sans-serif',color:'#193849'},colorway:colors,
    xaxis:{title:{text:x},automargin:true},yaxis:{title:{text:unit},automargin:true},
    legend:{orientation:'h',y:1.04},hovermode:'x unified',...extra
  },{responsive:true,displaylogo:false});
}
const line=(name,y,x=times)=>({name,x,y,mode:'lines+markers',marker:{size:4}});
const bar=(name,y,x)=>({name,x,y,type:'bar'});
const subtract=(a,b)=>a.map((v,i)=>v-b[i]);
const sum=a=>a.reduce((x,y)=>x+y,0);
const cumulative=a=>a.map((_,i)=>sum(a.slice(0,i+1)));
let profiles;
function update(){
  const ix=Math.round((el('date').valueAsNumber-Date.UTC(2015,6,1))/86400000);
  if(!Number.isInteger(ix)||ix<0||ix>=62)return;
  const rows=profiles[el('station').value].map(a=>a.slice(24*ix,24*ix+24));
  const m=el('model').selectedIndex, t=el('target').selectedIndex, p=2+2*m;
  const pair=i=>t===2?subtract(rows[i],rows[i+1]):rows[i+t];
  const y=pair(0),pred=pair(p),e=subtract(pred,y);
  const traces=[];
  if(!m&&t!==2){
    const j=2+2*models.length+4*t;
    for(const [k,name] of [[j+2,'95%'],[j,'80%']]){
      traces.push({y:rows[k],x:times,line:{width:0},mode:'lines',showlegend:false,hoverinfo:'skip'});
      traces.push({y:rows[k+1],x:times,line:{width:0},mode:'lines',fill:'tonexty',fillcolor:'rgba(7,119,112,.15)',name});
    }
  }
  traces.push({...line('Recorded',y),line:{color:colors[0]}},{...line('Expected',pred),line:{color:colors[1]}});
  const peak=[7,8,9,16,17,18].map(i=>Math.abs(e[i]));
  el('stat').textContent='Recorded '+sum(y)+'  ·  Expected '+sum(pred).toFixed(1)+'  ·  Peak MAE '+(sum(peak)/6).toFixed(3);
  plot('trace',traces,'Hourly '+el('target').value,'Bikes');
  plot('res',[bar('Error',e,times)],'Predicted minus recorded','Bikes');
  plot('cum',[line('Recorded',cumulative(subtract(rows[0],rows[1]))),line('Expected',cumulative(subtract(rows[p],rows[p+1])))],'Cumulative customer flow','Bikes');
  const uplift=Number(el('uplift').value);
  el('pct').textContent=uplift+'%';
  plot('scenario',[line('Expected',rows[p+1]),line('Hypothetical',rows[p+1].map(x=>x*(1+uplift/100)))],'Rental stress · '+el('date').value,'Departures');
}
function chooseCity(){
  const available=stations.filter(s=>s.city===el('city').value).sort((a,b)=>b.error-a.error);
  options('station',available.map(s=>[s.station_id,s.station_name]));
  update();
}
async function start(){
  const data=Uint8Array.from(atob(blob),s=>s.charCodeAt(0));
  profiles=await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('gzip'))).json();
  options('city',[...new Set(stations.map(s=>s.city))].sort().map(v=>[v,v]));
  options('model',models.map(v=>[v,v]));
  el('city').value='San Francisco';
  el('city').onchange=chooseCity;
  for(const id of ['station','model','target','date'])el(id).onchange=update;
  el('uplift').oninput=update;
  chooseCity();
  await plot('map',[{type:'scatter',mode:'markers',x:stations.map(s=>s.longitude),y:stations.map(s=>s.latitude),
    text:stations.map(s=>s.station_name+' · '+s.activity+' · '+s.error.toFixed(3)),
    hovertemplate:'%{text}<extra></extra>',marker:{size:12,color:stations.map(s=>s.error),colorscale:'Teal',
    showscale:true,colorbar:{title:{text:'MAE'}},line:{width:1,color:'white'}}}],
    'Historical station locations · zoom to inspect clusters','Latitude','Longitude',
    {height:560,hovermode:'closest',yaxis:{title:{text:'Latitude'},scaleanchor:'x',scaleratio:1.26}});
  el('map').on('plotly_click',ev=>{
    const station=stations[ev.points[0].pointIndex];
    el('city').value=station.city;chooseCity();el('station').value=station.station_id;
    update();location.hash='day';
  });
  const targets=['arrivals','departures'];
  plot('hourly',targets.map(t=>line(t,hours.filter(h=>h.target===t).map(h=>h.mae))),'Test error by hour','MAE');
  plot('hist',targets.map(t=>bar(t,hist[t],seq(13).map(i=>i-6))),'Rounded residuals','Labels','Bikes');
  plot('zero',zeroY.map((y,i)=>line(i?'Implied':'Recorded',y,zeroX)),'Zero frequency by mean bin','Share','Lower edge');
  plot('features',[bar('Δ MAE',permY,permX)],'Permutation importance','MAE increase','',{height:430});
  plot('coverage',targets.map(t=>bar(t,coverage.filter(d=>d.target===t).map(d=>100*d.coverage),['80%','95%'])),'Empirical coverage','Percent','Nominal interval');
  document.body.dataset.ready='true';
}
start().catch(e=>{el('stat').textContent=e.message;console.error(e)});
