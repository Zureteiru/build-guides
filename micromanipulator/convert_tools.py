"""Mesh the rod-making tools (no assembly exists for them). Usage: python convert_tools.py <src/construction> <out_dir>"""
import sys, zipfile, re, numpy as np, trimesh
CON, OUT = sys.argv[1], sys.argv[2]
sys.argv = ["x", CON, OUT]
exec(open(__file__.replace("convert_tools.py", "convert_freecad.py")).read().split("meshes = {}")[0])
T = "tools/rod_embossing_tools/"
FILES = {"press_guide": T + "rod_lenth_setting_press/rod_guide.FCStd", "press_collet": T + "rod_lenth_setting_press/rod_collet.FCStd",
         "caliper_clamp": T + "rod_lenth_setting_press/caliper_clamp.FCStd", "grind_jig_a": T + "rod_lenth_setting_press/RodGrindingJig_A.FCStd",
         "grind_jig_b": T + "rod_lenth_setting_press/RodGrindingJig_B.FCStd", "sharpener_guide": T + "rod_sharper/RodGuide.FCStd",
         "blade_carrier": T + "rod_sharper/BladeCarrier.FCStd"}
for k, f in FILES.items():
    z = zipfile.ZipFile(f"{CON}/{f}")
    m = mesh_brp(z.read("Body.Shape.brp"))
    m.export(f"{OUT}/{k}.glb", include_normals=True)
    print(k, m.extents.round(1).tolist())
