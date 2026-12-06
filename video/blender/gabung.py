"""Gabung frame PNG 640x360 jadi MP4 1920x1080, diperbesar tanpa dihaluskan (piksel tetap tajam).

  blender -b -P gabung.py -- <folder_frame> <file_mp4>
"""
import os
import sys

import bpy

src, dst = sys.argv[sys.argv.index("--") + 1:][:2]
files = sorted(f for f in os.listdir(src) if f.endswith(".png"))

sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
sc.render.fps = 24
sc.frame_start, sc.frame_end = 1, len(files)
ed = sc.sequence_editor_create()
strips = ed.strips if hasattr(ed, "strips") else ed.sequences  # 5.x: strips, 4.x: sequences
s = strips.new_image("frame", os.path.join(src, files[0]), 1, 1)
for f in files[1:]:
    s.elements.append(f)
s.frame_final_duration = len(files)
s.transform.filter = "NEAREST"  # strip otomatis di-fit ke 1920x1080; nearest = piksel tetap tajam
r = sc.render
if hasattr(r.image_settings, "media_type"):  # Blender 5.x memisahkan video dari format gambar
    r.image_settings.media_type = "VIDEO"
r.image_settings.file_format = "FFMPEG"
r.ffmpeg.format, r.ffmpeg.codec = "MPEG4", "H264"
r.ffmpeg.constant_rate_factor = "HIGH"
r.filepath = dst
bpy.ops.render.render(animation=True)
