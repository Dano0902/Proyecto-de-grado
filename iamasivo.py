import os
import glob
import subprocess
import json
import csv
import time

RUTA_SISTEMA = os.path.expanduser("~/tesis/Sistema/")
PATH_TEMP_IA = os.path.join(RUTA_SISTEMA, "temp_ia.json")
PATH_DATABASE_IA = os.path.join(RUTA_SISTEMA, "base_datos_IA_total.csv")

ALGORITMOS = ["Skyline", "MaxRects", "OR-Tools", "Genetico"] 

def main():
    print(f"{'='*60}")
    print(" GENERADOR DE BASE DE DATOS IA (MODO DEBUG) ")
    print(f"{'='*60}")

    patron = os.path.join(RUTA_SISTEMA, "input_ia_*.json")
    archivos = glob.glob(patron)

    if not archivos:
        print("[ERROR] No hay archivos de entrada en la carpeta.")
        return

    print(f"Procesando {len(archivos)} voluntarios...\n")

    file_exists = os.path.isfile(PATH_DATABASE_IA)
    
    with open(PATH_DATABASE_IA, 'a', newline='') as f_csv:
        writer = csv.writer(f_csv)
        
        if not file_exists or os.stat(PATH_DATABASE_IA).st_size == 0:
            writer.writerow(["Voluntario", "Algoritmo", "Cajas_Logradas", "Tiempo_IA(s)", "Eficiencia(%)"])

        for ruta_json in archivos:
            nombre_vol = os.path.basename(ruta_json).replace("input_ia_", "").replace(".json", "")
            print(f"\n{'='*40}")
            print(f" VOLUNTARIO: {nombre_vol}")
            print(f"{'='*40}")

            for alg in ALGORITMOS:
                if os.path.exists(PATH_TEMP_IA): os.remove(PATH_TEMP_IA)

                print(f"   -> Ejecutando {alg}... ", end="", flush=True)
                inicio_reloj = time.time()

                try:
                    proceso = subprocess.run(
                        ["python3", os.path.join(RUTA_SISTEMA, "iamasiva.py"), ruta_json, nombre_vol, alg],
                        stdout=subprocess.PIPE, 
                        stderr=subprocess.PIPE,
                        text=True
                    )
                except Exception as e:
                    print(f"[ERROR FATAL AL EJECUTAR]: {e}")
                    continue

                duracion_real = time.time() - inicio_reloj

                if proceso.stderr.strip() != "" and "Warning" not in proceso.stderr:
                    print(f"[CRASHEÓ]")
                    lineas_error = proceso.stderr.strip().split('\n')
                    print(f"      Motivo del fallo: {lineas_error[-1]}")
                    continue
                
                if "Error" in proceso.stdout:
                    print(f"[CRASHEÓ]")
                    print(f"      Motivo del fallo (Interno): {proceso.stdout.strip()}")
                    continue

                if os.path.exists(PATH_TEMP_IA):
                    try:
                        with open(PATH_TEMP_IA, "r") as f:
                            res = json.load(f)
                        
                        writer.writerow([
                            nombre_vol, res.get('algoritmo', alg), res.get('cajas', 0),
                            res.get('tiempo_ia', 0), f"{res.get('eficiencia', 0)}%"
                        ])
                        print(f"[OK] (Tardó {duracion_real:.1f}s)")
                    except:
                        print(f"[ERROR DE LECTURA JSON]")
                else:
                    print(f"[FALLÓ] (El archivo temp_ia.json no se generó pero no hay error visible)")

    print(f"\n{'='*60}")
    print(f" PROCESO COMPLETADO ")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()