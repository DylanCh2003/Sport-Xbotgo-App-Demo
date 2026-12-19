from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import asyncio
import json
import pandas as pd
import os
from collections import defaultdict
from datetime import datetime

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Sirve los heatmaps como archivos estáticos ─────────────
if os.path.exists("heatmaps"):
    app.mount("/heatmaps", StaticFiles(directory="heatmaps"), name="heatmaps")

# ── Estado global del sistema ──────────────────────────────
estado = {
    "jugadores":   {},   # {id: {distancia, velocidad, sprints, pos_x, pos_y}}
    "activo":      False,
    "frame_actual": 0,
    "inicio":      None,
}

clientes_ws = []

# ── Leer CSV más reciente de stream_output ─────────────────
def cargar_metricas():
    directorio = "stream_output"
    if not os.path.exists(directorio):
        return pd.DataFrame()

    archivos = [f for f in os.listdir(directorio) if f.endswith(".csv")]
    if not archivos:
        # Fallback al CSV del video
        if os.path.exists("metricas.csv"):
            return pd.read_csv("metricas.csv")
        return pd.DataFrame()

    # Toma el más reciente
    ultimo = max(archivos, key=lambda f: os.path.getmtime(os.path.join(directorio, f)))
    return pd.read_csv(os.path.join(directorio, ultimo))

def construir_estado_jugadores(df):
    if df.empty:
        return {}

    resumen = df.groupby("jugador_id").agg(
        distancia =("distancia",  "max"),
        velocidad =("velocidad",  "max"),
        sprints   =("sprints",    "max"),
        pos_x     =("pos_x_m",   "last"),
        pos_y     =("pos_y_m",   "last"),
        vel_actual=("velocidad",  "last"),
    ).reset_index()

    jugadores = {}
    for _, row in resumen.iterrows():
        jugadores[int(row.jugador_id)] = {
            "id":        int(row.jugador_id),
            "distancia": round(float(row.distancia), 1),
            "vel_max":   round(float(row.velocidad), 1),
            "vel_actual":round(float(row.vel_actual), 1),
            "sprints":   int(row.sprints),
            "pos_x":     round(float(row.pos_x), 2),
            "pos_y":     round(float(row.pos_y), 2),
        }
    return jugadores

# ── Endpoints REST ─────────────────────────────────────────
@app.get("/api/status")
def get_status():
    return {"activo": estado["activo"], "frame": estado["frame_actual"]}

@app.get("/api/jugadores")
def get_jugadores():
    df = cargar_metricas()
    return {"jugadores": list(construir_estado_jugadores(df).values())}

@app.get("/api/jugador/{jugador_id}/heatmap")
def get_heatmap(jugador_id: int):
    ruta = f"heatmaps/heatmap_jugador_{jugador_id}.png"
    if os.path.exists(ruta):
        return {"url": f"/heatmaps/heatmap_jugador_{jugador_id}.png"}
    return {"url": None}

@app.get("/api/jugador/{jugador_id}/heatmap")
def get_heatmap(jugador_id: int):
    ruta = f"heatmaps/heatmap_jugador_{jugador_id}.png"
    if os.path.exists(ruta):
        return {"url": f"/heatmaps/heatmap_jugador_{jugador_id}.png"}
    return {"url": None}

# ── WebSocket para tiempo real ─────────────────────────────
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    clientes_ws.append(ws)
    try:
        while True:
            df = cargar_metricas()
            jugadores = construir_estado_jugadores(df)

            payload = {
                "timestamp": datetime.now().isoformat(),
                "jugadores": list(jugadores.values()),
                "total":     len(jugadores),
            }
            await ws.send_text(json.dumps(payload))
            await asyncio.sleep(2)   # actualiza cada 2 segundos
    except WebSocketDisconnect:
        clientes_ws.remove(ws)

@app.get("/")
def root():
    return {"status": "Soccer Tracker API corriendo"}