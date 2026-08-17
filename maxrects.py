import rectpack, json, os, time, pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np

def ejecutar_maxrects(ancho_bin=60, alto_bin=60, ruta_json="", ax=None):
    if not os.path.exists(ruta_json): return
    with open(ruta_json, "r") as f:
        datos = json.load(f)
    
    paquetes = [(p['ancho'], p['alto'], p['id']) for p in datos]
    packer = rectpack.newPacker(rotation=False)
    packer.add_bin(ancho_bin, alto_bin)
    for p in paquetes: packer.add_rect(*p)

    start = time.time()
    packer.pack()
    t_total = time.time() - start

    rects = packer.rect_list()
    
    area_ocupada = sum(r[3] * r[4] for r in rects)
    efc = (area_ocupada / (ancho_bin * alto_bin)) * 100
    
    stats = {
        'eficiencia': efc, 
        'tiempo': t_total, 
        'conteo': len(rects), 
        'total': len(datos), 
        'ancho_bin': ancho_bin, 
        'alto_bin': alto_bin
    }

    show_plot = False
    fig = None
    if ax is None:
        fig, ax = plt.subplots(figsize=(8, 8))
        show_plot = True

    ax.set_xlim(0, ancho_bin)
    ax.set_ylim(0, alto_bin)
    ax.set_aspect('equal')
    
    ax.add_patch(patches.Rectangle((0, 0), ancho_bin, alto_bin, linewidth=2, edgecolor='black', facecolor='none'))

    colores = plt.cm.turbo(np.linspace(0, 1, len(rects)))
    
    for i, r in enumerate(rects):
        bin_idx, x, y, w, h, rid = r
        
        ax.add_patch(patches.Rectangle((x, y), w, h, lw=0.5, ec='white', fc=colores[i], alpha=0.9))
        
        cx = x + w / 2
        cy = y + h / 2
        ax.text(cx, cy, f"{rid}", color='black', fontsize=8, ha='center', va='center', weight='bold')

    if fig is not None:
        exportar_pdf(fig, stats, "MaxRects")
    
    ax.set_title(f"MaxRects | Efic: {efc:.2f}% | Paq: {len(rects)}/{len(datos)}")
    if show_plot:
        plt.show()
    
    df = pd.DataFrame([{
        'Nombre': 'MaxRects',
        'Número de paquetes': f"{len(rects)}/{len(datos)}",
        'Eficiencia': round(efc, 2),
        'Tiempo': round(t_total, 4),
        'E/T': round(efc / max(t_total, 0.001), 2)
    }])
    
    df.to_csv("eficiencias.csv", mode='a', 
              header=not os.path.exists("eficiencias.csv"), 
              index=False)

def exportar_pdf(fig, s, nombre_alg):
    try:
        with PdfPages(f"Reporte_{nombre_alg}.pdf") as pdf:
            pdf.savefig(fig)
            f_txt = plt.figure(figsize=(8.5, 11))
            plt.axis('off')
            info = (f"TESIS: REPORTE {nombre_alg}\n\n"
                    f"Resultados de Optimización:\n"
                    f"---------------------------\n"
                    f"Eficiencia: {s['eficiencia']:.2f}%\n"
                    f"Tiempo: {s['tiempo']:.4f}s\n"
                    f"Paquetes: {s['conteo']} de {s['total']}\n"
                    f"Dimensiones Bin: {s['ancho_bin']}x{s['alto_bin']}")
            plt.text(0.1, 0.9, info, fontsize=12, family='monospace', va='top')
            pdf.savefig(f_txt)
            plt.close(f_txt)
    except Exception as e:
        print(f"No se pudo generar el PDF: {e}")