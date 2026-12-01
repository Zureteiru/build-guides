"""Convert the FreeCAD v4 assembly into GLB meshes + an instance list with global transforms."""
import re, sys, json, zipfile, os
import numpy as np, trimesh
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape, TopoDS
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopLoc import TopLoc_Location
from OCP.BRepLib import BRepLib_ToolTriangulatedShape

SRC = sys.argv[1]; OUT = sys.argv[2]
os.makedirs(OUT + "/m", exist_ok=True)

def doc(f):
    with zipfile.ZipFile(f"{SRC}/{f}") as z:
        return z.read("Document.xml").decode()

def objects(xml):
    od = xml[xml.find("<ObjectData"):]
    res = {}
    for m in re.finditer(r'<Object name="([^"]+)"[^>]*>(.*?)</Object>', od, re.S):
        n, b = m.group(1), m.group(2)
        p = re.search(r'<Property name="Placement".*?<PropertyPlacement ([^/]*)/>', b, re.S)
        v = dict(re.findall(r'(\w+)="([-\d.e]+)"', p.group(1))) if p else {}
        lk = re.search(r'<Property name="LinkedObject".*?<XLink file="([^"]*)"[^>]*name="([^"]*)"', b, re.S)
        res[n] = dict(pl=v, link=(lk.group(1), lk.group(2)) if lk else None)
    return res

def mat(v):
    if not v: return np.eye(4)
    x, y, z, w = (float(v.get(k, 0)) for k in ("Q0", "Q1", "Q2", "Q3"))
    M = np.eye(4)
    M[:3, :3] = trimesh.transformations.quaternion_matrix([w, x, y, z])[:3, :3]
    M[:3, 3] = [float(v.get(k, 0)) for k in ("Px", "Py", "Pz")]
    return M

def mesh_brp(data, defl=0.03, ang=0.26):
    """Tessellate a BRep. Vertices are kept per CAD face, with normals from the
    surface, so shading stays smooth on curved faces and sharp at CAD edges."""
    s = TopoDS_Shape(); b = BRep_Builder()
    tmp = OUT + "/_t.brp"; open(tmp, "wb").write(data)
    BRepTools.Read_s(s, tmp, b)
    BRepMesh_IncrementalMesh(s, defl, False, ang, True)
    V, N, F = [], [], []; off = 0
    ex = TopExp_Explorer(s, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face(ex.Current()); loc = TopLoc_Location()
        t = BRep_Tool.Triangulation_s(f, loc)
        if t is not None:
            tr = loc.Transformation()
            if not t.HasNormals():
                BRepLib_ToolTriangulatedShape.ComputeNormals_s(f, t)
            rev = f.Orientation() == TopAbs_REVERSED
            sg = -1.0 if rev else 1.0
            for i in range(1, t.NbNodes() + 1):
                p = t.Node(i).Transformed(tr); V.append((p.X(), p.Y(), p.Z()))
                n = t.Normal(i).Transformed(tr); N.append((sg * n.X(), sg * n.Y(), sg * n.Z()))
            for i in range(1, t.NbTriangles() + 1):
                a, bb, c = t.Triangle(i).Get()
                F.append((a - 1 + off, c - 1 + off, bb - 1 + off) if rev else (a - 1 + off, bb - 1 + off, c - 1 + off))
            off += t.NbNodes()
        ex.Next()
    os.remove(tmp)
    return trimesh.Trimesh(np.array(V), np.array(F), vertex_normals=np.array(N), process=False)

meshes = {}
# parts with many small features: coarser, normals keep them smooth
COARSE = {"EncoderMagnetArray.FCStd": (0.08, 0.5), "StepperMotorNema17.FCStd": (0.08, 0.4), "RubberBand.FCStd": (0.05, 0.5), "CrimpBead.FCStd": (0.05, 0.5)}
def part_mesh(fname):
    """Mesh of a part document in its object-local frame (bodies combined, Part container placements applied)."""
    if fname[:-6] in meshes: return meshes[fname[:-6]]
    with zipfile.ZipFile(f"{SRC}/{fname}") as z:
        names = z.namelist(); xml = z.read("Document.xml").decode()
        objs = objects(xml)
        bodies = sorted(n[:-len(".Shape.brp")] for n in names if re.fullmatch(r"Body\d*\.Shape\.brp", n))
        parts = []
        for bn in bodies:
            m = mesh_brp(z.read(bn + ".Shape.brp"), *COARSE.get(fname, (0.03, 0.26)))
            parts.append(m)
    m = trimesh.util.concatenate(parts)
    m.vertex_normals = np.vstack([p.vertex_normals for p in parts])  # concatenate drops them
    meshes[fname[:-6]] = m
    return m

inst = []  # (mesh key, 4x4, tags)
def add(key, M, tags):
    inst.append(dict(mesh=key, m=M.T.flatten().round(5).tolist(), **tags))

fast = {}
def fastener(asmfile, name, M, tags):
    key = f"{asmfile[:-6]}_{name}"
    with zipfile.ZipFile(f"{SRC}/{asmfile}") as z:
        m = mesh_brp(z.read(f"{name}.Shape.brp"), 0.02, 0.2)
    # brp already carries the placement; express it in the assembly frame
    meshes[key] = m
    add(key, M, tags)

SUB = {"Assembly_Actuator.FCStd", "Assembly_LinkageUnit.FCStd", "Assembly_BallJointPlate.FCStd"}
def walk(asmfile, M, tags, depth=0):
    objs = objects(doc(asmfile))
    with zipfile.ZipFile(f"{SRC}/{asmfile}") as z:
        brps = [n[:-10] for n in z.namelist() if n.endswith(".Shape.brp")]
    for n, o in objs.items():
        lk = o["link"]
        if lk and lk[0] and lk[0].endswith(".FCStd"):
            if lk[0] in SUB and lk[1] != "Assembly":  # internal copy of an AssemblyLink child
                continue
            Mc = M @ mat(o["pl"])
            if lk[0] in SUB:
                k = lk[0][9:-6]
                walk(lk[0], Mc, {**tags, k: tags.get("path", "") + "/" + n, "path": tags.get("path", "") + "/" + n, k + "F": Mc.T.flatten().round(5).tolist()}, depth + 1)
            else:
                add(lk[0][:-6], Mc, {**tags, "name": n})
                part_mesh(lk[0])
    for n in brps:
        fastener(asmfile, n, M, {**tags, "name": n, "fastener": True})

walk("Assembly_MicroManipulator.FCStd", np.eye(4), {})
# export meshes
for k, m in meshes.items():
    m.export(f"{OUT}/m/{k}.glb", include_normals=True)
json.dump(inst, open(f"{OUT}/instances.json", "w"))
print(len(inst), "instances", len(meshes), "meshes")
for k, m in meshes.items(): print(k, len(m.faces), m.bounds.round(1).tolist())
