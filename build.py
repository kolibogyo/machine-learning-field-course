"""Build the offline dashboard and presentation from the local source files.

Run .venv/bin/python build.py for the complete, screenshot-backed presentation.
Use --dashboard-only while editing the dashboard.
"""
import argparse
import datetime as dt
import json
import math
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent


def compact(value):
    return json.dumps(value, separators=(',', ':'), ensure_ascii=False)


def valid_price(value):
    return isinstance(value, (int, float)) and math.isfinite(value) and value > 0


def read_prices(workbook, sheet_name, suffix):
    """Return date → country → EUR/1000 litres, plus the workbook exchange rates."""
    rows = iter(workbook[sheet_name].values)
    headers = next(rows)
    columns = {h.split('_')[0]: i for i, h in enumerate(headers)
               if isinstance(h, str) and h.endswith(suffix)
               and h.split('_')[0] not in {'EU', 'EUR', 'UK'}}
    exchange_columns = {h.split('_')[0]: i for i, h in enumerate(headers)
                        if isinstance(h, str) and h.endswith('_exchange_rate')}
    prices, exchange = {}, {}
    for row in rows:
        if not isinstance(row[0], dt.datetime):
            continue
        date = row[0].date().isoformat()
        prices[date] = {code: row[i] for code, i in columns.items() if valid_price(row[i])}
        exchange[date] = {code: row[i] for code, i in exchange_columns.items() if valid_price(row[i])}
    return prices, exchange


def price_pair(gross, net):
    if not valid_price(gross) or not valid_price(net) or net > gross:
        return None
    # snippet:price-pair:start
    retail = gross / 1000
    tax_share = 100 * (gross - net) / gross
    # snippet:price-pair:end
    return [round(retail, 5), round(tax_share, 2)]


def project_ring(ring):
    """Lambert azimuthal equal-area, centred at 12°E, 53°N; screen y points down."""
    result = []
    for lon, lat in ring:
        longitude, latitude, centre = map(math.radians, [lon - 12, lat, 53])
        k = math.sqrt(2 / (1 + math.sin(centre) * math.sin(latitude)
                           + math.cos(centre) * math.cos(latitude) * math.cos(longitude)))
        x = 178 + 465 * k * math.cos(latitude) * math.sin(longitude)
        y = 168 - 465 * k * (math.cos(centre) * math.sin(latitude)
                            - math.sin(centre) * math.cos(latitude) * math.cos(longitude))
        result.append([round(x, 2), round(y, 2)])
    return result


def load_data():
    files = sorted((ROOT / 'data').glob('*.xlsx'))
    # Prefer the most recently modified local workbook if more than one exists.
    source = max(files, key=lambda path: path.stat().st_mtime)
    workbook = openpyxl.load_workbook(source, read_only=True, data_only=True)
    gross, gross_fx = read_prices(workbook, 'Prices with taxes', '_price_with_tax_euro95')
    net, net_fx = read_prices(workbook, 'Prices wo taxes', '_price_wo_tax_euro95')
    workbook.close()
    hicp = json.loads((ROOT / 'data/hicp.json').read_text())
    categories = lambda key: hicp['dimension'][key]['category']['index']
    def index(month):
        month_position = categories('time').get(month)
        if month_position is None:
            return None
        offset = categories('geo')['EA'] * len(categories('time')) + month_position
        value = hicp['value'].get(str(offset))
        return value if valid_price(value) else None
    dates = sorted(gross)
    codes = sorted(set().union(*(row.keys() for row in gross.values())))
    names = {code: hicp['dimension']['geo']['category']['label'][{'GR': 'EL'}.get(code, code)]
             for code in codes}
    data = {code: [price_pair(gross[date].get(code), net.get(date, {}).get(code))
                   for date in dates] for code in codes}
    borders = []
    for feature in json.loads((ROOT / 'data/countries.geojson').read_text())['features']:
        code = {'EL': 'GR'}.get(feature['properties']['CNTR_ID'], feature['properties']['CNTR_ID'])
        geometry = feature['geometry']
        polygons = geometry['coordinates'] if geometry['type'] == 'MultiPolygon' else [geometry['coordinates']]
        # Retain European polygons, with their holes; omit distant overseas territories.
        polygons = [polygon for polygon in polygons
                    if any(-13 < x < 40 and 33 < y < 72 for x, y in polygon[0])]
        if polygons:
            borders.append({'type': 'Feature', 'properties': {'code': code, 'name': names.get(code, code)},
                            'geometry': {'type': 'MultiPolygon',
                                         'coordinates': [[project_ring(ring) for ring in polygon] for polygon in polygons]}})
    audit_date = '2026-02-16'
    # The workbook's HU_exchange_rate is EUR per HUF: divide, do not multiply.
    gross_huf = gross[audit_date]['HU'] / 1000 / gross_fx[audit_date]['HU']
    net_huf = net[audit_date]['HU'] / 1000 / net_fx[audit_date]['HU']
    audit = {'date': audit_date, 'retailHuf': round(gross_huf, 2),
             'netHuf': round(net_huf, 2), 'taxHuf': round(gross_huf - net_huf, 2)}
    indices = [index(date[:7]) for date in dates]
    return dict(dates=dates, data=data, names=names, indices=indices, borders=borders, audit=audit,
                metadata={'workbook': source.name, 'firstWeek': dates[0], 'lastWeek': dates[-1],
                          'lastRealWeek': max(date for date, value in zip(dates, indices) if value),
                          'hicpBase': '2025 annual average = 100', 'projection': 'preprojected LAEA 12E 53N'})


def build_dashboard(payload):
    page = (ROOT / 'src/template.html').read_text()
    replacements = {
        '__VEGA__': 'vendor/vega.min.js', '__VL__': 'vendor/vega-lite.min.js',
        '__VL_API__': 'vendor/vega-lite-api.min.js', '__APP__': 'src/chart.js',
        '__EXAMPLES__': 'src/examples.js',
    }
    for token, filename in replacements.items():
        page = page.replace(token, (ROOT / filename).read_text())
    page = page.replace('__DATA__', compact(payload).replace('</', '<\\/'))
    (ROOT / 'EU_petrol_prices.html').write_text(page)
    (ROOT / 'presentation/data-audit.json').write_text(json.dumps(payload['audit'], indent=2))
    print(f"Dashboard: {len(payload['dates'])} weeks, {len(payload['names'])} countries; "
          f"{payload['metadata']['firstWeek']} to {payload['metadata']['lastWeek']}")
    print('Workbook HUF check:', payload['audit'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dashboard-only', action='store_true')
    args = parser.parse_args()
    payload = load_data()
    build_dashboard(payload)
    if not args.dashboard_only:
        from scripts.build_presentation import build_presentation
        build_presentation(ROOT, payload)


if __name__ == '__main__':
    main()
