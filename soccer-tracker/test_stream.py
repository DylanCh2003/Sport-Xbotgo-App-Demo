# test_stream.py
import cv2

STREAM_URL = "https://cloud.xbotgo.net/api/core/api/live/room/user/task/play/US/2070694439404511232"

print("Conectando al stream...")
cap = cv2.VideoCapture(STREAM_URL)

if not cap.isOpened():
    print("✗ No se pudo conectar. Probando con ffmpeg backend...")
    cap = cv2.VideoCapture(STREAM_URL, cv2.CAP_FFMPEG)

if cap.isOpened():
    ret, frame = cap.read()
    if ret:
        print(f"✓ Stream conectado correctamente")
        print(f"  Resolución: {int(cap.get(3))}x{int(cap.get(4))}")
        print(f"  FPS: {cap.get(cv2.CAP_PROP_FPS)}")
        cv2.imwrite("frame_prueba.jpg", frame)
        print("  Frame de prueba guardado: frame_prueba.jpg")
    else:
        print("✗ Conectado pero no lee frames")
else:
    print("✗ No se pudo conectar al stream")

cap.release()