import cv2
import numpy as np
import pandas as pd
from ultralytics import YOLO
from collections import defaultdict
from datetime import datetime
import os
import time

# ── Configuración ──────────────────────────────────────────
STREAM_URL    = "https://cloud.xbotgo.net/api/core/api/live/room/user/task/play/US/2070694439404511232"
OUTPUT_DIR    = "stream_output"
CONFIANZA     = 0.4
CANCHA_M_X    = 105.0
CANCHA_M_Y    = 68.0
UMBRAL_SPRINT = 25.0
ROTAR_FRAME   = True
PROCESAR_CADA = 2      # procesa 1 de cada 2 frames
ESCALA_PROC   = 0.6    # procesa al 60% de resolución
# ───────────────────────────────────────────────────────────

os.makedirs(OUTPUT_DIR, exist_ok=True)
model = YOLO("yolov8n.pt")
model.fuse()

print("Conectando al stream...")
cap = cv2.VideoCapture(STREAM_URL, cv2.CAP_FFMPEG)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

if not cap.isOpened():
    print("✗ No se pudo conectar")
    exit()

fps   = cap.get(cv2.CAP_PROP_FPS) or 25
ancho = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
alto  = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

if ROTAR_FRAME:
    ancho, alto = alto, ancho

escala_x = CANCHA_M_X / ancho
escala_y = CANCHA_M_Y / alto

print(f"✓ Conectado: {ancho}x{alto} @ {fps:.1f}fps")
print("Presiona Q para detener\n")

# ── Estructuras de datos ───────────────────────────────────
posicion_anterior = {}
distancia_total   = defaultdict(float)
velocidad_actual  = defaultdict(float)
sprints_count     = defaultdict(int)
en_sprint         = defaultdict(bool)
registros         = []

np.random.seed(42)
COLORES = np.random.randint(0, 255, size=(50, 3), dtype=np.uint8).tolist()

frame_num       = 0
ultimo_guardado = 0
inicio          = datetime.now()

# ── Truco para reducir delay ───────────────────────────────
# Descarta frames acumulados antes de leer el actual
def leer_frame_reciente(cap, descartar=3):
    for _ in range(descartar):
        cap.grab()   # consume el frame sin decodificarlo (muy rápido)
    return cap.retrieve()

while True:
    # Descarta frames viejos y lee el más reciente
    ret, frame = leer_frame_reciente(cap)
    if not ret:
        print("⚠ Reconectando...")
        cap.release()
        cap = cv2.VideoCapture(STREAM_URL, cv2.CAP_FFMPEG)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        continue

    frame_num += 1

    if ROTAR_FRAME:
        frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)

    # ── Mostrar siempre, pero procesar solo cada N frames ──
    frame_display = frame.copy()

    if frame_num % PROCESAR_CADA == 0:
        # Reducir resolución solo para YOLO
        ancho_p = int(frame.shape[1] * ESCALA_PROC)
        alto_p  = int(frame.shape[0] * ESCALA_PROC)
        frame_p = cv2.resize(frame, (ancho_p, alto_p))

        resultados = model.track(
            frame_p,
            classes=[0],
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
                # Escalar coordenadas de vuelta al tamaño original
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                x1 = int(x1 / ESCALA_PROC)
                y1 = int(y1 / ESCALA_PROC)
                x2 = int(x2 / ESCALA_PROC)
                y2 = int(y2 / ESCALA_PROC)

                tid  = int(track_id)
                cx_m = ((x1 + x2) / 2) * escala_x
                cy_m = ((y1 + y2) / 2) * escala_y

                # ── Métricas ───────────────────────────────
                if tid in posicion_anterior:
                    px_m, py_m = posicion_anterior[tid]
                    delta_m    = np.sqrt((cx_m-px_m)**2 + (cy_m-py_m)**2)

                    if delta_m < 2.0:
                        distancia_total[tid] += delta_m
                        vel_kmh = delta_m * fps * 3.6

                        if vel_kmh <= 40.0:
                            velocidad_actual[tid] = (
                                velocidad_actual[tid] * 0.7 + vel_kmh * 0.3
                            )

                        if velocidad_actual[tid] >= UMBRAL_SPRINT:
                            if not en_sprint[tid]:
                                sprints_count[tid] += 1
                                en_sprint[tid] = True
                        else:
                            en_sprint[tid] = False

                posicion_anterior[tid] = (cx_m, cy_m)

                registros.append({
                    "frame":      frame_num,
                    "tiempo_seg": round(frame_num / fps, 2),
                    "jugador_id": tid,
                    "pos_x_m":    round(cx_m, 2),
                    "pos_y_m":    round(cy_m, 2),
                    "velocidad":  round(velocidad_actual[tid], 2),
                    "distancia":  round(distancia_total[tid], 2),
                    "sprint":     en_sprint[tid],
                    "sprints":    sprints_count[tid]
                })

                # ── Dibujar sobre frame display ────────────
                color      = COLORES[tid % 50]
                color_caja = (0, 0, 255) if en_sprint[tid] else color

                cv2.rectangle(frame_display, (x1,y1), (x2,y2), color_caja, 2)

                label = f"#{tid} {velocidad_actual[tid]:.1f}km/h"
                if en_sprint[tid]:
                    label += " SPRINT"

                (tw, th), _ = cv2.getTextSize(
                    label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                cv2.rectangle(frame_display,
                              (x1, y1-th-6), (x1+tw+4, y1), color_caja, -1)
                cv2.putText(frame_display, label, (x1+2, y1-4),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255,255,255), 1)

                jugadores_frame += 1

    # ── HUD ────────────────────────────────────────────────
    elapsed = (datetime.now() - inicio).seconds
    hud = f"LIVE | {elapsed//60:02d}:{elapsed%60:02d} | Jugadores: {jugadores_frame if frame_num % PROCESAR_CADA == 0 else '...'}"
    cv2.rectangle(frame_display, (0,0), (420,32), (0,0,0), -1)
    cv2.putText(frame_display, hud, (8,22),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0), 1)

    if distancia_total:
        top3 = sorted(distancia_total.items(),
                      key=lambda x: x[1], reverse=True)[:3]
        for i, (tid, dist) in enumerate(top3):
            txt = f"#{tid}: {dist:.0f}m | {velocidad_actual[tid]:.1f}km/h"
            cv2.putText(frame_display, txt, (8, 58+i*22),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,0), 1)

    cv2.imshow("Soccer Tracker — Live", frame_display)

    # ── Guardar CSV cada 60 segundos ──────────────────────
    if registros and frame_num - ultimo_guardado >= fps * 60:
        ts   = datetime.now().strftime("%H%M%S")
        ruta = os.path.join(OUTPUT_DIR, f"metricas_live_{ts}.csv")
        pd.DataFrame(registros).to_csv(ruta, index=False)
        print(f"✓ CSV guardado: {ruta}")
        ultimo_guardado = frame_num

    if cv2.waitKey(1) & 0xFF == ord('q'):
        print("\nDeteniendo...")
        break

cap.release()
cv2.destroyAllWindows()

if registros:
    ruta_final = os.path.join(OUTPUT_DIR, "metricas_final.csv")
    pd.DataFrame(registros).to_csv(ruta_final, index=False)
    print(f"✓ Métricas finales: {ruta_final}")

print(f"✓ Finalizado — {frame_num} frames procesados")