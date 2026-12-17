"""Parse the downloaded OpenStreetMap extract into scene-space JSON.
Scene frame: origin = Erqi Memorial Tower, +X = east, +Y = north, units = metres.
"""
import json, math, os
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OSM = os.path.join(ROOT, "data", "osm_area.osm")
if not os.path.exists(OSM):
    OSM = os.path.join(ROOT, "..", "research", "osm_area.osm")
OUT = os.path.join(ROOT, "data", "osm.json")

LAT0, LON0 = 34.7533347, 113.6603997
M_PER_LAT = 110540.0
M_PER_LON = 111320.0 * math.cos(math.radians(LAT0))


def to_xy(lat, lon):
    return [round((lon - LON0) * M_PER_LON, 2), round((lat - LAT0) * M_PER_LAT, 2)]


def parse():
    root = ET.parse(OSM).getroot()
    nodes, ways, rels = {}, {}, {}
    for e in root:
        if e.tag == "node":
            tags = {t.attrib["k"]: t.attrib["v"] for t in e.findall("tag")}
            nodes[e.attrib["id"]] = (float(e.attrib["lat"]), float(e.attrib["lon"]), tags)
        elif e.tag == "way":
            tags = {t.attrib["k"]: t.attrib["v"] for t in e.findall("tag")}
            ways[e.attrib["id"]] = ([n.attrib["ref"] for n in e.findall("nd")], tags)
        elif e.tag == "relation":
            tags = {t.attrib["k"]: t.attrib["v"] for t in e.findall("tag")}
            rels[e.attrib["id"]] = tags

    buildings = []
    for wid, (nds, tags) in ways.items():
        if "building" not in tags:
            continue
        if tags.get("location") == "underground" or tags.get("building") == "train_station":
            continue
        if "二七纪念塔" in tags.get("name", ""):
            continue
        pts = []
        for n in nds:
            if n in nodes:
                p = to_xy(nodes[n][0], nodes[n][1])
                if not pts or (abs(p[0] - pts[-1][0]) + abs(p[1] - pts[-1][1]) > 0.05):
                    pts.append(p)
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        if len(pts) < 3:
            continue
        area = abs(sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                       for i in range(len(pts)))) / 2.0
        if area < 12:
            continue
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        buildings.append({
            "id": wid, "name": tags.get("name", ""), "type": tags.get("building", "yes"),
            "levels": tags.get("building:levels", ""), "height": tags.get("height", ""),
            "area": round(area, 1), "cx": round(cx, 1), "cy": round(cy, 1), "pts": pts,
            "shop": tags.get("shop", ""), "amenity": tags.get("amenity", ""),
        })

    roads = []
    for wid, (nds, tags) in ways.items():
        if "highway" not in tags:
            continue
        hw = tags["highway"]
        if hw in ("footway", "steps", "path", "cycleway", "corridor", "elevator"):
            continue
        pts = []
        for n in nds:
            if n in nodes:
                p = to_xy(nodes[n][0], nodes[n][1])
                if not pts or (abs(p[0] - pts[-1][0]) + abs(p[1] - pts[-1][1]) > 0.1):
                    pts.append(p)
        if len(pts) < 2:
            continue
        roads.append({
            "id": wid, "name": tags.get("name", ""), "class": hw, "tunnel": tags.get("tunnel") == "yes",
            "layer": tags.get("layer", ""), "oneway": tags.get("oneway", ""),
            "lanes": tags.get("lanes", ""), "pts": pts,
        })

    pois = []
    for nid, (lat, lon, tags) in nodes.items():
        if not tags:
            continue
        if any(k in tags for k in ("railway", "public_transport", "shop", "amenity", "tourism", "historic")):
            x, y = to_xy(lat, lon)
            pois.append({"id": nid, "x": x, "y": y, "tags": tags})

    data = {
        "origin": {"lat": LAT0, "lon": LON0},
        "buildings": buildings, "roads": roads, "pois": pois,
        "counts": {"buildings": len(buildings), "roads": len(roads), "pois": len(pois)},
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    print("wrote", OUT, data["counts"])
    # quick stats
    xs = [p[0] for b in buildings for p in b["pts"]]
    ys = [p[1] for b in buildings for p in b["pts"]]
    print("extent x %.0f..%.0f  y %.0f..%.0f" % (min(xs), max(xs), min(ys), max(ys)))


if __name__ == "__main__":
    parse()
