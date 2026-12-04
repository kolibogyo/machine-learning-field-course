// All chart specifications below use the same JavaScript API as the course.
vl.register(vega, vegaLite);
const $ = id => document.getElementById(id);
const codes = Object.keys(db.names).sort((a,b)=>db.names[a].localeCompare(db.names[b]));
const palette = ['#963657','#107c79','#5859aa','#c07614','#226d9c','#874c28','#477930','#bd5261'];
const selected = new Map([['HU',palette[0]]]);
const times = db.dates.map(d => Date.parse(d+'T00:00:00Z'));
const day = 86400000;
const basis = $('basis'), span = $('span'), widthToggle = $('width-toggle');
const dateFormat = new Intl.DateTimeFormat('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
let firstWeek=0, lastWeek=times.length-1, availableLast=lastWeek;
let view, mapView, frame, drag;

function nearestWeek(time) {
  let low=0, high=times.length-1;
  while(low<high){
    const mid=Math.floor((low+high)/2);
    if(times[mid]<time)low=mid+1;else high=mid;
  }
  return low>0 && time-times[low-1]<times[low]-time ? low-1 : low;
}
function yearsFrom(time,years) {
  const date=new Date(time);
  date.setUTCFullYear(date.getUTCFullYear()+years);
  return +date;
}
function windowDomain() {
  return [times[firstWeek],times[lastWeek]];
}
function applyPreset() {
  if(span.value==='all'){
    firstWeek=0;lastWeek=availableLast;
  }else if(span.value!=='custom'){
    firstWeek=Math.max(0,Math.min(lastWeek-1,nearestWeek(yearsFrom(times[lastWeek],-Number(span.value)))));
  }
}
function setLimits(keepLatest=false) {
  const length=lastWeek-firstWeek;
  availableLast=basis.value==='real' ? db.indices.findLastIndex(Boolean) : times.length-1;
  if(keepLatest || lastWeek>availableLast){
    lastWeek=availableLast;firstWeek=Math.max(0,lastWeek-length);
  }
  applyPreset();
}
function toggle(c) {
  if(selected.has(c))selected.delete(c);
  else selected.set(c,palette.find(v=>![...selected.values()].includes(v)) || 'hsl('+((codes.indexOf(c)*137)%360)+' 54% 38%)');
  render();
}
for(const c of codes){
  const button=document.createElement('button');
  button.textContent=db.names[c];button.id='btn'+c;
  // snippet:button-click:start
  button.onclick = () => toggle(c);
  // snippet:button-click:end
  $('choices').append(button);
}
function price(code, i) {
  const row = db.data[code][i];
  if (!row) return null;
  const nominal = row[0];
  // snippet:real-price:start
  if (basis.value === 'nom') return nominal;
  const hicp = db.indices[i];
  return hicp ? nominal * 100 / hicp : null;
  // snippet:real-price:end
}

function countryWeeks() {
  const rows = [];
  for (const code of selected.keys()) {
    let run = 0, previous = null;
    for (let i = 0; i <= availableLast; i++) {
      const retail = price(code, i);
      if (retail === null) { previous = null; continue; }
      if (previous === null || times[i] - previous > 8 * day) run++;
      const week = times[i];
      // snippet:country-week:start
      rows.push({
        country: db.names[code],
        week,
        retail,
        tax: db.data[code][i][1],
        run
      });
      // snippet:country-week:end
      previous = week;
    }
  }
  return rows;
}

function weeklySegments(rows) {
  // snippet:segments:start
  const segments = [];
  for (let i = 1; i < rows.length; i++) {
    const start = rows[i - 1];
    const end = rows[i];
    if (start.country === end.country && start.run === end.run) {
      segments.push({
        ...start,
        endWeek: end.week,
        endRetail: end.retail
      });
    }
  }
  // snippet:segments:end
  return segments;
}

function readout(i) {
  const cards=[];
  for(const [c,color] of selected){
    const card=document.createElement('article');
    card.className='country-card';card.style.setProperty('--col',color);
    const heading=document.createElement('div');heading.className='card-heading';
    const name=document.createElement('b');name.textContent=db.names[c];
    const amount=document.createElement('strong');const p=price(c,i), row=db.data[c][i];
    amount.textContent=p===null ? 'Unavailable' : '€'+p.toFixed(3)+'/L';
    heading.append(name,amount);card.append(heading);
    if(p!==null && row){
      const tax=row[1], net=p*(1-tax/100);
      const bar=document.createElement('div');bar.className='tax-bar';
      bar.setAttribute('role','img');bar.setAttribute('aria-label',tax.toFixed(1)+'% tax; '+(100-tax).toFixed(1)+'% before tax');
      const fill=document.createElement('span');fill.style.width=tax+'%';bar.append(fill);
      const labels=document.createElement('div');labels.className='tax-amounts';
      const netLabel=document.createElement('span');netLabel.textContent='Before tax €'+net.toFixed(3);
      const taxLabel=document.createElement('span');taxLabel.textContent='Tax '+tax.toFixed(1)+'% · €'+(p-net).toFixed(3);
      labels.append(netLabel,taxLabel);card.append(bar,labels);
    }else{
      const note=document.createElement('p');note.textContent='No price for this week and price basis.';card.append(note);
    }
    cards.push(card);
  }
  if(!cards.length){
    const note=document.createElement('p');note.textContent='Select a country on the map or below it.';cards.push(note);
  }
  $('info').replaceChildren(...cards);
}
function updateWeek() {
  const i=lastWeek, domain=windowDomain();
  const startLabel=dateFormat.format(domain[0]), endLabel=dateFormat.format(domain[1]);
  $('date').textContent=startLabel+' – '+endLabel;
  $('snapshot-date').textContent=dateFormat.format(times[i]);
  $('range-start').value=db.dates[firstWeek];$('range-end').value=db.dates[lastWeek];
  for(const id of ['range-start','range-end']){$(id).min=db.dates[0];$(id).max=db.dates[availableLast];}
  const length=lastWeek-firstWeek;
  for(const [id,min,max,value,label] of [
    ['window',0,availableLast-length,firstWeek,startLabel+' to '+endLabel],
    ['start-handle',0,lastWeek-1,firstWeek,startLabel],
    ['end-handle',firstWeek+1,availableLast,lastWeek,endLabel]
  ]){
    const control=$(id);
    control.setAttribute('aria-valuemin',min);control.setAttribute('aria-valuemax',max);
    control.setAttribute('aria-valuenow',value);control.setAttribute('aria-valuetext',label);
  }
  const full=times[availableLast]-times[0];
  const start=100*(domain[0]-times[0])/full, end=100*(domain[1]-times[0])/full;
  $('window').style.left=start+'%';$('window').style.width=(end-start)+'%';
  $('start-handle').style.left=start+'%';$('end-handle').style.left=end+'%';
  $('mask-before').style.width=start+'%';$('mask-after').style.width=(100-end)+'%';
  const years=(domain[1]-domain[0])/(365.25*day);
  const weeks=Math.round((domain[1]-domain[0])/(7*day));
  $('window-label').textContent=span.value==='all' ? 'All history' : years>=1 ? years.toFixed(1).replace(/\.0$/,'')+' years' : weeks+(weeks===1 ? ' week' : ' weeks');
  const windowWidth=(end-start)/100*$('timeline').clientWidth;
  $('window-label').hidden=windowWidth<80;
  $('timeline').classList.toggle('is-narrow',windowWidth<56);
  readout(i);
  if(view){
    const points=[];
    for(const [c,color] of selected){
      const p=price(c,i);
      if(p!==null)points.push({week:times[i],retail:p,tax:db.data[c][i][1],country:db.names[c]});
    }
    // Moving the shared x domain scrolls every segment in both charts.
    view.signal('windowStart',domain[0]).signal('windowEnd',domain[1])
      .change('endpoints',vega.changeset().remove(()=>true).insert(points)).run();
  }
}
function scheduleWeek() {
  cancelAnimationFrame(frame);
  frame=requestAnimationFrame(updateWeek);
}
function drawOverview() {
  const svg=$('overview');svg.replaceChildren();
  const width=1000,height=72,pad=7,last=availableLast,full=times[last]-times[0];
  const series=[...selected].map(([c,color])=>({c,color,values:times.slice(0,last+1).map((t,i)=>({t,p:price(c,i)}))}));
  let max=1;
  for(const {values} of series)for(const {p} of values)if(p!==null)max=Math.max(max,p);
  for(const {color,values} of series){
    let path='',previous=null;
    for(const {t,p} of values){
      if(p===null){previous=null;continue;}
      const x=(t-times[0])/full*width,y=height-pad-p/max*(height-2*pad);
      path+=(previous!==null && t-previous<=8*day ? 'L' : 'M')+x.toFixed(2)+','+y.toFixed(2);
      previous=t;
    }
    const line=document.createElementNS(svg.namespaceURI,'path');
    line.setAttribute('d',path);line.setAttribute('stroke',color);line.setAttribute('stroke-width','1.7');
    line.setAttribute('fill','none');line.setAttribute('vector-effect','non-scaling-stroke');svg.append(line);
  }
  const labels=[];
  for(let i=0;i<=4;i++){
    const label=document.createElement('span');label.textContent=new Date(times[0]+full*i/4).getUTCFullYear();labels.push(label);
  }
  $('timeline-years').replaceChildren(...labels);
}
function chartPanel(field, priceMax, width) {
  // snippet:encodings:start
  let week = vl.x().fieldT('week');
  let value = vl.y().fieldQ(field);
  let countryColour = vl.color().fieldN('country');
  // snippet:encodings:end
  week = week.scale({type: 'utc', domain: {expr: '[windowStart, windowEnd]'}})
    .axis({title: null, grid: false, tickCount: 6, labelOverlap: true,
      labelExpr: "utcFormat(datum.value, windowEnd-windowStart>2*365.25*86400000?'%Y':windowEnd-windowStart>90*86400000?'%b %Y':'%d %b')"});
  value = value.scale({domain: field === 'tax' ? [0, 100] : [0, priceMax], nice: false})
    .axis({title: field === 'tax' ? 'Tax share (%)' : basis.value === 'nom' ? 'Retail price (€/litre)' : 'Retail price (2025 €/litre)',
      tickCount: 5, format: field === 'tax' ? '.0f' : '.2f', minExtent: 42});
  countryColour = countryColour.scale({domain: [...selected.keys()].map(c => db.names[c]), range: [...selected.values()]})
    .legend(selected.size ? {title: null, orient: 'top', symbolType: 'stroke', labelLimit: 160} : null);
  // snippet:series:start
  const series = vl.markLine({clip: true, strokeWidth: 2.4})
    .data({name: 'weekly'})
    .encode(
      week, value, countryColour,
      vl.detail().fieldN('run'),
      vl.order().fieldT('week')
    );
  // snippet:series:end
  // snippet:tax-segments:start
  const taxSegments = vl.markRule({clip: true})
    .data({name: 'segments'})
    .encode(
      week, value, countryColour,
      vl.x2().fieldT('endWeek'),
      vl.y2().fieldQ('endRetail'),
      // snippet:width-scale:start
      vl.size().fieldQ('tax')
        .scale({domain: [0, 100], range: [0.4, 9]})
        .legend({title: 'Tax share (%)', values: [25, 50, 75], orient: 'bottom'})
      // snippet:width-scale:end
    );
  // snippet:tax-segments:end
  // snippet:width-choice:start
  const priceMark =
    field === 'retail' && widthToggle.checked ? taxSegments : series;
  // snippet:width-choice:end
  const lastPoint = vl.markPoint({clip: true, filled: true, size: 60, stroke: 'white', strokeWidth: 1})
    .data({name: 'endpoints'}).encode(week, value, countryColour);
  const hover = vl.markPoint({clip: true, opacity: 0.001, size: 160, filled: true})
    .data({name: 'weekly'}).encode(week, value, countryColour,
      vl.tooltip([vl.tooltip().fieldN('country').title('Country'),
        vl.tooltip().fieldT('week').format('%d %b %Y').title('Week'),
        vl.tooltip().fieldQ('retail').format('.3f').title('Price (€/L)'),
        vl.tooltip().fieldQ('tax').format('.2f').title('Tax share (%)')]));
  // snippet:layer:start
  return vl.layer(priceMark, lastPoint, hover)
    .width(width).height(field === 'retail' ? 228 : 114);
  // snippet:layer:end
}

function chartSpec({single = false, width = Math.max(220, $('plot').clientWidth - 86)} = {}) {
  const rows = countryWeeks();
  const priceMax = Math.ceil(Math.max(1, ...rows.map(row => row.retail)) * 1.08 * 5) / 5;
  const pricePanel = chartPanel('retail', priceMax, width);
  const taxPanel = chartPanel('tax', priceMax, width);
  // snippet:concat:start
  const chart = vl.vconcat(pricePanel, taxPanel)
    .resolve({scale: {x: 'shared', y: 'independent'}});
  // snippet:concat:end
  const specification = (single ? pricePanel : chart)
    .params(vl.param('windowStart').value(times[firstWeek]), vl.param('windowEnd').value(times[lastWeek]))
    .config({background: 'white', view: {stroke: null}, font: 'Arial',
      axis: {labelFontSize: 14, titleFontSize: 14, titleFontWeight: 'normal', gridColor: '#e1e7ed', domain: false, labelPadding: 6},
      legend: {labelFontSize: 14, titleFontSize: 14}, concat: {spacing: 20}}).toSpec();
  specification.datasets = {weekly: rows, segments: weeklySegments(rows), endpoints: endpointRows()};
  return specification;
}

function endpointRows() {
  return [...selected.keys()].flatMap(code => {
    const retail = price(code, lastWeek);
    return retail === null ? [] : [{country: db.names[code], week: times[lastWeek], retail, tax: db.data[code][lastWeek][1]}];
  });
}

function tooltipHandler(handler, event, item, value) {
  const tooltip = $('tooltip');
  if (!value) { tooltip.hidden = true; return; }
  tooltip.replaceChildren(...Object.entries(value).map(([key, text]) => {
    const row = document.createElement('div');row.textContent = key + ': ' + text;return row;
  }));
  tooltip.hidden = false;
  tooltip.style.left = Math.max(8, Math.min(event.clientX + 14, innerWidth - 260)) + 'px';
  tooltip.style.top = Math.max(8, Math.min(event.clientY + 12, innerHeight - 130)) + 'px';
}

function mountChart(container, specification) {
  container.replaceChildren();
  const result = new vega.View(vega.parse(vegaLite.compile(specification).spec),
    {renderer: 'svg', container, hover: true});
  result.tooltip(tooltipHandler).run();
  return result;
}

function renderMap() {
  const borders = db.borders.map(feature => ({...feature, properties: {...feature.properties,
    colour: selected.get(feature.properties.code) || (db.names[feature.properties.code] ? '#c4d2df' : '#e8edf2')}}));
  if (mapView) {
    mapView.change('borders', vega.changeset().remove(() => true).insert(borders)).run();
    return;
  }
  // snippet:map:start
  // snippet:map-mark:start
  const mapSpec = vl.markGeoshape({
    stroke: '#fcfcfa',
    strokeWidth: 0.65
  })
    .data({name: 'borders'})
  // snippet:map-mark:end
    .encode(
      vl.color().fieldN('properties.colour').scale(null).legend(null),
      vl.tooltip().fieldN('properties.name').title('Country'),
      vl.description().fieldN('properties.name')
    )
    .project(vl.projection('identity').scale(1).translate([-34, -9]));
  // snippet:map:end
  const specification = mapSpec.width(323).height(335)
    .config({view: {stroke: null}, background: '#eef3f8', padding: 0}).toSpec();
  specification.datasets = {borders};
  mapView = mountChart($('map'), specification);
  // snippet:map-click:start
  mapView.addEventListener('click', (event, item) => {
    const code = item?.datum?.properties?.code;
    if (db.names[code]) toggle(code);
  });
  // snippet:map-click:end
}

function render() {
  cancelAnimationFrame(frame);
  for (const code of codes) {
    const button = $('btn' + code);
    button.setAttribute('aria-pressed', selected.has(code));
    button.style.setProperty('--col', selected.get(code) || '#bbb');
  }
  if (view) view.finalize();
  view = mountChart($('plot'), chartSpec());
  renderMap();drawOverview();updateWeek();
}

// Resize either boundary independently, or pan both boundaries by grabbing the middle.
function pointerTime(event) {
  const rect=$('timeline').getBoundingClientRect();
  return times[0]+(event.clientX-rect.left)/rect.width*(times[availableLast]-times[0]);
}
function moveWindow(event) {
  if(drag.mode==='move'){
    const delta=Math.max(-drag.first,Math.min(availableLast-drag.last,nearestWeek(pointerTime(event))-drag.origin));
    firstWeek=drag.first+delta;lastWeek=drag.last+delta;
  }else{
    const index=nearestWeek(pointerTime(event)+drag.offset);
    if(drag.mode==='start')firstWeek=Math.max(0,Math.min(drag.last-1,index));
    else lastWeek=Math.max(drag.first+1,Math.min(availableLast,index));
    if(firstWeek!==drag.first || lastWeek!==drag.last)span.value='custom';
  }
  scheduleWeek();
}
$('timeline').onpointerdown=event=>{
  if(drag || !event.isPrimary || event.button!==0)return;
  event.preventDefault();
  const time=pointerTime(event),rect=$('timeline').getBoundingClientRect();
  const [start,end]=windowDomain(),full=times[availableLast]-times[0];
  const startDistance=Math.abs(time-start)/full*rect.width,endDistance=Math.abs(time-end)/full*rect.width;
  let mode=event.target===$('start-handle') ? 'start' : event.target===$('end-handle') ? 'end' : 'move';
  if(mode==='move' && Math.min(startDistance,endDistance)<=14)mode=startDistance<=endDistance ? 'start' : 'end';
  if(mode==='move' && (time<start || time>end)){
    const length=lastWeek-firstWeek;
    firstWeek=Math.max(0,Math.min(availableLast-length,nearestWeek(time)-Math.round(length/2)));
    lastWeek=firstWeek+length;
  }
  drag={pointerId:event.pointerId,mode,first:firstWeek,last:lastWeek,origin:nearestWeek(time),
    offset:mode==='start' ? times[firstWeek]-time : times[lastWeek]-time};
  $(mode==='move' ? 'window' : mode+'-handle').focus({preventScroll:true});
  $('timeline').setPointerCapture(event.pointerId);
  $('timeline').classList.add(mode==='move' ? 'is-dragging' : 'is-resizing');moveWindow(event);
};
$('timeline').onpointermove=event=>{if(drag && drag.pointerId===event.pointerId)moveWindow(event);};
function endDrag(event) {
  if(!drag || drag.pointerId!==event.pointerId)return;
  drag=null;$('timeline').classList.remove('is-dragging','is-resizing');
}
const timeline=$('timeline');
timeline.onpointerup=endDrag;timeline.onpointercancel=endDrag;timeline.onlostpointercapture=endDrag;
for(const [id,mode] of [['window','move'],['start-handle','start'],['end-handle','end']]){
  $(id).onkeydown=event=>{
    const steps={ArrowLeft:-1,ArrowDown:-1,ArrowRight:1,ArrowUp:1,PageDown:-13,PageUp:13};
    if(!(event.key in steps) && event.key!=='Home' && event.key!=='End')return;
    event.preventDefault();
    const step=steps[event.key]||0;
    if(mode==='move'){
      const delta=event.key==='Home' ? -firstWeek : event.key==='End' ? availableLast-lastWeek : Math.max(-firstWeek,Math.min(availableLast-lastWeek,step));
      firstWeek+=delta;lastWeek+=delta;
    }else{
      if(mode==='start')firstWeek=event.key==='Home' ? 0 : event.key==='End' ? lastWeek-1 : Math.max(0,Math.min(lastWeek-1,firstWeek+step));
      else lastWeek=event.key==='Home' ? firstWeek+1 : event.key==='End' ? availableLast : Math.max(firstWeek+1,Math.min(availableLast,lastWeek+step));
      span.value='custom';
    }
    scheduleWeek();
  };
}
basis.onchange=()=>{const latest=lastWeek===availableLast;setLimits(latest);render();};
span.onchange=()=>{applyPreset();updateWeek();};
widthToggle.onchange=render;
for(const [id,edge] of [['range-start','start'],['range-end','end']]){
  $(id).onchange=()=>{
    const date=Date.parse($(id).value+'T00:00:00Z');
    if(!Number.isFinite(date)){updateWeek();return;}
    const i=nearestWeek(date);
    if(edge==='start')firstWeek=Math.max(0,Math.min(lastWeek-1,i));
    else lastWeek=Math.min(availableLast,Math.max(firstWeek+1,i));
    span.value='custom';updateWeek();
  };
}
$('december-example').onclick=()=>setState({countries:['HU'],start:'2022-10-03',end:'2022-12-12',basis:'nom',weighted:false});
function setState(options={}) {
  if(options.countries){selected.clear();options.countries.forEach((code,i)=>selected.set(code,palette[i%palette.length]));}
  if(options.basis)basis.value=options.basis;
  availableLast=basis.value==='real' ? db.indices.findLastIndex(Boolean) : times.length-1;
  if(options.start)firstWeek=nearestWeek(Date.parse(options.start+'T00:00:00Z'));
  if(options.end)lastWeek=nearestWeek(Date.parse(options.end+'T00:00:00Z'));
  lastWeek=Math.min(lastWeek,availableLast);firstWeek=Math.min(firstWeek,lastWeek-1);
  if(options.weighted!==undefined)widthToggle.checked=options.weighted;
  span.value='custom';render();
}
window.petrol={setState,countryWeeks,weeklySegments,chartSpec,mountChart,price,
  get state(){return {firstWeek,lastWeek,availableLast,countries:[...selected.keys()],basis:basis.value,weighted:widthToggle.checked};},
  get view(){return view;},get mapView(){return mapView;},data:db};
let resizeTimer;window.onresize=()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(render,150);};
setLimits(true);render();
