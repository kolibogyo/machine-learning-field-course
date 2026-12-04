"""Capture real browser output, extract exact source snippets, and verify the offline article."""
import base64
import hashlib
import html
import json
import keyword
import os
import re
import textwrap
from pathlib import Path

from playwright.sync_api import sync_playwright


def digest(value):
    return hashlib.sha256(value if isinstance(value, bytes) else value.encode()).hexdigest()


def highlight_code(source, filename):
    """Colour local Python/JavaScript excerpts without changing their text."""
    python = filename.endswith('.py')
    keywords = set(keyword.kwlist) if python else set(
        'const let var function return if else for while of in new class extends '
        'import from export default async await throw try catch finally typeof '
        'instanceof switch case break continue true false null undefined'.split())
    pattern = re.compile(
        r'''(?P<string>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)'''
        + (r'|(?P<comment>\#[^\n]*)' if python else r'|(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)')
        + r'|(?P<number>\b(?:0[xX][\da-fA-F]+|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\b)'
        + r'|(?P<identifier>\b[A-Za-z_$][\w$]*)'
    )
    output, end = [], 0
    for token in pattern.finditer(source):
        output.append(html.escape(source[end:token.start()]))
        text, kind = token.group(), token.lastgroup
        if kind == 'identifier':
            kind = ('keyword' if text in keywords else
                    'function' if source[token.end():].lstrip().startswith('(') else 'name')
        output.append(f'<span class="syntax-{kind}">{html.escape(text)}</span>')
        end = token.end()
    output.append(html.escape(source[end:]))
    return ''.join(output)


def extract_snippets(root):
    snippets = {}
    for filename in ['build.py', 'src/chart.js', 'src/examples.js']:
        lines = (root / filename).read_text().splitlines()
        for i, line in enumerate(lines):
            match = re.search(r'snippet:([\w-]+):start', line)
            if not match:
                continue
            name = match[1]
            end = next(j for j in range(i + 1, len(lines)) if f'snippet:{name}:end' in lines[j])
            code = textwrap.dedent('\n'.join(line for line in lines[i + 1:end] if 'snippet:' not in line))
            snippets[name] = {'file': filename, 'line': i + 2, 'code': code}
    return snippets


def check_dashboard(page, checks):
    """Exercise actual DOM controls as well as chart data and shared scale invariants."""
    def check(expression, label):
        if not page.evaluate(expression):
            raise AssertionError(label)
        checks.append(label)
    check("petrol.state.countries.join(',') === 'HU'", 'Hungary is selected by default')
    check("vega.version.startsWith('5.') && vegaLite.version.startsWith('5.') && typeof vl.markLine === 'function'", 'Compatible Vega 5, Vega-Lite 5 and JavaScript API loaded')
    check("petrol.view.scale('x').domain().map(Number).join(',') === [petrol.data.dates[petrol.state.firstWeek], petrol.data.dates[petrol.state.lastWeek]].map(d=>Date.parse(d+'T00:00:00Z')).join(',')", 'Rendered x domain matches the actual selected dates')
    check("petrol.chartSpec().vconcat[1].layer[0].encoding.y.scale.domain.join(',') === '0,100'", 'Tax axis is fixed at 0–100 percent')
    page.locator('#btnAT').click()
    check("petrol.state.countries.join(',') === 'HU,AT' && document.querySelectorAll('.country-card').length === 2", 'Austria button adds the country and its readout')
    check("petrol.countryWeeks().some(r=>r.country==='Austria') && document.querySelector('#map path[aria-label=Austria]').getAttribute('fill')===document.querySelector('#btnAT').style.getPropertyValue('--col')", 'Country colour agrees across selected button, map and chart input')
    page.locator('#btnAT').click()
    check("!petrol.state.countries.includes('AT')", 'Austria button removes the country')

    def click_austria():
        point = page.locator('#map path[aria-label="Austria"]').evaluate('''path => {
          const box=path.getBBox();
          for(let fy=.2;fy<.9;fy+=.1)for(let fx=.2;fx<.9;fx+=.1){
            const p=new DOMPoint(box.x+box.width*fx,box.y+box.height*fy);
            if(path.isPointInFill(p)){const screen=p.matrixTransform(path.getScreenCTM());return {x:screen.x,y:screen.y};}
          }
          throw Error('No interior point for Austria');
        }''')
        page.mouse.click(point['x'], point['y'])
    click_austria()
    check("petrol.state.countries.includes('AT')", 'A real map click adds Austria')
    click_austria()
    check("!petrol.state.countries.includes('AT')", 'A second map click removes Austria')

    page.evaluate("petrol.setState({countries:['HU'],start:'2020-01-06',end:'2025-01-06',basis:'nom',weighted:false})")
    old = page.evaluate('petrol.state')
    y_domain = page.evaluate("petrol.chartSpec().vconcat[0].layer[0].encoding.y.scale.domain")
    box = page.locator('#start-handle').bounding_box()
    page.mouse.move(box['x'] + box['width']/2, box['y'] + box['height']/2)
    page.mouse.down();page.mouse.move(box['x'] + box['width']/2 + 65, box['y'] + box['height']/2, steps=8);page.mouse.up()
    page.wait_for_timeout(60)
    state = page.evaluate('petrol.state')
    assert state['firstWeek'] > old['firstWeek'] and state['lastWeek'] == old['lastWeek']
    checks.append('Dragging the left handle changes only the starting date')
    box=page.locator('#end-handle').bounding_box()
    page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2)
    page.mouse.down();page.mouse.move(box['x']+box['width']/2-35,box['y']+box['height']/2,steps=6);page.mouse.up()
    page.wait_for_timeout(60)
    after=page.evaluate('petrol.state')
    assert after['lastWeek']<state['lastWeek'] and after['firstWeek']==state['firstWeek']
    checks.append('Dragging the right handle changes only the ending date')
    box=page.locator('#window').bounding_box()
    page.mouse.move(box['x']+box['width']/2,box['y']+box['height']*.75)
    page.mouse.down();page.mouse.move(box['x']+box['width']/2-45,box['y']+box['height']*.75,steps=8);page.mouse.up()
    page.wait_for_timeout(60)
    moved=page.evaluate('petrol.state')
    assert moved['firstWeek']<after['firstWeek'] and moved['lastWeek']-moved['firstWeek']==after['lastWeek']-after['firstWeek']
    assert y_domain==page.evaluate("petrol.chartSpec().vconcat[0].layer[0].encoding.y.scale.domain")
    checks.append('Panning shifts both boundaries and preserves the price scale')
    page.locator('#span').select_option('all')
    page.locator('#start-handle').focus();page.keyboard.press('ArrowRight');page.wait_for_timeout(50)
    check("petrol.state.firstWeek===1 && document.getElementById('span').value==='custom'", 'The full-history range can be resized with the keyboard')

    page.evaluate("petrol.setState({countries:['HU'],start:'2022-10-03',end:'2022-12-12',basis:'nom',weighted:false})")
    before=page.evaluate("({price:petrol.price('HU',petrol.state.lastWeek),tax:petrol.data.data.HU[petrol.state.lastWeek][1],last:petrol.state.lastWeek})")
    page.locator('#basis').select_option('real')
    after=page.evaluate("({price:petrol.price('HU',petrol.state.lastWeek),tax:petrol.data.data.HU[petrol.state.lastWeek][1],last:petrol.state.lastWeek})")
    assert before['price']!=after['price'] and before['tax']==after['tax'] and before['last']==after['last']
    assert round(before['price'],3)==1.585 and round(after['price'],3)==1.693
    checks.append('Current/2025 euros change the price for the same week, preserving the tax share')
    check("(()=>{const i=petrol.state.lastWeek,old=petrol.data.indices[i];try{petrol.data.indices[i]=null;return petrol.price('HU',i)===null&&!petrol.countryWeeks().some(r=>r.week===Date.parse(petrol.data.dates[i]+'T00:00:00Z'));}finally{petrol.data.indices[i]=old}})()", 'Missing HICP produces no real price or plotted observation')
    page.locator('#basis').select_option('nom')
    check("(()=>{const i=petrol.state.lastWeek-1,old=petrol.data.data.HU[i];try{petrol.data.data.HU[i]=null;const t=Date.parse(petrol.data.dates[i]+'T00:00:00Z'),segments=petrol.weeklySegments(petrol.countryWeeks());return !segments.some(s=>s.week<t&&s.endWeek>t);}finally{petrol.data.data.HU[i]=old}})()", 'Missing price observations are never bridged by a line segment')
    check("petrol.weeklySegments(petrol.countryWeeks()).every(s=>s.endWeek-s.week<=8*86400000)", 'No segment spans a gap longer than eight days')
    before=page.evaluate("({domain:petrol.chartSpec().vconcat[0].layer[0].encoding.y.scale.domain,state:petrol.state})")
    page.locator('#width-toggle').check()
    check("petrol.chartSpec().vconcat[0].layer[0].mark.type==='rule' && petrol.chartSpec().datasets.segments.length>0", 'The width switch activates genuine tax-encoded weekly rules')
    after=page.evaluate("({domain:petrol.chartSpec().vconcat[0].layer[0].encoding.y.scale.domain,state:petrol.state})")
    assert before['domain']==after['domain'] and before['state']['firstWeek']==after['state']['firstWeek'] and before['state']['lastWeek']==after['state']['lastWeek']
    checks.append('Line-width mode preserves the data window and price domain')
    page.locator('#width-toggle').uncheck()
    check("petrol.chartSpec().vconcat[0].layer[0].mark.type==='line'", 'The width switch restores constant-width lines')
    page.evaluate("petrol.setState({start:'2020-01-06',end:petrol.data.dates.at(-1),basis:'nom'})")
    page.locator('#basis').select_option('real')
    check("petrol.state.lastWeek===petrol.data.indices.findLastIndex(Boolean)", 'Real-price mode stops at the last available HICP week')
    page.locator('#btnHU').click()
    check("petrol.countryWeeks().length===0 && document.getElementById('info').textContent.includes('Select a country')", 'Empty country selection has a usable prompt')
    page.evaluate("petrol.setState({countries:['HU'],basis:'nom'})")
    page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(220)
    check("document.documentElement.scrollWidth <= innerWidth+1", 'Dashboard fits a narrow mobile viewport')
    page.set_viewport_size({'width':1440,'height':1000});page.wait_for_timeout(220)


def build_presentation(root, payload):
    os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(root / '.playwright'))
    assets = root / 'presentation/assets'
    assets.mkdir(parents=True, exist_ok=True)
    snippets = extract_snippets(root)
    checks, errors, requests, screenshots = [], [], [], {}
    uri = (root / 'EU_petrol_prices.html').as_uri()
    with sync_playwright() as playwright:
        # The full Chromium build supports screenshots on this macOS installation.
        browser = playwright.chromium.launch(channel='chromium')
        context = browser.new_context(viewport={'width': 1440, 'height': 1000}, device_scale_factor=2,
                                      locale='en-GB', timezone_id='Europe/Vienna', offline=True)
        context.on('request', lambda request: requests.append(request.url) if request.url.startswith(('http:', 'https:')) else None)
        page = context.new_page()
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('console', lambda message: errors.append(page.url + ': ' + message.text) if message.type=='error' else None)
        page.goto(uri)
        page.wait_for_function("window.petrol && document.querySelector('#plot svg')")
        check_dashboard(page, checks)
        versions = page.evaluate("({vega:vega.version,vegaLite:vegaLite.version})")
        comparison_states = {}
        for name in ['stack','rows','real','line','panels','weighted','linked']:
            page.goto(uri + '?example=' + name)
            page.wait_for_function("window.petrol && document.querySelector('#plot svg')")
            page.evaluate('document.fonts.ready')
            if name=='linked':
                target=page.locator('#comparison')
                page.locator('#info').screenshot(path=str(assets/'linked-summary.png'))
            else:
                target=page.locator('#milestone-output')
                assert target.locator('h2').count()==0, 'Output images should not repeat section headings'
            path=assets/(name+'.png')
            target.screenshot(path=str(path))
            screenshots[name]={'file':str(path.relative_to(root)),'sha256':digest(path.read_bytes()),
                               'state':page.evaluate('petrol.state')}
            if name in ['panels','weighted']:
                comparison_states[name]=page.evaluate("({rows:petrol.countryWeeks(),start:petrol.state.firstWeek,end:petrol.state.lastWeek,y:petrol.chartSpec().vconcat[0].layer[0].encoding.y.scale.domain})")
            print('Captured browser output:',name,flush=True)
        assert comparison_states['panels']==comparison_states['weighted'], 'Width comparison must use identical data and axes'
        checks.append('Fixed/weighted screenshots use identical observations, date bounds and y domains')

        template=(root/'src/presentation.html').read_text()
        used_snippets={}
        def code(match):
            name=match[1];item=snippets[name];used_snippets[name]=item
            return ('<figure class="code"><figcaption>'+html.escape(f"{item['file']}:{item['line']}")+
                    '</figcaption><pre><code>'+highlight_code(item['code'], item['file'])+'</code></pre></figure>')
        deck=re.sub(r'\{\{code:([\w-]+)\}\}',code,template)
        deck=re.sub(r'\{\{image:([\w-]+)\}\}',lambda m:'data:image/png;base64,'+base64.b64encode((assets/(m[1]+'.png')).read_bytes()).decode(),deck)
        deck=re.sub(r'\{\{audit:(\w+)\}\}',lambda m:f"{payload['audit'][m[1]]:.2f}",deck)
        dashboard_json=json.dumps((root/'EU_petrol_prices.html').read_text()).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
        deck=deck.replace('{{dashboard-json}}',dashboard_json)
        assert '{{code:' not in deck and '{{image:' not in deck
        output=root/'EU_petrol_presentation.html'
        output.write_text(deck)
        page.goto(output.as_uri())
        page.wait_for_selector('main section')
        assert page.locator('main section').count()==9
        assert page.locator('main section').evaluate_all('(sections)=>sections.every(s=>getComputedStyle(s).display!=="none" && getComputedStyle(s).position==="static")')
        assert page.locator('main img').evaluate_all('(images)=>images.every(i=>i.complete&&i.naturalWidth>0)')
        assert page.locator('.deck-nav, .slide, #previous, #next').count()==0
        assert page.locator('pre').evaluate_all('(blocks)=>blocks.every(b=>getComputedStyle(b).backgroundColor==="rgba(0, 0, 0, 0)" && getComputedStyle(b).padding==="0px")')
        assert page.locator('pre code').all_text_contents() == [item['code'] for item in used_snippets.values()]
        assert page.locator('pre .syntax-number').count() > 0 and page.locator('pre .syntax-keyword').count() > 0
        for section in ['components','observations','real-prices','weekly-line','aligned-panels','line-width','countries']:
            assert page.locator('#'+section).evaluate("""section => {
              const elements=[...section.children];
              const code=elements.findIndex(e=>e.classList.contains('code'));
              const text=elements.findIndex(e=>e.tagName==='P');
              const image=elements.findIndex(e=>e.querySelector('img'));
              return code>0 && text>code && image>text;
            }"""), section+' must follow heading, code, prose, output order'
        checks.append('All nine sections appear in normal document flow, with heading/code/prose/output order')
        checks.append('Plain white article has no slide navigation, code boxes or coloured code backgrounds')
        comparison=page.locator('#width-comparison')
        comparison.scroll_into_view_if_needed()
        assert page.locator('#width-fixed').is_visible() and not page.locator('#width-weighted').is_visible()
        fixed_bounds=page.locator('#width-fixed').bounding_box()
        following_top=page.locator('#countries').evaluate('(element)=>element.getBoundingClientRect().top')
        page.locator('#compare-width').check()
        assert not page.locator('#width-fixed').is_visible() and page.locator('#width-weighted').is_visible()
        assert page.locator('#width-caption').inner_text()=='Tax-weighted line width'
        weighted_bounds=page.locator('#width-weighted').bounding_box()
        assert all(abs(fixed_bounds[key]-weighted_bounds[key])<1 for key in ['x','y','width','height'])
        assert abs(page.locator('#countries').evaluate('(element)=>element.getBoundingClientRect().top')-following_top)<1
        comparison.screenshot(path=str(assets/'width-comparison-weighted.png'))
        page.locator('#compare-width').focus();page.keyboard.press('Space')
        assert page.locator('#width-fixed').is_visible() and not page.locator('#width-weighted').is_visible()
        assert page.locator('#width-caption').inner_text()=='Fixed line width'
        comparison.screenshot(path=str(assets/'width-comparison-fixed.png'))
        checks.append('Width comparison switches in place with no layout movement, using mouse and keyboard')
        page.evaluate('window.scrollTo(0,0)')
        page.screenshot(path=str(assets/'article-opening.png'))
        page.locator('#components').scroll_into_view_if_needed()
        page.screenshot(path=str(assets/'article-components.png'))
        frame=page.locator('#demo').content_frame
        frame.locator('#btnAT').wait_for()
        frame.locator('#btnAT').click()
        assert frame.locator('#btnAT').get_attribute('aria-pressed')=='true'
        frame.locator('#range-start').fill('2022-10-03');frame.locator('#range-start').press('Tab')
        frame.locator('#range-end').fill('2022-12-12');frame.locator('#range-end').press('Tab')
        before=frame.locator('#info').inner_text()
        frame.locator('#basis').select_option('real')
        after=frame.locator('#info').inner_text()
        assert before!=after and '39.7%' in before and '39.7%' in after
        frame.locator('#width-toggle').check();assert frame.locator('#width-toggle').is_checked()
        frame.locator('#range-end').fill('2022-12-05');frame.locator('#range-end').press('Tab')
        assert frame.locator('#snapshot-date').inner_text()=='5 Dec 2022'
        checks.append('Embedded offline dashboard supports selection, price basis, date changes and width mode')
        for viewport in [{'width':1280,'height':800},{'width':390,'height':844}]:
            page.set_viewport_size(viewport);page.wait_for_timeout(250)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        checks.append('Scrolling article fits desktop and mobile widths without horizontal page overflow')
        page.set_viewport_size({'width':1280,'height':800});page.wait_for_timeout(250)
        page.evaluate('window.scrollTo(0,0)')
        page.screenshot(path=str(assets/'presentation-opening.png'))
        assert not errors, '\n'.join(errors)
        assert not requests, 'Unexpected network dependency: '+repr(requests)
        checks.append('Entire build and live article verified with browser networking offline')
        browser.close()

    source_files=['build.py','src/chart.js','src/template.html','src/examples.js','src/presentation.html','scripts/build_presentation.py']
    manifest={'checks':checks,'versions':{**versions,'vegaLiteApi':'5.6.0'},'sourceHashes':{name:digest((root/name).read_bytes()) for name in source_files},
              'screenshots':screenshots,'snippets':used_snippets,'audit':payload['audit'],
              'widthComparison':{'identicalDataAndAxes':True,'rowsHash':digest(json.dumps(comparison_states['panels'],sort_keys=True))},
              'networkRequests':requests,'browserErrors':errors}
    (root/'presentation/build-report.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False))
    print(f'Presentation: {output.name}; {len(checks)} checks passed; no network requests.',flush=True)
