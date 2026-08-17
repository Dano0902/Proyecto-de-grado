import numpy as np
import random
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import copy
import json
import os
import time
import pandas as pd

CONTENEDOR_ANCHO = 60
CONTENEDOR_ALTO = 60
NOMBRE_ARCHIVO = "/home/tesis/Desktop/Tesis/Organizador/datos_paquetes.json"

POBLACION_TAMANO = 50
GENERACIONES = 100
TASA_MUTACION = 0.2
ELITISMO = 2 

class Paquete:
    def __init__(self, id, ancho, alto):
        self.id = id
        self.ancho = ancho
        self.alto = alto
        self.x = 0
        self.y = 0
        self.colocado = False

    def __repr__(self):
        return f"P{self.id}[{self.ancho}x{self.alto}]"

def cargar_paquetes_desde_json(archivo):
    if not os.path.exists(archivo):
        print(f"Error: No se encontró el archivo '{archivo}'.")
        return []
    
    print(f"Leyendo datos de {archivo}...")
    with open(archivo, 'r') as f:
        datos_json = json.load(f)
    
    paquetes_objetos = []
    for dato in datos_json:
        nuevo_paquete = Paquete(dato['id'], dato['ancho'], dato['alto'])
        paquetes_objetos.append(nuevo_paquete)
        
    return paquetes_objetos

def se_superpone(p1, p2):
    return not (p1.x + p1.ancho <= p2.x or  
                p2.x + p2.ancho <= p1.x or  
                p1.y + p1.alto <= p2.y or   
                p2.y + p2.alto <= p1.y)     

def evaluar_orden(orden_paquetes):
    colocados = []
    cola_procesamiento = copy.deepcopy(orden_paquetes)
    
    for paq in cola_procesamiento:
        mejor_x, mejor_y = -1, -1
        colocado = False
        
        posibles_puntos = [(0,0)]
        for p in colocados:
            posibles_puntos.append((p.x + p.ancho, p.y)) 
            posibles_puntos.append((p.x, p.y + p.alto)) 
            
        posibles_puntos.sort(key=lambda pt: (pt[1], pt[0]))
        
        for px, py in posibles_puntos:
            if px + paq.ancho > CONTENEDOR_ANCHO or py + paq.alto > CONTENEDOR_ALTO:
                continue
                
            paq.x, paq.y = px, py
            choque = False
            for otro in colocados:
                if se_superpone(paq, otro):
                    choque = True
                    break
            
            if not choque:
                mejor_x, mejor_y = px, py
                colocado = True
                break 
        
        if colocado:
            paq.x = mejor_x
            paq.y = mejor_y
            paq.colocado = True
            colocados.append(paq)
            
    area_ocupada = sum([p.ancho * p.alto for p in colocados])
    return area_ocupada, colocados

def crear_individuo(paquetes_base):
    ind = list(paquetes_base)
    random.shuffle(ind)
    return ind

def crossover_orden(padre1, padre2):
    size = len(padre1)
    if size < 2: return padre1 
    
    start, end = sorted(random.sample(range(size), 2))
    hijo = [None] * size
    hijo[start:end] = padre1[start:end]
    
    pointer = 0
    for gen in padre2:
        ids_en_hijo = [p.id for p in hijo if p is not None]
        if gen.id not in ids_en_hijo:
            while hijo[pointer] is not None:
                pointer += 1
            hijo[pointer] = gen
    return hijo

def mutacion(individuo):
    if len(individuo) < 2: return individuo
    if random.random() < TASA_MUTACION:
        idx1, idx2 = random.sample(range(len(individuo)), 2)
        individuo[idx1], individuo[idx2] = individuo[idx2], individuo[idx1]
    return individuo

def ejecutar_algoritmo_genetico(paquetes_iniciales):
    num_items = len(paquetes_iniciales)
    print(f"Iniciando AG para {num_items} paquetes...")
    start_time = time.time()
    
    poblacion = [crear_individuo(paquetes_iniciales) for _ in range(POBLACION_TAMANO)]
    mejor_fitness_global = 0
    mejor_solucion_global = None
    gens_sin_mejora = 0

    for gen in range(GENERACIONES):
        fitness_best_start = mejor_fitness_global
        fitness_poblacion = []
        for ind in poblacion:
            fit, _ = evaluar_orden(ind)
            fitness_poblacion.append((fit, ind))
            
            if fit > mejor_fitness_global:
                mejor_fitness_global = fit
                mejor_solucion_global = ind
        
        if mejor_fitness_global > fitness_best_start:
            gens_sin_mejora = 0
        else:
            gens_sin_mejora += 1
            
        if gens_sin_mejora >= 20:
             print(f"Parada temprana en Gen {gen}: Sin mejora por 20 generaciones.")
             break

        fitness_poblacion.sort(key=lambda x: x[0], reverse=True)
        
        if gen % 20 == 0:
            ocupacion = (fitness_poblacion[0][0] / (CONTENEDOR_ANCHO * CONTENEDOR_ALTO)) * 100
            print(f"Gen {gen}: Mejor Ocupación {ocupacion:.2f}%")

        nueva_poblacion = []
        for i in range(ELITISMO):
            nueva_poblacion.append(fitness_poblacion[i][1])
            
        while len(nueva_poblacion) < POBLACION_TAMANO:
            padres = random.sample(fitness_poblacion, 4)
            p1 = max(padres[:2], key=lambda item: item[0])[1]
            p2 = max(padres[2:], key=lambda item: item[0])[1]
            hijo = mutacion(crossover_orden(p1, p2))
            nueva_poblacion.append(hijo)
            
        poblacion = nueva_poblacion

    elapsed_time = time.time() - start_time
    return evaluar_orden(mejor_solucion_global), elapsed_time

def visualizar_contenedor(paquetes_colocados, area_ocupada, tiempo, ax=None):
    show_plot = False
    if ax is None:
        fig, ax = plt.subplots(figsize=(8, 8))
        show_plot = True

    ax.set_xlim(0, CONTENEDOR_ANCHO)
    ax.set_ylim(0, CONTENEDOR_ALTO)
    
    contenedor = patches.Rectangle((0, 0), CONTENEDOR_ANCHO, CONTENEDOR_ALTO, linewidth=2, edgecolor='k', facecolor='none')
    ax.add_patch(contenedor)
    
    if len(paquetes_colocados) > 0:
        colores = plt.cm.turbo(np.linspace(0, 1, len(paquetes_colocados)))
        for i, p in enumerate(paquetes_colocados):
            rect = patches.Rectangle((p.x, p.y), p.ancho, p.alto, linewidth=1, edgecolor='white', facecolor=colores[i], alpha=0.85)
            ax.add_patch(rect)
            rx, ry = p.x + p.ancho/2.0, p.y + p.alto/2.0
            ax.annotate(f"{p.id}", (rx, ry), color='black', weight='bold', fontsize=7, ha='center', va='center')

    eficiencia = (area_ocupada / (CONTENEDOR_ANCHO * CONTENEDOR_ALTO)) * 100
    ratio = eficiencia / tiempo if tiempo > 0 else 0
    ax.set_title(f"Genético | Efic: {eficiencia:.2f}% | Paq: {len(paquetes_colocados)} | T: {tiempo:.2f}s | E/T: {ratio:.2f}")
    ax.set_aspect('equal', adjustable='box')
    
    if show_plot:
        plt.show()

def ejecutar_genetico(ancho_bin=100, alto_bin=100, ruta_json="", ax=None):
    paquetes_iniciales = cargar_paquetes_desde_json(ruta_json)
    if not paquetes_iniciales: 
        return

    (area_ocupada, resueltos), tiempo = ejecutar_algoritmo_genetico(paquetes_iniciales)
    
    eficiencia = (area_ocupada / (ancho_bin * alto_bin)) * 100
    ratio = eficiencia / tiempo if tiempo > 0 else 0

    df = pd.DataFrame([{
        'Nombre': 'Genético', 
        'Número de paquetes': f"{len(resueltos)}/{len(paquetes_iniciales)}",
        'Eficiencia': round(eficiencia, 2), 
        'Tiempo': round(tiempo, 4), 
        'E/T': round(ratio, 2)
    }])
    df.to_csv("eficiencias.csv", mode='a', header=not os.path.exists("eficiencias.csv"), index=False)
    
    visualizar_contenedor(resueltos, area_ocupada, tiempo, ax=ax)

if __name__ == "__main__":
    ejecutar_genetico(CONTENEDOR_ANCHO, CONTENEDOR_ALTO, NOMBRE_ARCHIVO)