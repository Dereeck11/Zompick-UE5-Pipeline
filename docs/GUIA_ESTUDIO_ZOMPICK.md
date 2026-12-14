# Guía de Estudio y Exposición — Proyecto ZOMPICK (Unreal Engine 5.7)

> Esta guía está diseñada para que puedas **entender, estudiar y explicar de principio a fin** cómo está construido **ZOMPICK**, tanto a nivel de jugabilidad como a nivel técnico (arquitectura, programación, gráficos 3D/PBR, audio, IA y optimización).

---

## 1. Resumen Ejecutivo (Cómo presentarlo en 30 segundos)

**ZOMPICK** es un videojuego **FPS (First-Person Shooter) de supervivencia y terror zombi** desarrollado en **Unreal Engine 5.7**, con arquitectura híbrida de **Blueprints + Motor Runtime en Python (`9,405` líneas)** y pipeline automatizado de generación e importación de assets 3D/PBR.

- **Objetivo del jugador:** sobrevivir a través de **5 sectores interconectados** con estética y atmósfera propias, derrotar hordas variadas de zombis y sabuesos mutantes, conseguir la **Llave Dorada** de cada sector, mejorar su arsenal entre **30 armas** usando la **Caja Militar (500 pts)** y la **Máquina de Mejora (3000 pts)**, y derrotar al **Jefe Final OMEGA-09** (3 fases) en la Rotonda final.
- **Cifras reales del proyecto:**
  - **10 personajes esqueletales 3D** y **25 animaciones reales** (Mixamo + Sketchfab).
  - **30 armas** (cuerpo a cuerpo, pistolas, escopetas, rifles, francotiradores, lanzacohetes y armas de energía).
  - **194 modelos 3D**, **249 texturas PBR (2K/4K)**, **139 materiales/instancias**, **84 archivos de audio** y **6 pantallas de interfaz UMG**.

---

## 2. Arquitectura General del Juego

1. Al abrir `Zompick.uproject`, Unreal Engine 5.7 ejecuta automáticamente `Content/Python/init_unreal.py`.
2. `init_unreal.py` registra el puente del editor (`ZompickEditorBridge`) y carga el motor principal `Scripts/UE5_Builder/zompick_runtime.py`.
3. Al iniciar **Play-In-Editor (PIE)**, el runtime detecta el nivel `Lvl_FirstPerson`, localiza los actores pre-colocados mediante **Tags** (`ZompickPooledEnemy`, `ZompickUpgradeMachine`, `ZompickRoomDoor`, etc.), inicializa los pools en memoria, carga `mixamo_config.json` y ejecuta el bucle principal `tick(world, dt)` que coordina:
   - Máquina de estados (`MAIN_MENU`, `PLAYING`, `PAUSED`, `DYING`, `BOSS_DYING`, `GAME_OVER`, `VICTORY`).
   - Combate FPS por Raycast puro + hitboxes + explosiones diferenciadas.
   - IA de enemigos + Object Pooling + Jefe Final en 3 fases.
   - Progresión de los 5 sectores (puertas, llaves, Caja Militar, Máquina de Mejora).
   - Audio 3D espacializado + música ambiental con *ducking* automático.
   - Interfaz UMG (6 widgets `WBP_*`).

---

## 3. Estructura de Carpetas del Proyecto

| Carpeta / Archivo | Cantidad / Tamaño | Qué contiene y para qué sirve |
|---|---|---|
| `Zompick.uproject` | Archivo raíz | Descriptor del proyecto UE 5.7 y plugins habilitados (Python, Modeling, etc.). |
| `Content/FirstPerson/Lvl_FirstPerson` | Nivel principal | Mapa completo con los 5 sectores, iluminación, puertas, brechas, cajas, máquinas y actores en pool. |
| `Content/Blueprints/` | 36 assets | Clases base del jugador, GameMode y enemigos (`BP_ZombieSlow`, `BP_ZombieFat`, `BP_ZombieDwarf`, `BP_BeastFast`, `BP_FinalBoss`). |
| `Content/Mixamo/` | 87 assets | 8 personajes humanoides/monstruos 3D y 18 animaciones de combate, marcha, carrera y muerte. |
| `Content/Hellhound_Realistic/` y `MagmaHound_Realistic/` | 36 assets | 2 modelos 3D realistas de perros (Hell Hound 28.4k tris + Magma Hound 12.5k tris) con PBR y animaciones. |
| `Content/Models/` | 194 assets | Las 30 armas, brazos FPS, casquillos 3D, arquitectura de salas y la Máquina de Mejora Sci-Fi (`SM_UpgradeBench_SciFi`). |
| `Content/Textures/` y `Content/Materials/` | 249 tex / 139 mat | Texturas PBR 2K/4K (AmbientCG CC0 y Substance Painter), materiales maestros (`M_Zompick_TexturedActor`, `M_FX_MissileFireball`) e instancias. |
| `Content/Audio/` | 84 assets | Disparos de las 30 armas, recargas, 12 sonidos de muerte variados, jingles de Caja/Mejora, Jefe Final y música ambiental `BGM_Zompick_Ambient`. |
| `Content/UI/` | 6 widgets UMG | `WBP_HUD`, `WBP_MainMenu`, `WBP_PauseMenu`, `WBP_SettingsMenu`, `WBP_GameOver`, `WBP_Victory`. |
| `Scripts/UE5_Builder/` | Scripts Python | Motor runtime (`zompick_runtime.py`), constructor de UI (`v3_ui_menus.py`), configuración de personajes (`mixamo_config.json`) y scripts de construcción/importación (`01` a `34`). |
| `Scripts/Blender_Builder/` y `Texture_Builder/` | Pipeline offline | Scripts de modelado procedural en Blender, librería PBR CC0 y generación de texturas/efectos. |

---

## 4. Desglose de los Sistemas del Juego

### A. Progresión por 5 Sectores (`ROOMS_CONFIG`)

| Sector | Nombre | Geometría | Enemigos | Mecánica especial |
|---|---|---|---|---|
| **1** | Casa Abandonada | Rectángulo con techo a dos aguas | 12 | Introducción, Caja Militar (máx. 2 giros). |
| **2** | Almacén en Cruz | Cruz con alcobas laterales | 16 | Más perros rápidos y barriles explosivos. |
| **3** | BioLab Octogonal | Cúpula octogonal | 22 | Aparece la **Máquina de Mejora (3000 pts)** y Caja sin límite. |
| **4** | Túnel de Turbinas | Túnel hexagonal industrial | 30 | Alta densidad de Gordos, Enanos y Perros + 2.ª Máquina de Mejora. |
| **5** | Rotonda OMEGA-09 | Arena circular gigante ampliada (`X: 7700..13214`) | **Jefe Final** | Combate en 3 fases + oleadas de perros + **curas periódicas (`+HP`)** cada 22 s. |

### B. Sistema de Combate FPS, Raycast y Hitboxes
- **Raycast físico puro (sin autoapuntado):** `line_trace_single` contra el entorno + intersección analítica exacta contra esfera de cabeza (`_ray_sphere_intersect`) y cápsula de cuerpo (`_ray_capsule_intersect`).
- **Hitboxes calibradas por arquetipo (`_enemy_head_and_body_volumes`):** Zombi estándar (~182 cm), Gordo/Mutante (208–216 cm), Enano Goblin (152 cm), Perros cuadrúpedos (horizontal 92–97 cm), Zombis arrastrándose (`Z = 20–34 cm`) y Jefe Final (~310 cm).
- **Arsenal de 30 armas (`WEAPONS_DB`) + 2 ranuras (`[1]`/`[2]`):** daño, cadencia, retroceso, penetración (`pierce_count`), daño en área (`aoe_radius`) y audio propio.
- **Explosiones diferenciadas (`_spawn_explosion_fx`):** energía/plasma para RayGun/Plasma/Railgun vs bola de fuego turbulenta animada (`M_FX_MissileFireball`) + 3 columnas de humo para misiles, barriles y bombas del Jefe.
- **Máquina de Mejora (3000 pts) en 2 fases:** Fase 1 Forja (`0–2.25 s`, giro acelerado, chispas, música propia `SFX_Upgrade_Jingle`, transformación a Skin Elite a `1.6 s`) → Fase 2 Entrega (`2.25–4.10 s`, avanza hacia el jugador, `+45%` daño y `+40%` munición).

### C. Enemigos, IA y Object Pooling
- **Object Pooling:** todos los enemigos, proyectiles, casquillos, explosiones y drops están pre-instanciados bajo el mapa (`Z = -750`) y se reciclan dinámicamente sin `SpawnActor`/`DestroyActor` en combate, evitando tirones.
- **Variedad de enemigos:** 4 zombis estándar (`Warzombie`, `Copzombie`, `Zombiegirl`, `Parasite`), 2 Gordos (`Pumpkinhulk` y `Mutant`), Enano monstruoso (`Goblin`), 3 variantes de perros (`Hell Hound`, `Sabueso Plaga` verde bioluminiscente, `Infernal Magma Hound`) y Jefe Final `OMEGA-09` (3 fases + curas periódicas).
- **25 animaciones reales:** 3 formas de caminar (incluyendo `walk_crawl` con lógica anti-levantamiento), 2 de correr, 4 ataques, 4 muertes distintas de zombis y 3 desplomes físicos para perros.

### D. Gráficos PBR y Optimización de FPS
- **PBR con mapas ORM:** Albedo (`sRGB`), Normal (`TC_NORMALMAP`) y ORM empaquetado (`R=AO, G=Roughness, B=Metallic` en `TC_DEFAULT + sRGB=False`).
- **Perfiles de calidad (`_apply_render_quality_commands`):** en **ALTA**, desactiva Lumen/VSM pesados, usa reflejos SSR, niebla volumétrica con rejilla de `16 px`, TSR al `82%` y tope `120 FPS` para lograr 2×–3× más rendimiento manteniendo el look oscuro de terror.

### E. Audio Dinámico y UI (UMG)
- **84 archivos de audio:** 9 muertes distintas de zombis + 3 de perros sin repetición consecutiva, audios renovados de armas láser/energía, jingles propios de Caja y Mejora, y `BGM_Zompick_Ambient` con **ducking automático** (`0.20 → 0.032`) al interactuar o pausar.
- **6 pantallas UMG (`v3_ui_menus.py`):** Menú Principal con diorama 3D en vivo del Jefe Final, estilo oscuro minimalista *survival horror*, y bloqueo de `show Navigation 0` al pulsar `P`/`TAB` para que no aparezca el suelo verde de NavMesh del editor.

---

## 5. Guión Recomendado para tu Exposición (5 a 8 minutos)

1. **Minuto 0–1 | Introducción y Menú:** muestra el Menú Principal con el Jefe Final en vivo y explica el concepto y los 5 sectores.
2. **Minuto 1–3 | Combate en Sala 1 y 2:** enseña disparo raycast, headshots, variedad de zombis/perros y la Caja Militar (destacando el *ducking* de la música).
3. **Minuto 3–4 | Máquina de Mejora y Explosiones:** mejora un arma (3000 pts) y compara explosiones de misiles/barriles vs RayGun.
4. **Minuto 4–5 | Sala 5 y Jefe Final OMEGA-09:** muestra la arena ampliada, las fases del Jefe y las curas periódicas.
5. **Minuto 5–7 | Arquitectura y Código:** explica **Object Pooling**, **Raycast analítico**, **PBR/ORM** y **optimización de FPS**.

---

## 6. Preguntas Frecuentes de Profesores / Jurado (y cómo responderlas)

1. **¿Por qué usaron Python además de Blueprints en Unreal Engine?**  
   Para centralizar la lógica en `zompick_runtime.py` y automatizar la creación del mapa, UI, materiales PBR e importación de más de 600 assets de forma reproducible.
2. **¿Cómo evitan caídas de FPS con tantos enemigos y efectos?**  
   Mediante **Object Pooling** (reciclaje de actores sin crearlos/destruirlos en combate) y optimización de CVars en calidad Alta (SSR, TSR al 82%, niebla volumétrica ligera, 120 FPS).
3. **¿Cómo funcionan los headshots sin autoapuntado?**  
   Raycast físico contra paredes + intersección matemática del rayo de cámara contra esfera de cabeza (`_ray_sphere_intersect`) y cápsula de cuerpo (`_ray_capsule_intersect`) calibradas por tipo de enemigo.
4. **¿Qué retos técnicos resolvieron con los modelos 3D?**  
   Estandarización de escalas (ej. corregir el factor `100×` del hueso `Root` entre Blender y UE5), orientaciones (`yaw_offset`), materiales `OPAQUE + TwoSided` y estados dedicados para zombis arrastrándose.
5. **¿Qué es PBR con mapas ORM?**  
   *Physically Based Rendering* empaquetando Ambient Occlusion (R), Roughness (G) y Metallic (B) en una sola textura lineal para ahorrar memoria de video y mejorar rendimiento.
6. **¿Cómo funciona la música ambiental sin tapar las interacciones?**  
   Un `AudioComponent` en loop con *ducking* automático que interpola su volumen de `0.20` a `0.032` durante la Caja Militar, Máquina de Mejora, cinemáticas del Jefe o Pausa.
