from matplotlib.font_manager import findfont
from PIL import Image, ImageDraw, ImageFont
import pyvista as pv

from .report import size, rows, distribution


def render(r, mesh, target):
    bg, muted, white = "#101925", "#96aabe", "#eef6ff"
    colors = dict(PASS="#5ae2bd", WARN="#ffc56c", FAIL="#ff847b")
    canvas = Image.new("RGB", (1600, 900), bg)
    if mesh.exists():
        scene = pv.Plotter(off_screen=True, window_size=(980, 660))
        scene.set_background(bg)
        scene.add_mesh(pv.read(mesh), color="#8bc8e6", smooth_shading=True,
                       split_sharp_edges=True, specular=.24, ambient=.23)
        scene.camera_position = (1, -1.45, 1.25)
        scene.enable_parallel_projection()
        scene.reset_camera()
        scene.camera.zoom(1.14)
        canvas.paste(Image.fromarray(scene.screenshot()), (0, 155))
        scene.close()
    draw = ImageDraw.Draw(canvas)

    def label(x, y, text, pixels=22, color=white, bold=False):
        font = ImageFont.truetype(findfont("DejaVu Sans:weight=bold" if bold else "DejaVu Sans"), pixels)
        draw.text((x, y), text, font=font, fill=color)

    draw.rectangle((980, 0, 1600, 900), "#192636")
    label(50, 42, "STEP   /   MANUFACTURABILITY REVIEW", 20, colors["PASS"], True)
    label(50, 87, r["file"][:37], 35, bold=True)
    label(50, 830, f"{r['material'].upper()}    /    {r['mass_kg']:.6f} kg    /    {r.get('volume_mm3',0):,.1f} mm³", 24)
    label(1030, 42, "DFM SUMMARY", 26, bold=True)
    label(1440, 40, r["verdict"], 29, colors[r["verdict"]], True)
    for i, (title, dims) in enumerate([("ENVELOPE", r.get("bbox_mm", [])), ("RAW STOCK", r["stock_mm"])]):
        label(1030, 110+i*79, title+"   /   mm", 17, muted)
        label(1030, 135+i*79, size(dims), 25)
    for i, ((name, status), detail) in enumerate(zip(r["checks"].items(), rows(r))):
        y = 276+i*91
        draw.line((1030,y,1550,y), "#334557")
        label(1030,y+12,name,22,bold=True)
        label(1460,y+12,status,21,colors[status],True)
        label(1030,y+47,detail,18,muted)
    label(1030,745,"WALL   /   MIN · P10 · MEDIAN · P90 · MAX   (mm)",17,muted)
    label(1030,781,distribution(r),22,bold=True)
    label(1030,837,"Sampled geometry   /   Verify local features",18,muted)
    canvas.save(target)
