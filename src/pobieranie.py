"""Pozyskanie danych: RCN (WFS Geoportalu), granice dzielnic (ArcGIS REST), OpenStreetMap (Overpass).

Kod przeniesiony z notebooks/01_pozyskanie_danych.ipynb do funkcji, bez zmiany logiki.
Autor kodu pobierania w notebooku: Mateusz Ozga.

Uruchomienie (z katalogu głównego repozytorium):
    python src/pobieranie.py --out data/raw/warszawa_mieszkania_nowe.csv
    python src/pobieranie.py --probka 1     # test: jedna strona RCN i porównanie z data/raw

Pełne pobranie trwa długo (180 stron WFS, 18 zapytań Overpass). Przerwane można wznowić – gotowe strony
i kafelki są pomijane. RCN i OSM to rejestry żywe, więc nowe pobranie da INNY zbiór niż zapisany
w repo; wyniki projektu odtwarzamy z data/raw/warszawa_mieszkania_full.csv, dlatego skrypt go nie nadpisuje.
"""

from __future__ import annotations

import argparse
import gzip
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import geopandas as gpd
import numpy as np
import osmnx as ox
import pandas as pd
import requests
import shapely
from pyproj import Transformer
from requests.adapters import HTTPAdapter
from shapely.strtree import STRtree
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "raw"
SNAPSHOT = BASE / "warszawa_mieszkania_full.csv"

WFS_URL = "https://mapy.geoportal.gov.pl/wss/service/rcn"
DZIELNICE_URL = ("https://services.arcgis.com/VU1dOESuQS3Z8oTW/ArcGIS/rest/services/"
                 "baza__WTP_widok/FeatureServer/4/query")
PAGE_SIZE = 500
CENTRUM = (52.23184, 21.00673)  # Pałac Kultury i Nauki
NS_WFS = "{http://www.opengis.net/wfs/2.0}"
NS_GML = "{http://www.opengis.net/gml/3.2}"
FILTR = """<fes:Filter xmlns:fes="http://www.opengis.net/fes/2.0"><fes:And>
<fes:PropertyIsEqualTo><fes:ValueReference>TERYT</fes:ValueReference><fes:Literal>1465</fes:Literal></fes:PropertyIsEqualTo>
<fes:PropertyIsEqualTo><fes:ValueReference>LOK_FUNKCJA</fes:ValueReference><fes:Literal>mieszkalna</fes:Literal></fes:PropertyIsEqualTo>
<fes:PropertyIsGreaterThanOrEqualTo><fes:ValueReference>DOK_DATA</fes:ValueReference><fes:Literal>2023-01-01</fes:Literal></fes:PropertyIsGreaterThanOrEqualTo>
<fes:PropertyIsLessThan><fes:ValueReference>DOK_DATA</fes:ValueReference><fes:Literal>2027-01-01</fes:Literal></fes:PropertyIsLessThan>
</fes:And></fes:Filter>"""

# Dwa zestawy obiektów OSM: (katalog, tagi zapytania, kolumny do zapisania)
ZESTAWY_OSM = {
    "uslugi": ("osm", {"shop": True, "leisure": "park"}, ["shop", "leisure"]),
    "transport": ("osm_transport_schools",
                  {"amenity": "school", "highway": "bus_stop", "station": "subway", "subway": "yes"},
                  ["amenity", "highway", "railway", "station", "subway", "public_transport"]),
}


def parse_page(content: bytes) -> list[dict]:
    """Rekordy z jednej strony GML: atrybuty RCN i współrzędne punktu w EPSG:2180."""
    root = ET.fromstring(content)
    if root.tag.split("}")[-1] != "FeatureCollection":
        raise ValueError("Nieprawidłowa odpowiedź WFS: " + content[:300].decode("utf-8", "replace"))
    rekordy = []
    for member in root.findall(f".//{NS_WFS}member"):
        if len(member) == 0:
            continue
        rek = {"northing_2180": np.nan, "easting_2180": np.nan}
        for el in member[0]:
            nazwa = el.tag.split("}")[-1]
            if nazwa == "GEOMETRIA":
                punkt = el.find(f".//{NS_GML}Point")
                pos = punkt.find(f"{NS_GML}pos") if punkt is not None else None
                if pos is not None and pos.text and "2180" in punkt.get("srsName", ""):
                    # kolejność osi w EPSG:2180: northing, easting
                    rek["northing_2180"], rek["easting_2180"] = map(float, pos.text.split()[:2])
            elif nazwa != "boundedBy":
                rek[nazwa] = "".join(el.itertext()).strip() or None
        if rek.get("gid"):
            rekordy.append(rek)
    return rekordy


def pobierz_rcn(max_stron: int | None = None, katalog: Path | None = None) -> pd.DataFrame:
    """Stronicowane pobranie transakcji z WFS. Strony GML są zapisywane, więc pobieranie można wznowić."""
    katalog = katalog or BASE / "raw"
    katalog.mkdir(parents=True, exist_ok=True)
    sesja = requests.Session()
    sesja.mount("https://", HTTPAdapter(max_retries=Retry(
        total=4, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504])))
    params = {"SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature",
              "TYPENAMES": "ms:lokale", "FILTER": FILTR}
    r = sesja.get(WFS_URL, params={**params, "RESULTTYPE": "hits"}, timeout=(20, 120))
    r.raise_for_status()
    oczekiwane = int(ET.fromstring(r.content).get("numberMatched"))
    stron = -(-oczekiwane // PAGE_SIZE)
    print(f"RCN: {oczekiwane:,} rekordów ({stron} stron)")

    rekordy = []
    for nr in range(min(stron, max_stron or stron)):
        plik = katalog / f"page_{nr * PAGE_SIZE:08d}.gml.gz"
        if plik.exists():
            tresc = gzip.decompress(plik.read_bytes())
        else:
            r = sesja.get(WFS_URL, timeout=(20, 120), params={
                **params, "COUNT": PAGE_SIZE, "STARTINDEX": nr * PAGE_SIZE, "SORTBY": "gid"})
            r.raise_for_status()
            tresc = r.content
            parse_page(tresc)  # kontrola przed zapisem
            plik.write_bytes(gzip.compress(tresc))
            time.sleep(0.5)
        rekordy += parse_page(tresc)
    df = pd.DataFrame(rekordy).drop_duplicates(subset="gid").reset_index(drop=True)
    if max_stron is None and len(df) != oczekiwane:
        raise ValueError(f"Zbiór niekompletny: {len(df):,} z {oczekiwane:,} rekordów")
    return df


def dodaj_wspolrzedne(df: pd.DataFrame) -> pd.DataFrame:
    """EPSG:2180 → EPSG:4326, kontrola położenia i odległość (haversine) od centrum."""
    lon, lat = Transformer.from_crs("EPSG:2180", "EPSG:4326", always_xy=True).transform(
        df["easting_2180"].to_numpy(), df["northing_2180"].to_numpy())
    df = df.assign(latitude=lat, longitude=lon).replace([np.inf, -np.inf], np.nan)
    df["warsaw_location_ok"] = df["latitude"].between(51.9, 52.5) & df["longitude"].between(20.7, 21.4)
    f1, l1, f2, l2 = (np.radians(x) for x in (df["latitude"], df["longitude"], *CENTRUM))
    a = np.sin((f2 - f1) / 2) ** 2 + np.cos(f1) * np.cos(f2) * np.sin((l2 - l1) / 2) ** 2
    df["distance_center_km"] = 2 * 6371.0088 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
    return df


def punkty(df: pd.DataFrame) -> gpd.GeoSeries:
    """Punkty lokali w EPSG:4326."""
    return gpd.GeoSeries(gpd.points_from_xy(df["longitude"], df["latitude"]), index=df.index, crs=4326)


def dodaj_dzielnice(df: pd.DataFrame) -> pd.DataFrame:
    """Złączenie przestrzenne z granicami 18 dzielnic."""
    r = requests.get(DZIELNICE_URL, timeout=90, params={
        "where": "czyWarszawa='TAK'", "outFields": "Nazwa,czyWarszawa", "returnGeometry": "true",
        "outSR": 4326, "f": "geojson"})
    r.raise_for_status()
    dzielnice = gpd.GeoDataFrame.from_features(r.json()["features"], crs="EPSG:4326")
    if dzielnice["Nazwa"].nunique() != 18:
        raise ValueError("Nie otrzymano 18 dzielnic")
    zlaczone = gpd.sjoin(gpd.GeoDataFrame(geometry=punkty(df)), dzielnice[["Nazwa", "geometry"]],
                         how="left", predicate="within")
    if zlaczone.index.duplicated().any():
        raise ValueError("Niektóre mieszkania pasują do wielu dzielnic")
    return df.assign(district=zlaczone["Nazwa"])


def pobierz_osm(zestaw: str, df: pd.DataFrame) -> gpd.GeoDataFrame:
    """Obiekty OSM z siatki 3×3 (margines ok. 1,5 km), 3 próby na kafelek, bez duplikatów."""
    katalog, tagi, kolumny = ZESTAWY_OSM[zestaw]
    katalog = BASE / katalog
    katalog.mkdir(parents=True, exist_ok=True)
    ox.settings.cache_folder = str(BASE / "osm_cache")
    ox.settings.requests_timeout = 180
    lat = np.linspace(df["latitude"].min() - 0.014, df["latitude"].max() + 0.014, 4)
    lon = np.linspace(df["longitude"].min() - 0.023, df["longitude"].max() + 0.023, 4)
    czesci = []
    for i in range(3):
        for j in range(3):
            plik = katalog / f"tile_{i}_{j}.gpkg"
            for proba in range(3):
                if plik.exists():
                    break
                try:
                    poi = ox.features_from_bbox((lon[j], lat[i], lon[j + 1], lat[i + 1]), tags=tagi)
                    dane = {"osm_key": [f"{typ}/{nr}" for typ, nr in poi.index]}
                    for k in kolumny:
                        dane[k] = (poi[k].fillna("").astype(str).str.lower().str.strip().tolist()
                                   if k in poi else [""] * len(poi))
                    gpd.GeoDataFrame(dane, geometry=list(poi.geometry), crs=poi.crs).to_file(plik, driver="GPKG")
                except Exception as e:  # Overpass bywa przeciążony (502/504)
                    if proba == 2:
                        raise
                    print(f"OSM {zestaw} {i},{j}: {type(e).__name__}, ponawiam")
                    time.sleep(20 * 2 ** proba)
            czesci.append(gpd.read_file(plik))
    osm = gpd.GeoDataFrame(pd.concat(czesci, ignore_index=True), crs=4326).drop_duplicates("osm_key")
    osm[kolumny] = osm[kolumny].fillna("")
    return osm[osm.geometry.notna() & ~osm.geometry.is_empty].to_crs(2180)


def licz_w_promieniu(pkt: np.ndarray, obiekty: gpd.GeoDataFrame, promien: float) -> np.ndarray:
    """Liczba obiektów w promieniu (m) od każdego punktu, z indeksem przestrzennym STRtree."""
    drzewo = STRtree(obiekty.geometry.to_numpy())
    wynik = np.zeros(len(pkt), dtype=np.int32)
    for s in range(0, len(pkt), 500):
        paczka = pkt[s:s + 500]
        pary = drzewo.query(paczka, predicate="dwithin", distance=promien)
        wynik[s:s + 500] = np.bincount(pary[0], minlength=len(paczka))
    return wynik


def dodaj_otoczenie(df: pd.DataFrame, uslugi: gpd.GeoDataFrame, transport: gpd.GeoDataFrame) -> pd.DataFrame:
    """Cechy otoczenia z OSM liczone raz na unikalną lokalizację."""
    g = punkty(df).to_crs(2180)
    xy, odwrotnie = np.unique(np.round(np.column_stack([g.x, g.y]), 3), axis=0, return_inverse=True)
    odwrotnie = odwrotnie.ravel()
    pkt = shapely.points(xy)
    # tylko czynne stacje: railway=station (bez planowanych i w budowie)
    metro = transport[transport["railway"].eq("station") & transport["station"].eq("subway")]
    cechy = {
        "shops_500m": licz_w_promieniu(pkt, uslugi[~uslugi["shop"].isin(["", "no", "vacant"])], 500),
        "parks_1000m": licz_w_promieniu(pkt, uslugi[uslugi["leisure"].eq("park")], 1000),
        "schools_1000m": licz_w_promieniu(pkt, transport[transport["amenity"].eq("school")], 1000),
        "bus_stops_500m": licz_w_promieniu(pkt, transport[transport["highway"].eq("bus_stop")], 500),
        "distance_metro_m": STRtree(metro.geometry.to_numpy()).query_nearest(
            pkt, return_distance=True, all_matches=False)[1],
    }
    return df.assign(**{k: v[odwrotnie] for k, v in cechy.items()})


def test_probki(stron: int) -> None:
    """Pobiera kilka stron RCN do pamięci podręcznej i porównuje je z zapisanym zbiorem."""
    df = dodaj_dzielnice(dodaj_wspolrzedne(pobierz_rcn(stron, BASE / "rcn_pages")))
    ref = pd.read_csv(SNAPSHOT, encoding="utf-8-sig", low_memory=False)
    ref["gid"] = ref["gid"].astype(str)
    m = df.merge(ref, on="gid", suffixes=("", "_ref"))
    print(f"Pobrano {len(df)}, wspólnych z zapisanym zbiorem: {len(m)}")
    for kol in ("LOK_POW_UZYT", "LOK_CENA_BRUTTO", "latitude", "longitude", "distance_center_km"):
        a, b = (pd.to_numeric(m[k], errors="coerce").to_numpy() for k in (kol, f"{kol}_ref"))
        print(f"  {kol}: zgodne {np.isclose(a, b, rtol=1e-6, equal_nan=True).sum()}/{len(m)}")
    print(f"  district: zgodne {(m['district'] == m['district_ref']).sum()}/{len(m)}")


def run(out: Path) -> None:
    if out.resolve() == SNAPSHOT.resolve():
        raise SystemExit("Nie nadpisuję zapisanego zbioru – podaj inną ścieżkę w --out.")
    df = dodaj_dzielnice(dodaj_wspolrzedne(pobierz_rcn()))
    df = dodaj_otoczenie(df, pobierz_osm("uslugi", df), pobierz_osm("transport", df))
    df.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"Zapisano {out}: {df.shape}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=BASE / "warszawa_mieszkania_nowe.csv")
    parser.add_argument("--probka", type=int, help="liczba stron RCN do testu (bez OSM)")
    args = parser.parse_args()
    test_probki(args.probka) if args.probka else run(args.out)
