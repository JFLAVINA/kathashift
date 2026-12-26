"""Render a textured, illustrated environment in Blender background mode."""
import argparse
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument("--setting", choices=["coast", "street", "forest", "room", "space"], required=True)
parser.add_argument("--output", required=True)
parser.add_argument("--seed", type=int, default=1)
parser.add_argument("--save-blend", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
rng = random.Random(args.seed)
out = Path(args.output).resolve()
out.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
try:
    scene.render.engine = "BLENDER_EEVEE"
except TypeError:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x, scene.render.resolution_y = 720, 1280
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(out)
scene.view_settings.view_transform = "AgX"
world = bpy.data.worlds.new("Atmosphere")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (.16, .24, .32, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = .55
wn, wl = world.node_tree.nodes, world.node_tree.links
coord = wn.new("ShaderNodeTexCoord")
sep = wn.new("ShaderNodeSeparateXYZ")
wl.new(coord.outputs["Normal"], sep.inputs[0])
sky_ramp = wn.new("ShaderNodeValToRGB")
sky_ramp.color_ramp.elements[0].position = 0
sky_ramp.color_ramp.elements[0].color = (.44, .54, .60, 1)
sky_ramp.color_ramp.elements[1].position = .75
sky_ramp.color_ramp.elements[1].color = (.065, .18, .30, 1)
wl.new(sep.outputs["Z"], sky_ramp.inputs[0])
wl.new(sky_ramp.outputs["Color"], wn["Background"].inputs["Color"])


def material(name, color, rough=.7, texture=True, emission=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    n, links = m.node_tree.nodes, m.node_tree.links
    p = n.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    if emission:
        p.inputs["Emission Color"].default_value = (*color, 1)
        p.inputs["Emission Strength"].default_value = emission
    if texture:
        noise = n.new("ShaderNodeTexNoise")
        position = n.new("ShaderNodeNewGeometry")
        links.new(position.outputs["Position"], noise.inputs["Vector"])
        noise.inputs["Scale"].default_value = 2.8
        noise.inputs["Detail"].default_value = 5
        ramp = n.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*(v * .55 for v in color), 1)
        ramp.color_ramp.elements[1].color = (*(min(1, v * 1.3) for v in color), 1)
        links.new(noise.outputs["Fac"], ramp.inputs[0])
        links.new(ramp.outputs["Color"], p.inputs["Base Color"])
        bump = n.new("ShaderNodeBump")
        fine = n.new("ShaderNodeTexNoise")
        fine.inputs["Scale"].default_value = 32
        fine.inputs["Detail"].default_value = 3
        links.new(position.outputs["Position"], fine.inputs["Vector"])
        bump.inputs["Strength"].default_value = .28
        bump.inputs["Distance"].default_value = .045
        links.new(fine.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


earth = material("Earth", (.22, .15, .09))
stone = material("Stone", (.20, .24, .24))
wood = material("Weathered wood", (.20, .095, .045))
leaf = material("Foliage", (.055, .19, .09))
water = material("Sea", (.025, .21, .27), .22)
gold = material("Warm windows", (.95, .48, .13), .4, False, 2.5)
metal = material("Metal", (.055, .08, .11), .32)
sky = material("Distant atmosphere", (.16, .32, .40))


def cube(name, loc, size, mat, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Soft edges", "BEVEL")
        mod.width, mod.segments = bevel, 2
        obj.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return obj


def blob(name, loc, scale, mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=loc)
    obj = bpy.context.object
    obj.name, obj.scale = name, scale
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def tree(x, y, z=0):
    h = rng.uniform(1.6, 2.7)
    cube("Trunk", (x, y, z + h / 2), (.18, .18, h), wood)
    for dx, dy, dz in ((0, 0, .15), (.42, .1, -.2), (-.4, .12, -.15)):
        blob("Canopy", (x + dx, y + dy, z + h + dz), (.72, .68, .9), leaf)
    for i in range(5):
        angle = i * math.tau / 5
        blob("Leaf cluster", (x + math.cos(angle) * .6, y + math.sin(angle) * .55, z + h),
             (.37, .39, .46), leaf)


def house(x, y):
    h = rng.uniform(1.8, 2.6)
    cube("Timber building", (x, y, h / 2), (2.1, 2.0, h), wood, .06)
    cube("Roof", (x, y, h + .10), (2.5, 2.4, .25), metal, .07)
    for dx in (-.55, .55):
        cube("Lit window", (x + dx, y - 1.015, h * .62), (.47, .035, .58), gold, .02)
        cube("Window sill", (x + dx, y - 1.05, h * .62 - .31), (.56, .10, .07), wood)


if args.setting == "coast":
    cube("Ocean", (0, 10, -.24), (80, 65, .25), water)
    cube("Shore", (0, -4, -.13), (35, 8, .24), earth, .06)
    for _ in range(22):
        x, y = rng.uniform(-11, 11), rng.uniform(-5, 0)
        blob("Shore rock", (x, y, .04), (rng.uniform(.12, .5), .33, .22), stone)
    for i in range(13):
        blob("Distant island", (rng.uniform(-20, 20), rng.uniform(13, 25), -.1),
             (rng.uniform(2, 5), rng.uniform(2, 4), rng.uniform(1, 5)), leaf)
    for x in (-7, -5, 5, 7):
        tree(x, -1.6)
elif args.setting == "street":
    cube("Street", (0, 5, -.16), (40, 40, .3), stone)
    for side in (-1, 1):
        for i in range(5):
            house(side * (2.3 + rng.random() * .3), i * 3.0 + 1)
    for i in range(8):
        cube("Paving seam", (0, i * 1.4, .005), (3.1, .025, .012), metal)
elif args.setting == "forest":
    cube("Forest floor", (0, 5, -.16), (40, 40, .3), earth)
    cube("Worn trail", (0, 5, .005), (1.8, 24, .035), material("Trail", (.28, .19, .10)))
    for _ in range(42):
        x, y = rng.uniform(-12, 12), rng.uniform(-1, 23)
        if abs(x) > 1.3:
            tree(x, y)
    for _ in range(25):
        blob("Mossy stone", (rng.uniform(-6, 6), rng.uniform(-1, 15), .04), (.26, .31, .20), stone)
    for _ in range(100):
        x, y = rng.uniform(-7, 7), rng.uniform(-1, 18)
        if abs(x) > 1.1:
            blob("Undergrowth", (x, y, .08), (.15, .20, rng.uniform(.10, .28)), leaf)
elif args.setting == "room":
    cube("Floor", (0, 3, -.12), (25, 30, .24), wood)
    cube("Back wall", (0, 9, 3), (22, .3, 6), stone)
    for side in (-1, 1):
        cube("Side wall", (side * 7, 2, 3), (.3, 18, 6), stone)
        for y in (2, 5, 8):
            cube("Shelf", (side * 4.4, y, 1.4), (1.1, 2.3, 2.8), wood, .04)
    cube("Display table", (0, 5, .7), (2, 1.2, 1.4), wood, .08)
    cube("Window", (0, 8.8, 3.1), (2.4, .05, 1.6), gold, .04)
else:
    cube("Deck", (0, 5, -.18), (15, 25, .35), metal)
    for y in range(-2, 16, 2):
        for side in (-1, 1):
            cube("Wall rib", (side * 4, y, 2), (.3, .35, 4), stone, .04)
            cube("Status light", (side * 3.8, y, 2), (.08, .22, .8), gold, .02)
    cube("Hatch", (0, 12, 2), (6, .3, 4), stone, .1)
    cube("Hatch light", (0, 11.8, 2.1), (4.8, .05, .12), gold)


def light(name, loc, color, energy, size):
    data = bpy.data.lights.new(name, "AREA")
    data.color, data.energy, data.shape, data.size = color, energy, "DISK", size
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector((0, 3, 0)) - obj.location).to_track_quat("-Z", "Y").to_euler()


light("Warm key", (-4, -1, 9), (1, .72, .43), 1600, 7)
light("Cool rim", (4, 7, 7), (.34, .65, 1), 1100, 5)
camera_data = bpy.data.cameras.new("Camera")
camera = bpy.data.objects.new("Camera", camera_data)
scene.collection.objects.link(camera)
camera.location = (3.2, -8.5, 5.2)
camera.rotation_euler = (Vector((0, 3.5, 1.0)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera_data.lens = 38
scene.camera = camera
if args.save_blend:
    bpy.ops.wm.save_as_mainfile(filepath=str(out.with_suffix(".blend")))
bpy.ops.render.render(write_still=True)
