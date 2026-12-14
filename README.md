# ZOMPICK — FPS Survival Horror en Unreal Engine 5.7 + Pipeline Procedural en Python

![Unreal Engine 5.7](https://img.shields.io/badge/Unreal%20Engine-5.7-0E1128?logo=unrealengine&logoColor=white)
![Python](https://img.shields.io/badge/Runtime%20%26%20Pipeline-Python%203-3776AB?logo=python&logoColor=white)
![Blender](https://img.shields.io/badge/3D%20Procedural-Blender%20bpy-E87D0D?logo=blender&logoColor=white)
![PBR](https://img.shields.io/badge/Materials-PBR%20ORM%20(NumPy%20%2B%20Pillow)-2E7D32)

**ZOMPICK** es un videojuego **FPS (First-Person Shooter) de supervivencia y terror zombi** construido en **Unreal Engine 5.7** con una arquitectura híbrida de **Blueprints + Motor Runtime en Python (`9,912` líneas en `zompick_runtime.py`)** y un **pipeline completamente automatizado en Python** para modelado 3D procedural en Blender, generación de texturas PBR/ORM y ensamblaje reproducible de niveles, UI UMG y audio en Unreal Engine.

> **Nota sobre este repositorio:** Para mantener el repositorio liviano y fácil de inspeccionar, se incluye el código fuente completo del motor runtime, el pipeline de Blender (`Blender_Builder`), el generador PBR (`Texture_Builder`), los scripts de automatización de UE5 (`UE5_Builder`), el descriptor `Zompick.uproject`, los manifiestos, créditos de licencias y capturas showcase. Los binarios pesados generados (`.uasset`, `.umap`, `.fbx`, `Intermediate/`, `Saved/`) se excluyen intencionalmente.

---

## Galería del Pipeline 3D y PBR

| Arsenal Procedural (30 Armas) | Enemigos y Sabuesos Mutantes |
| :---: | :---: |
| ![Weapons Showcase](showcase/aaa_weapons_showcase.png) | ![Zombies and Dogs Showcase](showcase/aaa_zombies_and_dogs.png) |

| Jefe Final OMEGA-09 y Proyectiles | Hoja de Texturas PBR Procedurales (Albedo / Normal / ORM) |
| :---: | :---: |
| ![Boss and Projectiles](showcase/aaa_boss_and_projectiles.png) | ![PBR Texture Sheet](showcase/preview_sheet.png) |

---

## Arquitectura Técnica

```mermaid
flowchart TD
    subgraph Offline["Pipeline Procedural Offline (Python)"]
        BB["Blender_Builder (bpy): Generación y exportación .FBX de armas, enemigos, salas y props"]
        TB["Texture_Builder (NumPy + Pillow): Ruido fBm periódico, Normal Maps tangentes, ORM y UI RGBA"]
    end

    subgraph UE5["Unreal Engine 5.7 (Editor + Runtime)"]
        Init["Content/Python/init_unreal.py (Bridge del Editor)"]
        Build["Scripts/UE5_Builder/01..36 (Importación PBR/Mixamo, Mapas, Blueprints, UMG, Audio)"]
        Runtime["zompick_runtime.py (9,912 líneas — Bucle tick 60 FPS)"]
        Init --> Runtime
        BB --> Build
        TB --> Build
        Build --> Runtime
    end

    subgraph Systems["Sistemas de Gameplay en Tiempo Real"]
        Combat["Raycast Físico + Intersección Analítica Esfera/Cápsula (Headshot 2.2x)"]
        AI["Object Pooling + IA de Hordas + Jefe Final 3 Fases"]
        AudioUI["Audio 3D con Ducking Automático + 6 Widgets UMG"]
    end

    Runtime --> Combat
    Runtime --> AI
    Runtime --> AudioUI
```

---

## Aspectos Destacados de Ingeniería

- **Motor Runtime en Python (`Scripts/UE5_Builder/zompick_runtime.py`):**
  - **Combate FPS por Raycast puro (sin autoapuntado):** `line_trace_single` contra geometría del nivel combinado con intersección analítica rayo-esfera (`_ray_sphere_intersect`) y rayo-cápsula (`_ray_capsule_intersect`) con hitboxes calibradas por arquetipo (zombis, mutantes pesados, cuadrúpedos, arrastrándose y Jefe Final).
  - **Object Pooling en memoria:** enemigos, proyectiles, casquillos, explosiones y drops se pre-instancian y reciclan dinámicamente sin `SpawnActor`/`DestroyActor` durante el combate, evitando picos de frame time.
  - **Progresión por 5 sectores interconectados:** Casa Abandonada, Almacén en Cruz, BioLab Octogonal, Túnel de Turbinas y Rotonda del Jefe Final **OMEGA-09** (combate de 3 fases + curas periódicas), con Caja Militar, Máquina de Mejora Sci-Fi y arsenal de **30 armas**.
  - **Optimización de rendimiento:** perfiles automáticos de CVars (SSR, TSR al 82%, niebla volumétrica ligera, 120 FPS) y audio ambiental con *ducking* dinámico.
- **Generador 3D Procedural (`Scripts/Blender_Builder/`):** más de 40 scripts Python que construyen y exportan en lote (`blender --background --python`) armas, enemigos, estructuras modulares, props de terror y renders de vista previa.
- **Generador PBR Procedural (`Scripts/Texture_Builder/`):** algoritmos en `NumPy` y `Pillow` para generar texturas 100% *tileables* (ruido fBm periódico, derivación de Normal Maps en espacio tangente y empaquetado ORM: `R=AO`, `G=Roughness`, `B=Metallic`) además de elementos HUD/menús en RGBA.

---

## Estructura del Repositorio

```text
Zompick-UE5-Pipeline/
├── Zompick.uproject             # Descriptor de proyecto Unreal Engine 5.7
├── CREDITS_AUDIO.txt            # Atribuciones de audio libre (CC0 / CC-BY 3.0)
├── Content/Python/
│   └── init_unreal.py           # Inicialización automática del puente y runtime al abrir UE5
├── Scripts/
│   ├── UE5_Builder/             # Motor runtime (zompick_runtime.py), UI UMG, scripts de fases 00–36, mixamo_config.json
│   ├── Blender_Builder/         # Scripts bpy de modelado 3D procedural y materiales JSON
│   └── Texture_Builder/         # Generadores PBR/UI con NumPy/Pillow y manifiestos JSON
├── docs/
│   └── GUIA_ESTUDIO_ZOMPICK.md  # Documentación técnica completa (arquitectura, sistemas y Q&A)
└── showcase/                    # Renders generados por el pipeline (armas, enemigos, jefe y texturas)
```

> Para una explicación exhaustiva de cada sistema (progresión, matemáticas de raycast, optimización PBR/ORM y preguntas técnicas), consulta [docs/GUIA_ESTUDIO_ZOMPICK.md](docs/GUIA_ESTUDIO_ZOMPICK.md).

---

## Autor

**Dereeck Baruc Laínez Castellanos**  
Estudiante de Ingeniería en Computación — Universidad Tecnológica de Honduras (UTH)  
GitHub: [@Dereeck11](https://github.com/Dereeck11)
