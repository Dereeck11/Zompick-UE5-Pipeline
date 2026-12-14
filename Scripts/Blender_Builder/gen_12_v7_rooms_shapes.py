# -*- coding: utf-8 -*-
"""
gen_12_v7_rooms_shapes.py
Modelos 3D Low-Poly PBR para dar identidad y forma arquitectonica UNICA a cada una de las 5 salas:
  - Sala 1 (Casa Abandonada): SM_Prop_SofaRuined, SM_Prop_DiningTable, SM_Prop_Bookshelf,
                              SM_Prop_BoardedWindow, SM_Arch_HouseRafter
  - Sala 2 (Almacen en Cruz): SM_Arch_OverheadCrane
  - Sala 3 (BioLab Octogonal): SM_Prop_LabTable, SM_Arch_LabSkylight
  - Sala 4 (Tunel Hexagonal Turbinas): SM_Arch_TunnelRib
  - Sala 5 (Rotonda Circular OMEGA-09): SM_Arch_ArenaDomeRing, SM_Arch_BossPedestal
"""
import math
import blender_utils as bu


# =============================================================================
# SALA 1: CASA ABANDONADA (Muebles derruidos, tablones y cerchas de techo)
# =============================================================================
def build_prop_sofa_ruined(output_dir):
    """Sofa viejo volcado/rasgado como cobertura domestica (2.00 x 0.90 x 0.94m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_SofaRuined")
    # Base de madera + patas cortas
    b.add_box((0.0, 0.0, 0.16), (0.86, 1.98, 0.18), "Mat_Wood_Dark")
    # Cojines rasgados (asiento inclinado)
    b.add_box((0.04, -0.46, 0.34), (0.74, 0.88, 0.20), "Mat_Earth_Muted", rot_deg=(3.0, -4.0, 2.0))
    b.add_box((0.02,  0.46, 0.35), (0.74, 0.88, 0.20), "Mat_Zombie_Rags", rot_deg=(-4.0, 3.0, -3.0))
    # Respaldo acolchado con inclinacion y rotura lateral
    b.add_box((-0.34, 0.0, 0.64), (0.24, 1.96, 0.62), "Mat_Earth_Muted", rot_deg=(0.0, -10.0, 0.0))
    b.add_box((-0.30, -0.35, 0.68), (0.14, 0.78, 0.44), "Mat_Leather_Brown", rot_deg=(2.0, -10.0, 0.0))
    # Reposabrazos izquierdo y derecho
    for sy in (-0.90, 0.90):
        b.add_box((0.0, sy, 0.46), (0.88, 0.22, 0.48), "Mat_Leather_Brown")
    return b.finish_and_export(output_dir)


def build_prop_dining_table(output_dir):
    """Mesa pesada de comedor volcada de costado como barricada casera (0.68 x 1.96 x 1.06m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_DiningTable")
    # Tablero de madera grueso volcado casi verticalmente como escudo
    b.add_box((0.0, 0.0, 0.54), (0.12, 1.96, 1.02), "Mat_Wood_Dark", rot_deg=(0.0, -8.0, 0.0))
    b.add_box((0.06, 0.0, 0.54), (0.04, 1.80, 0.86), "Mat_Leather_Brown", rot_deg=(0.0, -8.0, 0.0))
    # Patas sobresaliendo hacia atras (-X) para sostenerla inclinada
    for sy in (-0.78, 0.78):
        for sz in (0.16, 0.86):
            b.add_box((-0.34, sy, sz), (0.62, 0.11, 0.11), "Mat_Wood_Dark", rot_deg=(0.0, -6.0, 0.0))
    # Tablon roto clavado en diagonal
    b.add_box((0.10, 0.08, 0.62), (0.05, 1.48, 0.14), "Mat_Earth_Muted", rot_deg=(16.0, -8.0, 0.0))
    return b.finish_and_export(output_dir)


def build_prop_bookshelf(output_dir):
    """Librero de madera viejo pegado al muro (0.48 x 1.44 x 2.24m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_Bookshelf")
    # Laterales, trasera y techo
    b.add_box((-0.20, 0.0, 1.12), (0.06, 1.42, 2.24), "Mat_Wood_Dark")
    for sy in (-0.68, 0.68):
        b.add_box((0.0, sy, 1.12), (0.46, 0.08, 2.24), "Mat_Wood_Dark")
    for sz in (0.08, 0.62, 1.14, 1.66, 2.20):
        b.add_box((0.0, 0.0, sz), (0.44, 1.38, 0.07), "Mat_Wood_Dark", rot_deg=(2.5 if sz == 1.14 else 0.0, 0.0, 0.0))
    # Bloques de libros viejos variados en los estantes
    book_mats = ["Mat_Boss_RustRed", "Mat_Olive_Drab", "Mat_Leather_Brown", "Mat_Charcoal_Cloth", "Mat_Earth_Muted"]
    for ri, sz in enumerate((0.26, 0.80, 1.32, 1.84)):
        for bi in range(5):
            by = -0.50 + bi * 0.24
            bh = 0.26 + ((ri + bi) % 3) * 0.04
            b.add_box((0.02, by, sz + bh * 0.5 - 0.10), (0.28, 0.16, bh), book_mats[(ri + bi) % len(book_mats)],
                      rot_deg=(12.0 if (bi == 2 and ri == 1) else 0.0, 0.0, 0.0))
    return b.finish_and_export(output_dir)


def build_prop_boarded_window(output_dir):
    """Ventana rota de casa clausurada con tablones cruzados (sale +X 0..0.18m, ancho Y 1.64m, alto Z 1.76m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_BoardedWindow")
    # Hueco oscuro + marco de madera
    b.add_box((0.04, 0.0, 0.88), (0.06, 1.48, 1.62), "Mat_Black_Matte")
    for sy in (-0.78, 0.78):
        b.add_box((0.08, sy, 0.88), (0.12, 0.12, 1.76), "Mat_Wood_Dark")
    for sz in (0.06, 1.70):
        b.add_box((0.08, 0.0, sz), (0.14, 1.68, 0.12), "Mat_Wood_Dark")
    # Tablones clavados desiguales
    for sz, roll in ((0.36, 4.0), (0.76, -6.0), (1.14, 5.0), (1.46, -3.5)):
        b.add_box((0.15, 0.0, sz), (0.05, 1.78, 0.18), "Mat_Leather_Brown", rot_deg=(roll, 0.0, 0.0))
    return b.finish_and_export(output_dir)


def build_arch_house_rafter(output_dir):
    """Cercha de madera de techo a dos aguas (span Y +-6.4m = 12.8m, base en Z=0, cumbrera en Z=+1.18m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Arch_HouseRafter")
    # Tirante horizontal inferior
    b.add_box((0.0, 0.0, 0.08), (0.20, 12.8, 0.22), "Mat_Wood_Dark")
    # Pendolon central y diagonales de cercha
    b.add_box((0.0, 0.0, 0.62), (0.18, 0.22, 1.06), "Mat_Wood_Dark")
    for side in (-1.0, 1.0):
        b.add_box((0.0, side * 3.25, 0.64), (0.22, 6.65, 0.24), "Mat_Wood_Dark", rot_deg=(-side * 10.2, 0.0, 0.0))
        b.add_box((0.0, side * 1.95, 0.36), (0.16, 2.20, 0.14), "Mat_Leather_Brown", rot_deg=(side * 18.0, 0.0, 0.0))
    # Placa metalica de union en la cumbrera
    b.add_box((0.0, 0.0, 1.12), (0.26, 0.56, 0.26), "Mat_Steel_Dark")
    return b.finish_and_export(output_dir)


# =============================================================================
# SALA 2: ALMACEN EN CRUZ (Grua puente industrial en techo)
# =============================================================================
def build_arch_overhead_crane(output_dir):
    """Viga de grua puente amarilla industrial con polipasto (span Y +-7.4m = 14.8m, top Z=0)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Arch_OverheadCrane")
    for ox in (-0.36, 0.36):
        b.add_box((ox, 0.0, -0.34), (0.24, 14.8, 0.52), "Mat_Hazard_Yellow")
        b.add_box((ox, 0.0, -0.06), (0.30, 14.8, 0.10), "Mat_Steel_Dark")
    # Carro polipasto central + gancho recogido arriba
    b.add_box((0.0, -1.2, -0.48), (1.15, 1.45, 0.42), "Mat_Steel_Dark")
    b.add_cylinder((0.0, -1.2, -0.78), 0.24, 0.36, "Mat_Steel_Worn", segments=8, rot_deg=(90.0, 0.0, 0.0))
    b.add_box((0.0, -1.2, -1.16), (0.12, 0.28, 0.44), "Mat_Hazard_Yellow")
    return b.finish_and_export(output_dir)


# =============================================================================
# SALA 3: BIOLAB OCTOGONAL (Mesa cientifica + Cupula luminosa octogonal)
# =============================================================================
def build_prop_lab_table(output_dir):
    """Mesa de laboratorio de acero inoxidable con monitor bio-esmeralda y frascos (0.82 x 1.86 x 0.96m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_LabTable")
    # Estructura metalica inferior + tablero superior limpio
    b.add_box((0.0, 0.0, 0.88), (0.82, 1.86, 0.10), "Mat_Steel_Worn")
    b.add_box((0.0, 0.0, 0.44), (0.72, 1.72, 0.78), "Mat_Steel_Dark")
    b.add_box((0.37, 0.0, 0.46), (0.04, 1.56, 0.62), "Mat_Concrete_Stone")
    # Monitor holografico / consola verde sobre la mesa + 3 cilindros de muestras
    b.add_box((-0.14, -0.45, 1.14), (0.10, 0.54, 0.38), "Mat_Black_Matte", rot_deg=(0.0, 12.0, 0.0))
    b.add_box((-0.09, -0.45, 1.14), (0.04, 0.46, 0.30), "Mat_Bio_Glow", rot_deg=(0.0, 12.0, 0.0))
    for vy in (0.18, 0.40, 0.62):
        b.add_cylinder((0.05, vy, 1.08), 0.065, 0.28, "Mat_Bio_Glow", segments=8)
        b.add_cylinder((0.05, vy, 1.24), 0.072, 0.05, "Mat_Steel_Dark", segments=8)
    return b.finish_and_export(output_dir)


def build_arch_lab_skylight(output_dir):
    """Anillo luminoso octogonal de techo de laboratorio (radio 4.2m, top en Z=0, NoCollision)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Arch_LabSkylight")
    segs = 8
    rad = 4.2
    seg_len = 2.0 * rad * math.tan(math.pi / segs) + 0.18
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs + (math.pi / segs)
        px = math.cos(ang) * rad
        py = math.sin(ang) * rad
        yaw = math.degrees(ang)
        b.add_box((px, py, -0.22), (0.36, seg_len, 0.44), "Mat_Steel_Dark", rot_deg=(0.0, 0.0, yaw))
        b.add_box((px * 0.94, py * 0.94, -0.34), (0.14, seg_len * 0.88, 0.12), "Mat_Bio_Glow", rot_deg=(0.0, 0.0, yaw))
    # 4 tirantes cruzados hacia el anillo central
    for deg in (0.0, 45.0, 90.0, 135.0):
        b.add_box((0.0, 0.0, -0.18), (0.20, rad * 1.96, 0.28), "Mat_Steel_Worn", rot_deg=(0.0, 0.0, deg))
    b.add_cylinder((0.0, 0.0, -0.26), 0.95, 0.26, "Mat_Bio_Glow", segments=8)
    return b.finish_and_export(output_dir)


# =============================================================================
# SALA 4: TUNEL HEXAGONAL DE TURBINAS (Arco industrial achaflanado)
# =============================================================================
def build_arch_tunnel_rib(output_dir):
    """Arco estructural hexagonal tipo tunel/reactor (ancho Y +-7.0m, alto Z 0..5.8m, NoCollision)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Arch_TunnelRib")
    # Columnas verticales bajas en ambos lados (Z 0..3.7m)
    for side in (-1.0, 1.0):
        b.add_box((0.0, side * 6.72, 1.85), (0.54, 0.42, 3.70), "Mat_Steel_Dark")
        b.add_box((0.0, side * 6.50, 1.15), (0.38, 0.16, 0.80), "Mat_Hazard_Yellow")
        # Chaflan superior inclinado a 45 deg formando techo hexagonal (Y: +-6.72 -> +-4.4, Z: 3.6 -> 5.75)
        b.add_box((0.0, side * 5.52, 4.65), (0.56, 3.20, 0.46), "Mat_Boss_Iron", rot_deg=(-side * 42.0, 0.0, 0.0))
        b.add_box((0.0, side * 5.42, 4.55), (0.32, 2.80, 0.16), "Mat_Steel_Worn", rot_deg=(-side * 42.0, 0.0, 0.0))
    # Tramo horizontal de corona superior (Y +-4.6m, Z=5.62m)
    b.add_box((0.0, 0.0, 5.60), (0.58, 9.20, 0.42), "Mat_Steel_Dark")
    b.add_box((0.0, 0.0, 5.36), (0.38, 8.80, 0.10), "Mat_Boss_RustRed")
    return b.finish_and_export(output_dir)


# =============================================================================
# SALA 5: ROTONDA CIRCULAR OMEGA-09 (Halo cenital + Pedestal del Jefe)
# =============================================================================
def build_arch_arena_dome_ring(output_dir):
    """Gran anillo cenital circular de 16 segmentos sobre la Rotonda de OMEGA-09 (radio 8.4m, top Z=0)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Arch_ArenaDomeRing")
    segs = 16
    for rad, h_off, thick, mat_n in ((8.4, -0.32, 0.56, "Mat_Boss_Iron"), (5.0, -0.52, 0.40, "Mat_Steel_Dark")):
        seg_len = 2.0 * rad * math.tan(math.pi / segs) + 0.20
        for i in range(segs):
            ang = (2.0 * math.pi * i) / segs
            px = math.cos(ang) * rad
            py = math.sin(ang) * rad
            yaw = math.degrees(ang)
            b.add_box((px, py, h_off), (thick, seg_len, 0.46), mat_n, rot_deg=(0.0, 0.0, yaw))
            if rad < 6.0 and i % 2 == 0:
                b.add_box((px * 0.94, py * 0.94, h_off - 0.18), (0.14, seg_len * 0.85, 0.12), "Mat_Boss_Core", rot_deg=(0.0, 0.0, yaw))
    # 8 radios estructurales conectando el anillo exterior con el nucleo cenital
    for i in range(8):
        ang = (math.pi * i) / 4.0
        b.add_box((math.cos(ang) * 4.4, math.sin(ang) * 4.4, -0.34), (7.6, 0.34, 0.36), "Mat_Boss_RustRed", rot_deg=(0.0, 0.0, math.degrees(ang)))
    b.add_cylinder((0.0, 0.0, -0.58), 1.45, 0.36, "Mat_Boss_Core", segments=12)
    return b.finish_and_export(output_dir)


def build_arch_boss_pedestal(output_dir):
    """Pedestal circular/octogonal blindado con anillo carmesi donde emerge OMEGA-09 (radio 2.0m, alto 0.18m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Arch_BossPedestal")
    b.add_cylinder((0.0, 0.0, 0.06), 2.05, 0.12, "Mat_Boss_Iron", segments=12)
    b.add_cylinder((0.0, 0.0, 0.14), 1.65, 0.08, "Mat_Steel_Dark", segments=12)
    # 12 segmentos luminosos carmesi alrededor de la compuerta del reactor
    segs = 12
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs
        b.add_box((math.cos(ang) * 1.82, math.sin(ang) * 1.82, 0.15), (0.14, 0.62, 0.06),
                  "Mat_Boss_Core" if i % 2 == 0 else "Mat_Hazard_Yellow", rot_deg=(0.0, 0.0, math.degrees(ang)))
    return b.finish_and_export(output_dir)
