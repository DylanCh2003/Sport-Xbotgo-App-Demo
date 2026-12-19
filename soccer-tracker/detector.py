import cv2
import numpy as np
import pandas as pd
from ultralytics import YOLO
from collections import defaultdict

# ── Configuración ──────────────────────────────────────────
VIDEO_PATH   = "partido.mp4"
OUTPUT_PATH  = "output_metricas.mp4"
OUTPUT_CSV   = "metricas.csv"
CONFIANZA    = 0.4
DETECTAR_BALON = True 

# Dimensiones reales de la cancha en metros (estándar FIFA)
CANCHA_M_X   = 105.0
CANCHA_M_Y   = 68.0

# Velocidad mínima para considerar sprint (km/h)
UMBRAL_SPRINT = 25.0
# ───────────────────────────────────────────────────────────

model = YOLO("yolov8n.pt")

cap   = cv2.VideoCapture(VIDEO_PATH)
fps   = int(cap.get(cv2.CAP_PROP_FPS))
ancho = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
alto  = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

# Escala píxeles → metros
escala_x = CANCHA_M_X / ancho
escala_y = CANCHA_M_Y / alto

out = cv2.VideoWriter(
    OUTPUT_PATH,
    cv2.VideoWriter_fourcc(*"mp4v"),
    fps,
    (ancho, alto)
)

print(f"Video: {ancho}x{alto} @ {fps}fps")
print(f"Escala: 1px = {escala_x:.4f}m (X) | {escala_y:.4f}m (Y)\n")

# ── Estructuras de datos por jugador ───────────────────────
posicion_anterior  = {}   # {id: (px, py)} en metros
distancia_total    = defaultdict(float)
velocidad_actual   = defaultdict(float)
sprints_count      = defaultdict(int)
en_sprint          = defaultdict(bool)
registros          = []   # para exportar CSV
trayectorias       = defaultdict(list)   # {id: [(x,y), (x,y), ...]}
MAX_TRAYECTORIA    = 45                  # últimos 45 frames (~1.5 segundos)

np.random.seed(42)
COLORES = np.random.randint(0, 255, size=(50, 3), dtype=np.uint8).tolist()

frame_num = 0

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame_num += 1
    tiempo_seg = frame_num / fps

    resultados = model.track(
        frame,
        classes=[0, 32],
        conf=CONFIANZA,
        tracker="bytetrack_custom.yaml",
        persist=True,
        verbose=False
    )

    jugadores_frame = 0

    for r in resultados:
        if r.boxes.id is None:
            continue

        for box, track_id in zip(r.boxes, r.boxes.id):
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            tid = int(track_id)
            clase = int(box.cls[0])

            # ── Balón ──────────────────
            if clase == 32:
                cx_balon = (x1 + x2) // 2
                cy_balon = (y1 + y2) // 2

                # Caja blanca para el balón
                cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 255, 255), 2)
                cv2.circle(frame, (cx_balon, cy_balon), 6, (255, 255, 255), -1)
                cv2.putText(frame, "Balon", (x1, y1-6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
                continue   # no procesar como jugador

            # Centro del jugador en píxeles → metros
            cx_px = (x1 + x2) / 2
            cy_px = (y1 + y2) / 2
            cx_m  = cx_px * escala_x
            cy_m  = cy_px * escala_y

            # ── Calcular distancia y velocidad ──
            if tid in posicion_anterior:
                px_m, py_m = posicion_anterior[tid]
                delta_m    = np.sqrt((cx_m - px_m)**2 + (cy_m - py_m)**2)

                # Filtro: ignorar saltos imposibles (>5m entre frames = corte de cámara)
                if delta_m < 2.0:  # máximo 2m entre frames (era 5.0)
                    distancia_total[tid] += delta_m
                    vel_kmh = delta_m * fps * 3.6

                    # Ignorar velocidades físicamente imposibles
                    if vel_kmh <= 40.0:
                        velocidad_actual[tid] = (velocidad_actual[tid] * 0.7 + vel_kmh * 0.3)

                    if velocidad_actual[tid] >= UMBRAL_SPRINT:
                        if not en_sprint[tid]:
                            sprints_count[tid] += 1
                            en_sprint[tid] = True
                    else:
                        en_sprint[tid] = False

                    # Detectar sprint
                    if velocidad_actual[tid] >= UMBRAL_SPRINT:
                        if not en_sprint[tid]:
                            sprints_count[tid] += 1
                            en_sprint[tid] = True
                    else:
                        en_sprint[tid] = False

            posicion_anterior[tid] = (cx_m, cy_m)

            # ── Guardar registro ──
            registros.append({
                "frame":      frame_num,
                "tiempo_seg": round(tiempo_seg, 2),
                "jugador_id": tid,
                "pos_x_m":    round(cx_m, 2),
                "pos_y_m":    round(cy_m, 2),
                "velocidad":  round(velocidad_actual[tid], 2),
                "distancia":  round(distancia_total[tid], 2),
                "sprint":     en_sprint[tid],
                "sprints":    sprints_count[tid]
            })

            # ── Dibujar en frame ──
            color      = COLORES[tid % 50]
            es_sprint  = en_sprint[tid]
            color_caja = (0, 0, 255) if es_sprint else color

            # Guardar posición central del jugador para trayectoria
            cx_px = (x1 + x2) // 2
            cy_px =  y2        # base de la caja (pies del jugador)
            trayectorias[tid].append((cx_px, cy_px))

            # Mantener solo los últimos N puntos
            if len(trayectorias[tid]) > MAX_TRAYECTORIA:
                trayectorias[tid] = trayectorias[tid][-MAX_TRAYECTORIA:]

            # Dibujar trayectoria con opacidad gradual
            puntos = trayectorias[tid]
            for i in range(1, len(puntos)):
                # Más opaco mientras más reciente
                alpha = i / len(puntos)
                grosor = max(1, int(alpha * 3))
                color_linea = tuple(int(c * alpha) for c in color)
                cv2.line(frame, puntos[i-1], puntos[i], color_linea, grosor)

            # Caja del jugador
            cv2.rectangle(frame, (x1, y1), (x2, y2), color_caja, 2)

            # Etiqueta con ID y velocidad
            label = f"#{tid} {velocidad_actual[tid]:.1f}km/h"
            if es_sprint:
                label += " SPRINT"

            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
            cv2.rectangle(frame, (x1, y1-th-6), (x1+tw+4, y1), color_caja, -1)
            cv2.putText(frame, label, (x1+2, y1-4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)

            jugadores_frame += 1

    # ── Panel de estadísticas en pantalla ──
    cv2.rectangle(frame, (0, 0), (320, 30), (0, 0, 0), -1)
    cv2.putText(frame,
                f"Frame: {frame_num} | Jugadores: {jugadores_frame}",
                (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)

    out.write(frame)

    if frame_num % 30 == 0:
        # Mostrar top 3 jugadores por distancia
        top = sorted(distancia_total.items(), key=lambda x: x[1], reverse=True)[:3]
        top_str = " | ".join([f"#{tid}: {d:.0f}m" for tid, d in top])
        print(f"Frame {frame_num:4d} — Top distancia: {top_str}")

cap.release()
out.release()

# ── Exportar CSV ──
df = pd.DataFrame(registros)
df.to_csv(OUTPUT_CSV, index=False)

# ── Resumen final ──
print(f"\n✓ Video guardado en: {OUTPUT_PATH}")
print(f"✓ Métricas exportadas en: {OUTPUT_CSV}")
print(f"\n{'─'*45}")
print(f"{'ID':>4} | {'Distancia':>10} | {'Vel Max':>8} | {'Sprints':>7}")
print(f"{'─'*45}")
print(f"\n✓ Total IDs únicos detectados: {df['jugador_id'].nunique()}")

resumen = df.groupby("jugador_id").agg(
    distancia_max=("distancia", "max"),
    velocidad_max=("velocidad", "max"),
    sprints_max=("sprints", "max")
).sort_values("distancia_max", ascending=False).head(15)

for tid, row in resumen.iterrows():
    print(f"#{tid:>3} | {row.distancia_max:>8.0f}m | {row.velocidad_max:>6.1f}km/h | {row.sprints_max:>5}")
print(f"{'─'*45}")