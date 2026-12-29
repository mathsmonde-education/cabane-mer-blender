import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SEED = 42


def reinitialiser_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)


def creer_collection(nom):
    collection = bpy.data.collections.new(nom)
    bpy.context.scene.collection.children.link(collection)
    return collection


def deplacer_collection(obj, collection):
    for old_collection in list(obj.users_collection):
        old_collection.objects.unlink(obj)
    collection.objects.link(obj)


def creer_materiau(nom, couleur, rugosite=0.7, metallic=0.0, emission=0.0):
    materiau = bpy.data.materials.new(nom)
    materiau.diffuse_color = (*couleur, 1.0)
    materiau.use_nodes = True
    noeuds = materiau.node_tree.nodes
    for noeud in list(noeuds):
        noeuds.remove(noeud)
    principled = noeuds.new("ShaderNodeBsdfPrincipled")
    sortie = noeuds.new("ShaderNodeOutputMaterial")
    materiau.node_tree.links.new(principled.outputs["BSDF"], sortie.inputs["Surface"])
    principled.inputs["Base Color"].default_value = (*couleur, 1.0)
    principled.inputs["Roughness"].default_value = rugosite
    principled.inputs["Metallic"].default_value = metallic
    if emission:
        if "Emission Color" in principled.inputs:
            principled.inputs["Emission Color"].default_value = (*couleur, 1.0)
        elif "Emission" in principled.inputs:
            principled.inputs["Emission"].default_value = (*couleur, 1.0)
        principled.inputs["Emission Strength"].default_value = emission
    return materiau


def creer_materials():
    return {
        "sable": creer_materiau("Sable fin", (0.76, 0.58, 0.34), 0.92),
        "eau_peu": creer_materiau("Eau turquoise", (0.05, 0.48, 0.55), 0.24, 0.12),
        "eau_profonde": creer_materiau("Eau bleue", (0.025, 0.20, 0.38), 0.20, 0.18),
        "ecume": creer_materiau("Ecume", (0.88, 0.95, 0.93), 0.65),
        "bois": creer_materiau("Bois medial", (0.34, 0.17, 0.07), 0.82),
        "bois_clair": creer_materiau("Bois clair", (0.52, 0.30, 0.13), 0.78),
        "bois_fonce": creer_materiau("Bois fonce", (0.16, 0.075, 0.035), 0.88),
        "palme": creer_materiau("Palme verte", (0.16, 0.30, 0.07), 0.86),
        "palme_claire": creer_materiau("Palme claire", (0.28, 0.42, 0.10), 0.84),
        "palme_seche": creer_materiau("Palme seche", (0.43, 0.31, 0.10), 0.92),
        "tronc": creer_materiau("Tronc cocotier", (0.30, 0.19, 0.10), 0.95),
        "tronc_clair": creer_materiau("Tronc cocotier clair", (0.43, 0.29, 0.15), 0.93),
        "coco": creer_materiau("Noix de coco", (0.20, 0.10, 0.035), 0.9),
        "roche": creer_materiau("Roche grise", (0.25, 0.27, 0.26), 0.95),
        "roche_claire": creer_materiau("Roche claire", (0.40, 0.39, 0.34), 0.94),
        "verre": creer_materiau("Verre bleu", (0.08, 0.24, 0.32), 0.18, 0.25),
        "laiton": creer_materiau("Laiton", (0.55, 0.34, 0.08), 0.35, 0.65),
        "cordage": creer_materiau("Cordage", (0.48, 0.36, 0.20), 0.95),
        "bouee": creer_materiau("Bouee orange", (0.85, 0.20, 0.035), 0.55),
        "nuage": creer_materiau("Nuages", (0.92, 0.95, 1.0), 1.0, emission=0.18),
        "soleil": creer_materiau("Soleil couchant", (1.0, 0.38, 0.08), 0.5, emission=4.0),
    }


def creer_mesh(nom, vertices, faces, materiau, collection, location=(0, 0, 0)):
    mesh = bpy.data.meshes.new(nom + "_Mesh")
    mesh.from_pydata([tuple(vertex) for vertex in vertices], [], faces)
    mesh.update()
    obj = bpy.data.objects.new(nom, mesh)
    collection.objects.link(obj)
    obj.location = location
    if materiau:
        mesh.materials.append(materiau)
    for polygon in mesh.polygons:
        polygon.use_smooth = False
    return obj


def creer_cube(nom, centre, dimensions, materiau, collection, biseau=0.0):
    x, y, z = (dimension / 2 for dimension in dimensions)
    vertices = [
        (-x, -y, -z),
        (x, -y, -z),
        (x, y, -z),
        (-x, y, -z),
        (-x, -y, z),
        (x, -y, z),
        (x, y, z),
        (-x, y, z),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    obj = creer_mesh(nom, vertices, faces, materiau, collection, centre)
    if biseau:
        modifier = obj.modifiers.new("Aretes_adoucies", "BEVEL")
        modifier.width = biseau
        modifier.segments = 1
    return obj


def creer_poutre(nom, point1, point2, largeur, profondeur, materiau, collection, biseau=0.0):
    point1 = Vector(point1)
    point2 = Vector(point2)
    direction = point2 - point1
    obj = creer_cube(
        nom,
        (point1 + point2) / 2,
        (largeur, profondeur, direction.length),
        materiau,
        collection,
        biseau,
    )
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(direction.normalized())
    return obj


def creer_cylindre(nom, point1, point2, rayon1, rayon2, materiau, collection, sommets=8):
    point1 = Vector(point1)
    point2 = Vector(point2)
    direction = point2 - point1
    bpy.ops.mesh.primitive_cone_add(
        vertices=sommets,
        radius1=rayon1,
        radius2=rayon2,
        depth=direction.length,
        end_fill_type="NGON",
        location=(point1 + point2) / 2,
    )
    obj = bpy.context.object
    obj.name = nom
    deplacer_collection(obj, collection)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(direction.normalized())
    obj.data.materials.append(materiau)
    for polygon in obj.data.polygons:
        polygon.use_smooth = False
    return obj


def creer_ico(nom, location, echelle, materiau, collection, subdivisions=1, lisse=False):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=1.0, location=location)
    obj = bpy.context.object
    obj.name = nom
    obj.scale = echelle
    deplacer_collection(obj, collection)
    obj.data.materials.append(materiau)
    for polygon in obj.data.polygons:
        polygon.use_smooth = lisse
    return obj


def creer_courbe(nom, points, rayon, materiau, collection):
    curve = bpy.data.curves.new(nom + "_Curve", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 1
    curve.bevel_depth = rayon
    curve.bevel_resolution = 0
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, coordinate in zip(spline.points, points):
        point.co = (*coordinate, 1.0)
    obj = bpy.data.objects.new(nom, curve)
    collection.objects.link(obj)
    curve.materials.append(materiau)
    return obj


def hauteur_sable(y):
    if y >= 0:
        return 0.12 + 0.018 * y + 0.06 * math.sin(y * 0.18)
    return 0.12 + 0.10 * y


def hauteur_vague(x, y):
    return (
        0.055 * math.sin(0.32 * x + 0.18 * y)
        + 0.035 * math.sin(0.75 * y - 0.12 * x)
        + 0.02 * math.cos(0.5 * x + 0.4 * y)
    )


def construire_terrain(collection, materiaux):
    vertices = []
    faces = []
    nx, ny = 36, 40
    for j in range(ny + 1):
        y = -8 + 40 * j / ny
        for i in range(nx + 1):
            x = -45 + 90 * i / nx
            z = hauteur_sable(y) + 0.035 * math.sin(x * 0.35) * math.sin(y * 0.4)
            vertices.append((x, y, z))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    creer_mesh("Plage_sable_fin", vertices, faces, materiaux["sable"], collection)


def construire_mer(collection, materiaux):
    vertices = []
    faces = []
    nx, ny = 56, 35
    for j in range(ny + 1):
        y = -70 + 70 * j / ny
        for i in range(nx + 1):
            x = -70 + 140 * i / nx
            vertices.append((x, y, hauteur_vague(x, y)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    ocean = creer_mesh("Mer_petites_vagues", vertices, faces, materiaux["eau_peu"], collection)
    ocean.data.materials.append(materiaux["eau_profonde"])
    for polygon in ocean.data.polygons:
        y_moyen = sum(ocean.data.vertices[index].co.y for index in polygon.vertices) / len(polygon.vertices)
        polygon.material_index = 0 if y_moyen > -12 else 1
    for index, (y, phase) in enumerate(((-0.45, 0.0), (-1.25, 1.7), (-2.4, 3.1), (-4.0, 4.4))):
        vertices = []
        faces = []
        x_values = [-38 + 1.2 * i for i in range(64)]
        for i, x in enumerate(x_values):
            centre_y = y + 0.24 * math.sin(x * 0.35 + phase)
            largeur = 0.07 + 0.035 * (1 + math.sin(x * 0.7 + phase))
            z = 0.13 + 0.25 * hauteur_vague(x, centre_y)
            vertices.extend([(x, centre_y - largeur, z), (x, centre_y + largeur, z)])
            if i and random.random() > 0.12:
                a = (i - 1) * 2
                faces.append((a, a + 2, a + 3, a + 1))
        creer_mesh(f"Ecume_{index + 1}", vertices, faces, materiaux["ecume"], collection)


def mur_planks(nom, axe, fixe, debut, longueur, base_z, hauteur, collection, materiaux, porte=False):
    nombre = max(1, round(longueur / 0.38))
    pas = longueur / nombre
    choix = (materiaux["bois"], materiaux["bois_clair"], materiaux["bois"])
    for i in range(nombre):
        position = debut + (i + 0.5) * pas
        materiau = random.choice(choix)
        if porte and abs(position) < 0.72:
            hauteur_haute = hauteur - 1.9
            centre_z = base_z + 1.9 + hauteur_haute / 2
            dimensions_z = hauteur_haute
        else:
            centre_z = base_z + hauteur / 2
            dimensions_z = hauteur
        if axe == "X":
            centre = (position, fixe, centre_z)
            dimensions = (pas - 0.025, 0.14, dimensions_z)
        else:
            centre = (fixe, position, centre_z)
            dimensions = (0.14, pas - 0.025, dimensions_z)
        creer_cube(f"{nom}_{i + 1:02d}", centre, dimensions, materiau, collection, 0.012)


def ruban_feuille(nom, point1, point2, largeur, materiau, collection, cote=(0, 1, 0)):
    point1 = Vector(point1)
    point2 = Vector(point2)
    milieu = (point1 + point2) / 2
    cote = Vector(cote).normalized() * (largeur / 2)
    vertices = [point1, milieu + cote, point2, milieu - cote, milieu + Vector((0, 0, 0.045))]
    faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    return creer_mesh(nom, vertices, faces, materiau, collection)


def rampe(nom, point1, point2, collection, materiaux):
    point1 = Vector((point1[0], point1[1], 2.5))
    point2 = Vector((point2[0], point2[1], 2.5))
    nombre = max(1, math.ceil((point2 - point1).length / 1.1))
    for i in range(nombre + 1):
        point = point1.lerp(point2, i / nombre)
        creer_cube(
            f"{nom}_potelet_{i + 1}",
            (point.x, point.y, 3.05),
            (0.13, 0.13, 1.1),
            materiaux["bois_fonce"],
            collection,
            0.015,
        )
    for z in (3.02, 3.55):
        creer_poutre(
            f"{nom}_rail_{z}",
            (point1.x, point1.y, z),
            (point2.x, point2.y, z),
            0.11,
            0.11,
            materiaux["bois_clair"],
            collection,
            0.015,
        )


def panneau_toit(nom, cote, collection, materiau):
    x_exterieur = cote * 3.8
    y0, y1 = -2.7, 3.7
    z_exterieur, z_faite = 5.0, 6.35
    haut = [
        (x_exterieur, y0, z_exterieur),
        (0, y0, z_faite),
        (0, y1, z_faite),
        (x_exterieur, y1, z_exterieur),
    ]
    bas = [(x, y, z - 0.14) for x, y, z in haut]
    vertices = haut + bas
    faces = [
        (0, 1, 2, 3),
        (7, 6, 5, 4),
        (0, 4, 5, 1),
        (1, 5, 6, 2),
        (2, 6, 7, 3),
        (3, 7, 4, 0),
    ]
    return creer_mesh(nom, vertices, faces, materiau, collection)


def pignon(nom, y, collection, materiau):
    vertices = [
        (-3, y, 5.0),
        (3, y, 5.0),
        (0, y, 6.35),
        (-3, y + 0.12, 5.0),
        (3, y + 0.12, 5.0),
        (0, y + 0.12, 6.35),
    ]
    faces = [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    return creer_mesh(nom, vertices, faces, materiau, collection)


def construire_cabane(collection, materiaux):
    creer_cube("Plancher_cabane", (0, 0.5, 2.35), (6, 5, 0.24), materiaux["bois"], collection, 0.025)
    creer_cube("Terrasse_avant", (0, -3.25, 2.35), (7.6, 2.5, 0.24), materiaux["bois_clair"], collection, 0.025)
    creer_cube("Terrasse_cote", (4, -0.75, 2.35), (2, 7.5, 0.24), materiaux["bois_clair"], collection, 0.025)
    pilotis = [(x, y) for x in (-3.5, 0, 3.5, 5) for y in (-4.2, -1.5, 2.7)]
    for index, (x, y) in enumerate(pilotis):
        bas = hauteur_sable(y) - 0.25
        haut = 2.25
        creer_cube(
            f"Pilotis_{index + 1:02d}",
            (x, y, (bas + haut) / 2),
            (0.28, 0.28, haut - bas),
            materiaux["bois_fonce"],
            collection,
            0.02,
        )
    for index, (x1, x2) in enumerate(((-3.5, 0), (0, 3.5))):
        creer_poutre(
            f"Contrevent_avant_{index + 1}",
            (x1, -4.2, hauteur_sable(-4.2)),
            (x2, -4.2, 2.2),
            0.15,
            0.15,
            materiaux["bois_fonce"],
            collection,
        )
    mur_planks("Mur_avant", "X", -2, -3, 6, 2.5, 2.5, collection, materiaux, porte=True)
    mur_planks("Mur_arriere", "X", 3, -3, 6, 2.5, 2.5, collection, materiaux)
    mur_planks("Mur_gauche", "Y", -3, -2, 5, 2.5, 2.5, collection, materiaux)
    mur_planks("Mur_droit", "Y", 3, -2, 5, 2.5, 2.5, collection, materiaux)
    creer_cube("Porte", (0, -2.09, 3.45), (1.25, 0.12, 1.9), materiaux["bois_fonce"], collection, 0.025)
    for x in (-0.68, 0.68):
        creer_poutre("Cadre_porte", (x, -2.18, 2.5), (x, -2.18, 4.42), 0.12, 0.12, materiaux["bois_clair"], collection)
    creer_poutre("Cadre_porte_haut", (-0.68, -2.18, 4.42), (0.68, -2.18, 4.42), 0.12, 0.12, materiaux["bois_clair"], collection)
    creer_ico("Poignee_porte", (0.45, -2.19, 3.4), (0.07, 0.07, 0.07), materiaux["laiton"], collection, 2)
    creer_cube("Vitre_avant", (1.8, -2.09, 3.85), (1.15, 0.05, 0.9), materiaux["verre"], collection)
    for x in (1.18, 2.42):
        creer_poutre("Cadre_vitre_avant", (x, -2.16, 3.35), (x, -2.16, 4.35), 0.09, 0.09, materiaux["bois_clair"], collection)
    for z in (3.35, 4.35):
        creer_poutre("Cadre_vitre_avant_horizontal", (1.18, -2.16, z), (2.42, -2.16, z), 0.09, 0.09, materiaux["bois_clair"], collection)
    creer_cube("Vitre_cote", (3.09, 0.5, 3.85), (0.05, 1.2, 0.9), materiaux["verre"], collection)
    for y in (-0.18, 1.18):
        creer_poutre("Cadre_vitre_cote", (3.16, y, 3.35), (3.16, y, 4.35), 0.09, 0.09, materiaux["bois_clair"], collection)
    for z in (3.35, 4.35):
        creer_poutre("Cadre_vitre_cote_horizontal", (3.16, -0.18, z), (3.16, 1.18, z), 0.09, 0.09, materiaux["bois_clair"], collection)
    pignon("Pignon_avant", -2.12, collection, materiaux["bois"])
    pignon("Pignon_arriere", 2.88, collection, materiaux["bois"])
    for cote in (-1, 1):
        panneau_toit(f"Toit_{cote}", cote, collection, materiaux["bois_fonce"])
        for ligne in range(16):
            y = -2.55 + ligne * 0.42
            for index, t in enumerate((0.18, 0.5, 0.82)):
                exterieur = Vector((cote * 3.8, y, 5.12))
                faite = Vector((0, y, 6.47))
                point1 = exterieur.lerp(faite, max(0, t - 0.22))
                point2 = exterieur.lerp(faite, min(1, t + 0.22))
                materiau = random.choice((materiaux["palme"], materiaux["palme_seche"], materiaux["palme_claire"]))
                ruban_feuille(f"Palmes_toit_{cote}_{ligne}_{index}", point1, point2, 0.44, materiau, collection)
    creer_cylindre("Faitiere", (0, -2.8, 6.38), (0, 3.8, 6.38), 0.13, 0.13, materiaux["bois_fonce"], collection)
    for cote in (-1, 1):
        creer_cylindre("Rive_toit", (cote * 3.8, -2.8, 5.02), (cote * 3.8, 3.8, 5.02), 0.11, 0.11, materiaux["bois_fonce"], collection)
        for y in (-2.7, 3.7):
            creer_poutre("Chevrons_pignon", (cote * 3.8, y, 5.0), (0, y, 6.35), 0.13, 0.13, materiaux["bois_fonce"], collection)
    rampe("Rambarde_avant", (-3.8, -4.5), (5, -4.5), collection, materiaux)
    rampe("Rambarde_cote", (5, -4.5), (5, 3), collection, materiaux)
    rampe("Rambarde_gauche", (-3.8, -4.5), (-3.8, -2), collection, materiaux)
    nombre_marches = 11
    emmarchement = 0.32
    for i in range(nombre_marches):
        y = 3 + (i + 0.5) * emmarchement
        z = 2.47 - (i + 1) * 0.202
        creer_cube(f"Marche_escalier_{i + 1:02d}", (4, y, z - 0.09), (2, emmarchement + 0.03, 0.18), materiaux["bois_clair"], collection, 0.015)
    for x in (3.08, 4.92):
        creer_poutre("Limons_escalier", (x, 3, 2.35), (x, 3 + nombre_marches * emmarchement, 0.15), 0.16, 0.18, materiaux["bois_fonce"], collection)
        points_rampe = []
        for i in range(0, nombre_marches, 2):
            y = 3 + (i + 0.5) * emmarchement
            z = 2.47 - (i + 1) * 0.202
            creer_cube("Potelet_escalier", (x, y, z + 0.5), (0.11, 0.11, 1.0), materiaux["bois_fonce"], collection)
            points_rampe.append((x, y, z + 1.0))
        points_rampe.append((x, 3 + nombre_marches * emmarchement, 0.85))
        creer_courbe("Main_courante_escalier", points_rampe, 0.055, materiaux["bois_clair"], collection)


def feuille_palmier(nom, depart, direction, longueur, materiau, collection):
    direction = Vector((direction.x, direction.y, 0)).normalized()
    cote = Vector((-direction.y, direction.x, 0))
    centres = []
    for i in range(9):
        t = i / 8
        centre = depart + direction * (longueur * t) + Vector((0, 0, 0.45 * math.sin(math.pi * t) - 1.1 * t * t))
        centres.append(centre)
    vertices = []
    faces = []
    for i in range(1, 8):
        t = i / 8
        centre = centres[i]
        longueur_foliole = (0.72 * (1 - t) + 0.18) * longueur / 3
        for signe in (-1, 1):
            pointe = centre + cote * (signe * longueur_foliole) + direction * (0.25 * longueur_foliole) + Vector((0, 0, -0.12))
            index = len(vertices)
            vertices.extend([centre - direction * 0.07, pointe, centre + direction * 0.12])
            faces.append((index, index + 1, index + 2))
    for i in range(8):
        index = len(vertices)
        vertices.extend([centres[i] - cote * 0.035, centres[i] + cote * 0.035, centres[i + 1] + cote * 0.025, centres[i + 1] - cote * 0.025])
        faces.append((index, index + 1, index + 2, index + 3))
    return creer_mesh(nom, vertices, faces, materiau, collection)


def cocotier(nom, position, hauteur, inclinaison, collection, materiaux):
    base = Vector((position[0], position[1], hauteur_sable(position[1])))
    points = []
    segments = 6
    for i in range(segments + 1):
        t = i / segments
        points.append(base + Vector((inclinaison.x * t * t, inclinaison.y * t * t, hauteur * t)))
    for i in range(segments):
        t = i / segments
        rayon1 = 0.24 - 0.10 * t
        rayon2 = 0.24 - 0.10 * (i + 1) / segments
        materiau = materiaux["tronc"] if i % 2 else materiaux["tronc_clair"]
        creer_cylindre(f"{nom}_tronc_{i + 1}", points[i], points[i + 1], rayon1, rayon2, materiau, collection, 9)
    sommet = points[-1]
    for i in range(9):
        angle = 2 * math.pi * i / 9 + random.uniform(-0.15, 0.15)
        direction = Vector((math.cos(angle), math.sin(angle), 0))
        materiau = random.choice((materiaux["palme"], materiaux["palme_claire"], materiaux["palme"]))
        feuille_palmier(f"{nom}_fronde_{i + 1}", sommet, direction, random.uniform(2.5, 3.4), materiau, collection)
    for i in range(4):
        angle = random.uniform(0, 2 * math.pi)
        location = sommet + Vector((0.22 * math.cos(angle), 0.22 * math.sin(angle), -0.18 - 0.08 * i))
        creer_ico(f"{nom}_coco_{i + 1}", location, (0.16, 0.16, 0.18), materiaux["coco"], collection, 1)


def construire_foret(collection, materiaux):
    positions = [
        (-11, 8),
        (-7, 10),
        (-3, 9),
        (2, 11),
        (6, 9),
        (-14, 14),
        (-9, 16),
        (-4, 15),
        (1, 17),
        (6, 15),
        (-12, 21),
        (3, 22),
    ]
    for index, position in enumerate(positions):
        inclinaison = Vector((random.uniform(-0.8, 0.8), random.uniform(-0.8, 0.8), 0))
        cocotier(f"Cocotier_{index + 1:02d}", position, random.uniform(5.2, 7.0), inclinaison, collection, materiaux)


def construire_rochers(collection, materiaux):
    positions = [
        (-8, -3),
        (7, -5),
        (12, -1.5),
        (-15, -8),
        (4, 5),
        (-6, 7),
        (10, 9),
        (-12, 4),
        (2, -2),
        (16, 3),
    ]
    for index, (x, y) in enumerate(positions):
        echelle = (
            random.uniform(0.45, 1.25),
            random.uniform(0.4, 1.0),
            random.uniform(0.35, 0.85),
        )
        if y < 0:
            z = 0.08 + echelle[2] * 0.35
        else:
            z = hauteur_sable(y) + echelle[2] * 0.35
        materiau = materiaux["roche"] if index % 2 else materiaux["roche_claire"]
        obj = creer_ico(f"Rocher_{index + 1:02d}", (x, y, z), echelle, materiau, collection, 1)
        obj.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(0, math.pi))


def parenter(obj, parent):
    obj.parent = parent
    return obj


def construire_bateau(collection, materiaux):
    racine = bpy.data.objects.new("Bateau_pecheur", None)
    collection.objects.link(racine)
    racine.location = (-14, -18, 0.15)
    racine.rotation_euler.z = math.radians(-25)
    sections = [(-2.6, 0.75), (-1.8, 1.0), (1.4, 0.95), (2.8, 0.08)]
    vertices = []
    for y, largeur in sections:
        vertices.extend([(-largeur, y, 0.75), (largeur, y, 0.75), (0, y, -0.35)])
    faces = []
    for i in range(len(sections) - 1):
        a = i * 3
        b = (i + 1) * 3
        faces.append((a, a + 2, b + 2, b))
        faces.append((a + 2, a + 1, b + 1, b + 2))
    faces.append((0, 1, 2))
    faces.append((9, 11, 10))
    parenter(creer_mesh("Coque_bateau", vertices, faces, materiaux["bois_fonce"], collection), racine)
    parenter(creer_cube("Pont_bateau", (0, -0.2, 0.15), (1.3, 3.8, 0.12), materiaux["bois_clair"], collection), racine)
    for y in (-1.2, 1.2):
        parenter(creer_cube("Banc_bateau", (0, y, 0.65), (1.7, 0.35, 0.12), materiaux["bois_clair"], collection), racine)
    for cote in (-1, 1):
        points = [(cote * largeur, y, 0.75) for y, largeur in sections]
        parenter(creer_courbe("Rebord_coque", points, 0.055, materiaux["bois_clair"], collection), racine)
    parenter(creer_cube("Cabine_bateau", (0, -0.9, 1.25), (1.25, 1.4, 1.1), materiaux["bois"], collection, 0.025), racine)
    parenter(creer_cube("Toit_cabine_bateau", (0, -0.9, 1.85), (1.5, 1.65, 0.12), materiaux["bois_fonce"], collection), racine)
    parenter(creer_cube("Vitre_cabine_bateau", (0, -1.61, 1.4), (0.85, 0.05, 0.45), materiaux["verre"], collection), racine)
    parenter(creer_cylindre("Mat_bateau", (0, 1, 0.7), (0, 1, 3.4), 0.07, 0.05, materiaux["bois_fonce"], collection), racine)
    parenter(creer_poutre("Bout_horizontal", (0, 1, 2.8), (0, -1.8, 2.8), 0.07, 0.07, materiaux["bois_fonce"], collection), racine)
    parenter(creer_cube("Caisse_peche_1", (-0.35, -1.9, 0.55), (0.55, 0.55, 0.55), materiaux["bois_clair"], collection), racine)
    parenter(creer_cube("Caisse_peche_2", (0.35, -1.85, 0.48), (0.45, 0.45, 0.45), materiaux["bois"], collection), racine)
    parenter(creer_ico("Feu_bateau", (0, 1, 3.45), (0.09, 0.09, 0.09), materiaux["soleil"], collection, 1), racine)
    parenter(creer_ico("Bouee_mouillage", (2.8, 4.2, 0.15), (0.28, 0.28, 0.35), materiaux["bouee"], collection, 2), racine)
    points_cordage = [
        (0, 2.7, 0.75),
        (0.7, 3.2, 0.35),
        (1.5, 3.7, 0.18),
        (2.8, 4.2, 0.2),
    ]
    parenter(creer_courbe("Cordage_mouillage", points_cordage, 0.025, materiaux["cordage"], collection), racine)


def construire_ciel(collection, materiaux):
    creer_ico("Soleil_couchant", (-32, -58, 11), (2.8, 2.8, 2.8), materiaux["soleil"], collection, 3, True)
    nuages = [
        (-28, -35, 17, 1.2),
        (5, -45, 21, 1.5),
        (28, -20, 19, 1.1),
        (-42, 5, 20, 1.4),
        (18, 28, 23, 1.3),
    ]
    for index, (x, y, z, echelle) in enumerate(nuages):
        for partie in range(5):
            decalage = (
                random.uniform(-2.8, 2.8) * echelle,
                random.uniform(-0.8, 0.8) * echelle,
                random.uniform(-0.35, 0.55) * echelle,
            )
            dimensions = (
                random.uniform(2.0, 3.4) * echelle,
                random.uniform(1.1, 1.8) * echelle,
                random.uniform(0.7, 1.2) * echelle,
            )
            creer_ico(f"Nuage_{index + 1}_{partie + 1}", (x + decalage[0], y + decalage[1], z + decalage[2]), dimensions, materiaux["nuage"], collection, 1)


def orienter_vers(obj, cible):
    direction = Vector(cible) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def configurer_lumieres_camera(collection):
    scene = bpy.context.scene
    monde = scene.world or bpy.data.worlds.new("Ciel_tropical")
    scene.world = monde
    monde.use_nodes = True
    noeuds = monde.node_tree.nodes
    for noeud in list(noeuds):
        noeuds.remove(noeud)
    fond = noeuds.new("ShaderNodeBackground")
    sortie = noeuds.new("ShaderNodeOutputWorld")
    monde.node_tree.links.new(fond.outputs["Background"], sortie.inputs["Surface"])
    fond.inputs["Color"].default_value = (0.28, 0.55, 0.95, 1.0)
    fond.inputs["Strength"].default_value = 0.35
    donnees_soleil = bpy.data.lights.new("Soleil_couchant_lumiere", "SUN")
    donnees_soleil.energy = 2.2
    donnees_soleil.color = (1.0, 0.55, 0.28)
    donnees_soleil.angle = 0.12
    soleil = bpy.data.objects.new("Soleil_couchant_lumiere", donnees_soleil)
    collection.objects.link(soleil)
    soleil.location = (-30, -45, 18)
    orienter_vers(soleil, (0, 0, 0))
    donnees_remplissage = bpy.data.lights.new("Remplissage_ciel", "AREA")
    donnees_remplissage.energy = 550
    donnees_remplissage.color = (0.55, 0.72, 1.0)
    donnees_remplissage.shape = "DISK"
    donnees_remplissage.size = 15
    remplissage = bpy.data.objects.new("Remplissage_ciel", donnees_remplissage)
    collection.objects.link(remplissage)
    remplissage.location = (10, 15, 18)
    orienter_vers(remplissage, (0, 0, 2))
    donnees_camera = bpy.data.cameras.new("Camera_principale")
    camera = bpy.data.objects.new("Camera_principale", donnees_camera)
    collection.objects.link(camera)
    camera.location = (17, 20, 11)
    orienter_vers(camera, (-2, -5, 2))
    donnees_camera.lens = 45
    donnees_camera.clip_end = 300
    scene.camera = camera
    for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = engine
            break
        except (TypeError, ValueError):
            continue
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.unit_settings.system = "METRIC"
    try:
        scene.view_settings.view_transform = "AgX"
    except (TypeError, ValueError):
        pass


def analyser_arguments():
    arguments = sys.argv
    if "--" in arguments:
        arguments = arguments[arguments.index("--") + 1 :]
    else:
        arguments = []
    parser = argparse.ArgumentParser(description="Genere la scene Cabane sur la mer pour Blender 5.3")
    parser.add_argument("--output", help="Chemin du fichier .blend a enregistrer")
    parser.add_argument("--render", help="Chemin de l'image PNG a rendre")
    return parser.parse_known_args(arguments)[0]


def main():
    random.seed(SEED)
    reinitialiser_scene()
    materiaux = creer_materials()
    collections = {
        "terrain": creer_collection("01_Terrain"),
        "mer": creer_collection("02_Mer"),
        "cabane": creer_collection("03_Cabane_terrasse"),
        "foret": creer_collection("04_Foret_cocotiers"),
        "rochers": creer_collection("05_Rochers"),
        "bateau": creer_collection("06_Bateau_pecheur"),
        "ciel": creer_collection("07_Ciel_soleil_nuages"),
        "lumieres": creer_collection("08_Lumieres_camera"),
    }
    construire_terrain(collections["terrain"], materiaux)
    construire_mer(collections["mer"], materiaux)
    construire_cabane(collections["cabane"], materiaux)
    construire_foret(collections["foret"], materiaux)
    construire_rochers(collections["rochers"], materiaux)
    construire_bateau(collections["bateau"], materiaux)
    construire_ciel(collections["ciel"], materiaux)
    configurer_lumieres_camera(collections["lumieres"])
    scene = bpy.context.scene
    scene["description"] = "Cabane low-poly sur pilotis, plage tropicale et soleil couchant"
    scene["graine"] = SEED
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    arguments = analyser_arguments()
    if arguments.output:
        sortie = Path(arguments.output).expanduser().resolve()
        sortie.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(sortie))
    if arguments.render:
        rendu = Path(arguments.render).expanduser().resolve()
        rendu.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(rendu)
        bpy.ops.render.render(write_still=True)
    print(f"Scene generee : {len(bpy.data.objects)} objets, graine {SEED}")


if __name__ == "__main__":
    main()
