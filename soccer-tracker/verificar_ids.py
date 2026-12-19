# verificar_ids.py
import pandas as pd

df = pd.read_csv("metricas.csv")
top = (df.groupby("jugador_id")["distancia"]
         .max()
         .sort_values(ascending=False)
         .head(10))

print("Top 10 jugadores en el CSV actual:")
print(top)