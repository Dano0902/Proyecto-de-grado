import cv2
import numpy as np
from picamera2 import Picamera2
import serial
import time
import os
import json
import subprocess
import csv
import tkinter as tk
from tkinter import simpledialog, messagebox
from pyzbar import pyzbar

RUTA_SISTEMA = os.path.expanduser("~/tesis/Sistema/")
PATH_LIBRO_SAGRADO = os.path.join(RUTA_SISTEMA, "datos_paquetes.json")
PATH_RESULTADOS = os.path.join(RUTA_SISTEMA, "comparativa_final.csv")
PATH_TEMP_MANUAL = os.path.join(RUTA_SISTEMA, "temp_manual.json")
PATH_TEMP_IA = os.path.join(RUTA_SISTEMA, "temp_ia.json")
PATH_CAPTURAS = os.path.join(RUTA_SISTEMA, "capturas_medidas/")

for f in [PATH_TEMP_MANUAL, PATH_TEMP_IA]:
    if os.path.exists(f): os.remove(f)

for path in [RUTA_SISTEMA, PATH_CAPTURAS]:
    if not os.path.exists(path): os.makedirs(path)

FOCO_BANDA = 5.37
UMBRAL_BANDA_HSV = [np.array([5, 40, 40]), np.array([35, 255, 255])]

def pedir_tiempo_gui(nombre):
    root = tk.Tk()
    root.withdraw()
    tiempo = simpledialog.askstring("Tiempo Manual", f"Daniel, ¿cuantos segundos se demoro {nombre}?", parent=root)
    root.destroy()
    return tiempo if tiempo else "0"

def inicializar_hardware():
    for p in ["/dev/ttyACM0", "/dev/ttyACM1"]:
        try:
            s = serial.Serial(p, 115200, timeout=1)
            s.setDTR(False); time.sleep(0.5); s.flushInput(); s.setDTR(True)
            return s
        except: continue
    return None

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
    print(f"{'='*60}\n SISTEMA DE VALIDACION - TESIS DANIEL PERALTA \n{'='*60}")
    ser = inicializar_hardware()
    if not ser: print("Error: ESP32 no detectado."); return
    
    nombre_user = input("\nIngrese el nombre del voluntario: ").strip()
    
    while True:
        try:
            entrada = input("¿Cuantas cajas vas a medir?: ")
            num = int(entrada.split('/')[0]) 
            break
        except: print("Ingresa un numero valido.")
    
    count, paquetes_medidos, l_esp = 0, [], 0.0
    cam = Picamera2(camera_num=0)
    cam.configure(cam.create_preview_configuration(main={"size": (1280, 720)}))
    cam.start()
    cam.set_controls({"AfMode": 0, "LensPosition": FOCO_BANDA})

    print("\nIniciando Banda...")
    ser.write(b"DALE\n")
    while count < num:
        img_raw = cam.capture_array()
        frame = cv2.cvtColor(img_raw, cv2.COLOR_RGB2BGR)
        f_mon, _, _ = procesar_visual(frame.copy(), l_esp, count+1, num, False)
        
        if ser.in_waiting > 0:
            linea = ser.readline().decode('utf-8', errors='ignore').strip()
            if "LARGO:" in linea: 
                # AQUI ESTA LA CORRECCION: Leemos directo, sin alterar el numero
                l_esp = round(float(linea.split(":")[1]), 2)
                
            elif "READY" in linea:
                print("Centrando caja para la foto...")
                time.sleep(2.0) 
                
                img_fresca = cam.capture_array()
                frame_fresco = cv2.cvtColor(img_fresca, cv2.COLOR_RGB2BGR)
                f_fot, qid_fresco, acm_fresco = procesar_visual(frame_fresco.copy(), l_esp, count+1, num, True)
                
                cv2.imwrite(f"{PATH_CAPTURAS}{nombre_user}_C{count+1}.jpg", f_fot)
                paquetes_medidos.append({"id": qid_fresco, "ancho": acm_fresco, "alto": l_esp})
                
                print(f"OK: Caja {count+1} registrada centrada. (Largo exacto: {l_esp} cm)")
                count += 1
                l_esp = 0.0
                if count < num:
                    input("\nRetire la caja. Presione ENTER para medir la siguiente..."); ser.write(b"DALE\n")
                else: break

        cv2.imshow("MONITOR BANDA", cv2.resize(f_mon, (960, 540)))
        if cv2.waitKey(1) & 0xFF == ord('q'): break

    PATH_SESION = os.path.join(RUTA_SISTEMA, f"{nombre_user}_medidas.json")
    with open(PATH_SESION, 'w') as f:
        json.dump(paquetes_medidos, f, indent=4)

    cam.stop(); cv2.destroyAllWindows(); ser.close()

    print(f"\nIniciando fase MANUAL para {nombre_user}...")
    subprocess.run(["python3", os.path.join(RUTA_SISTEMA, "contenedor.py")])
    
    print("\nPreparando el lote original para la IA...")
    try:
        if not os.path.exists(PATH_SESION):
            print("No se encontro el registro de la banda."); return
            
        with open(PATH_SESION, "r") as f:
            banda_res = json.load(f)
            ids_iniciales = [str(x["id"]).upper() for x in banda_res]

        with open(PATH_LIBRO_SAGRADO, "r") as f:
            db_maestra = {str(p["id"]).upper(): p for p in json.load(f)}

        cajas_ia = [db_maestra[id_h] for id_h in ids_iniciales if id_h in db_maestra]
        
        PATH_INPUT_IA = os.path.join(RUTA_SISTEMA, f"input_ia_{nombre_user}.json")
        with open(PATH_INPUT_IA, "w") as f:
            json.dump(cajas_ia, f, indent=4)
        
        print(f"Lote enviado: Pasando las {len(cajas_ia)} cajas iniciales a los algoritmos.")

        print("\nEjecutando Algoritmos...")
        subprocess.run(["python3", os.path.join(RUTA_SISTEMA, "Master_IA_Enhanced.py"), PATH_INPUT_IA, nombre_user])
        
        if os.path.exists(PATH_TEMP_IA) and os.path.exists(PATH_TEMP_MANUAL):
            with open(PATH_TEMP_IA, "r") as f: ia_res = json.load(f)
            with open(PATH_TEMP_MANUAL, "r") as f: man_res = json.load(f)

            tiempo_m = pedir_tiempo_gui(nombre_user)

            file_exists = os.path.isfile(PATH_RESULTADOS)
            with open(PATH_RESULTADOS, 'a', newline='') as f:
                writer = csv.writer(f)
                if not file_exists or os.stat(PATH_RESULTADOS).st_size == 0:
                    writer.writerow(["Nombre", "Efi_Man", "Cajas_Man", "Tiempo_Man", "Algoritmo", "Efi_IA", "Cajas_IA", "Tiempo_IA"])
                
                writer.writerow([
                    nombre_user, 
                    f"{man_res['eficiencia']}%", 
                    man_res['cajas'], 
                    f"{tiempo_m}s",
                    ia_res['algoritmo'], 
                    f"{ia_res['eficiencia']}%", 
                    ia_res['cajas'],
                    f"{ia_res['tiempo_ia']}s"
                ])
            print("\nDATOS GUARDADOS EN EL CSV.")
            print(f"Resumen de cajas empaquetadas: Manual metio {man_res['cajas']} vs IA metio {ia_res['cajas']}")
            messagebox.showinfo("Tesis Daniel", "Prueba finalizada y datos guardados en el CSV")
        else:
            print("Alerta: Faltan datos para guardar el CSV.")

    except Exception as e:
        print(f"Error en el flujo final: {e}")

if __name__ == "__main__": main()