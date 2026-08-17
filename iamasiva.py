import json
import os
import pandas as pd
import sys
import tkinter as tk
from tkinter import messagebox
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import warnings

import skyline
import maxrects
import OR_Tools as ortools
import Prueba1 as genetico

warnings.filterwarnings('ignore')

RUTA_SISTEMA = os.path.expanduser("~/tesis/Sistema/")
PATH_TEMP_IA = os.path.join(RUTA_SISTEMA, "temp_ia.json")
PATH_GRAFICOS = os.path.join(RUTA_SISTEMA, "graficos_resultados/")

if not os.path.exists(PATH_GRAFICOS):
    os.makedirs(PATH_GRAFICOS)

class EnhancedMasterIA:
    def __init__(self, ruta_json, nombre_voluntario="Prueba"):
        self.ruta_json = ruta_json
        self.nombre_voluntario = nombre_voluntario
        self.figuras = {}
        self.resultados = []
        self.root = None
    def iniciar_silencioso(self, nombre_alg):
        algs_dict = {
            "Skyline": skyline.ejecutar_skyline, 
            "MaxRects": maxrects.ejecutar_maxrects,
            "OR-Tools": ortools.ejecutar_ortools, 
            "Genetico": genetico.ejecutar_genetico
        }
        
        if nombre_alg not in algs_dict:
            print(f"Error: Algoritmo {nombre_alg} no reconocido.")
            return

        func = algs_dict[nombre_alg]
        
        if os.path.exists("eficiencias.csv"):
            try: os.remove("eficiencias.csv")
            except: pass
            
        try:
            fig, ax = plt.subplots(figsize=(8, 7))
            func(60, 60, self.ruta_json, ax=ax)
            fig.tight_layout()
            self.figuras[nombre_alg] = fig
            
            if os.path.exists("eficiencias.csv"):
                df = pd.read_csv("eficiencias.csv")
                if not df.empty:
                    last = df.iloc[-1]
                    self.resultados.append({
                        'Algoritmo': nombre_alg, 'Eficiencia': last['Eficiencia'],
                        'Paquetes': last['Número de paquetes'], 'Tiempo': last['Tiempo']
                    })
            
            self.guardar_datos(nombre_alg)
            plt.close(fig) 
        except Exception as e:
            print(f"Error en {nombre_alg}: {e}")

    def guardar_datos(self, nombre_alg):
        res = next((i for i in self.resultados if i['Algoritmo'] == nombre_alg), None)
        if res:
            try:
                path_img = os.path.join(PATH_GRAFICOS, f"IA_{self.nombre_voluntario}_{nombre_alg}.png")
                self.figuras[nombre_alg].savefig(path_img, dpi=150)
                
                num_cajas = int(str(res['Paquetes']).split('/')[0])
                datos = {
                    "cajas": num_cajas,
                    "eficiencia": float(res['Eficiencia']),
                    "tiempo_ia": float(res['Tiempo']), 
                    "algoritmo": nombre_alg
                }
                
                with open(PATH_TEMP_IA, "w") as f:
                    json.dump(datos, f, indent=4)
            except Exception as e:
                print(f"No se pudo guardar: {e}")

    def iniciar(self):
        print(f"IA procesando optimizacion para: {self.nombre_voluntario}")
        algs = [("Skyline", skyline.ejecutar_skyline), ("MaxRects", maxrects.ejecutar_maxrects),
                ("OR-Tools", ortools.ejecutar_ortools), ("Genetico", genetico.ejecutar_genetico)]
        
        if os.path.exists("eficiencias.csv"):
            try: os.remove("eficiencias.csv")
            except: pass
        
        for nom, func in algs:
            try:
                fig, ax = plt.subplots(figsize=(8, 7))
                func(60, 60, self.ruta_json, ax=ax)
                fig.tight_layout()
                self.figuras[nom] = fig
                
                if os.path.exists("eficiencias.csv"):
                    df = pd.read_csv("eficiencias.csv")
                    if not df.empty:
                        last = df.iloc[-1]
                        self.resultados.append({
                            'Algoritmo': nom, 'Eficiencia': last['Eficiencia'],
                            'Paquetes': last['Número de paquetes'], 'Tiempo': last['Tiempo']
                        })
            except Exception as e:
                print(f"Error en {nom}: {e}")

        self.lanzar_ui()

    def registrar_seleccion(self, nombre_alg):
        self.guardar_datos(nombre_alg)
        print("IA seleccionada y guardada.")
        self.root.quit()
        self.root.destroy()

    def lanzar_ui(self):
        self.root = tk.Tk()
        self.root.title(f"Dashboard IA - {self.nombre_voluntario}")
        self.root.geometry("1100x850")
        self.root.configure(bg="#f2f2f5")
        
        main_frame = tk.Frame(self.root, bg="#f2f2f5")
        main_frame.pack(fill="both", expand=True)
        tk.Label(main_frame, text="Resultados de Optimizacion IA", font=("Arial", 24, "bold"), bg="#f2f2f5").pack(pady=20)
        
        grid = tk.Frame(main_frame, bg="#f2f2f5")
        grid.pack(expand=True)
        
        for i, res in enumerate(self.resultados):
            card = tk.Frame(grid, bg="white", bd=1, relief="solid", padx=20, pady=20)
            card.grid(row=i//2, column=i%2, padx=15, pady=15)
            tk.Label(card, text=res['Algoritmo'], font=("Arial", 16, "bold"), fg="#0052cc", bg="white").pack()
            tk.Label(card, text=f"Eficiencia: {res['Eficiencia']}%", font=("Arial", 13), bg="white").pack(pady=5)
            tk.Label(card, text=f"Cajas: {res['Paquetes']}", font=("Arial", 11), fg="#666", bg="white").pack()
            tk.Button(card, text="Ver y Seleccionar", bg="#0052cc", fg="white", font=("Arial", 10, "bold"),
                      command=lambda n=res['Algoritmo']: self.abrir_visor(n)).pack(pady=10)
        self.root.mainloop()

    def abrir_visor(self, nombre_alg):
        v = tk.Toplevel(self.root)
        v.title(f"Solucion: {nombre_alg}")
        
        bar = tk.Frame(v, bg="#333", height=50)
        bar.pack(fill="x", side="top")
        tk.Button(bar, text="SELECCIONAR Y GUARDAR GRAFICO", bg="#28a745", fg="white", font=("Arial", 11, "bold"),
                  padx=20, command=lambda: self.registrar_seleccion(nombre_alg)).pack(side="right", padx=10, pady=5)
        
        canvas = FigureCanvasTkAgg(self.figuras[nombre_alg], master=v)
        canvas.draw()
        canvas.get_tk_widget().pack(expand=True, fill="both")

if __name__ == "__main__":
    RUTA_JSON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RUTA_SISTEMA, "datos_paquetes.json")
    NOMBRE = sys.argv[2] if len(sys.argv) > 2 else "Prueba"
    
    app = EnhancedMasterIA(RUTA_JSON, NOMBRE)
    
    if len(sys.argv) > 3:
        ALGORITMO_BATCH = sys.argv[3]
        app.iniciar_silencioso(ALGORITMO_BATCH)
    else:
        app.iniciar()