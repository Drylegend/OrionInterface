"""
Orion Orb - Deep-space scene generator for Blender (bpy).
This script builds the 3D scene structure, materials, and animations.
The user renders manually with F12 in the Blender UI.
"""

import bpy
import bmesh
import math
import os
import random
from mathutils import Matrix

# ---------------------------------------------------------------------------
# 0. Resolve paths relative to this script
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(bpy.data.filepath or __file__))
REF_IMAGE_PATH = os.path.join(SCRIPT_DIR, "image.png")

# ---------------------------------------------------------------------------
# 1. Scene cleanup
# ---------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------------------------------------------------------------------
# 2. World background - pure deep black-navy
# ---------------------------------------------------------------------------
scene.world = bpy.data.worlds.new("World")
scene.world.use_nodes = True

world_tree = scene.world.node_tree
for node in world_tree.nodes:
    world_tree.nodes.remove(node)

bg_node = world_tree.nodes.new("ShaderNodeBackground")
bg_node.inputs["Color"].default_value = (0.002, 0.001, 0.01, 1.0)
bg_node.inputs["Strength"].default_value = 1.0
output_node = world_tree.nodes.new("ShaderNodeOutputWorld")
world_tree.links.new(bg_node.outputs["Background"], output_node.inputs["Surface"])

# ---------------------------------------------------------------------------
# Helper functions for Bmesh data-level object creation (no ops)
# ---------------------------------------------------------------------------

def create_cube_mesh(name, size=1.0):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=size)
    bm.to_mesh(mesh)
    bm.free()
    return mesh

def create_cylinder_mesh(name, radius=1.0, depth=2.0, vertices=32):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=vertices, radius1=radius, radius2=radius, depth=depth)
    bm.to_mesh(mesh)
    bm.free()
    return mesh

def create_sphere_mesh(name, radius=1.0, segments=32, ring_count=16):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=ring_count, radius=radius)
    bm.to_mesh(mesh)
    bm.free()
    return mesh

def create_icosphere_mesh(name, radius=1.0, subdivisions=2):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius)
    bm.to_mesh(mesh)
    bm.free()
    return mesh

def create_torus_safe(name, major_radius=1.0, minor_radius=0.1):
    curve_data = bpy.data.curves.new(name, type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.fill_mode = 'FULL'
    curve_data.bevel_depth = minor_radius
    curve_data.bevel_resolution = 4
    
    spline = curve_data.splines.new('BEZIER')
    spline.use_cyclic_u = True
    spline.bezier_points.add(3)
    
    r = major_radius
    h = r * 0.5522847
    
    coords = [
        (r, 0, 0),
        (0, r, 0),
        (-r, 0, 0),
        (0, -r, 0)
    ]
    handles_left = [
        (r, -h, 0),
        (h, r, 0),
        (-r, h, 0),
        (-h, -r, 0)
    ]
    handles_right = [
        (r, h, 0),
        (-h, r, 0),
        (-r, -h, 0),
        (h, -r, 0)
    ]
    
    for i in range(4):
        bp = spline.bezier_points[i]
        bp.co = coords[i]
        bp.handle_left = handles_left[i]
        bp.handle_right = handles_right[i]
        bp.handle_left_type = 'FREE'
        bp.handle_right_type = 'FREE'
        
    obj = bpy.data.objects.new(name, curve_data)
    return obj

def create_bezier_circle(name, radius=1.0, bevel_depth=0.1, bevel_resolution=3):
    curve_data = bpy.data.curves.new(name, type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.fill_mode = 'FULL'
    curve_data.bevel_depth = bevel_depth
    curve_data.bevel_resolution = bevel_resolution
    
    spline = curve_data.splines.new('BEZIER')
    spline.use_cyclic_u = True
    spline.bezier_points.add(3)
    
    r = radius
    h = r * 0.5522847
    
    coords = [
        (r, 0, 0),
        (0, r, 0),
        (-r, 0, 0),
        (0, -r, 0)
    ]
    handles_left = [
        (r, -h, 0),
        (h, r, 0),
        (-r, h, 0),
        (-h, -r, 0)
    ]
    handles_right = [
        (r, h, 0),
        (-h, r, 0),
        (-r, -h, 0),
        (h, -r, 0)
    ]
    
    for i in range(4):
        bp = spline.bezier_points[i]
        bp.co = coords[i]
        bp.handle_left = handles_left[i]
        bp.handle_right = handles_right[i]
        bp.handle_left_type = 'FREE'
        bp.handle_right_type = 'FREE'
        
    obj = bpy.data.objects.new(name, curve_data)
    return obj

def make_emission_mat(name, color, strength=1.0, use_transparency=False, mix_factor=0.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (*color[:3], 1.0)
    emission.inputs["Strength"].default_value = strength

    output = nodes.new("ShaderNodeOutputMaterial")

    if use_transparency:
        transparent = nodes.new("ShaderNodeBsdfTransparent")
        mix = nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = mix_factor
        links.new(transparent.outputs["BSDF"], mix.inputs[1])
        links.new(emission.outputs["Emission"], mix.inputs[2])
        links.new(mix.outputs["Shader"], output.inputs["Surface"])
        try:
            mat.blend_method = 'BLEND'
            mat.shadow_method = 'NONE'
        except AttributeError:
            pass
    else:
        links.new(emission.outputs["Emission"], output.inputs["Surface"])

    return mat

def make_volume_mat(name, color, density=0.02):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    scatter = nodes.new("ShaderNodeVolumeScatter")
    scatter.inputs["Color"].default_value = (*color[:3], 1.0)
    scatter.inputs["Density"].default_value = density
    scatter.inputs["Anisotropy"].default_value = 0.3

    output = nodes.new("ShaderNodeOutputMaterial")
    links.new(scatter.outputs["Volume"], output.inputs["Volume"])
    return mat

def lerp_color(c1, c2, t):
    return (
        c1[0] + (c2[0] - c1[0]) * t,
        c1[1] + (c2[1] - c1[1]) * t,
        c1[2] + (c2[2] - c1[2]) * t,
    )

# ---------------------------------------------------------------------------
# 3. Central glowing core sphere - orange-gold (pulsing)
# ---------------------------------------------------------------------------
core_mesh = create_sphere_mesh("CoreMesh", radius=0.45, segments=64, ring_count=32)
core = bpy.data.objects.new("Core_Glow", core_mesh)
core.location = (0, 0, 0)
scene.collection.objects.link(core)

core_mat = bpy.data.materials.new("Core_Emission")
core_mat.use_nodes = True
nodes = core_mat.node_tree.nodes
links = core_mat.node_tree.links
nodes.clear()

tex_coord = nodes.new("ShaderNodeTexCoord")
mapping = nodes.new("ShaderNodeMapping")
gradient = nodes.new("ShaderNodeTexGradient")
gradient.gradient_type = 'SPHERICAL'

color_ramp = nodes.new("ShaderNodeValToRGB")
color_ramp.color_ramp.elements[0].position = 0.0
color_ramp.color_ramp.elements[0].color = (1.0, 0.6, 0.08, 1.0)   # orange-gold center
color_ramp.color_ramp.elements[1].position = 1.0
color_ramp.color_ramp.elements[1].color = (1.0, 0.75, 0.3, 1.0)    # edge

emission = nodes.new("ShaderNodeEmission")
emission.name = "CoreEmission"
emission.inputs["Strength"].default_value = 25.0

output = nodes.new("ShaderNodeOutputMaterial")

links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
links.new(mapping.outputs["Vector"], gradient.inputs["Vector"])
links.new(gradient.outputs["Color"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], emission.inputs["Color"])
links.new(emission.outputs["Emission"], output.inputs["Surface"])

core.data.materials.append(core_mat)

# Animate emission strength of core sphere: oscillates 15 to 25 with sine
for f in range(1, 122):
    val = 20.0 + 5.0 * math.sin((f - 1) / 120.0 * 2 * math.pi)
    emission.inputs["Strength"].default_value = val
    emission.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)

# Halo Sphere
halo_mesh = create_sphere_mesh("HaloMesh", radius=0.8, segments=32, ring_count=16)
halo = bpy.data.objects.new("Core_Halo", halo_mesh)
halo.location = (0, 0, 0)
scene.collection.objects.link(halo)

halo_mat = make_emission_mat("Halo_Emission",
                             color=(1.0, 0.6, 0.08),
                             strength=6.0,
                             use_transparency=True)
halo.data.materials.append(halo_mat)

# ---------------------------------------------------------------------------
# 4. CRITICAL: 3D Spherical Dot rings wrapping around a sphere (fingerprint wave)
# ---------------------------------------------------------------------------
random.seed(42)

COLOR_EQUATOR = (0.9, 0.3, 0.1)    # orange
COLOR_POLES = (0.4, 0.02, 0.15)    # dark pink
NUM_RINGS = 20
DOTS_PER_RING = 120

dot_collection = bpy.data.collections.new("DotRings")
scene.collection.children.link(dot_collection)

# Pre-create one material per ring
ring_materials = []
for ring_index in range(NUM_RINGS):
    phi = (ring_index / 19.0) * math.pi
    # Interpolation factor: 0.0 at equator (phi = pi/2), 1.0 at poles (phi = 0, pi)
    t = abs(phi - math.pi / 2.0) / (math.pi / 2.0)
    ring_color = lerp_color(COLOR_EQUATOR, COLOR_POLES, t)
    mat = make_emission_mat(f"DotRing_{ring_index}", color=ring_color, strength=5.0)
    ring_materials.append(mat)

# Shared dot mesh (icosphere r=0.028)
dot_mesh_original = create_icosphere_mesh("DotMeshOriginal", radius=0.028, subdivisions=2)

# Template object placed far off screen
dot_template = bpy.data.objects.new("DotTemplate", dot_mesh_original)
dot_template.location = (999, 999, 999)
dot_template.hide_render = True
dot_template.hide_viewport = True
scene.collection.objects.link(dot_template)

# Create per-ring mesh copies
ring_meshes = []
for ring_index in range(NUM_RINGS):
    mesh_copy = dot_mesh_original.copy()
    mesh_copy.materials.clear()
    mesh_copy.materials.append(ring_materials[ring_index])
    ring_meshes.append(mesh_copy)

# Dot Rings Parent Empty
dot_rings_empty = bpy.data.objects.new("DotRingsParent", None)
dot_rings_empty.location = (0, 0, 0)
dot_collection.objects.link(dot_rings_empty)

# Generate dots on a 3D sphere using spherical coordinates
for ring_index in range(NUM_RINGS):
    phi = (ring_index / 19.0) * math.pi

    for dot_index in range(DOTS_PER_RING):
        theta = (dot_index / 120.0) * 2 * math.pi

        # Wave and positions calculations from user formula
        r_mod = 2.8 + math.sin(theta * 5.0 + phi * 3.0) * 0.08
        x = math.sin(phi) * math.cos(theta) * r_mod
        y = math.sin(phi) * math.sin(theta) * r_mod
        z = math.cos(phi) * 2.8 + math.sin(theta * 6.0 + ring_index * 0.5) * 0.12

        dot = bpy.data.objects.new(f"D{ring_index}_{dot_index}", ring_meshes[ring_index])
        dot.location = (x, y, z)

        s = random.uniform(0.8, 1.2)
        dot.scale = (s, s, s)

        dot_collection.objects.link(dot)
        dot.parent = dot_rings_empty
        dot.matrix_parent_inverse = Matrix()

# Animate Z rotation: 0 degrees at frame 1, 360 degrees at frame 120
dot_rings_empty.rotation_mode = 'XYZ'
dot_rings_empty.rotation_euler[2] = 0.0
dot_rings_empty.keyframe_insert(data_path="rotation_euler", index=2, frame=1)

dot_rings_empty.rotation_euler[2] = math.radians(360)
dot_rings_empty.keyframe_insert(data_path="rotation_euler", index=2, frame=120)

# Set linear interpolation for smooth loops
if dot_rings_empty.animation_data and dot_rings_empty.animation_data.action:
    action = dot_rings_empty.animation_data.action
    try:
        fcurve = action.fcurve_ensure_for_datablock(datablock=dot_rings_empty, data_path="rotation_euler", index=2)
        for kp in fcurve.keyframe_points:
            kp.interpolation = 'LINEAR'
    except AttributeError:
        for fcurve in action.fcurves:
            if fcurve.data_path == "rotation_euler" and fcurve.array_index == 2:
                for kp in fcurve.keyframe_points:
                    kp.interpolation = 'LINEAR'

print(f"[Orion Orb] Created 3D Sphere dot system: 2400 dots")

# ---------------------------------------------------------------------------
# 5. Orbital bezier curves - 4 thin paths
# ---------------------------------------------------------------------------
orbital_collection = bpy.data.collections.new("OrbitalCurves")
scene.collection.children.link(orbital_collection)

# Two white-blue (strength 8), two purple (strength 6)
COLOR_WHITE_BLUE = (0.8, 0.85, 1.0)
COLOR_PURPLE = (0.6, 0.3, 1.0)

ORBITAL_CONFIGS = [
    # (radius, tilt_x, tilt_y, tilt_z, color, strength)
    (4.2, 15,  0,  0, COLOR_WHITE_BLUE, 8.0),
    (4.5,  0, 45,  0, COLOR_PURPLE,     6.0),
    (4.8,  0,  0, 75, COLOR_WHITE_BLUE, 8.0),
    (5.0, 105, 0,  0, COLOR_PURPLE,     6.0),
]

for idx, (radius, tilt_x, tilt_y, tilt_z, color, strength) in enumerate(ORBITAL_CONFIGS):
    mat = make_emission_mat(f"OrbitMat_{idx}", color=color, strength=strength, use_transparency=True)
    
    curve_data = bpy.data.curves.new(f"Orbital_{idx}", type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.fill_mode = 'FULL'
    curve_data.bevel_depth = 0.018
    curve_data.bevel_resolution = 3

    spline = curve_data.splines.new('BEZIER')
    num_points = 24
    spline.bezier_points.add(num_points - 1)
    spline.use_cyclic_u = True

    eccentricity = random.uniform(0.88, 1.0)

    for p in range(num_points):
        a = (2 * math.pi / num_points) * p
        rx = radius
        ry = radius * eccentricity
        px = rx * math.cos(a)
        py = ry * math.sin(a)
        pz = 0.2 * math.sin(2 * a)

        bp = spline.bezier_points[p]
        bp.co = (px, py, pz)
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'

    curve_obj = bpy.data.objects.new(f"Orbital_{idx}", curve_data)
    curve_obj.rotation_euler = (
        math.radians(tilt_x),
        math.radians(tilt_y),
        math.radians(tilt_z),
    )

    curve_data.materials.append(mat)
    orbital_collection.objects.link(curve_obj)

    # Animate orbital curves rotation at different speeds
    speeds = [1.0, -1.0, 2.0, -2.0]
    speed = speeds[idx]

    curve_obj.rotation_mode = 'XYZ'
    
    # Frame 1: initial rotation
    curve_obj.rotation_euler[2] = math.radians(tilt_z)
    curve_obj.keyframe_insert(data_path="rotation_euler", index=2, frame=1)

    # Frame 121: initial rotation + speed * 2 * pi (seamless loop)
    curve_obj.rotation_euler[2] = math.radians(tilt_z) + speed * 2 * math.pi
    curve_obj.keyframe_insert(data_path="rotation_euler", index=2, frame=121)

    # Set linear interpolation for smooth looping
    if curve_obj.animation_data and curve_obj.animation_data.action:
        action = curve_obj.animation_data.action
        try:
            fcurve = action.fcurve_ensure_for_datablock(datablock=curve_obj, data_path="rotation_euler", index=2)
            for kp in fcurve.keyframe_points:
                kp.interpolation = 'LINEAR'
        except AttributeError:
            for fcurve in action.fcurves:
                if fcurve.data_path == "rotation_euler" and fcurve.array_index == 2:
                    for kp in fcurve.keyframe_points:
                        kp.interpolation = 'LINEAR'

# ---------------------------------------------------------------------------
# 5b. Containment Field Structure
# ---------------------------------------------------------------------------
containment_collection = bpy.data.collections.new("ContainmentField")
scene.collection.children.link(containment_collection)

# 1. First set of 4 large sweeping arc curves (thick & semi-transparent)
thick_rotations = [
    (1.2, 0.0, 0.3),
    (0.4, 0.8, 1.1),
    (0.2, 1.4, 0.5),
    (1.0, 0.3, 1.8)
]
thick_radii = [4.5, 4.8, 5.2, 5.5]
thick_mat = make_emission_mat("Containment_Thick_Mat", color=(0.5, 0.2, 0.9), strength=3.0, use_transparency=True, mix_factor=0.35)

for idx, rot in enumerate(thick_rotations):
    curve_obj = create_bezier_circle(f"Containment_Thick_{idx}", radius=thick_radii[idx], bevel_depth=0.04, bevel_resolution=8)
    curve_obj.rotation_euler = rot
    curve_obj.data.materials.append(thick_mat)
    containment_collection.objects.link(curve_obj)

# 2. Second set of 3 thinner curves
thin_rotations = [
    (1.2, 0.0, 0.3),
    (0.4, 0.8, 1.1),
    (1.0, 0.3, 1.8)
]
thin_radii = [4.0, 5.0, 6.0]
thin_mat = make_emission_mat("Containment_Thin_Mat", color=(0.8, 0.5, 1.0), strength=5.0, use_transparency=True, mix_factor=0.2)

for idx, rot in enumerate(thin_rotations):
    curve_obj = create_bezier_circle(f"Containment_Thin_{idx}", radius=thin_radii[idx], bevel_depth=0.012, bevel_resolution=8)
    curve_obj.rotation_euler = rot
    curve_obj.data.materials.append(thin_mat)
    containment_collection.objects.link(curve_obj)

# 3. Containment volume scatter sphere
containment_vol_mesh = create_sphere_mesh("ContainmentVolMesh", radius=5.5, segments=32, ring_count=16)
containment_vol = bpy.data.objects.new("Containment_Volume", containment_vol_mesh)
containment_vol.location = (0, 0, 0)
containment_collection.objects.link(containment_vol)

containment_vol_mat = make_volume_mat("Containment_Volume_Mat", color=(0.3, 0.1, 0.6), density=0.015)
containment_vol.data.materials.append(containment_vol_mat)

# ---------------------------------------------------------------------------
# 6. Volumetric atmospheric haze - r=12 sphere
# ---------------------------------------------------------------------------
vol_mesh = create_sphere_mesh("VolumetricMesh", radius=12.0, segments=32, ring_count=16)
vol_sphere = bpy.data.objects.new("Volumetric_Haze", vol_mesh)
vol_sphere.location = (0, 0, 0)
scene.collection.objects.link(vol_sphere)

vol_mat = make_volume_mat("Purple_Haze",
                          color=(0.15, 0.05, 0.3),
                          density=0.008)
vol_sphere.data.materials.append(vol_mat)

# ---------------------------------------------------------------------------
# 7. Camera setup (50mm lens + Track To constraint)
# ---------------------------------------------------------------------------
cam_data = bpy.data.cameras.new("Camera")
cam_data.lens = 50
cam_data.clip_start = 0.1
cam_data.clip_end = 200

cam_obj = bpy.data.objects.new("Camera", cam_data)
cam_obj.location = (0, -22, 6)
bpy.context.collection.objects.link(cam_obj)
bpy.context.scene.camera = cam_obj

target_empty = bpy.data.objects.new("CameraTarget", None)
target_empty.location = (0, 0, 0)
target_empty.empty_display_size = 0.1
bpy.context.collection.objects.link(target_empty)

track_constraint = cam_obj.constraints.new('TRACK_TO')
track_constraint.target = target_empty
track_constraint.track_axis = 'TRACK_NEGATIVE_Z'
track_constraint.up_axis = 'UP_Y'

# Load reference image as camera background
if os.path.isfile(REF_IMAGE_PATH):
    img = bpy.data.images.load(REF_IMAGE_PATH)
    cam_data.show_background_images = True
    bg_img = cam_data.background_images.new()
    bg_img.image = img
    bg_img.alpha = 0.3
    bg_img.display_depth = 'BACK'

# ---------------------------------------------------------------------------
# 8. Lighting - point light at core
# ---------------------------------------------------------------------------
light_data = bpy.data.lights.new("Core_Light", type='POINT')
light_data.energy = 5000
light_data.color = (1.0, 0.6, 0.08)
light_data.shadow_soft_size = 2.5
try:
    light_data.use_shadow = True
except AttributeError:
    pass

light_obj = bpy.data.objects.new("Core_Light", light_data)
light_obj.location = (0, 0, 0)
scene.collection.objects.link(light_obj)

# ---------------------------------------------------------------------------
# 9. HUD Overlay Elements (parented to camera in camera-local space)
# ---------------------------------------------------------------------------
HUD_DEPTH = 3.0

hud_collection = bpy.data.collections.new("HUD_Overlay")
scene.collection.children.link(hud_collection)

hud_red_mat = make_emission_mat("HUD_Red", color=(1.0, 0.15, 0.25), strength=4.0)
hud_pink_mat = make_emission_mat("HUD_Pink", color=(1.0, 0.3, 0.55), strength=5.0)
hud_white_mat = make_emission_mat("HUD_White", color=(0.95, 0.95, 1.0), strength=5.0)
hud_dot_mat = make_emission_mat("HUD_Dot_Blue", color=(0.45, 0.5, 0.95), strength=5.0)
hud_line_mat = make_emission_mat("HUD_Line_Purple", color=(0.5, 0.35, 0.8), strength=3.5)

def hud_place(obj, local_x, local_y):
    obj.parent = cam_obj
    obj.matrix_parent_inverse = Matrix()
    obj.location = (local_x, local_y, -HUD_DEPTH)
    hud_collection.objects.link(obj)

# =========================================================================
# 9a. Bottom-center: "00" text + "SECONDS" label + pink barcode
# =========================================================================
txt_00_data = bpy.data.curves.new("HUD_Text_00_Data", type='FONT')
txt_00_data.body = "00"
txt_00_data.size = 0.12
txt_00_data.align_x = 'CENTER'
txt_00_data.extrude = 0.005
txt_00 = bpy.data.objects.new("HUD_Text_00", txt_00_data)
txt_00.data.materials.append(hud_red_mat)
hud_place(txt_00, -0.28, -0.72)

txt_sec_data = bpy.data.curves.new("HUD_Sec_Data", type='FONT')
txt_sec_data.body = "SECONDS"
txt_sec_data.size = 0.025
txt_sec_data.align_x = 'CENTER'
txt_sec_data.extrude = 0.002
txt_sec = bpy.data.objects.new("HUD_Text_Seconds", txt_sec_data)
txt_sec.data.materials.append(hud_red_mat)
hud_place(txt_sec, -0.22, -0.79)

# Pink barcode bars
bar_count = 30
bar_start_x = -0.05
bar_mesh = create_cube_mesh("HUDBarMesh", size=1.0)
for bi in range(bar_count):
    bar = bpy.data.objects.new(f"HUD_Bar_{bi}", bar_mesh)
    h = random.uniform(0.012, 0.025)
    bar.scale = (0.003, h, 0.001)
    bar.data.materials.append(hud_pink_mat)
    hud_place(bar, bar_start_x + bi * 0.012, -0.76)

# =========================================================================
# 9b. Bottom-right: Crosshair / reticle
# =========================================================================
reticle_cx = 1.25
reticle_cy = -0.50

vline_mesh = create_cylinder_mesh("ReticleVLine", radius=0.003, depth=0.35, vertices=8)
vline = bpy.data.objects.new("HUD_Reticle_VLine", vline_mesh)
vline.rotation_euler = (math.radians(90), 0, 0)
vline.data.materials.append(hud_white_mat)
hud_place(vline, reticle_cx, reticle_cy)

hline_mesh = create_cylinder_mesh("ReticleHLine", radius=0.002, depth=0.10, vertices=8)
hline = bpy.data.objects.new("HUD_Reticle_HLine", hline_mesh)
hline.rotation_euler = (0, math.radians(90), 0)
hline.data.materials.append(hud_white_mat)
hud_place(hline, reticle_cx, reticle_cy + 0.04)

tick_positions = [-0.14, -0.10, -0.06, -0.02, 0.02, 0.06, 0.10, 0.14]
for ti, ty in enumerate(tick_positions):
    tick_w = 0.03 if ti % 2 == 0 else 0.015
    tick_mesh = create_cylinder_mesh(f"ReticleTick_{ti}", radius=0.0015, depth=tick_w, vertices=6)
    tick = bpy.data.objects.new(f"HUD_Reticle_Tick_{ti}", tick_mesh)
    tick.rotation_euler = (0, math.radians(90), 0)
    tick.data.materials.append(hud_white_mat)
    hud_place(tick, reticle_cx, reticle_cy + ty)

reticle_ring = create_torus_safe("HUD_Reticle_Ring", major_radius=0.02, minor_radius=0.003)
reticle_ring.data.materials.append(hud_white_mat)
hud_place(reticle_ring, reticle_cx, reticle_cy + 0.04)

# =========================================================================
# 9c. Left side: Connected dot network (constellation)
# =========================================================================
network_nodes = [
    (-1.30, -0.10), (-1.15,  0.12), (-1.05, -0.05), (-0.95,  0.18),
    (-1.25,  0.30), (-1.40,  0.15), (-1.10,  0.35), (-1.35, -0.25),
    (-1.20, -0.35), (-1.00, -0.20), (-0.90,  0.05), (-1.45,  0.00),
]

network_edges = [
    (0, 1), (0, 2), (1, 3), (1, 5), (2, 3), (2, 10),
    (3, 4), (3, 6), (4, 5), (4, 6), (5, 11),
    (0, 7), (7, 8), (7, 11), (8, 9), (9, 2), (9, 10), (11, 0),
]

for ni, (nx, ny) in enumerate(network_nodes):
    dot_r = 0.012 if ni in (0, 3, 5, 8) else 0.007
    ndot_mesh = create_sphere_mesh(f"NetDot_{ni}", radius=dot_r, segments=12, ring_count=8)
    ndot = bpy.data.objects.new(f"HUD_NetDot_{ni}", ndot_mesh)
    ndot.data.materials.append(hud_dot_mat)
    hud_place(ndot, nx, ny)

for ei, (a, b) in enumerate(network_edges):
    ax, ay = network_nodes[a]
    bx, by = network_nodes[b]

    curve_d = bpy.data.curves.new(f"HUD_NetLine_{ei}", type='CURVE')
    curve_d.dimensions = '3D'
    curve_d.fill_mode = 'FULL'
    curve_d.bevel_depth = 0.0018
    curve_d.bevel_resolution = 2

    spline = curve_d.splines.new('BEZIER')
    spline.bezier_points.add(1)

    pa = spline.bezier_points[0]
    pa.co = (ax, ay, 0)
    pa.handle_left_type = 'AUTO'
    pa.handle_right_type = 'AUTO'

    pb = spline.bezier_points[1]
    pb.co = (bx, by, 0)
    pb.handle_left_type = 'AUTO'
    pb.handle_right_type = 'AUTO'

    curve_d.materials.append(hud_line_mat)

    line_obj = bpy.data.objects.new(f"HUD_NetLine_{ei}", curve_d)
    line_obj.parent = cam_obj
    line_obj.matrix_parent_inverse = Matrix()
    line_obj.location = (0, 0, -HUD_DEPTH)
    hud_collection.objects.link(line_obj)

print("[Orion Orb] HUD overlay elements created")

# ---------------------------------------------------------------------------
# 10. Render settings - EEVEE with bloom
# ---------------------------------------------------------------------------
try:
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
except TypeError:
    scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'

# Create frames directory next to script
FRAMES_DIR = os.path.join(SCRIPT_DIR, "frames")
os.makedirs(FRAMES_DIR, exist_ok=True)

# 120 frames animation configuration
scene.frame_start = 1
scene.frame_end = 120
scene.frame_step = 1
scene.render.filepath = os.path.join(FRAMES_DIR, "frame_")

eevee = scene.eevee

# Bloom - strong dramatic glow
try:
    eevee.use_bloom = True
    eevee.bloom_threshold = 0.4
    eevee.bloom_intensity = 1.2
    eevee.bloom_radius = 7.0
    eevee.bloom_knee = 0.5
    eevee.bloom_color = (1.0, 1.0, 1.0)
    eevee.bloom_clamp = 0.0
except AttributeError:
    pass

# Volumetrics
try:
    eevee.volumetric_start = 0.1
    eevee.volumetric_end = 200.0
    eevee.volumetric_tile_size = '4'
    eevee.volumetric_samples = 64
    eevee.use_volumetric_shadows = True
except AttributeError:
    pass

try:
    eevee.use_gtao = True
    eevee.gtao_distance = 5.0
except AttributeError:
    pass

try:
    eevee.use_ssr = True
except AttributeError:
    pass

try:
    scene.eevee.taa_render_samples = 64
except AttributeError:
    pass

scene.view_settings.view_transform = 'Filmic'
scene.view_settings.look = 'High Contrast'
scene.view_settings.exposure = 0.5

# ---------------------------------------------------------------------------
# 11. Compositor - Glare (Fog Glow)
# ---------------------------------------------------------------------------
try:
    scene.use_nodes = True
except AttributeError:
    pass

comp_tree = None
if hasattr(scene, "compositing_node_group"):
    if not scene.compositing_node_group:
        scene.compositing_node_group = bpy.data.node_groups.new("CompositingTree", "CompositorNodeTree")
    comp_tree = scene.compositing_node_group
else:
    comp_tree = scene.node_tree

comp_nodes = comp_tree.nodes
comp_links = comp_tree.links

comp_nodes.clear()

rl_node = comp_nodes.new("CompositorNodeRLayers")
rl_node.location = (0, 300)

glare_node = comp_nodes.new("CompositorNodeGlare")
glare_node.location = (300, 300)

# Configure Glare Node settings (handles both older direct properties and Blender 5+ inputs)
try:
    glare_node.glare_type = 'FOG_GLOW'
    glare_node.quality = 'HIGH'
    glare_node.mix = 0
    glare_node.threshold = 0.3
    glare_node.size = 8
except AttributeError:
    # Blender 5.0+ API
    if 'Type' in glare_node.inputs:
        glare_node.inputs['Type'].default_value = 'Fog Glow'
    if 'Quality' in glare_node.inputs:
        glare_node.inputs['Quality'].default_value = 'High'
    if 'Threshold' in glare_node.inputs:
        glare_node.inputs['Threshold'].default_value = 0.3
    if 'Size' in glare_node.inputs:
        glare_node.inputs['Size'].default_value = 0.8

comp_output = None
is_blender_5 = False
try:
    comp_output = comp_nodes.new("CompositorNodeComposite")
    comp_output.location = (600, 300)
except (RuntimeError, TypeError, ValueError):
    # Blender 5.0+ API: Use NodeGroupOutput and set up interface output socket
    comp_output = comp_nodes.new("NodeGroupOutput")
    comp_output.location = (600, 300)
    is_blender_5 = True

viewer_node = comp_nodes.new("CompositorNodeViewer")
viewer_node.location = (600, 100)

if is_blender_5:
    # Ensure there is an output socket in the tree interface
    try:
        if hasattr(comp_tree, "interface") and comp_tree.interface:
            # Clear existing sockets to start clean
            comp_tree.interface.clear()
            comp_tree.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    except Exception as e:
        print(f"Failed to setup interface socket: {e}")

# Link Render Layers to Glare
try:
    comp_links.new(rl_node.outputs["Image"], glare_node.inputs["Image"])
except (KeyError, IndexError):
    try:
        comp_links.new(rl_node.outputs[0], glare_node.inputs[0])
    except Exception as e:
        print(f"Failed to link Render Layers to Glare: {e}")

# Link Glare to Composite Output
try:
    comp_links.new(glare_node.outputs["Image"], comp_output.inputs["Image"])
except (KeyError, IndexError):
    try:
        comp_links.new(glare_node.outputs[0], comp_output.inputs[0])
    except Exception as e:
        print(f"Failed to link Glare to Composite Output: {e}")

# Link Glare to Viewer
try:
    comp_links.new(glare_node.outputs["Image"], viewer_node.inputs["Image"])
except (KeyError, IndexError):
    try:
        comp_links.new(glare_node.outputs[0], viewer_node.inputs[0])
    except Exception as e:
        print(f"Failed to link Glare to Viewer: {e}")

print("[Orion Orb] Compositor: Fog Glow glare node active")

# Scene built successfully. Use Blender UI or hotkeys to render.
