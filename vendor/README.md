# Local chart libraries

The HTML build embeds these local files in this order:

1. `vega.min.js` — Vega 5.33.1, the rendering runtime.
2. `vega-lite.min.js` — Vega-Lite 5.23.0, the specification compiler.
3. `vega-lite-api.min.js` — Vega-Lite API 5.6.0, the JavaScript builder used in class (`vl.markLine()`, `vl.layer()`, etc.).

`src/chart.js` registers the API with `vl.register(vega, vegaLite)` before constructing specifications. The API returns new builder objects when methods add configuration; assignments retain those returned objects.

Vega-Lite API 5.6.0 was downloaded from:
https://cdn.jsdelivr.net/npm/vega-lite-api@5.6.0/build/vega-lite-api.min.js

Its package declares Vega 5 and Vega-Lite 5 development dependencies. The full project is also tested together in Chromium. The corresponding BSD-3-Clause license is in `vega-lite-api.LICENSE`.

Official API repository: https://github.com/vega/vega-lite-api

No CDN request is made when opening either generated HTML file.
