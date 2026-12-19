import { useState, useEffect, useRef } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
} from "recharts";
import { Activity, Zap, Navigation, Users } from "lucide-react";
import axios from "axios";

const API = "http://localhost:8000";

// ── Colores únicos por jugador ─────────────────────────────
const COLORES = Array.from({ length: 50 }, (_, i) => {
  const h = (i * 47) % 360;
  return `hsl(${h}, 70%, 55%)`;
});

// ── Componente: Cancha con posiciones ─────────────────────
function CanchaMap({ jugadores }) {
  return (
    <div
      style={{
        position: "relative",
        background: "#2d8a2d",
        borderRadius: 8,
        border: "2px solid #1a5c1a",
        aspectRatio: "105/68",
        width: "100%",
      }}
    >
      {/* Líneas de la cancha */}
      <svg
        width="100%"
        height="100%"
        viewBox="0 0 105 68"
        style={{ position: "absolute", top: 0, left: 0 }}
      >
        <rect
          x="0"
          y="0"
          width="105"
          height="68"
          fill="none"
          stroke="white"
          strokeWidth="0.5"
        />
        <line
          x1="52.5"
          y1="0"
          x2="52.5"
          y2="68"
          stroke="white"
          strokeWidth="0.5"
        />
        <circle
          cx="52.5"
          cy="34"
          r="9.15"
          fill="none"
          stroke="white"
          strokeWidth="0.5"
        />
        <circle cx="52.5" cy="34" r="0.5" fill="white" />
        <rect
          x="0"
          y="13.84"
          width="16.5"
          height="40.32"
          fill="none"
          stroke="white"
          strokeWidth="0.5"
        />
        <rect
          x="88.5"
          y="13.84"
          width="16.5"
          height="40.32"
          fill="none"
          stroke="white"
          strokeWidth="0.5"
        />
        <rect
          x="0"
          y="24.84"
          width="5.5"
          height="18.32"
          fill="none"
          stroke="white"
          strokeWidth="0.5"
        />
        <rect
          x="99.5"
          y="24.84"
          width="5.5"
          height="18.32"
          fill="none"
          stroke="white"
          strokeWidth="0.5"
        />
        {jugadores.map((j, i) => (
          <g key={j.id}>
            <circle
              cx={j.pos_x}
              cy={j.pos_y}
              r="2"
              fill={COLORES[j.id % 50]}
              stroke="white"
              strokeWidth="0.3"
            />
            <text
              x={j.pos_x + 2.5}
              y={j.pos_y + 1}
              fontSize="2.5"
              fill="white"
              fontWeight="bold"
            >
              #{j.id}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}

// ── Componente: Tarjeta de estadística ────────────────────
function StatCard({ icon: Icon, label, value, color }) {
  return (
    <div
      style={{
        background: "#1e1e2e",
        border: "1px solid #333",
        borderRadius: 10,
        padding: "14px 18px",
        display: "flex",
        alignItems: "center",
        gap: 14,
      }}
    >
      <div style={{ background: color + "22", borderRadius: 8, padding: 10 }}>
        <Icon size={22} color={color} />
      </div>
      <div>
        <div style={{ fontSize: 11, color: "#888", marginBottom: 2 }}>
          {label}
        </div>
        <div style={{ fontSize: 22, fontWeight: 700, color: "#fff" }}>
          {value}
        </div>
      </div>
    </div>
  );
}

// ── App principal ──────────────────────────────────────────
export default function App() {
  const [jugadores, setJugadores] = useState([]);
  const [seleccionado, setSeleccionado] = useState(null);
  const [heatmapUrl, setHeatmapUrl] = useState(null);
  const [conectado, setConectado] = useState(false);
  const [historial, setHistorial] = useState([]);
  const wsRef = useRef(null);

  // WebSocket para tiempo real
  useEffect(() => {
    const conectar = () => {
      const ws = new WebSocket("ws://localhost:8000/ws");
      wsRef.current = ws;

      ws.onopen = () => setConectado(true);
      ws.onclose = () => {
        setConectado(false);
        setTimeout(conectar, 3000);
      };

      ws.onmessage = (e) => {
        const data = JSON.parse(e.data);
        setJugadores(data.jugadores);
        setHistorial((prev) => [
          ...prev.slice(-20),
          {
            tiempo: new Date().toLocaleTimeString(),
            total: data.total,
          },
        ]);
      };
    };
    conectar();
    return () => wsRef.current?.close();
  }, []);

  // Cargar heatmap del jugador seleccionado
  useEffect(() => {
    if (!seleccionado) return;
    axios.get(`${API}/api/jugador/${seleccionado}/heatmap`).then((r) => {
      if (r.data.url) {
        setHeatmapUrl(`http://localhost:8000${r.data.url}`);
      } else {
        setHeatmapUrl(null);
      }
    });
  }, [seleccionado]);

  const top5 = [...jugadores]
    .sort((a, b) => b.distancia - a.distancia)
    .slice(0, 5);

  const totalSprints = jugadores.reduce((s, j) => s + j.sprints, 0);
  const velMax = jugadores.reduce((m, j) => Math.max(m, j.vel_max), 0);
  const distMax = jugadores.reduce((m, j) => Math.max(m, j.distancia), 0);

  return (
    <div
      style={{
        minHeight: "100vh",
        background: "#12121f",
        color: "#fff",
        fontFamily: "system-ui, sans-serif",
        padding: 20,
      }}
    >
      {/* Header */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 20,
        }}
      >
        <div>
          <h1 style={{ margin: 0, fontSize: 22, fontWeight: 700 }}>
            ⚽ Soccer Tracker
          </h1>
          <div style={{ fontSize: 12, color: "#666", marginTop: 2 }}>
            Sistema de análisis de rendimiento — Xbotgo Chameleon
          </div>
        </div>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 8,
            background: conectado ? "#0d2e1a" : "#2e0d0d",
            border: `1px solid ${conectado ? "#1a7a3a" : "#7a1a1a"}`,
            borderRadius: 20,
            padding: "6px 14px",
            fontSize: 12,
          }}
        >
          <div
            style={{
              width: 8,
              height: 8,
              borderRadius: "50%",
              background: conectado ? "#00e676" : "#ff4444",
              animation: conectado ? "pulse 1.5s infinite" : "none",
            }}
          />
          {conectado ? "EN VIVO" : "Desconectado"}
        </div>
      </div>

      {/* Stats generales */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(4,1fr)",
          gap: 12,
          marginBottom: 20,
        }}
      >
        <StatCard
          icon={Users}
          label="Jugadores detectados"
          value={jugadores.length}
          color="#4fc3f7"
        />
        <StatCard
          icon={Navigation}
          label="Distancia máx (m)"
          value={distMax.toFixed(0) + "m"}
          color="#81c784"
        />
        <StatCard
          icon={Zap}
          label="Velocidad máx"
          value={velMax.toFixed(1) + "km/h"}
          color="#ffb74d"
        />
        <StatCard
          icon={Activity}
          label="Sprints totales"
          value={totalSprints}
          color="#f06292"
        />
      </div>

      {/* Contenido principal */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: 16,
          marginBottom: 16,
        }}
      >
        {/* Cancha en vivo */}
        <div
          style={{
            background: "#1e1e2e",
            borderRadius: 10,
            padding: 16,
            border: "1px solid #333",
          }}
        >
          <div
            style={{
              fontSize: 13,
              fontWeight: 600,
              marginBottom: 12,
              color: "#aaa",
            }}
          >
            Posiciones en cancha
          </div>
          <CanchaMap jugadores={jugadores} />
        </div>

        {/* Tabla de jugadores */}
        <div
          style={{
            background: "#1e1e2e",
            borderRadius: 10,
            padding: 16,
            border: "1px solid #333",
            overflowY: "auto",
            maxHeight: 380,
          }}
        >
          <div
            style={{
              fontSize: 13,
              fontWeight: 600,
              marginBottom: 12,
              color: "#aaa",
            }}
          >
            Ranking de jugadores
          </div>
          <table
            style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}
          >
            <thead>
              <tr style={{ color: "#666", borderBottom: "1px solid #333" }}>
                <th style={{ textAlign: "left", padding: "6px 8px" }}>#ID</th>
                <th style={{ textAlign: "right", padding: "6px 8px" }}>
                  Dist.
                </th>
                <th style={{ textAlign: "right", padding: "6px 8px" }}>Vel.</th>
                <th style={{ textAlign: "right", padding: "6px 8px" }}>
                  Sprints
                </th>
                <th style={{ textAlign: "right", padding: "6px 8px" }}>
                  Heatmap
                </th>
              </tr>
            </thead>
            <tbody>
              {[...jugadores]
                .sort((a, b) => b.distancia - a.distancia)
                .map((j, i) => (
                  <tr
                    key={j.id}
                    onClick={() => setSeleccionado(j.id)}
                    style={{
                      borderBottom: "1px solid #222",
                      cursor: "pointer",
                      background:
                        seleccionado === j.id ? "#2a2a3e" : "transparent",
                    }}
                  >
                    <td style={{ padding: "7px 8px" }}>
                      <span
                        style={{
                          display: "inline-block",
                          width: 10,
                          height: 10,
                          borderRadius: "50%",
                          background: COLORES[j.id % 50],
                          marginRight: 6,
                        }}
                      />
                      #{j.id}
                    </td>
                    <td
                      style={{
                        textAlign: "right",
                        padding: "7px 8px",
                        color: "#81c784",
                      }}
                    >
                      {j.distancia.toFixed(0)}m
                    </td>
                    <td
                      style={{
                        textAlign: "right",
                        padding: "7px 8px",
                        color: "#ffb74d",
                      }}
                    >
                      {j.vel_max.toFixed(1)} km/h
                    </td>
                    <td
                      style={{
                        textAlign: "right",
                        padding: "7px 8px",
                        color: "#f06292",
                      }}
                    >
                      {j.sprints}
                    </td>
                    <td style={{ textAlign: "right", padding: "7px 8px" }}>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setSeleccionado(j.id);
                          axios
                            .get(`${API}/api/jugador/${j.id}/heatmap`)
                            .then((r) => {
                              if (r.data.url) {
                                setHeatmapUrl(
                                  `http://localhost:8000${r.data.url}`,
                                );
                              } else {
                                setHeatmapUrl(null);
                              }
                            });
                        }}
                        style={{
                          background: [92, 111, 166, 169, 173].includes(j.id)
                            ? "#1a3a1a"
                            : "#2a1a1a",
                          border: `1px solid ${[92, 111, 166, 169, 173].includes(j.id) ? "#1a7a3a" : "#3a1a1a"}`,
                          borderRadius: 4,
                          color: [92, 111, 166, 169, 173].includes(j.id)
                            ? "#81c784"
                            : "#555",
                          padding: "2px 8px",
                          cursor: "pointer",
                          fontSize: 11,
                        }}
                      >
                        {[92, 111, 166, 169, 173].includes(j.id)
                          ? "Ver ✓"
                          : "Ver"}
                      </button>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Fila inferior */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
        {/* Gráfica top 5 distancia */}
        <div
          style={{
            background: "#1e1e2e",
            borderRadius: 10,
            padding: 16,
            border: "1px solid #333",
          }}
        >
          <div
            style={{
              fontSize: 13,
              fontWeight: 600,
              marginBottom: 12,
              color: "#aaa",
            }}
          >
            Top 5 — Distancia recorrida
          </div>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={top5}>
              <XAxis
                dataKey="id"
                tickFormatter={(v) => `#${v}`}
                tick={{ fill: "#666", fontSize: 11 }}
              />
              <YAxis tick={{ fill: "#666", fontSize: 11 }} unit="m" />
              <Tooltip
                formatter={(v) => [`${v.toFixed(0)}m`, "Distancia"]}
                labelFormatter={(l) => `Jugador #${l}`}
                contentStyle={{
                  background: "#1e1e2e",
                  border: "1px solid #333",
                }}
              />
              <Bar dataKey="distancia" fill="#4fc3f7" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Heatmap del jugador seleccionado */}
        <div
          style={{
            background: "#1e1e2e",
            borderRadius: 10,
            padding: 16,
            border: "1px solid #333",
          }}
        >
          <div
            style={{
              fontSize: 13,
              fontWeight: 600,
              marginBottom: 12,
              color: "#aaa",
            }}
          >
            {seleccionado
              ? `Heatmap — Jugador #${seleccionado}`
              : "Heatmap — Selecciona un jugador"}
          </div>
          {heatmapUrl ? (
            <img
              src={heatmapUrl}
              alt={`Heatmap jugador ${seleccionado}`}
              style={{ width: "100%", borderRadius: 8, objectFit: "contain" }}
            />
          ) : (
            <div
              style={{
                height: 180,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                color: "#444",
                fontSize: 13,
              }}
            >
              {seleccionado
                ? "Heatmap no disponible para este jugador"
                : "Haz clic en 'Ver' en la tabla para mostrar el heatmap"}
            </div>
          )}
        </div>
      </div>

      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.4; }
        }
        * { box-sizing: border-box; }
        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: #1e1e2e; }
        ::-webkit-scrollbar-thumb { background: #333; border-radius: 3px; }
      `}</style>
    </div>
  );
}
