"""Adegan 1 (gaya pixel, malam): iPhone bergetar di meja kerja, notifikasi "Bos" masuk,
Mike mengambilnya. Kamera dari balik bahu kanan Mike.

Aset (wajib dicantumkan di kredit video):
- "Mike Rig" oleh Artell (Blend Swap #93458), CC BY 3.0
- "iPhone 17 Pro" oleh Ranguel (Sketchfab), CC BY 4.0
- Meja kerja: video/aset/meja (hasil konversi ImageToStl, sumber & lisensi asli belum dicatat)

Jalankan (file meja dibuka sebagai dasar, Mike dan iPhone dimasukkan oleh skrip):
  blender -b video/aset/meja/Meja+Kerjaa+1200x750x750.blend --disable-autoexec \
      -P video/blender/adegan1.py -- <folder_output> [frame] [luar]
Render 640x360 (gaya pixel), lalu gabung.py memperbesarnya ke 1080p tanpa dihaluskan.
Satuan: meter (meja 1,42 x 0,70 m, permukaan di z 0,758).
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else "//render/adegan1/"
FRAME_UJI = [int(f) for f in ARGS[1].split(",")] if len(ARGS) > 1 else []  # cek pose cepat: "70,104,134"
SATU_FRAME = FRAME_UJI[0] if FRAME_UJI else None
FPS, FRAMES = 24, 140
ASET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "aset")
MEJA_Z = 0.758
LOGO = Vector((0.802, 0.237, 0.931))  # logo merek di monitor (disembunyikan)
HP_POS, HP_PUTAR = Vector((1.17, 0.45, MEJA_Z)), math.radians(202)  # bagian kanan meja yang kosong, miring; ujung atas menjauhi Mike


def lin(hex_):
    h = hex_.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def shade(col, k):
    return tuple(min(1.0, v * k) for v in col[:3]) + (1.0,)


INK, MIST, DUSK, LAGOON, AMBER = (lin(c) for c in ("#1D2340", "#EEF1F6", "#7B5EA7", "#2B7A80", "#E8B04B"))
SKIN = lin("#C98E6B")


def toon(name, col, m=None):
    """Bayangan 3 tingkat (toon) supaya cocok dengan gaya pixel. `m` diisi = ubah material yang ada."""
    m = m or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, shade(col, 0.35)
    els[1].position, els[1].color = 0.12, shade(col, 0.7)
    els.new(0.45).color = col
    em = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs[0], s2r.inputs[0])
    nt.links.new(s2r.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def warna_asli(m):
    """Warna dasar material bawaan model (rata-rata tekstur bila ada) untuk dijadikan toon."""
    if not m.use_nodes or not m.node_tree:
        return tuple(m.diffuse_color)
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            inp = n.inputs["Base Color"]
            if inp.is_linked and inp.links[0].from_node.type == "TEX_IMAGE" and inp.links[0].from_node.image:
                img = inp.links[0].from_node.image
                px = img.pixels[:]
                if px:
                    step = max(4, (len(px) // 4 // 2000) * 4)  # cukup ~2000 sampel
                    s = [px[i:i + 3] for i in range(0, len(px) - 3, step)]
                    return tuple(sum(c[k] for c in s) / len(s) for k in range(3)) + (1.0,)
            return tuple(inp.default_value)
    return tuple(m.diffuse_color)


def glow(name, col, strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = col
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m, em


def box(name, size, loc, mat, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    o.location = loc
    return o


def key(o, f, *paths):
    for p in paths:
        o.keyframe_insert(p, frame=f)


def kotak_dunia(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [o.evaluated_get(dg).matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
    return (Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)]))


# --- dasar: meja dari file. Kursi disembunyikan (badan Mike menggantikannya), lampu & kamera lama dibuang ---
sc = bpy.context.scene
vl = bpy.context.view_layer
vl.active_layer_collection = vl.layer_collection
dg = bpy.context.evaluated_depsgraph_get()
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA"):
        bpy.data.objects.remove(o)
        continue
    if o.type != "MESH":
        continue
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    if lo.y > 0.72:
        o.hide_render = True  # kursi (satu-satunya benda di belakang tepi meja)
    elif max(hi - lo) < 0.06 and ((lo + hi) / 2 - LOGO).length < 0.04:
        o.hide_render = True  # logo merek di dagu monitor (posisi dicari dengan mode "cari"); hindari merek dagang
GELAP = (0.42, 0.44, 0.6)  # malam: semua benda lebih gelap dan kebiruan
for m in list(bpy.data.materials):  # semua material meja jadi toon
    c = warna_asli(m)
    toon(m.name, tuple(c[i] * GELAP[i] for i in range(3)) + (1.0,), m)

# --- iPhone: diimpor, diputar agar layar menghadap atas & ujung atas ke +Y, pusatnya di titik asal "hp" ---
sebelum = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(ASET, "iphone", "iphone_17_pro.glb"))
iphone = [o for o in bpy.data.objects if o not in sebelum]
akar = next(o for o in iphone if o.parent is None)
oled = next(o for o in iphone if any(s.material and s.material.name == "OLED" for s in o.material_slots))
lensa = next(o for o in iphone if any(s.material and s.material.name == "Camera_Lens" for s in o.material_slots))
for o in iphone:
    if any(s.material and s.material.name == "Glass" for s in o.material_slots):
        o.hide_render = True  # kaca depan menutupi isi layar
    for s in o.material_slots:
        if s.material and s.material.name not in ("OLED",) and not s.material.get("toon"):
            toon(s.material.name, warna_asli(s.material), s.material)["toon"] = 1
lo, hi = kotak_dunia(iphone)
pusat = (lo + hi) / 2
s_layar = 1 if kotak_dunia([oled])[0].y > pusat.y else -1   # layar di sisi +Y / -Y
s_atas = 1 if kotak_dunia([lensa])[0].z > pusat.z else -1   # kamera belakang ada di ujung atas
ey, ez = Vector((0, 0, s_layar)), Vector((0, s_atas, 0))
M = Matrix((ey.cross(ez), ey, ez)).transposed().to_4x4()
akar.matrix_world = M @ Matrix.Translation(-pusat) @ akar.matrix_world
hp = empty("hp")
akar.parent = hp
vl.update()
lo, hi = kotak_dunia(iphone)
tebal_setengah = -lo.z
o_lo, o_hi = kotak_dunia([oled])
layar_mat, layar_em = glow("layar", shade(INK, 1.2), 0.0)
oled.material_slots[0].material = layar_mat

# isi layar: kartu notifikasi. Ukuran dirancang untuk layar 0,70 m lalu diskalakan ke layar iPhone.
K = (o_hi.x - o_lo.x) / 0.70
isi = empty("isi_layar", ((o_lo.x + o_hi.x) / 2, (o_lo.y + o_hi.y) / 2, o_hi.z + 0.0003), hp)
isi.scale = (K, K, K)
NOTIF = [("Bos", "revisi malam ini ya"), ("Bos", "kok belum dibales?"), ("3 panggilan", "tak terjawab")]
kartu_mat, _ = glow("kartu", MIST, 1.0)
teks_mat, _ = glow("teks", INK, 1.0)
judul_mat, _ = glow("judul", DUSK, 1.0)
DATANG = [26, 44, 62]
for i, ((judul, isi_teks), f) in enumerate(zip(NOTIF, DATANG)):
    piv = empty(f"notif{i}", (0, 0.42 - i * 0.3, 0.003), isi)
    box(f"kartu{i}", (0.64, 0.25, 0.002), (0, 0, 0), kartu_mat, parent=piv)
    for txt, mat, y, size in ((judul, judul_mat, 0.035, 0.075), (isi_teks, teks_mat, -0.07, 0.068)):
        cu = bpy.data.curves.new(f"t{i}{y}", "FONT")
        cu.body, cu.size = txt, size
        t = bpy.data.objects.new(f"teks{i}{y}", cu)
        sc.collection.objects.link(t)
        t.data.materials.append(mat)
        t.parent, t.location = piv, (-0.29, y, 0.003)
    piv.scale = (0, 0, 0)
    key(piv, f - 1, "scale")
    piv.scale = (1, 1, 1)
    key(piv, f + 3, "scale")

layar_em.inputs["Strength"].keyframe_insert("default_value", frame=22)
layar_em.inputs["Strength"].default_value = 1.0
layar_em.inputs["Strength"].keyframe_insert("default_value", frame=25)

# HP tergeletak di meja; bergetar tiap notifikasi masuk
hp.location = HP_POS + Vector((0, 0, tebal_setengah))
hp.rotation_euler.z = HP_PUTAR
key(hp, 1, "location", "rotation_euler")
for f in DATANG:
    for j in range(10):
        hp.rotation_euler.z = HP_PUTAR + math.radians(1.6 if j % 2 else -1.6)
        hp.location.x = HP_POS.x + (0.0012 if j % 2 else -0.0012)
        key(hp, f + j, "rotation_euler", "location")
    hp.rotation_euler.z, hp.location.x = HP_PUTAR, HP_POS.x
    key(hp, f + 10, "rotation_euler", "location")

# --- suasana malam: ruangan gelap, cahaya bulan dingin dari samping, layar HP & monitor memantul ---
sc.world = bpy.data.worlds.new("malam")
sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = shade(INK, 0.5)
sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.12
box("lantai", (12, 12, 0.02), (0.7, 0.7, -0.01), toon("lantai", shade(INK, 0.9)))
box("dinding", (12, 0.05, 6), (0.7, -0.6, 3), toon("dinding", shade(DUSK, 0.45)))
bpy.ops.object.light_add(type="AREA", location=(3.0, 0.2, 2.6), rotation=(0, math.radians(-55), 0))
bulan = bpy.context.object
bulan.data.energy, bulan.data.size, bulan.data.color = 140, 1.5, (0.55, 0.6, 1.0)
bpy.ops.object.light_add(type="AREA", location=(0.9, 0.05, 1.05), rotation=(math.radians(-80), 0, 0))
monitor = bpy.context.object  # cahaya monitor menyinari meja & Mike dari depan
monitor.data.energy, monitor.data.size, monitor.data.color = 25, 0.5, (0.6, 0.7, 1.0)
bpy.ops.object.light_add(type="POINT", location=HP_POS + Vector((0, 0, 0.12)))
pantul = bpy.context.object
pantul.data.color, pantul.data.energy, pantul.data.shadow_soft_size = LAGOON[:3], 0, 0.02
key(pantul.data, 22, "energy")
pantul.data.energy = 4
key(pantul.data, 25, "energy")
pantul.parent = hp
pantul.location = (0, 0, 0.12)
# cahaya layar: panel kecil seukuran layar, memancar ke atas (menerangi tangan & wajah)
bpy.ops.object.light_add(type="AREA")
cl = bpy.context.object
cl.data.shape, cl.data.size, cl.data.size_y = "RECTANGLE", 0.065, 0.14
cl.data.color, cl.data.energy = shade(MIST, 1.0)[:3], 0
cl.parent, cl.location, cl.rotation_euler = hp, (0, 0, 0.012), (math.pi, 0, 0)  # area light memancar ke -Z lokal
key(cl.data, 22, "energy")
cl.data.energy = 3
key(cl.data, 25, "energy")
# rim light dingin dari belakang-kiri: siluet bahu & rambut Mike terpisah dari latar
bpy.ops.object.light_add(type="AREA", location=(1.7, 1.9, 2.0))
rim = bpy.context.object
rim.data.energy, rim.data.size, rim.data.color = 90, 0.8, (0.6, 0.55, 1.0)
rim.constraints.new("TRACK_TO").target = empty("rim_t", (1.0, 0.9, 1.2))

# --- Mike: dimuat dari file-nya, ukuran manusia, duduk menghadap monitor (-Y) di bagian kanan meja ---
with bpy.data.libraries.load(os.path.join(ASET, "mike", "mike.blend"), link=False) as (src, dst):
    dst.collections = ["mike"]
sc.collection.children.link(dst.collections[0])
rig = bpy.data.objects["mike_rig"]
TAMPIL = {"mike_body", "mike_shirt", "mike_jeans", "mike_hair"}
for o in dst.collections[0].all_objects:
    if o:  # koleksi dari file 2.79 kadang berisi slot kosong
        o.hide_render = o.name not in TAMPIL
for pb in rig.pose.bones:  # pose diam, tanpa animasi bawaan file
    pb.location, pb.scale = (0, 0, 0), (1, 1, 1)
    pb.rotation_quaternion, pb.rotation_euler = (1, 0, 0, 0), (0, 0, 0)
if rig.animation_data:
    rig.animation_data.action = None
grp = bpy.data.objects["mike_grp"]
grp.scale = (1.2, 1.2, 1.2)  # tangan ~19 cm
BAHU = Vector((0.97, 0.95, 1.12))  # bahu kanan saat duduk
vl.update()
grp.location += BAHU - rig.matrix_world @ rig.pose.bones["c_arm_fk.r"].head
vl.update()
kulit, kaus, jins, rambut = (toon("kulit", SKIN), toon("kaus", shade(LAGOON, 0.9)),
                             toon("jins", shade(INK, 1.4)), toon("rambut", lin("#3A2A22")))
for nama, mat in (("mike_body", kulit), ("mike_shirt", kaus), ("mike_jeans", jins), ("mike_hair", rambut)):
    for slot in bpy.data.objects[nama].material_slots:
        slot.material = mat

mw = rig.matrix_world
pb_ik = rig.pose.bones["c_hand_ik.r"]
pb_ik["auto_stretch"] = 0.0  # lengan tidak boleh memanjang seperti karet


def titik(n):
    return mw @ rig.pose.bones[n].head


# kerangka tangan saat diam: F = arah jari, T = arah jempol (kelingking->telunjuk)
F0 = (titik("c_middle1.r") - titik("c_hand_ik.r")).normalized()
T0 = titik("c_index1.r") - titik("c_pinky1.r")
T0 = (T0 - T0.dot(F0) * F0).normalized()
B0 = Matrix((T0, F0, T0.cross(F0))).transposed()
R0 = (mw @ pb_ik.matrix).to_3x3()


def pose_tangan(f, wrist, jari, telapak):
    """Kunci pergelangan di `wrist`, jari menunjuk `jari`, telapak menghadap `telapak` (vektor dunia)."""
    F = Vector(jari).normalized()
    N = -Vector(telapak)  # sumbu N di B0 menunjuk punggung tangan (dicek dari render)
    N = (N - N.dot(F) * F).normalized()
    B = Matrix((F.cross(N), F, N)).transposed()
    pegangan.matrix_world = Matrix.Translation(wrist) @ (B @ B0.transposed() @ R0).to_4x4()
    vl.update()
    key(pegangan, f, "location", "rotation_euler")
    return Vector(wrist), F, -N, F.cross(-N)  # pergelangan, jari, telapak, arah jempol


pegangan = empty("pegangan")
pb_ik.constraints.new("COPY_TRANSFORMS").target = pegangan
# siku kanan ke luar-belakang-bawah; tangan kiri diam di meja
rig.pose.bones["c_arms_pole.r"].constraints.new("COPY_LOCATION").target = empty("siku", BAHU + Vector((-0.35, 0.4, -0.5)))
rig.pose.bones["c_arms_pole.l"].constraints.new("COPY_LOCATION").target = empty("siku_l", BAHU + Vector((0.8, 0.4, -0.5)))
rig.pose.bones["c_hand_ik.l"].constraints.new("COPY_LOCATION").target = empty("tangan_l", (1.45, 0.7, MEJA_Z + 0.03))

# tangan kanan seperti orang sungguhan: diam di meja -> melayang di atas HP -> menjepit sisi HP
# (telapak di atas, jari ke kiri Mike) -> angkat -> putar pergelangan sampai layar menghadap mata.
for f in (1, 74):
    pose_tangan(f, (0.9, 0.7, MEJA_Z + 0.03), (0.15, -1, 0), (0, 0, -1))
R_hp = Matrix.Rotation(HP_PUTAR, 4, "Z")
X_hp, Y_hp = (R_hp @ Vector((1, 0, 0, 0))).xyz, (R_hp @ Vector((0, 1, 0, 0))).xyz
C = HP_POS + Vector((0, 0, tebal_setengah))
m_hp_meja = Matrix.Translation(C) @ R_hp
jepit = C + X_hp * 0.045 - Y_hp * 0.015 + Vector((0, 0, 0.032))  # pergelangan di sisi kanan HP
pose_tangan(90, jepit + Vector((0, 0.04, 0.07)), -X_hp, (0, 0, -1))
pose_tangan(100, jepit, -X_hp, (0, 0, -1))
m_jepit = pegangan.matrix_world.copy()
rel = m_jepit.inverted() @ m_hp_meja  # posisi HP terhadap tangan selama digenggam
pegangan.matrix_world = Matrix.Translation((0, 0.03, 0.12)) @ m_jepit
key(pegangan, 112, "location", "rotation_euler")


def tengah_mata():
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [o.evaluated_get(dg).matrix_world @ Vector(c) for n in ("mike_eye_ball.l", "mike_eye_ball.r")
           for o in [bpy.data.objects[n]] for c in o.bound_box]
    return sum(pts, Vector()) / len(pts)


mata = tengah_mata()
P = mata + Vector((-0.05, -0.3, -0.2))  # HP di depan dada-wajah
Z = (mata - P).normalized()  # layar menghadap mata
Y = (Vector((0, 0, 1)) - Vector((0, 0, 1)).dot(Z) * Z).normalized()  # ujung atas HP ke atas
# pegangan akhir: telapak di belakang HP (menghadap mata), jari ke kiri Mike, HP tegak searah jempol
F_akhir = Vector((1, 0, 0))
W, F, N, T = pose_tangan(134, P - F_akhir * 0.055 - Z * 0.016, F_akhir, Z)
m_tahan = Matrix.Translation(W + F * 0.055 + N * 0.016) @ Matrix((T.cross(N), T, N)).transposed().to_4x4()
rel_tahan = pegangan.matrix_world.inverted() @ m_tahan

JARI = ("index", "middle", "ring", "pinky")
for f, tekuk, tekuk_jempol in ((74, 10, 5), (90, 4, 0), (100, 45, 30), (114, 45, 30), (126, 50, 10)):
    for j in JARI:
        for i in (1, 2, 3):
            pb = rig.pose.bones[f"c_{j}{i}.r"]
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (math.radians(tekuk * (1 if i == 1 else 1.3)), 0, 0)
            key(pb, f, "rotation_euler")
    for i in (1, 2, 3):
        pb = rig.pose.bones[f"c_thumb{i}.r"]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (math.radians(tekuk_jempol), 0, 0)
        key(pb, f, "rotation_euler")

# HP ikut tangan mulai frame 100 (saat dijepit, posisinya sama persis dengan di meja: tidak meloncat)
hp_di_tangan = empty("hp_di_tangan", parent=pegangan)
hp_di_tangan.matrix_basis = rel
hp_c = hp.constraints.new("COPY_TRANSFORMS")
hp_c.target = hp_di_tangan
hp_c.influence = 0
hp_c.keyframe_insert("influence", frame=100)
hp_c.influence = 1
hp_c.keyframe_insert("influence", frame=101)
# ganti pegangan sambil memutar pergelangan (114-126): dari dijepit di atas layar -> bertumpu di telapak
hp_tahan = empty("hp_tahan", parent=pegangan)
hp_tahan.matrix_basis = rel_tahan
hp_c2 = hp.constraints.new("COPY_TRANSFORMS")
hp_c2.target = hp_tahan
hp_c2.influence = 0
hp_c2.keyframe_insert("influence", frame=114)
hp_c2.influence = 1
hp_c2.keyframe_insert("influence", frame=126)

# --- kamera belakang-kanan Mike, agak jauh + lensa panjang: kepala & lengan di samping garis pandang ---
bpy.ops.object.camera_add(location=(0.42, 1.05, 1.5))
cam = bpy.context.object
cam.data.lens = 55
cam.data.clip_start = 0.02
sc.camera = cam
key(cam, 100, "location")
cam.location = (0.42, 1.05, 1.6)
key(cam, 134, "location")
fokus = empty("fokus")
fokus.constraints.new("COPY_LOCATION").target = hp
c = cam.constraints.new("TRACK_TO")
c.target, c.track_axis, c.up_axis = fokus, "TRACK_NEGATIVE_Z", "UP_Y"

# --- render ---
sc.frame_start, sc.frame_end = 1, FRAMES
sc.render.fps = FPS
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try:
        sc.render.engine = eng
        break
    except TypeError:
        pass
sc.render.resolution_x, sc.render.resolution_y = 640, 360  # 1/3 dari 1080p: pixel terasa, detail tetap terbaca
sc.render.resolution_percentage = 100
sc.render.filter_size = 0.3  # tepi tajam, tidak blur sebelum diperbesar
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = OUT

if "cari" in ARGS:  # debug: benda apa di piksel (x, y) render? -- <out> <frame> cari <x> <y>
    i = ARGS.index("cari")
    px, py = float(ARGS[i + 1]) / 640, 1 - float(ARGS[i + 2]) / 360
    sc.frame_set(SATU_FRAME or 1)
    vl.update()
    fr = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]  # kanan-atas, kanan-bawah, kiri-bawah, kiri-atas
    titik_layar = fr[2] + (fr[1] - fr[2]) * px + (fr[3] - fr[2]) * py
    asal = cam.matrix_world.translation
    hit, loc, _, _, obj, _ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), asal, (titik_layar - asal).normalized())
    print("KENA", hit, obj.name if obj else None, tuple(round(v, 3) for v in loc), obj.dimensions[:] if obj else None)
    sys.exit(0)
if "luar" in ARGS:  # debug: lihat seluruh susunan dari samping
    cam.constraints.clear()
    cam.location = (3.2, 2.6, 2.2)
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = empty("t2", (0.9, 0.6, 0.9)), "TRACK_NEGATIVE_Z", "UP_Y"
    cam.data.lens = 24
if FRAME_UJI:
    for f in FRAME_UJI:
        sc.frame_set(f)
        sc.render.filepath = f"{OUT}{f:04d}.png"
        bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
