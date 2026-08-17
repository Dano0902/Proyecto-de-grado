import cv2
import numpy as np
from picamera2 import Picamera2
import serial
import time
import os
import json
import subprocess
import csv
from pyzbar import pyzbar

RUTA_SISTEMA = os.path.expanduser("~/tesis/Sistema/")
PATH_DATA = os.path.join(RUTA_SISTEMA, "datos_paquetes.json")
PATH_RESULTADOS = os.path.join(RUTA_SISTEMA, "comparativa_final.csv")
PATH_TEMP_MANUAL = os.path.join(RUTA_SISTEMA, "temp_manual.json")
PATH_TEMP_IA = os.path.join(RUTA_SISTEMA, "temp_ia.json")
PATH_CAPTURAS = os.path.join(RUTA_SISTEMA, "capturas_medidas/")

for path in [RUTA_SISTEMA, PATH_CAPTURAS]:
    if not os.path.exists(path): os.makedirs(path)

FOCO_BANDA = 5.37
UMBRAL_BANDA_HSV = [np.array([5, 40, 40]), np.array([35, 255, 255])]

cam0 = None 
ser = None
paquetes_medidos = []

def inicializar_hardware():
    global cam0, ser
    for p in ["/dev/ttyACM0", "/dev/ttyACM1"]:
        try:
            ser = serial.Serial(p, 115200, timeout=1)
            ser.setDTR(False); time.sleep(0.5); ser.flushInput(); ser.setDTR(True)
            print(f">>> ESP32-C3 detectado en {p}")
            return True
        except: continue
    return False

def procesar_visual(frame, largo_cm, u_id, total, para_foto=False):

    qrs = pyzbar.decode(frame)
    qr_id = "---"
    if qrs:
        qr_id = qrs[0].data.decode('utf-8').upper()
        cv2.polylines(frame, [np.array([p for p in qrs[0].polygon], np.int32).reshape((-1,1,2))], True, (0, 255, 0), 3)
    
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, UMBRAL_BANDA_HSV[0], UMBRAL_BANDA_HSV[1])
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    a_cm = 0
    if cnts:
        c = max(cnts, key=cv2.contourArea)
        rect = cv2.minAreaRect(c)
        cv2.drawContours(frame, [np.intp(cv2.boxPoints(rect))], 0, (255, 100, 0), 10)
        
        if largo_cm > 0:
            ppm = max(rect[1]) / largo_cm
            a_cm = round(min(rect[1]) / ppm, 2)
            txt = f"L:{largo_cm}cm A:{a_cm}cm"
            pos_y = int(rect[0][1] - (max(rect[1])/2) - 45)
            cv2.putText(frame, txt, (int(rect[0][0]-180), pos_y), cv2.FONT_HERSHEY_SIMPLEX, 1.9, (0,0,0), 12)
            cv2.putText(frame, txt, (int(rect[0][0]-180), pos_y), cv2.FONT_HERSHEY_SIMPLEX, 1.9, (0,255,255), 4)

    if not para_foto:
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (frame.shape[1], 150), (35, 35, 35), -1)
        frame = cv2.addWeighted(overlay, 0.7, frame, 0.3, 0)
        info = f"CAJA {u_id}/{total} | ID: {qr_id}"
        cv2.putText(frame, info, (40, 100), cv2.FONT_HERSHEY_SIMPLEX, 2.3, (0, 255, 0), 9)
            
    return frame, qr_id, a_cm

def main():
    if not inicializar_hardware(): print(" ESP32 no detectado."); return
    
    nombre_user = input("\nIngrese el nombre del voluntario: ").strip()
    
    while True:
        try:
            entrada = input(" ¿Cuántas cajas?: ")
            num = int(entrada.split('/')[0]) 
            break
        except: print(" Ingresa un número válido.")
    
    count = 0
    l_esp = 0.0
    cam0 = Picamera2(camera_num=0)
    cam0.configure(cam0.create_preview_configuration(main={"size": (1280, 720)}))
    cam0.start()
    cam0.set_controls({"AfMode": 0, "LensPosition": FOCO_BANDA})

    ser.write(b"DALE\n")

    while count < num:
        img_raw = cam0.capture_array()
        frame = cv2.cvtColor(img_raw, cv2.COLOR_RGB2BGR)
        
        f_monitor, qid, acm = procesar_visual(frame.copy(), l_esp, count+1, num, False)
        f_foto, _, _ = procesar_visual(frame.copy(), l_esp, count+1, num, True)
        
        if ser.in_waiting > 0:
            linea = ser.readline().decode('utf-8', errors='ignore').strip()
            
            if "LARGO:" in linea: 
                try: l_esp = float(linea.split(":")[1])
                except: pass
            
            elif "READY" in linea:
                cv2.imwrite(f"{PATH_CAPTURAS}{nombre_user}_C{count+1}.jpg", f_foto)
                paquetes_medidos.append({"id": qid, "ancho": acm, "alto": l_esp})
                print(f" Caja {count+1} registrada con éxito.")
                
                count += 1
                l_esp = 0.0 
                
                if count < num:
                    input(f"\n Retire la Caja {count}. Ponga la siguiente y presione ENTER para medir...")
                    ser.write(b"DALE\n")
                else:
                    break

        cv2.imshow("MONITOR TESIS - DANIEL PERALTA", cv2.resize(f_monitor, (960, 540)))
        if cv2.waitKey(1) & 0xFF == ord('q'): break

    with open(PATH_DATA, 'w') as f: json.dump(paquetes_medidos, f, indent=4)
    cv2.destroyAllWindows(); cam0.stop(); ser.close()

    print(f"\n Iniciando fase MANUAL...")
    subprocess.run(["python3", os.path.join(RUTA_SISTEMA, "contenedor.py")])
    
    print("\n Ejecutando Algoritmos...")
    subprocess.run(["python3", os.path.join(RUTA_SISTEMA, "Master_IA_Enhanced.py")])
    
    try:
        with open(PATH_TEMP_MANUAL, "r") as f: man = json.load(f)
        with open(PATH_TEMP_IA, "r") as f: ia = json.load(f)

        file_exists = os.path.isfile(PATH_RESULTADOS)
        with open(PATH_RESULTADOS, 'a', newline='') as f:
            writer = csv.writer(f)
            if not file_exists or os.stat(PATH_RESULTADOS).st_size == 0:
                writer.writerow(["Nombre", "Eficiencia Manual", "Cajas Manual", "Algoritmo Seleccionado", "Eficiencia IA", "Cajas IA"])
            
            writer.writerow([
                nombre_user, 
                f"{man['eficiencia']}%", 
                man["cajas"], 
                ia["algoritmo"], 
                f"{ia['eficiencia']}%", 
                ia["cajas"]
            ])
        print(f"\n COMPARATIVA FINAL GUARDADA PARA {nombre_user}.")
    except Exception as e:
        print(f" Error al unir datos: {e}")

if __name__ == "__main__": main()