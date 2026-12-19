import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from scipy.ndimage import gaussian_filter
import os

# ── Configuración ──────────────────────────────────────────
CSV_PATH    = "metricas.csv"
OUTPUT_DIR  = "heatmaps"
TOP_N       = 5          # cuántos jugadores generar (los de mayor distancia)
CANCHA_X    = 105.0      # metros
CANCHA_Y    = 68.0       # metros
# ───────────────────────────────────────────────────────────

os.makedirs(OUTPUT_DIR, exist_ok=True)

df = pd.read_csv(CSV_PATH)

def dibujar_cancha(ax):
    """Dibuja las líneas de una cancha de fútbol estándar."""
    ax.set_facecolor("#2d8a2d")

    def linea(x1, y1, x2, y2):
        ax.plot([x1, x2], [y1, y2], color="white", linewidth=1.2, zorder=2)

    # Borde
    linea(0, 0, CANCHA_X, 0)
    linea(0, CANCHA_Y, CANCHA_X, CANCHA_Y)
    linea(0, 0, 0, CANCHA_Y)
    linea(CANCHA_X, 0, CANCHA_X, CANCHA_Y)

    # Línea del medio
    linea(CANCHA_X/2, 0, CANCHA_X/2, CANCHA_Y)

    # Círculo central
    centro = plt.Circle((CANCHA_X/2, CANCHA_Y/2), 9.15,
                         color="white", fill=False, linewidth=1.2, zorder=2)
    ax.add_patch(centro)
    ax.plot(CANCHA_X/2, CANCHA_Y/2, "o", color="white", markersize=3, zorder=2)

    # Áreas grandes
    ax.add_patch(patches.Rectangle((0, (CANCHA_Y-40.32)/2),
                 16.5, 40.32, fill=False, edgecolor="white", linewidth=1.2, zorder=2))
    ax.add_patch(patches.Rectangle((CANCHA_X-16.5, (CANCHA_Y-40.32)/2),
                 16.5, 40.32, fill=False, edgecolor="white", linewidth=1.2, zorder=2))

    # Áreas chicas
    ax.add_patch(patches.Rectangle((0, (CANCHA_Y-18.32)/2),
                 5.5, 18.32, fill=False, edgecolor="white", linewidth=1.2, zorder=2))
    ax.add_patch(patches.Rectangle((CANCHA_X-5.5, (CANCHA_Y-18.32)/2),
                 5.5, 18.32, fill=False, edgecolor="white", linewidth=1.2, zorder=2))

    # Porterías
    ax.add_patch(patches.Rectangle((-2, (CANCHA_Y-7.32)/2),
                 2, 7.32, fill=False, edgecolor="white", linewidth=1.2, zorder=2))
    ax.add_patch(patches.Rectangle((CANCHA_X, (CANCHA_Y-7.32)/2),
                 2, 7.32, fill=False, edgecolor="white", linewidth=1.2, zorder=2))

    ax.set_xlim(-3, CANCHA_X + 3)
    ax.set_ylim(-3, CANCHA_Y + 3)
    ax.set_aspect("equal")
    ax.axis("off")


def generar_heatmap(jugador_id, datos_jugador):
    """Genera y guarda el heatmap de un jugador."""
    fig, ax = plt.subplots(figsize=(12, 8))
    dibujar_cancha(ax)

    # Crear grilla de densidad
    grilla_x = np.linspace(0, CANCHA_X, 210)
    grilla_y = np.linspace(0, CANCHA_Y, 136)
    heatmap  = np.zeros((len(grilla_y), len(grilla_x)))

    for _, row in datos_jugador.iterrows():
        xi = int(np.clip(row["pos_x_m"] / CANCHA_X * (len(grilla_x)-1), 0, len(grilla_x)-1))
        yi = int(np.clip(row["pos_y_m"] / CANCHA_Y * (len(grilla_y)-1), 0, len(grilla_y)-1))
        heatmap[yi, xi] += 1

    # Suavizar con filtro gaussiano
    heatmap = gaussian_filter(heatmap, sigma=6)

    # Dibujar heatmap encima de la cancha
    ax.imshow(
        heatmap,
        extent=[0, CANCHA_X, 0, CANCHA_Y],
        origin="lower",
        cmap="YlOrRd",
        alpha=0.65,
        aspect="auto",
        zorder=3
    )

    # Título y stats
    dist_max  = datos_jugador["distancia"].max()
    vel_max   = datos_jugador["velocidad"].max()
    sprints   = datos_jugador["sprints"].max()
    n_frames  = len(datos_jugador)

    ax.set_title(
        f"Jugador #{jugador_id}  —  Heatmap de posición",
        color="white", fontsize=15, fontweight="bold", pad=14
    )

    stats = (f"Distancia: {dist_max:.0f}m   |   "
             f"Vel. máx: {vel_max:.1f} km/h   |   "
             f"Sprints: {int(sprints)}   |   "
             f"Frames: {n_frames}")

    ax.text(CANCHA_X/2, -1.8, stats,
            ha="center", va="top", color="white",
            fontsize=9, style="italic")

    fig.patch.set_facecolor("#1a1a2e")
    plt.tight_layout()

    ruta = os.path.join(OUTPUT_DIR, f"heatmap_jugador_{jugador_id}.png")
    plt.savefig(ruta, dpi=150, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close()
    print(f"  ✓ Heatmap guardado: {ruta}")


# ── Generar heatmap colectivo del equipo ───────────────────
def generar_heatmap_equipo():
    fig, ax = plt.subplots(figsize=(12, 8))
    dibujar_cancha(ax)

    grilla_x = np.linspace(0, CANCHA_X, 210)
    grilla_y = np.linspace(0, CANCHA_Y, 136)
    heatmap  = np.zeros((len(grilla_y), len(grilla_x)))

    for _, row in df.iterrows():
        xi = int(np.clip(row["pos_x_m"] / CANCHA_X * (len(grilla_x)-1), 0, len(grilla_x)-1))
        yi = int(np.clip(row["pos_y_m"] / CANCHA_Y * (len(grilla_y)-1), 0, len(grilla_y)-1))
        heatmap[yi, xi] += 1

    heatmap = gaussian_filter(heatmap, sigma=6)

    ax.imshow(
        heatmap,
        extent=[0, CANCHA_X, 0, CANCHA_Y],
        origin="lower",
        cmap="plasma",
        alpha=0.65,
        aspect="auto",
        zorder=3
    )

    ax.set_title("Heatmap colectivo — Todo el equipo",
                 color="white", fontsize=15, fontweight="bold", pad=14)

    fig.patch.set_facecolor("#1a1a2e")
    plt.tight_layout()

    ruta = os.path.join(OUTPUT_DIR, "heatmap_equipo_completo.png")
    plt.savefig(ruta, dpi=150, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close()
    print(f"  ✓ Heatmap colectivo guardado: {ruta}")


# ── Main ───────────────────────────────────────────────────
print(f"Leyendo {CSV_PATH}...")
print(f"Total de registros: {len(df):,}")
print(f"IDs únicos: {df['jugador_id'].nunique()}\n")

# Top N jugadores por distancia recorrida
top_jugadores = (df.groupby("jugador_id")["distancia"]
                   .max()
                   .sort_values(ascending=False)
                   .head(TOP_N)
                   .index.tolist())

print(f"Generando heatmaps para top {TOP_N} jugadores...")
for jid in top_jugadores:
    datos = df[df["jugador_id"] == jid]
    generar_heatmap(jid, datos)

print("\nGenerando heatmap colectivo...")
generar_heatmap_equipo()

print(f"\n✓ Todos los heatmaps guardados en: /{OUTPUT_DIR}/")