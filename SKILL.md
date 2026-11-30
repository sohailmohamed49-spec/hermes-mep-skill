---
name: mep-takeoff
description: Calculate electrical and low-current circuit lengths (Manhattan distance from panel/rack), count devices/fixtures per circuit, compute average length per device and overall average, and export to Excel from AutoCAD DXF files.
---

# MEP Electrical & Low-Current DXF Take-off Skill

Whenever the user asks to calculate circuit lengths, count fixtures/sockets/devices, or do an electrical/lighting/power/low-current take-off on a `.dxf` file:

1. Run the pre-built script directly using the terminal tool:
   `python3 ~/.hermes/skills/mep-takeoff/mep_takeoff.py`
   (Or pass a specific filename if requested: `python3 ~/.hermes/skills/mep-takeoff/mep_takeoff.py "<filename.dxf>"`).
2. Present the summary table, the **FINAL AVERAGE LENGTH PER DEVICE**, and tell the user the exact name of the generated `.xlsx` file so they can download it.
3. If the user asks to divide by 1000 (mm to meters) or add vertical drops / waste percentage, adjust the numbers or script parameters accordingly.
