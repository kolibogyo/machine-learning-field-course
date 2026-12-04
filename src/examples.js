// These views run the same chart functions and data as the live dashboard.
// build.py captures their actual browser output for the presentation.
function reportedPriceChart() {
  // snippet:reported:start
  const reported = [
    {year: '2010', retail: 344, tax: 189},
    {year: '2026', retail: 559, tax: 352}
  ];
  const components = reported.flatMap(({year, retail, tax}) => [
    {year, part: 'Before tax', huf: retail - tax, order: 0,
      midpoint: (retail - tax) / 2, labelColour: '#172b44'},
    {year, part: 'Reported tax', huf: tax, order: 1,
      midpoint: retail - tax / 2, labelColour: '#ffffff'}
  ]);
  // snippet:reported:end
  // snippet:bars:start
  const bars = vl.markBar({size: 72}).data(components).encode(
    vl.x().fieldN('year'),
    vl.y().fieldQ('huf').stack('zero')
      .scale({domain: [0, 600]}).title('HUF per litre'),
    vl.color().fieldN('part'),
    vl.order().fieldQ('order')
  );
  // snippet:bars:end
  const colouredBars = bars.encode(vl.x().fieldN('year').title(null).axis({labelAngle: 0}),
    vl.color().fieldN('part').scale({domain: ['Before tax', 'Reported tax'], range: ['#b8cce0', '#245e91']})
      .legend({title: null, orient: 'bottom'}));
  const totals = vl.markText({dy: -14, fontSize: 24, fontWeight: 'bold', color: '#172b44'})
    .data(reported).encode(vl.x().fieldN('year'), vl.y().fieldQ('retail'), vl.text().fieldQ('retail'));
  const componentLabels = vl.markText({fontSize: 22, fontWeight: 'bold', baseline: 'middle'})
    .data(components).encode(
      vl.x().fieldN('year'), vl.y().fieldQ('midpoint'),
      vl.text().fieldQ('huf').format('.0f'),
      vl.color().fieldN('labelColour').scale(null).legend(null)
    );
  return vl.layer(colouredBars, componentLabels, totals).width(460).height(290)
    .config({background: 'white', view: {stroke: null}, font: 'Arial',
      axis: {labelFontSize: 18, titleFontSize: 18, domain: false, gridColor: '#e1e7ed'},
      legend: {labelFontSize: 18, titleFontSize: 18}}).toSpec();
}

function renderExample(name) {
  const output = $('milestone-output');
  document.body.classList.add('example-mode');output.hidden = false;
  output.replaceChildren();
  function context(text) {
    const p=document.createElement('p');p.className='example-subtitle';p.textContent=text;output.append(p);
  }
  function addChart(spec) {
    const container=document.createElement('div');output.append(container);
    return mountChart(container,spec);
  }
  if (name==='stack') {
    output.style.width='620px';
    context('Figures reported in the original post · nominal HUF per litre');
    addChart(reportedPriceChart());
  } else if (name==='rows') {
    output.style.width='1000px';
    setState({countries:['HU'],basis:'nom'});
    context('Hungary · December 2022 · EU Weekly Oil Bulletin');
    const rows=countryWeeks().filter(row=>['2022-12-05','2022-12-12'].includes(new Date(row.week).toISOString().slice(0,10)));
    const table=document.createElement('table');table.className='example-table';
    table.innerHTML='<thead><tr><th>Country</th><th>Week</th><th>Retail (€/L)</th><th>Tax share</th><th>Run</th></tr></thead><tbody>'+rows.map(row=>`<tr><td>${row.country}</td><td>${new Date(row.week).toISOString().slice(0,10)}</td><td>${row.retail.toFixed(5)}</td><td>${row.tax.toFixed(2)}%</td><td>${row.run}</td></tr>`).join('')+'</tbody>';
    output.append(table);
  } else if (name==='real') {
    output.style.width='1000px';
    const i=db.dates.indexOf('2022-12-12');basis.value='nom';const nominal=price('HU',i);
    basis.value='real';const real=price('HU',i);
    context('Hungary · week of 12 December 2022 · HICP '+db.indices[i].toFixed(2)+' (2025 = 100)');
    const cards=document.createElement('div');cards.className='value-comparison';
    cards.innerHTML=`<div class="value-card"><h3>Current euros</h3><strong>€${nominal.toFixed(3)}/L</strong><p>Tax share ${db.data.HU[i][1].toFixed(2)}%</p></div><div class="value-card"><h3>2025 euros</h3><strong>€${real.toFixed(3)}/L</strong><p>Tax share ${db.data.HU[i][1].toFixed(2)}%</p></div>`;
    output.append(cards);
    const note=document.createElement('p');note.className='example-note';
    note.textContent=`${nominal.toFixed(5)} × 100 / ${db.indices[i].toFixed(2)} = ${real.toFixed(5)} €/L in 2025 euros`;output.append(note);
  } else {
    const weighted=name==='weighted';
    setState({countries:name==='linked'?['HU','AT']:['HU'],basis:'nom',start:'2010-01-04',end:'2026-11-23',weighted});
    if(name==='linked'){
      document.body.classList.remove('example-mode');output.hidden=true;render();
      return;
    }
    output.style.width='900px';
    if(name!=='line')output.style.height='600px';
    context('Hungary · 4 January 2010 – 23 November 2026 · current euros');
    addChart(chartSpec({single:name==='line',width:790}));
  }
}
const exampleName=new URLSearchParams(location.search).get('example');
if(exampleName)renderExample(exampleName);
