import json, time, urllib.request, os
# name: (center lat, center lon, half-width deg lon, lat step, n transects)
SITES = {
 "ethiopia":  (6.05, 38.55, 0.32, 0.035, 5),   # Hambela Wamena, Guji
 "colombia":  (2.39, -75.89, 0.32, 0.035, 5),  # La Plata, Huila
 "kenya":     (-0.38, 37.05, 0.40, 0.04, 5),   # Nyeri toward Mt Kenya
 "guatemala": (15.52, -91.62, 0.32, 0.035, 5), # Cuchumatanes, Huehuetenango
 "hearthside":(35.60, -82.55, 0.32, 0.035, 5), # Asheville, Blue Ridge
 "roasters":  (35.76, -82.27, 0.30, 0.035, 5), # Black Mountains (Mt Mitchell)
 "asheville": (35.60, -82.65, 0.36, 0.02, 8),  # footer: 8 lines through Asheville
}
N=100
out = json.load(open("terrain.json")) if os.path.exists("terrain.json") else {}
for k,(lat,lon,hw,step,nt) in SITES.items():
    if k in out: continue
    rows=[]
    for j in range(nt):
        la = lat + (nt-1)/2*step - j*step   # north (back) first
        locs = "|".join(f"{la:.5f},{lon-hw+2*hw*i/(N-1):.5f}" for i in range(N))
        url = "https://api.opentopodata.org/v1/srtm90m?locations="+locs
        for attempt in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"terrain-fetch/1.0"}), timeout=30) as r:
                    d=json.load(r); break
            except Exception as e:
                print("retry", k, j, e); time.sleep(3)
        rows.append({"lat":la, "elev":[p["elevation"] if p["elevation"] is not None else 0 for p in d["results"]]})
        time.sleep(1.1)
    out[k]={"lat":lat,"lon":lon,"hw":hw,"rows":rows}
    json.dump(out, open("terrain.json","w"))
    print(k, [ (min(r["elev"]), max(r["elev"])) for r in rows])
