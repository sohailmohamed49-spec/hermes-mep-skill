import ezdxf, re, math, glob, os, sys
import pandas as pd
from collections import Counter

# 1. اختيار الملف (إما الممرر كوسيط أو أحدث ملف DXF في المجلد الرئيسي)
if len(sys.argv) > 1:
    dxf_file = sys.argv
else:
    files = glob.glob(os.path.expanduser('~/*.dxf')) + glob.glob('*.dxf')
    if not files:
        print("Error: No .dxf file found.")
        sys.exit(1)
    dxf_file = max(files, key=os.path.getmtime)

print(f"Processing file: {dxf_file}")
doc = ezdxf.readfile(dxf_file)
msp = doc.modelspace()

# 2. استخراج النصوص وإحداثياتها
texts = []
for e in msp:
    if e.dxftype() in ['TEXT', 'MTEXT']:
        txt = e.dxf.text if e.dxftype() == 'TEXT' else e.plain_text()
        texts.append((txt.strip(), e.dxf.insert))

# 3. تحديد أماكن اللوحات والراكات (DB, EDB, SMDB, MDB, IDF, MDF, FACP)
panels = {}
panel_pattern = re.compile(r'^((?:E?DB|SMDB|MDB|IDF|MDF|FACP)-[A-Z0-9-]+)$', re.I)
for txt, pos in texts:
    if panel_pattern.match(txt):
        panels[txt.upper()] = pos

# 4. تجميع نصوص السيركيتات (Lighting, Power, Low Current)
circuit_tags = []
circuits_pts = {}
ckt_pattern = re.compile(r'^([A-Z0-9-]+\d+)\s*/\s*((?:E?DB|SMDB|MDB|IDF|MDF|FACP)-[A-Z0-9-]+)$', re.I)
for txt, pos in texts:
    m = ckt_pattern.match(txt)
    if m:
        ckt = f"{m.group(1).upper()}/{m.group(2).upper()}"
        circuit_tags.append((ckt, pos))
        circuits_pts.setdefault(ckt, []).append(pos)

# 5. استخراج بلوكات الأجهزة/الكشافات/المخارج
ignore_keywords = ['door', 'chair', 'seat', 'wndw', 'dim', 'detail', 'anno', 'north', 'title', 'grid']
devices = []
for e in msp:
    if e.dxftype() == 'INSERT':
        bname = e.dxf.name
        if bname.startswith('*') or any(k in bname.lower() for k in ignore_keywords):
            continue
        devices.append((bname, e.dxf.insert))

# 6. ربط كل جهاز بأقرب نص سيركيت
ckt_devices = {ckt: [] for ckt in circuits_pts}
if circuit_tags:
    for bname, fpos in devices:
        nearest_ckt, tag_pos = min(
            circuit_tags,
            key=lambda t: math.hypot(fpos.x - t.x, fpos.y - t.y)
        )
        ckt_devices[nearest_ckt].append((bname, fpos))

# 7. الحسابات لكل سيركيت
rows = []
for ckt in sorted(circuits_pts.keys()):
    panel_name = ckt.split('/')
    start_pos = panels.get(panel_name)
    
    d_list = ckt_devices.get(ckt, [])
    pts = [p for _, p in d_list] if d_list else circuits_pts[ckt]
    types_summary = ", ".join(f"{k}: {v}" for k, v in Counter(b for b, _ in d_list).items())
    
    unvisited = pts.copy()
    curr = start_pos if start_pos else unvisited.pop(0)
    total_len = 0.0
    while unvisited:
        nxt = min(unvisited, key=lambda p: abs(p.x - curr.x) + abs(p.y - curr.y))
        total_len += abs(nxt.x - curr.x) + abs(nxt.y - curr.y)
        curr = nxt
        unvisited.remove(nxt)
    
    count_for_avg = len(d_list) if len(d_list) > 0 else len(circuits_pts[ckt])
    avg_len = (total_len / count_for_avg) if count_for_avg > 0 else 0.0
        
    rows.append({
        'Panel_or_Rack': panel_name,
        'Circuit': ckt,
        'Devices_Count': len(d_list),
        'Tags_Count': len(circuits_pts[ckt]),
        'Device_Types': types_summary if types_summary else 'None matched',
        'Total_Length': round(total_len, 2),
        'Avg_Length_Per_Device': round(avg_len, 2)
    })

df = pd.DataFrame(rows)
single_final_avg = df['Avg_Length_Per_Device'].mean() if not df.empty else 0.0

print(df.to_string(index=False))
print("\n==========================================")
print(f"FINAL AVERAGE LENGTH PER DEVICE = {round(single_final_avg, 2)}")
print("==========================================\n")

out_name = os.path.splitext(os.path.basename(dxf_file)) + "_takeoff.xlsx"
summary_row = pd.DataFrame([{
    'Panel_or_Rack': 'FINAL AVERAGE',
    'Circuit': 'ALL CIRCUITS',
    'Devices_Count': df['Devices_Count'].sum() if not df.empty else 0,
    'Tags_Count': df['Tags_Count'].sum() if not df.empty else 0,
    'Device_Types': '-',
    'Total_Length': round(df['Total_Length'].sum(), 2) if not df.empty else 0,
    'Avg_Length_Per_Device': round(single_final_avg, 2)
}])

df_final = pd.concat([df, summary_row], ignore_index=True)
df_final.to_excel(out_name, index=False)
print(f"Saved to {out_name}")
