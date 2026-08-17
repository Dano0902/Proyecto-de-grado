import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import warnings
import os

warnings.filterwarnings('ignore')

RUTA_SISTEMA = os.path.expanduser("~/tesis/Sistema/")
PATH_COMP = os.path.join(RUTA_SISTEMA, "comparativa_final.csv")
PATH_IA = os.path.join(RUTA_SISTEMA, "base_datos_IA_total.csv") 

if not os.path.exists(PATH_COMP) or not os.path.exists(PATH_IA):
    print("Error: No se encuentran los archivos CSV en la ruta especificada.")
    exit()

nombres_reales = ["Nombre", "Eficiencia Manual", "Cajas Manual", "Tiempo Manual", "Algoritmo", "Eficiencia Algoritmos", "Cajas IA", "Tiempo IA"]
df_comp = pd.read_csv(PATH_COMP, header=0, names=nombres_reales)
df_ia = pd.read_csv(PATH_IA)

df_comp['Eficiencia Manual'] = df_comp['Eficiencia Manual'].astype(str).str.replace('%', '').astype(float)
df_comp['Eficiencia Algoritmos'] = df_comp['Eficiencia Algoritmos'].astype(str).str.replace('%', '').astype(float)
df_comp['Tiempo Manual'] = df_comp['Tiempo Manual'].astype(str).str.replace('s', '').astype(float)
df_comp['Tiempo Algoritmo (s)'] = df_comp['Tiempo IA'].astype(str).str.replace('m', '').astype(float) * 60

df_ia['Eficiencia(%)'] = df_ia['Eficiencia(%)'].astype(str).str.replace('%', '').astype(float)

print("\n" + "="*70)
print("  CALCULANDO RESULTADOS ESTADÍSTICOS")
print("="*70)

stat_eff, p_eff = stats.wilcoxon(df_comp['Eficiencia Manual'], df_comp['Eficiencia Algoritmos'])
stat_cajas, p_cajas = stats.wilcoxon(df_comp['Cajas Manual'], df_comp['Cajas IA'])
stat_time, p_time = stats.wilcoxon(df_comp['Tiempo Manual'], df_comp['Tiempo Algoritmo (s)'])

algoritmos_data = [df_ia[df_ia['Algoritmo'] == alg]['Eficiencia(%)'] for alg in df_ia['Algoritmo'].unique()]
f_stat, p_anova = stats.f_oneway(*algoritmos_data)
resumen_alg = df_ia.groupby('Algoritmo')[['Eficiencia(%)', 'Cajas_Logradas', 'Tiempo_IA(s)']].mean().sort_values(by='Eficiencia(%)', ascending=False)

print("Generando archivos CSV con las tablas estadísticas...")

datos_wilcoxon = {
    "Metrica Evaluada": ["Eficiencia (%)", "Cantidad de Cajas", "Tiempo de Ejecucion (s)"],
    "Promedio Humano": [round(df_comp['Eficiencia Manual'].mean(), 2), round(df_comp['Cajas Manual'].mean(), 2), round(df_comp['Tiempo Manual'].mean(), 2)],
    "Promedio Algoritmos": [round(df_comp['Eficiencia Algoritmos'].mean(), 2), round(df_comp['Cajas IA'].mean(), 2), round(df_comp['Tiempo Algoritmo (s)'].mean(), 2)],
    "P-Valor (Wilcoxon)": [round(p_eff, 4), round(p_cajas, 4), round(p_time, 4)],
    "Diferencia Significativa? (<0.05)": ["Sí" if p < 0.05 else "No" for p in [p_eff, p_cajas, p_time]]
}
df_resumen_1 = pd.DataFrame(datos_wilcoxon)
path_csv1 = os.path.join(RUTA_SISTEMA, "1_Tabla_Humano_vs_Algoritmos.csv")
df_resumen_1.to_csv(path_csv1, index=False)

# 4.2 CSV: Comparativa de los 4 Algoritmos
df_resumen_2 = resumen_alg.round(2).copy()
df_resumen_2['P-Valor Global (ANOVA)'] = round(p_anova, 4)
df_resumen_2 = df_resumen_2.reset_index() # Para que el nombre del algoritmo sea una columna
path_csv2 = os.path.join(RUTA_SISTEMA, "2_Tabla_Comparativa_Algoritmos.csv")
df_resumen_2.to_csv(path_csv2, index=False)

print("Generando gráficos de alta calidad (300 dpi)...")
sns.set_theme(style="whitegrid")
color_humano = "#fc8d62"
color_algoritmo = "#8da0cb"

plt.figure(figsize=(7, 6))
sns.boxplot(data=df_comp[['Eficiencia Manual', 'Eficiencia Algoritmos']], palette=[color_humano, color_algoritmo])
plt.title("Comparativa de Eficiencia: Humano vs Algoritmos", fontsize=12, fontweight='bold')
plt.ylabel("Eficiencia (%)")
plt.savefig(os.path.join(RUTA_SISTEMA, "1_Boxplot_Eficiencia_Comparativa.png"), dpi=300)
plt.close()

plt.figure(figsize=(7, 6))
sns.boxplot(data=df_comp[['Tiempo Manual', 'Tiempo Algoritmo (s)']], palette=[color_humano, color_algoritmo])
plt.title("Comparativa de Tiempo: Humano vs Algoritmos", fontsize=12, fontweight='bold')
plt.ylabel("Tiempo (Segundos)")
plt.savefig(os.path.join(RUTA_SISTEMA, "2_Boxplot_Tiempo_Comparativa.png"), dpi=300)
plt.close()

orden = resumen_alg.index.tolist()

plt.figure(figsize=(8, 6))
sns.barplot(data=df_ia, x='Algoritmo', y='Eficiencia(%)', order=orden, palette="viridis", capsize=.1)
plt.title("Eficiencia Promedio por Algoritmo de Optimización", fontsize=12, fontweight='bold')
plt.ylabel("Eficiencia (%)")
plt.savefig(os.path.join(RUTA_SISTEMA, "3_Barras_Eficiencia_Algoritmos.png"), dpi=300)
plt.close()

plt.figure(figsize=(8, 6))
sns.barplot(data=df_ia, x='Algoritmo', y='Cajas_Logradas', order=orden, palette="magma", capsize=.1)
plt.title("Promedio de Cajas Empaquetadas por Algoritmo", fontsize=12, fontweight='bold')
plt.ylabel("Cantidad de Cajas")
plt.savefig(os.path.join(RUTA_SISTEMA, "4_Barras_Cajas_Algoritmos.png"), dpi=300)
plt.close()

plt.figure(figsize=(8, 6))
sns.barplot(data=df_ia, x='Algoritmo', y='Tiempo_IA(s)', order=orden, palette="coolwarm", capsize=.1)
plt.title("Tiempo de Procesamiento por Algoritmo de Optimización", fontsize=12, fontweight='bold')
plt.ylabel("Tiempo (Segundos)")
plt.savefig(os.path.join(RUTA_SISTEMA, "5_Barras_Tiempo_Algoritmos.png"), dpi=300)
plt.close()

print("\n¡Proceso Completado Exitosamente!")
print("Archivos generados en tu carpeta:")
print("2 Archivos CSV con las tablas de resultados estadísticos.")
print("5 Imágenes PNG de alta resolución listas para el documento de tesis.")