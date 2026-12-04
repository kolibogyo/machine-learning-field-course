# European petrol prices · WU Assignment II

## [Prezentáció megnyitása](https://kolibogyo.github.io/machine-learning-field-course/)

**Az előadáshoz kattints a fenti „Prezentáció megnyitása” címre, vagy a repó jobb oldalán, az About résznél található webcímre.** Másik számítógépről, GitHub-bejelentkezés és telepítés nélkül is használható.

A GitHub fájllistájában a `.html` fájlokra kattintva a forráskód nézete nyílik meg, amely a nagy fájloknál méretkorlátot jelez. A fenti hivatkozás a kész, működő weboldalt nyitja meg.

- [Külön interaktív dashboard](https://kolibogyo.github.io/machine-learning-field-course/EU_petrol_prices.html)
- [Forráskód a GitHubon](https://github.com/kolibogyo/machine-learning-field-course)

A GitHub Pages a `main` ág gyökérmappájából szolgálja ki az oldalt. Az `index.html` a prezentációra irányít; a `.nojekyll` biztosítja, hogy a kész HTML-fájlok közvetlenül jelenjenek meg. Módosítás után futtasd a teljes buildet, majd a forrásokkal együtt a két friss `EU_petrol_*.html` fájlt is töltsd fel a repóba; a Pages automatikusan frissül.

## Mit nyiss meg az előadáshoz?

**`EU_petrol_presentation.html`** az egyetlen, függőlegesen görgethető angol bemutatóoldal. A képeket, könyvtárakat és az oldal végén lévő működő dashboardot is tartalmazza; offline, dupla kattintással megnyitható.

**`EU_petrol_prices.html`** a külön megnyitható interaktív dashboard. Tartsd a prezentáció mellett, hogy az „Open dashboard” link is működjön.

```sh
open EU_petrol_presentation.html
```

Az oldal egyszerű fehér háttéren, egymás alatt mutatja a lépéseket: cím, forráskód, magyarázat és tényleges kimenet. Nincs lapozás vagy diás navigáció; a végén a dashboard közvetlenül használható.

## Szerkesztés és újragenerálás

A projekt gyökérmappájában, a VS Code termináljából:

```sh
# Első alkalommal: környezet és a képernyőképekhez szükséges böngésző
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
PLAYWRIGHT_BROWSERS_PATH=.playwright .venv/bin/python -m playwright install chromium

# Minden módosítás után: adatok, dashboard, képernyőképek, bemutatóoldal és ellenőrzések
.venv/bin/python build.py
open EU_petrol_presentation.html
```

A teljes build valódi Chromium böngészőt indít, offline állapotban. A gépen engedélyezni kell a helyi böngésző futtatását; Codex sandboxban ehhez külön futtatási jogosultság kellhet. Az előadáshoz már nem kell Python, Playwright vagy internet.

Csak a dashboard gyors újragenerálásához:

```sh
.venv/bin/python build.py --dashboard-only
open EU_petrol_prices.html
```

Ez a rövid parancs nem frissíti a prezentációt és annak képeit. A teljes `build.py` minden újrageneráláskor új képernyőképeket készít, és a kódrészleteket a végleges forrásból emeli be. A kész HTML-ek kézi szerkesztését a következő build felülírja.

## Melyik fájl mire való?

| Hely | Feladat |
| --- | --- |
| `src/presentation.html` | **Itt szerkesztheted az angol oldal szövegét**. |
| `src/template.html` | Dashboard: HTML-szerkezet, CSS, vezérlők, időablak és térkép helye. |
| `src/chart.js` | Működő Vega-Lite API diagramok, országválasztás, reálár, kapcsolható vonalvastagság, méretezhető időablak, geoshape térkép. |
| `src/examples.js` | A prezentációhoz futtatott résznézetek és a poszt számaiból képzett oszlopdiagram. Ugyanazokat az adatokat és chart-függvényeket használja. |
| `build.py` | Excel és HICP összekapcsolása, érvényes árpárok, térképi vetítés, önálló HTML összeállítása. |
| `scripts/build_presentation.py` | Böngészős képek, forráskód-kivonatok, offline prezentáció és interakciós ellenőrzések. |
| `scripts/check_browser.py` | Fejlesztéshez használható gyors böngészős vizsgálat és képek. |
| `data/` | Helyi Excel, HICP JSON és GISCO GeoJSON. A build nem tölt le adatot. |
| `vendor/` | Vega 5, Vega-Lite 5 és a külön Vega-Lite API 5 helyi példánya. |
| `presentation/assets/` | A futó programból készített PNG-k. A végleges prezentációba be vannak ágyazva. |
| `presentation/build-report.json` | Az utolsó teljes build ellenőrzései, verziói, kódrészletei, képállapotai és SHA-256 lenyomatai. |
| `presentation/data-audit.json` | A 2026. február 16-i magyar árpár Excelből újraszámolt forintértékei. |
| `.venv/`, `.playwright/` | Helyi fejlesztői környezet és tesztböngésző; a bemutatáshoz nem kellenek. |

A `{{code:...}}` helyőrző a `snippet:...:start/end` kommentek közötti **tényleges forráskódot** emeli be. A `{{image:...}}` a frissen készített képet ágyazza be. Ne írj az oldalhoz ettől független, csak illusztrációként létező kódot.

## Adatok és értelmezés

- Termék: Euro-super 95. Egy megfigyelés egy ország egy hete; a `retail` és `tax` külön mutatók.
- Az Excel két munkalapja ország és dátum szerint kapcsolódik össze. A forrás EUR/1000 liter, a diagram EUR/liter.
- Adóarány: `100 × (bruttó − adó előtti ár) / bruttó`. A hiányzó, nem pozitív vagy bruttónál nagyobb nettó árpár hiányzó marad.
- A `run` új vonalszakaszt kezd hiányzó adat vagy nyolc napnál hosszabb szünet után.
- Reálár: nominális EUR/liter × 100 / a hét kezdőnapjának hónapjához tartozó euróövezeti all-items HICP. A bázis a 2025-ös éves átlag = 100. Hiányzó indexhez nincs reálár.
- A közös deflátor nem változtatja az adóarányt. A nem euróövezeti országok euróáraiban árfolyamhatás is van.
- A poszt állítása és a Bulletin adata külön forrás. A 2010/2026 oszlopdiagram szándékosan a poszt számait használja; a heti dashboard a Bulletinből számol. A forráskülönbség okáról nem teszünk állítást.
- A helyi ellenőrzés szerint 2026-02-16: 559,25 Ft/L bruttó, 278,55 Ft/L adó előtt, 280,70 Ft/L különbség. A munkafüzet árfolyama EUR/HUF; a HUF/L visszaszámításához osztunk vele.
- A térképadatot a build 12°E, 53°N középpontú Lambert azimutális területtartó vetületbe alakítja. Emiatt az API identity vetületet kap, nem földrajzi hosszúsági/szélességi fokokat.

## Dashboard használata

A térkép és az országgombok ugyanazt a kiválasztást állítják. Az időablak két széle külön húzható; a közepét húzva együtt mozdulnak. A From / To mezők pontos dátumot is engednek, a program a legközelebbi megfigyeléshez igazítja őket. A három slider billentyűzettel is használható.

A Tax-weighted line width kapcsoló a heti szakasz kezdőhetének adóarányát kódolja 0,4–9 pixel között. Az alsó százalékos panel mindkét módban megmarad. Egy adott országválasztáson és árbázison belül az időablak mozgatása nem változtatja az y skálákat.

Az „Explore December 2022” gomb a bemutató magyar példájára ugrik. A To mezőben 2022-12-05 és 2022-12-12 között váltva látható, hogy az ár és az adó euróösszege nő, miközben az adó százalékos aránya csökken.

## Kurzus és források

- Assignment II: https://data-science.wifo.ac.at/lecture-notes/data-viz.html#/assignment-ii
- Órai exportpélda: https://data-science.wifo.ac.at/lecture-notes/data-viz.html#/technological-phallacy
- Órai indexpélda: https://data-science.wifo.ac.at/lecture-notes/data-viz.html#/quote-in-context
- European Commission, Weekly Oil Bulletin: https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en
- Eurostat HICP: https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_minr/default/table
- GISCO országgeometria: https://gisco-services.ec.europa.eu/distribution/v2/countries/geojson/CNTR_RG_20M_2024_4326.geojson
- Eredeti poszt: https://www.facebook.com/peter.magyar.102/posts/pfbid02AfeSHFW2Us9h1nwxvYRhSUrXsPj6op1KtdE5s8fQHkc3P92ySXDkHvnBqpLKNB71l
- A közölt értékekről szóló cikk: https://www.szeretlekmagyarorszag.hu/hirek/magyar-peter-benzinar-adoemeles-orban-kormany/

Az eredeti kép helyben nem áll rendelkezésre; a dián jelölt számszerű átirat szerepel a feladatleírásban megadott értékekkel. Az eredeti tengely kezdőpontjáról nincs ellenőrizetlen állítás. Az oldal egyszerű, fehér hátterű dokumentum; nem hivatalos WU-sablon.

## Machine Learning Field Course · időjárási feladat

A korábbi `weather_alert.R` és a `.github/workflows/weather-alert.yml` a repóban marad. Feliratkozás: https://forms.gle/3dfgerxTMA2FmGhLA
