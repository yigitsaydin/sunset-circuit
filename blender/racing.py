"""Run in Blender 4.x or later. Replaces the scene and writes five GLBs.
Save the blend first. Save again after running to keep the arranged models.
"""
import bpy
import bmesh
from math import cos, sin, tau
from pathlib import Path
from mathutils import Vector

PALETTE = {
    "Cherry": "ED3346", "Ruby": "AE1936", "Vanilla": "FFF5DB",
    "Glass": "285474", "Ink": "162032", "Tire": "242838",
    "Rim": "B7D3DD", "Honey": "FFB633", "Lamp": "FFF192",
    "Brake": "FF6235", "Bark": "88513B", "Pine": "126052",
    "Fern": "208866", "Mint": "52B87A", "Slate": "63718B",
    "Granite": "8694A8", "Silver": "A1ACB9",
}


def material(name, hex_code):
    def linear(channel):
        c = int(channel, 16) / 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    rgba = tuple(linear(hex_code[i:i+2]) for i in (0, 2, 4)) + (1,)
    m = bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):
        m.use_nodes = True
    shader = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = rgba
    shader.inputs['Roughness'].default_value = .72
    m.diffuse_color = rgba
    return m


class Model:
    """Build closed components directly in local coordinates."""
    def __init__(self):
        self.vertices, self.faces, self.colors = [], [], []

    def face(self, indices, color):
        self.faces.append(indices)
        self.colors.append(color)

    def loft(self, rings, color):
        n = len(rings[0])
        base = len(self.vertices)
        self.face(list(reversed(range(base, base+n))), color)
        for level, ring in enumerate(rings):
            assert len(ring) == n
            self.vertices.extend(ring)
            if level:
                p = base + (level-1)*n
                for j in range(n):
                    a, b = p+j, p+(j+1)%n
                    self.face([a, b, b+n, a+n], color)
        top = len(self.vertices)-n
        self.face(list(range(top, top+n)), color)

    def box(self, color, center, size):
        x, y, z = center
        a, b, c = (v/2 for v in size)
        self.loft([[(x+i*a, y+j*b, h) for i, j in
                    [(-1,-1), (1,-1), (1,1), (-1,1)]]
                   for h in (z-c, z+c)], color)

    def tube(self, color, start, end, r, r2=None, n=10):
        axis = (Vector(end)-Vector(start)).normalized()
        u = axis.cross(Vector((0,0,1) if abs(axis.z)<.9 else (0,1,0))).normalized()
        v = axis.cross(u)
        circle = [u*cos(tau*i/n)+v*sin(tau*i/n) for i in range(n)]
        self.loft([[Vector(p)+radius*d for d in circle]
                   for p, radius in ((start,r), (end,r if r2 is None else r2))], color)

    def finish(self, name, materials):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        slots = list(dict.fromkeys(self.colors))
        for key in slots:
            mesh.materials.append(materials[key])
        for polygon, key in zip(mesh.polygons, self.colors):
            polygon.material_index = slots.index(key)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), name
        assert all(f.calc_area() > 1e-9 for f in bm.faces), name
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        assert obj.name == name, 'Object name already used: ' + name
        return obj


def outline(z, width, rear, front, cut):
    w, a, b, c = width/2, rear, front, cut
    return [(-w+c,a,z), (w-c,a,z), (w,a+c,z), (w,b-c,z),
            (w-c,b,z), (-w+c,b,z), (-w,b-c,z), (-w,a+c,z)]


def race_car(mats):
    m = Model()
    m.loft([outline(.23,1.58,-1.89,1.89,.23),
            outline(.39,1.76,-2,2,.28),
            outline(.76,1.78,-1.98,1.98,.28),
            outline(.93,1.54,-1.82,1.82,.21)], 'Cherry')
    m.loft([outline(.22,1.63,-1.94,1.94,.23),
            outline(.32,1.74,-1.99,1.99,.26)], 'Ink')
    m.loft([outline(.91,1.54,-1.25,.98,.18),
            outline(1.48,1.22,-.91,.48,.15)], 'Glass')
    m.loft([outline(1.46,1.29,-.96,.52,.16),
            outline(1.57,1.16,-.87,.44,.14)], 'Cherry')
    for s in (-1,1):
        for a,b in [(-1.07,-.76), (.8,.33), (-.34,-.34)]:
            m.tube('Cherry',(.767*s,a,.92),(.61*s,b,1.49),.046,n=6)
        for z,y,length in [(.935,1.355,.94),(1.575,-.215,1.29),(.935,-1.5,.63)]:
            m.box('Vanilla',(.135*s,y,z),(.17,length,.012))
        for color,y,r in [('Ink',1.958,.164),('Lamp',1.995,.128)]:
            m.tube(color,(s*.439,y,.585),(s*.439,y+.038,.585),r,n=12)
        m.box('Brake',(s*.46,-1.986,.62),(.31,.045,.147))
        m.box('Ruby',(s*.892,0,.4),(.05,1.56,.14))
        m.box('Honey',(s*.899,0,.738),(.02,1.55,.055))
        m.box('Ink',(s*.52,-1.65,1.087),(.085,.15,.365))
        m.box('Cherry',(s*.873,-1.65,1.275),(.065,.354,.226))
        m.box('Cherry',(s*.854,.51,1.06),(.234,.185,.126))
    m.box('Ink',(0,-1.65,1.27),(1.74,.292,.085))
    m.box('Ink',(0,1.996,.45),(.61,.035,.132))
    m.box('Honey',(0,2.016,.674),(.136,.028,.078))
    m.box('Vanilla',(0,-2.002,.53),(.47,.027,.169))
    car = m.finish('car',mats)
    group = [car]
    # Looking forward along +Y, left is -X. Wheels spin around local X.
    for axle,y in [('F',1.22),('R',-1.22)]:
        for side,s in [('L',-1),('R',1)]:
            wheel = Model()
            wheel.loft([[(s*x,r*cos(tau*i/12),r*sin(tau*i/12)) for i in range(12)]
                        for x,r in [(-.16,.34),(-.12,.38),(.12,.38),(.16,.34)]], 'Tire')
            for color,a,b,r,t in [
                                  ('Rim',.158,.176,.246,.246),
                                  ('Ink',.175,.183,.183,.183),
                                  ('Honey',.182,.203,.09,.09)]:
                wheel.tube(color,(s*a,0,0),(s*b,0,0),r,t,12)
            obj = wheel.finish('wheel_'+axle+side,mats)
            obj.parent = car
            obj.location = (s*.89,y,.38)
            group.append(obj)
    return group


def scenery(mats):
    pine = Model()
    pine.tube('Bark',(0,0,0),(0,0,1.65),.23,.155,8)
    for color,z,r in [('Pine',.72,1.16),('Fern',1.54,.95),('Mint',2.32,.71)]:
        pine.tube(color,(0,0,z),(0,0,z+1.62),r,.022,9)
    stone = Model()
    rings = []
    for z,r,dx,dy in [(0,.78,0,0),(.38,1,0,0),(.91,.67,.12,-.06),(1.15,.35,.19,0)]:
        ring = []
        for i,k in enumerate([1,.87,1.06,.97,.85,1.09,.94,1.02]):
            a = tau*i/8 + .17*z
            ring.append((dx+r*k*cos(a),dy+.77*r*k*sin(a),z))
        rings.append(ring)
    stone.loft(rings,'Granite')
    stone.colors[1:9] = ['Slate']*8
    stone.colors[-1] = 'Silver'
    wall = Model()
    for i in range(8):
        x = (i-3.5)*.5
        wall.loft([[(x+j*.25,k*w,z) for j,k in [(-1,-1),(1,-1),(1,1),(-1,1)]]
                   for z,w in [(0,.36),(.21,.36),(.55,.18),(.94,.18)]],
                  'Cherry' if i%2==0 else 'Vanilla')
    gate = Model()
    for s in (-1,1):
        x = 6.56*s
        gate.box('Ink',(x,0,.2),(.88,1.02,.4))
        gate.box('Cherry',(x,0,2.5),(.48,.49,4.4))
        for z in (.85,1.62,4.25):
            gate.box('Vanilla',(x,0,z),(.5,.51,.28))
    gate.box('Vanilla',(0,0,5.0),(14,.48,1.0))
    for row in range(2):
        for col in range(row%2,28,2):
            gate.box('Ink',(-6.75+col*.5,0,4.75+row*.5),(.5,.5,.5))
    return [[m.finish(name,mats)] for m,name in
            [(pine,'tree'),(stone,'rock'),(wall,'barrier'),(gate,'finish_gate')]]


def main():
    if not bpy.data.filepath:
        warning = 'Save this .blend file first, then run the script again. Scene unchanged.'
        print('WARNING:',warning)
        if not bpy.app.background:
            def draw(self, context):
                self.layout.label(text=warning)
            bpy.context.window_manager.popup_menu(draw,title='Save required',icon='ERROR')
        return
    folder = Path(bpy.data.filepath).parent / 'models'
    folder.mkdir(exist_ok=True)
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    scene = bpy.context.scene
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj,do_unlink=True)
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    mats = {key:material(key,value) for key,value in PALETTE.items()}
    groups = [race_car(mats)] + scenery(mats)
    for group in groups:
        root = group[0]
        triangles = sum(len(o.data.polygons) for o in group)
        assert triangles < (3000 if root.name=='car' else 500), (root.name,triangles)
        print(root.name,triangles,'triangles')
        bpy.ops.object.select_all(action='DESELECT')
        for obj in group:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = root
        bpy.context.view_layer.update()
        result = bpy.ops.export_scene.gltf(
            filepath=str(folder/(root.name+'.glb')),export_format='GLB',
            use_selection=True,export_materials='EXPORT',export_yup=True)
        if 'FINISHED' not in result:
            raise RuntimeError('Export failed: '+root.name)
    bpy.ops.object.select_all(action='DESELECT')
    for group,x in zip(groups,[-12,-8.5,-5.5,-1.5,9]):
        group[0].location.x = x
    bpy.context.view_layer.objects.active = groups[0][0]
    groups[0][0].select_set(True)
    bpy.context.view_layer.update()
    for area in getattr(bpy.context.screen,'areas',[]):
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.shading.type = 'SOLID'
            view.shading.color_type = 'MATERIAL'
            view.overlay.show_overlays = False
            view.region_3d.view_distance = 24
            view.region_3d.view_location = (1,0,2.4)
            view.region_3d.view_rotation = Vector((.21,-1,-.38)).to_track_quat('-Z','Y')
    print('Exported five models to',folder)


if __name__ == '__main__':
    main()

