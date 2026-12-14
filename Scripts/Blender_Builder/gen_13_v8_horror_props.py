# -*- coding: utf-8 -*-
"""
gen_13_v8_horror_props.py
10 nuevos modelos 3D Low-Poly PBR de terror y narrativa ambiental para enriquecer las 5 salas:
  1. SM_Prop_BloodDecal      - Mancha irregular de sangre seca en el suelo (NoCollision)
  2. SM_Prop_WallChains      - Cadenas metalicas pesadas con gancho colgando del techo (NoCollision)
  3. SM_Prop_MedStretcher    - Camilla medica hospitalaria abandonada y manchada
  4. SM_Prop_OldTV           - Televisor CRT viejo sobre mueble con pantalla estatica tenue
  5. SM_Prop_HorrorCage      - Jaula de especimenes con barrotes doblados/oxidados
  6. SM_Prop_HazardBarrels   - Grupo de 3 bidones toxicos con charco biohazard luminoso
  7. SM_Prop_WarningSign3D   - Letrero tripode de suelo "CUARENTENA / PELIGRO" amarillo-rojo
  8. SM_Prop_BrokenPipeSteam - Valvula industrial rota con tuberia incandescente mural
  9. SM_Prop_ContainmentPod  - Capsula de contencion rota con base luminosa cian-verde
 10. SM_Prop_DebrisPile      - Escombros, tablones rotos y cinta de peligro para esquinas
"""
import math
import blender_utils as bu


def build_prop_blood_decal(output_dir):
    """Mancha organica irregular de sangre seca rasante al suelo (Z=0..0.008m, ~1.5x1.2m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_BloodDecal")
    b.add_cylinder((0.0, 0.0, 0.004), 0.56, 0.007, "Mat_Beast_Flesh", segments=9)
    b.add_cylinder((0.36, 0.22, 0.004), 0.32, 0.007, "Mat_Boss_RustRed", segments=7)
    b.add_cylinder((-0.34, -0.18, 0.004), 0.28, 0.007, "Mat_Beast_Flesh", segments=7)
    b.add_cylinder((0.18, -0.34, 0.004), 0.18, 0.007, "Mat_Boss_RustRed", segments=6)
    b.add_cylinder((-0.46, 0.26, 0.004), 0.14, 0.007, "Mat_Beast_Flesh", segments=6)
    return b.finish_and_export(output_dir)


def build_prop_wall_chains(output_dir):
    """Cadenas metalicas pesadas colgando desde techo/viga hacia abajo (Z=0 en anclaje, baja a -1.75m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_WallChains")
    # Placa de anclaje superior
    b.add_box((0.0, 0.0, -0.04), (0.24, 0.42, 0.08), "Mat_Steel_Dark")
    for cy, length_links in ((-0.14, 11), (0.14, 8)):
        for li in range(length_links):
            lz = -0.14 - li * 0.14
            rot_y = 90.0 if (li % 2 == 1) else 0.0
            b.add_box((0.0, cy, lz), (0.045, 0.09, 0.15), "Mat_Steel_Worn", rot_deg=(0.0, 0.0, rot_y))
        # Gancho oxidado al final de la cadena larga
        if length_links == 11:
            hz = -0.14 - length_links * 0.14
            b.add_box((0.0, cy, hz - 0.05), (0.05, 0.14, 0.14), "Mat_Boss_RustRed", rot_deg=(18.0, 0.0, 0.0))
            b.add_box((0.0, cy + 0.06, hz - 0.12), (0.04, 0.05, 0.12), "Mat_Boss_RustRed", rot_deg=(-25.0, 0.0, 0.0))
    return b.finish_and_export(output_dir)


def build_prop_med_stretcher(output_dir):
    """Camilla medica hospitalaria con ruedas y sabana manchada (1.92 x 0.78 x 0.90m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_MedStretcher")
    # Chasis metalico y patas con ruedas
    for sx in (-0.78, 0.78):
        for sy in (-0.30, 0.30):
            b.add_cylinder((sx, sy, 0.38), 0.028, 0.68, "Mat_Steel_Worn", segments=6)
            b.add_cylinder((sx, sy, 0.06), 0.065, 0.04, "Mat_Black_Matte", segments=8, rot_deg=(90.0, 0.0, 0.0))
    b.add_box((0.0, 0.0, 0.24), (1.54, 0.56, 0.04), "Mat_Steel_Dark")
    b.add_box((0.0, 0.0, 0.74), (1.92, 0.76, 0.07), "Mat_Steel_Worn")
    # Colchoneta sucia + almohada + mancha de sangre
    b.add_box((0.0, 0.0, 0.83), (1.84, 0.70, 0.12), "Mat_Zombie_Rags")
    b.add_box((-0.68, 0.0, 0.91), (0.34, 0.58, 0.09), "Mat_Earth_Muted", rot_deg=(0.0, 8.0, 0.0))
    b.add_box((0.14, 0.05, 0.895), (0.64, 0.42, 0.015), "Mat_Beast_Flesh", rot_deg=(0.0, 0.0, 12.0))
    # Barandillas laterales abatidas
    for sy in (-0.39, 0.39):
        b.add_box((0.0, sy, 0.86), (1.28, 0.03, 0.04), "Mat_Steel_Worn")
    return b.finish_and_export(output_dir)


def build_prop_old_tv(output_dir):
    """Televisor CRT viejo de terror sobre mesita con pantalla estatica cian tenue (0.68 x 0.78 x 1.24m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_OldTV")
    # Mesita de madera vieja
    for sx in (-0.28, 0.28):
        for sy in (-0.34, 0.34):
            b.add_box((sx, sy, 0.30), (0.06, 0.06, 0.60), "Mat_Wood_Dark")
    b.add_box((0.0, 0.0, 0.60), (0.64, 0.78, 0.06), "Mat_Wood_Dark")
    # Carcasa CRT + trasera abultada
    b.add_box((0.02, 0.0, 0.90), (0.48, 0.66, 0.54), "Mat_Charcoal_Cloth")
    b.add_box((-0.24, 0.0, 0.90), (0.22, 0.44, 0.36), "Mat_Black_Matte")
    # Pantalla CRT luminosa tenue (estatica) + perillas laterales
    b.add_box((0.265, -0.05, 0.91), (0.02, 0.46, 0.38), "Mat_BioTank_Glow")
    for kz in (0.78, 0.86, 0.94):
        b.add_cylinder((0.265, 0.25, kz), 0.028, 0.03, "Mat_Steel_Worn", segments=8, rot_deg=(0.0, 90.0, 0.0))
    # Antenas de conejo torcidas arriba
    b.add_cylinder((0.0, -0.06, 1.32), 0.010, 0.38, "Mat_Steel_Worn", segments=6, rot_deg=(28.0, 0.0, 0.0))
    b.add_cylinder((0.0,  0.08, 1.30), 0.010, 0.34, "Mat_Steel_Worn", segments=6, rot_deg=(-22.0, 12.0, 0.0))
    return b.finish_and_export(output_dir)


def build_prop_horror_cage(output_dir):
    """Jaula oxidada de contencion de especimenes con barrotes doblados (1.28 x 1.28 x 1.62m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_HorrorCage")
    # Base y techo de hierro oxidado
    b.add_box((0.0, 0.0, 0.06), (1.28, 1.28, 0.12), "Mat_Boss_Iron")
    b.add_box((0.0, 0.0, 1.56), (1.28, 1.28, 0.10), "Mat_Boss_Iron")
    # Postes de esquina
    for sx in (-0.60, 0.60):
        for sy in (-0.60, 0.60):
            b.add_box((sx, sy, 0.81), (0.09, 0.09, 1.46), "Mat_Boss_RustRed")
    # Barrotes en 3 lados + lado frontal forzado/doblado
    for off in (-0.36, -0.12, 0.12, 0.36):
        b.add_cylinder((-0.60, off, 0.81), 0.024, 1.42, "Mat_Steel_Dark", segments=6)
        b.add_cylinder((off, -0.60, 0.81), 0.024, 1.42, "Mat_Steel_Dark", segments=6)
        b.add_cylinder((off,  0.60, 0.81), 0.024, 1.42, "Mat_Steel_Dark", segments=6)
        if abs(off) > 0.2:
            b.add_cylinder((0.60, off, 0.81), 0.024, 1.42, "Mat_Steel_Worn", segments=6, rot_deg=(off * 24.0, 0.0, 0.0))
    # Mancha de sangre dentro de la jaula
    b.add_cylinder((0.08, -0.05, 0.125), 0.36, 0.01, "Mat_Beast_Flesh", segments=8)
    return b.finish_and_export(output_dir)


def build_prop_hazard_barrels(output_dir):
    """Grupo de 3 bidones quimicos (uno volcado) con charco toxico luminoso (1.45 x 1.30 x 1.05m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_HazardBarrels")
    # Charco toxico en el suelo
    b.add_cylinder((0.18, 0.12, 0.008), 0.62, 0.012, "Mat_Zombie_Eye", segments=10)
    # 2 bidones de pie
    for bx, by, mat_b in ((-0.32, -0.26, "Mat_Hazard_Yellow"), (-0.28, 0.36, "Mat_Boss_RustRed")):
        b.add_cylinder((bx, by, 0.50), 0.28, 1.00, mat_b, segments=10)
        for rz in (0.18, 0.50, 0.82):
            b.add_cylinder((bx, by, rz), 0.295, 0.04, "Mat_Steel_Dark", segments=10)
    # 1 bidon volcado derramando liquido toxico
    b.add_cylinder((0.36, -0.04, 0.28), 0.27, 0.96, "Mat_Hazard_Yellow", segments=10, rot_deg=(0.0, 90.0, 24.0))
    b.add_cylinder((0.36, -0.04, 0.28), 0.285, 0.05, "Mat_Steel_Dark", segments=10, rot_deg=(0.0, 90.0, 24.0))
    return b.finish_and_export(output_dir)


def build_prop_warning_sign_3d(output_dir):
    """Senal tripode de suelo de cuarentena/peligro biologico (0.64 x 0.72 x 1.12m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_WarningSign3D")
    for side in (-1.0, 1.0):
        b.add_box((side * 0.18, 0.0, 0.52), (0.04, 0.66, 1.06), "Mat_Hazard_Yellow", rot_deg=(0.0, side * 14.0, 0.0))
        b.add_box((side * 0.22, 0.0, 0.62), (0.02, 0.50, 0.36), "Mat_Black_Matte", rot_deg=(0.0, side * 14.0, 0.0))
        b.add_box((side * 0.24, 0.0, 0.62), (0.02, 0.32, 0.10), "Mat_FX_WarningRed", rot_deg=(0.0, side * 14.0, 0.0))
    b.add_box((0.0, 0.0, 1.04), (0.12, 0.68, 0.06), "Mat_Steel_Dark")
    return b.finish_and_export(output_dir)


def build_prop_broken_pipe_steam(output_dir):
    """Valvula mural rota con tubo industrial y nucleo caliente (sale +X 0..0.44m, alto Z 0..1.45m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_BrokenPipeSteam")
    b.add_box((0.06, 0.0, 0.72), (0.12, 0.72, 1.44), "Mat_Boss_Iron")
    b.add_cylinder((0.24, -0.18, 0.72), 0.08, 1.40, "Mat_Boss_RustRed", segments=8)
    b.add_cylinder((0.24,  0.18, 0.72), 0.08, 1.40, "Mat_Steel_Dark", segments=8)
    # Valvula roja giratoria + grieta incandescente
    b.add_cylinder((0.36, -0.18, 0.76), 0.18, 0.05, "Mat_FX_WarningRed", segments=8, rot_deg=(0.0, 90.0, 0.0))
    b.add_box((0.34, 0.18, 0.58), (0.08, 0.12, 0.24), "Mat_Boss_Core")
    return b.finish_and_export(output_dir)


def build_prop_containment_pod(output_dir):
    """Capsula cilindrica de cuarentena agrietada/vacia (diametro 1.28m, alto 2.38m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_ContainmentPod")
    b.add_cylinder((0.0, 0.0, 0.18), 0.66, 0.36, "Mat_Steel_Dark", segments=10)
    b.add_cylinder((0.0, 0.0, 0.38), 0.54, 0.08, "Mat_BioTank_Glow", segments=10)
    b.add_cylinder((0.0, 0.0, 2.22), 0.66, 0.30, "Mat_Steel_Dark", segments=10)
    # 3 puntales verticales + cristal roto en 2 mitades (sin cerrar frente para simular escape!)
    for a_deg in (90.0, 210.0, 330.0):
        ar = math.radians(a_deg)
        b.add_box((math.cos(ar) * 0.58, math.sin(ar) * 0.58, 1.24), (0.10, 0.10, 1.88), "Mat_Boss_Iron", rot_deg=(0.0, 0.0, a_deg))
    # Pedazos de vidrio/panel trasero intacto
    b.add_box((-0.44, 0.0, 1.24), (0.06, 0.82, 1.72), "Mat_BioTank_Glow")
    b.add_box((0.20, 0.32, 0.54), (0.08, 0.24, 0.36), "Mat_BioTank_Glow", rot_deg=(12.0, 0.0, 35.0))
    return b.finish_and_export(output_dir)


def build_prop_debris_pile(output_dir):
    """Monton bajo de escombros, tablones rotos y ladrillos para rincones (1.35 x 1.05 x 0.48m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_DebrisPile")
    b.add_box((0.0, 0.0, 0.14), (1.15, 0.92, 0.28), "Mat_Earth_Muted", rot_deg=(4.0, -5.0, 12.0))
    b.add_box((-0.24, 0.18, 0.28), (0.68, 0.54, 0.24), "Mat_Charcoal_Cloth", rot_deg=(-8.0, 6.0, -18.0))
    b.add_box((0.28, -0.14, 0.24), (0.58, 0.42, 0.22), "Mat_Boss_Iron", rot_deg=(6.0, -10.0, 24.0))
    # Tablones rotos sobresaliendo
    b.add_box((0.06, 0.12, 0.36), (1.32, 0.16, 0.05), "Mat_Wood_Dark", rot_deg=(14.0, -18.0, 22.0))
    b.add_box((-0.12, -0.20, 0.34), (1.18, 0.14, 0.05), "Mat_Leather_Brown", rot_deg=(-12.0, 16.0, -30.0))
    return b.finish_and_export(output_dir)
