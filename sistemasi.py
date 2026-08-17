import os
import json
import subprocess
import csv
import tkinter as tk
from tkinter import simpledialog, messagebox

# --- CONFIGURACION DE RUTAS ---
RUTA_SISTEMA = os.path.expanduser("~/tesis/Sistema/")
PATH_LIBRO_SAGRADO = os.path.join(RUTA_SISTEMA, "datos_paquetes.json")
PATH_RESULTADOS = os.path.join(RUTA_SISTEMA, "comparativa_final.csv")
PATH_TEMP_MANUAL = os.path.join(RUTA_SISTEMA, "temp_manual.json")
PATH_TEMP_IA = os.path.join(RUTA_SISTEMA, "temp_ia.json")

# Limpieza de archivos temporales de ejecuciones anteriores
for f in [PATH_TEMP_MANUAL, PATH_TEMP_IA]:
    if os.path.exists(f): os.remove(f)

if not os.path.exists(RUTA_SISTEMA): os.makedirs(RUTA_SISTEMA)

def pedir_tiempo_gui(nombre):
    root = tk.Tk()
    root.withdraw()
    tiempo = simpledialog.askstring("Tiempo Manual", f"¿Cuantos segundos se demoro {nombre} en acomodar?", parent=root)
    root.destroy()
    return tiempo if tiempo else "0"

def main():
    
    nombre_user = input("\nIngrese el nombre del voluntario: ").strip()
    
    try:
        with open(PATH_LIBRO_SAGRADO, "r") as f:
            db_maestra = {str(p["id"]).upper(): p for p in json.load(f)}
    except FileNotFoundError:
        print(f"Error: No se encontro el archivo maestro en {PATH_LIBRO_SAGRADO}")
        return

    print("\nIngrese los numeros de las 12 cajas que se van a usar.")
    print("Puede ingresarlos separados por espacios. Ejemplo: 1 5 10 12 3 7...")
    entrada_cajas = input("Numeros de cajas: ").strip()
    
    ids_buscar = []
    elementos = entrada_cajas.replace(",", " ").split()
    
    for item in elementos:
        limpio = item.upper().replace("CAJA", "").strip()
        if limpio.isdigit():
            ids_buscar.append(f"CAJA {limpio}")
            
    cajas_para_ia = []
    cajas_no_encontradas = []
    
    for id_caja in ids_buscar:
        if id_caja in db_maestra:
            cajas_para_ia.append(db_maestra[id_caja])
        else:
            cajas_no_encontradas.append(id_caja)
            
    print(f"\n Se encontraron {len(cajas_para_ia)} cajas validas en la base de datos.")
    if cajas_no_encontradas:
        print(f" No se encontraron estas cajas: {', '.join(cajas_no_encontradas)}")
        
    if len(cajas_para_ia) == 0:
        print("Cancelando prueba. No hay cajas validas para procesar.")
        return
        
    PATH_INPUT_IA = os.path.join(RUTA_SISTEMA, f"input_ia_{nombre_user}.json")
    with open(PATH_INPUT_IA, "w") as f:
        json.dump(cajas_para_ia, f, indent=4)

    print(f"\n{'='*40}")
    print(f" Iniciando fase MANUAL para {nombre_user}...")
    print(f"{'='*40}")
    subprocess.run(["python3", os.path.join(RUTA_SISTEMA, "contenedor.py")])
    
    print(f"\n{'='*40}")
    print(" Ejecutando Algoritmos de IA...")
    print(f"{'='*40}")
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
            
        print("\n" + "*"*50)
        print(" PRUEBA FINALIZADA EXITOSAMENTE ")
        print("*"*50)
        print(f"Resumen de cajas empaquetadas:")
        print(f" - {nombre_user} (Manual): Metio {man_res['cajas']} cajas. Eficiencia: {man_res['eficiencia']}%")
        print(f" - Algoritmo (IA):     Metio {ia_res['cajas']} cajas. Eficiencia: {ia_res['eficiencia']}%")
        
        messagebox.showinfo("Resultados Guardados", "Prueba finalizada y datos guardados en el CSV")
    else:
        print("\n Faltan archivos de resultados temporales para guardar el CSV.")

if __name__ == "__main__":
    main()