"""Generate the historical station map from the original CSV and check audit totals."""
import csv
from html import escape
from math import sqrt
from pathlib import Path

import folium
from folium.plugins import Fullscreen
from folium.elements import Element
import xyzservices.providers as providers

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "outputs" / "reports"
COLORS = {
    "San Francisco": "#1853bf", "San Jose": "#b83c10",
    "Mountain View": "#007563", "Redwood City": "#8340b4", "Palo Alto": "#b11760",
}


def load_network():
    with (ROOT / "dataset/station.csv").open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    for row in rows:
        lat, lon = float(row["lat"]), float(row["long"])
        row["point"] = [lat, lon]
        row["docks"] = int(row["dock_count"])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180 and row["docks"] > 0):
            raise ValueError(f"Invalid coordinate or capacity at {row['id']}")
    if len(rows) != 70 or len({r["id"] for r in rows}) != 70 or sum(r["docks"] for r in rows) != 1236:
        raise ValueError("Station IDs or total capacity differ from the historical network")
    audit = (REPORTS / "data_audit.md").read_text(encoding="utf-8")
    block = audit.split("### Station footprint and installed docks")[1].strip().split("\n\n")[0]
    expected = {}
    for line in block.splitlines()[2:]:
        fields = [v.strip() for v in line.strip("|").split("|")]
        expected[fields[0]] = (int(fields[1]), int(fields[8]))
    groups = {city: [r for r in rows if r["city"] == city] for city in COLORS}
    actual = {city: (len(group), sum(r["docks"] for r in group)) for city, group in groups.items()}
    if actual != expected or sum(n for n, _ in actual.values()) != len(rows):
        raise ValueError(f"City totals differ from audit: {actual}")
    print(actual)
    return rows, groups


STYLE = """
<title>Bay Area bike share | Historical network 2013–2015</title>
<style>
.network {background:white;color:#172d40;font:13px/1.45 system-ui,sans-serif;
 width:272px;border-radius:12px;box-shadow:0 3px 18px #10284630;overflow:auto;
 max-height:calc(100dvh - 100px);font-variant-numeric:tabular-nums}
.network summary {cursor:pointer;padding:14px 16px;font-weight:700;font-size:17px}
.network small {display:block;color:#426575;letter-spacing:1px;font-size:10px;text-transform:uppercase}
.network section {padding:0 16px 14px}
.network strong {font-size:21px;letter-spacing:-.6px}
.network table {width:100%;margin:12px 0;border-collapse:collapse;font:inherit;color:inherit}
.network td,.network th {text-align:right;padding:4px 0;border-top:1px solid #e6ecf1}
.network th {font-size:11px;color:#516676}
.network td:first-child,.network th:first-child {text-align:left}
.network input {margin:0 6px 0 0;vertical-align:middle;cursor:pointer;width:15px;height:15px}
.network button {background:none;border:0;padding:0;color:#174e77;font:inherit;cursor:pointer}
.network button:hover {text-decoration:underline}
.network footer {color:#516676;font-size:12px;margin-top:8px}
.sizes {display:flex;align-items:center;gap:6px;color:#40576a;font-size:12px}
.sizes i,.dock {display:grid;place-items:center;background:#40576a;border-radius:50%;
 color:white;font:700 11px system-ui;flex-shrink:0}
.dock {position:absolute;transform:translate(-50%,-50%) scale(var(--factor,1));
 box-shadow:0 0 0 1.4px white,0 1px 5px #13213788}
.overview .dock {color:transparent}
.station-info {font:13px/1.65 system-ui;color:#172d40;min-width:195px}
.station-info b {display:block;font-size:15px;line-height:1.3;margin-bottom:6px}
</style>
"""


def diameter(docks):
    return 6 * sqrt(docks)


def add_station(group, row, color):
    name = escape(row["name"])
    lat, lon = row["point"]
    docks = row["docks"]
    size = diameter(docks)
    icon = folium.DivIcon(icon_size=(0, 0), icon_anchor=(0, 0), class_name="station",
        html=f'<span class="dock" style="background:{color};width:{size}px;height:{size}px">{docks}</span>')
    info = (f'<div class="station-info"><b>{name}</b>Station #{row["id"]} · {row["city"]}<br>'
            f'{docks} docks · Static capacity<br>Installed {row["installation_date"]}<br>'
            f'{lat:.6f}, {lon:.6f}</div>')
    folium.Marker(row["point"], icon=icon, title=None, rise_on_hover=True,
                  tooltip=f"{name} · {docks} docks", popup=folium.Popup(info, max_width=285)).add_to(group)


def add_panel(m, layers, rows):
    capacities = [r["docks"] for r in rows]
    total = sum(capacities)
    cities = ""
    bindings = ""
    for i, (city, layer) in enumerate(layers.items()):
        count = sum(r["city"] == city for r in rows)
        docks = sum(r["docks"] for r in rows if r["city"] == city)
        cities += f"""<tr><td><input type="checkbox" checked id="show{i}" aria-label="Show {city}"
          style="accent-color:{COLORS[city]}"><button id="zoom{i}" title="Zoom to {city}">{city}</button>
          </td><td>{count}</td><td>{docks}</td></tr>"""
        bindings += f"""
        const layer{i} = {layer.get_name()}, show{i} = panel.querySelector('#show{i}');
        show{i}.onchange = () => show{i}.checked ? layer{i}.addTo(map) : layer{i}.remove();
        panel.querySelector('#zoom{i}').onclick = () => {{
            show{i}.checked = true; layer{i}.addTo(map); fit(layer{i}.getBounds());
        }};"""
    sizes = "".join(f'<i style="width:{diameter(n)}px;height:{diameter(n)}px">{n}</i>'
                    for n in (min(capacities), max(capacities)))
    panel = f"""<summary><small>Historical network · 2013–2015</small>Bay Area bike share</summary>
    <section><strong>{len(rows)}</strong> stations &nbsp; <strong>{total:,}</strong> docks<br>
    {total/len(rows):.1f} avg · {min(capacities)} min · {max(capacities)} max
    <table><thead><tr><th>City · click to zoom</th><th>Sites</th><th>Docks</th></tr></thead>
    <tbody>{cities}</tbody></table>
    <div class="sizes">{sizes} Circle area shows docks</div>
    <footer>All-network totals · Static dock capacity from station.csv. No live bike availability.</footer>
    <button id="resetView">Fit full network</button></section>"""
    m.get_root().header.add_child(Element(STYLE))
    m.get_root().script.add_child(Element(f"""
    window.addEventListener('load', function() {{
      const map = {m.get_name()}, panel = L.DomUtil.create('details','network');
      panel.innerHTML = `{panel}`;
      const compact = () => map.getSize().x < 760 || map.getSize().y < 520;
      panel.open = !compact();
      L.DomEvent.disableClickPropagation(panel);
      L.DomEvent.disableScrollPropagation(panel);
      const control = L.control({{position:'topleft'}});
      control.onAdd = () => panel;
      control.addTo(map);
      function fit(bounds) {{
        if (compact()) panel.open = false;
        map.fitBounds(bounds, {{paddingTopLeft:[panel.open ? 310 : 25,compact()?180:40],
          paddingBottomRight:[35,55],maxZoom:16}});
      }}
      {bindings}
      const reset = () => fit({m.get_bounds()});
      panel.querySelector('#resetView').onclick = reset;
      function resizeMarkers() {{
        const z = map.getZoom(), el = map.getContainer();
        el.style.setProperty('--factor',Math.min(1,Math.max(.24,2**((z-14)/2))));
        el.classList.toggle('overview',z<14);
      }}
      map.on('zoomend', resizeMarkers);
      reset(); resizeMarkers();
    }});
    """))


def main():
    rows, groups = load_network()
    m = folium.Map(tiles=None, control_scale=True, zoom_snap=0.25, zoom_control=False)
    folium.TileLayer("OpenStreetMap", name="Street").add_to(m)
    folium.TileLayer(providers.Esri.WorldImagery, name="Satellite", show=False).add_to(m)
    layers = {}
    for city, stations in groups.items():
        layer = folium.FeatureGroup(name=city, control=False).add_to(m)
        layers[city] = layer
        for row in stations:
            add_station(layer, row, COLORS[city])
    m.fit_bounds(m.get_bounds())
    folium.LayerControl(collapsed=False).add_to(m)
    Fullscreen(position="topright").add_to(m)
    m.get_root().script.add_child(Element(
        f"window.addEventListener('load',()=>L.control.zoom({{position:'topright'}}).addTo({m.get_name()}));"))
    add_panel(m, layers, rows)
    path = REPORTS / "station_network_map.html"
    m.save(str(path))
    if path.read_text(encoding="utf-8").count("L.marker(") != len(rows):
        raise ValueError("Rendered station count differs from source")
    from check_file_accessibility import validate
    validate([path])
    print(path)


if __name__ == "__main__":
    main()

