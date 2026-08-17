import json
import os
import time
import csv  
from ortools.sat.python import cp_model
import matplotlib.pyplot as plt
import matplotlib.patches as patches

def ejecutar_ortools(ancho_bin=60, alto_bin=60, ruta_json="", ax=None):
    tiempo_inicio = time.time() 

    if not os.path.exists(ruta_json):
        return None

    with open(ruta_json, 'r') as f:
        paquetes = json.load(f)

    model = cp_model.CpModel()
    ESCALA = 100 
    ancho_b_int, alto_b_int = int(ancho_bin * ESCALA), int(alto_bin * ESCALA)
    x_iv, y_iv, is_p, areas = [], [], [], []

    for p in paquetes:
        packed = model.NewBoolVar(f'p_{p["id"]}')
        is_p.append(packed)
        w_p, h_p = int(float(p['ancho']) * ESCALA), int(float(p['alto']) * ESCALA)
        
        x, y = model.NewIntVar(0, ancho_b_int, f'x_{p["id"]}'), model.NewIntVar(0, alto_b_int, f'y_{p["id"]}')
        rot = model.NewBoolVar(f'r_{p["id"]}')
        w, h = model.NewIntVar(0, ancho_b_int, f'w_{p["id"]}'), model.NewIntVar(0, alto_b_int, f'h_{p["id"]}')
        
        model.Add(w == w_p).OnlyEnforceIf(rot.Not())
        model.Add(w == h_p).OnlyEnforceIf(rot)
        model.Add(h == h_p).OnlyEnforceIf(rot.Not())
        model.Add(h == w_p).OnlyEnforceIf(rot)

        x_iv.append(model.NewOptionalIntervalVar(x, w, model.NewIntVar(0, ancho_b_int, f'xe_{p["id"]}'), packed, f'xi_{p["id"]}'))
        y_iv.append(model.NewOptionalIntervalVar(y, h, model.NewIntVar(0, alto_b_int, f'ye_{p["id"]}'), packed, f'yi_{p["id"]}'))
        areas.append(w_p * h_p)

    model.AddNoOverlap2D(x_iv, y_iv)
    model.Maximize(sum(areas[i] * is_p[i] for i in range(len(paquetes))))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0 
    status = solver.Solve(model)
    
    tiempo_total = round(time.time() - tiempo_inicio, 2)

    res = []
    if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
        for i, p in enumerate(paquetes):
            if solver.Value(is_p[i]):
                res.append({
                    'id': p['id'], 
                    'x': solver.Value(x_iv[i].StartExpr()) / ESCALA,
                    'y': solver.Value(y_iv[i].StartExpr()) / ESCALA,
                    'w': solver.Value(x_iv[i].SizeExpr()) / ESCALA,
                    'h': solver.Value(y_iv[i].SizeExpr()) / ESCALA
                })

    if ax is None:
        fig, ax = plt.subplots(figsize=(5, 5))
    else:
        fig = ax.get_figure()

    ax.clear() 
    ax.set_xlim(0, ancho_bin)
    ax.set_ylim(0, alto_bin)
    ax.set_aspect('equal')
    
    for i, p in enumerate(res):
        ax.add_patch(patches.Rectangle((p['x'], p['y']), p['w'], p['h'], lw=1, ec='black', fc=plt.cm.Set3(i % 10), alpha=0.8))
        ax.text(p['x'] + p['w']/2, p['y'] + p['h']/2, f"{p['id']}", ha='center', va='center', fontsize=7)

    efc = (sum(p['w'] * p['h'] for p in res) / (ancho_bin * alto_bin)) * 100
    ax.set_title(f"OR-Tools | Eficiencia: {efc:.2f}%")
    
\
    archivo_csv = "eficiencias.csv"
    existe = os.path.isfile(archivo_csv)
    
    try:
        with open(archivo_csv, mode='a', newline='') as f_csv:
            writer = csv.writer(f_csv)
            if not existe or os.stat(archivo_csv).st_size == 0:
                writer.writerow(["Algoritmo", "Eficiencia", "Número de paquetes", "Tiempo"])
            
            texto_cajas = f"{len(res)}/{len(paquetes)}"
            
            writer.writerow(["OR-Tools", round(efc, 2), texto_cajas, tiempo_total])
    except Exception as e:
        print(f"Aviso interno: No se pudo escribir en eficiencias.csv - {e}")
    return fig, efc