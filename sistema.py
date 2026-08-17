import cv2
import numpy as np
from picamera2 import Picamera2
import serial
import time
import os

PUERTO = '/dev/ttyACM0'
ser = serial.Serial(PUERTO, 115200, timeout=1)
pc0 = Picamera2(camera_num=0)
pc0.configure(pc0.create_still_configuration())
pc0.start()

def analizar_caja(largo_mm, id_caja):
    frame = pc0.capture_array()
    img = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(cv2.GaussianBlur(gray, (5,5), 0), 50, 255, cv2.THRESH_BINARY)
    cnts, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    for c in cnts:
        if cv2.contourArea(c) < 10000: continue
        x, y, w, h = cv2.boundingRect(c)
        cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 4)
        cv2.putText(img, f"ID:{id_caja} L:{largo_mm}mm", (x, y-10), 0, 0.8, (0,255,0), 2)

    cv2.imshow("FOTO FINAL TESIS", img)
    cv2.waitKey(2000)
    cv2.destroyAllWindows()
    pc0.capture_file(f"caja_{id_caja}.jpg")

def main():
    try:
        limite = int(input("¿Cuántas cajas?: "))
        procesadas = 0
        while procesadas < limite:
            print(f"Procesando {procesadas+1}...")
            ser.write(b"DALE\n")
            
            largo = 0
            while True:
                linea = ser.readline().decode('utf-8', errors='ignore').strip()
                if "LARGO:" in linea:
                    largo = float(linea.split(":")[1])
                    print(f"Caja midio {largo}mm. Regresando...")
                    ser.write(b"RET:1\n") # Mandar a regresar
                
                if "READY" in linea:
                    print("Centrada. Tomando foto...")
                    analizar_caja(largo, procesadas + 1)
                    if (procesadas + 1) < limite:
                        input("ENTER para la siguiente...")
                        ser.write(b"NEXT\n")
                        while "LIMPIO" not in ser.readline().decode(): pass
                    procesadas += 1
                    break
    finally:
        pc0.stop()

if __name__ == "__main__":
    main()