import json
import os
import matplotlib
matplotlib.use('TkAgg') 
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import time
import pandas as pd

class SkylinePacker:
    def __init__(self, width, height):
        self.bin_width = width
        self.bin_height = height
        self.skyline = [(0, 0, width)]
        self.items = []

    def _fit_rect(self, w, h):
        best_x, best_y, best_index = -1, float('inf'), -1
        for i, (seg_x, seg_y, seg_w) in enumerate(self.skyline):
            if seg_x + w > self.bin_width: continue
            
            max_h_in_range = seg_y
            covered_w = seg_w
            j = i + 1
            while covered_w < w:
                if j >= len(self.skyline): break
                next_x, next_y, next_w = self.skyline[j]
                max_h_in_range = max(max_h_in_range, next_y)
                covered_w += next_w
                j += 1

            if max_h_in_range + h <= self.bin_height:
                if max_h_in_range < best_y:
                    best_y, best_x, best_index = max_h_in_range, seg_x, i
        return (best_x, best_y, best_index) if best_index != -1 else None

    def _add_skyline(self, x, y, w, h):
        temp_skyline = []
        for (sx, sy, sw) in self.skyline:
            s_end = sx + sw
            if sx < x: temp_skyline.append((sx, sy, min(s_end, x) - sx))
        
        temp_skyline.append((x, y + h, w))
        
        for (sx, sy, sw) in self.skyline:
            s_end = sx + sw
            if s_end > x + w: temp_skyline.append((max(sx, x + w), sy, s_end - max(sx, x + w)))
                
        temp_skyline.sort(key=lambda t: t[0])
        self.skyline = []
        curr_x, curr_y, curr_w = temp_skyline[0]
        for i in range(1, len(temp_skyline)):
            nx, ny, nw = temp_skyline[i]
            if ny == curr_y and abs((curr_x + curr_w) - nx) < 0.0001:
                curr_w += nw
            else:
                self.skyline.append((curr_x, curr_y, curr_w))
                curr_x, curr_y, curr_w = nx, ny, nw
        self.skyline.append((curr_x, curr_y, curr_w))

    def add_rect(self, w, h, rid):
        res = self._fit_rect(w, h)
        if res:
            x, y, _ = res
            self.items.append({'x': x, 'y': y, 'w': w, 'h': h, 'id': rid})
            self._add_skyline(x, y, w, h)
            return True
        return False


def ejecutar_skyline(ancho_bin=50, alto_bin=50, ruta_json="", ax=None):

    if not os.path.exists(ruta_json): return

    with open(ruta_json, 'r') as f:
        datos = json.load(f)

    datos_sorted = sorted(datos, key=lambda x: x['alto'], reverse=True)
    packer = SkylinePacker(ancho_bin, alto_bin)

    start_time = time.time()
    count = 0
    for p in datos_sorted:
        if packer.add_rect(p['ancho'], p['alto'], p['id']):
            count += 1
    elapsed_time = time.time() - start_time

    area_occupied = sum(i['w'] * i['h'] for i in packer.items)
    efficiency = (area_occupied / (ancho_bin * alto_bin)) * 100
    ratio = efficiency / elapsed_time if elapsed_time > 0 else 0

    stats = {
        'eficiencia': efficiency,
        'tiempo': elapsed_time,
        'ratio': ratio,
        'conteo': count,
        'total': len(datos),
        'ancho_bin': ancho_bin,
        'alto_bin': alto_bin
    }

    try:
        nuevo_dato = {
            'Nombre': 'Skyline',
            'Número de paquetes': f"{count}/{len(datos)}",
            'Eficiencia': round(efficiency, 2),
            'Tiempo': round(elapsed_time, 4),
            'E/T': round(ratio, 2)
        }
        df = pd.DataFrame([nuevo_dato])
        df.to_csv("eficiencias.csv", mode='a', header=not os.path.exists("eficiencias.csv"), index=False)
    except: pass


    show_plot = False
    if ax is None:
        fig, ax = plt.subplots(figsize=(8, 8))
        show_plot = True

    ax.set_xlim(0, ancho_bin); ax.set_ylim(0, alto_bin)
    ax.set_aspect('equal', adjustable='box')
    ax.add_patch(patches.Rectangle((0, 0), ancho_bin, alto_bin, lw=2, ec='black', fc='none'))
    
    colores = plt.cm.turbo(np.linspace(0, 1, len(packer.items)))
    for i, it in enumerate(packer.items):
        ax.add_patch(patches.Rectangle((it['x'], it['y']), it['w'], it['h'], lw=0.5, ec='white', fc=colores[i], alpha=0.9))
        ax.text(it['x']+it['w']/2, it['y']+it['h']/2, f"P{it['id']}", ha='center', va='center', fontsize=6, weight='bold')
    
    ax.set_title(f"Skyline | Efic: {efficiency:.2f}% | T: {elapsed_time:.2f}s")
    
    if show_plot:
        plt.show()
    df = pd.DataFrame([{
        'Nombre': 'Skyline',
        'Número de paquetes': f"{count}/{len(datos)}",
        'Eficiencia': round(efficiency, 2),
        'Tiempo': round(elapsed_time, 4),
        'E/T': round(efficiency/max(elapsed_time, 0.001), 2)
    }])
    df.to_csv("eficiencias.csv", mode='a', 
              header=not os.path.exists("eficiencias.csv"), 
              index=False)

if __name__ == "__main__":
    ejecutar_skyline(60, 60, "/home/tesis/Desktop/Tesis/Organizador/datos_paquetes.json")