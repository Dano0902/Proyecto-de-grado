import cv2
import numpy as np
from picamera2 import Picamera2
import json
import os
import time
from pyzbar import pyzbar

RUTA_SISTEMA = os.path.expanduser("~/tesis/Sistema/")
PATH_JSON = os.path.join(RUTA_SISTEMA, "datos_paquetes.json") # Medidas REALES
PATH_TEMP_MANUAL = os.path.join(RUTA_SISTEMA, "temp_manual.json")

BIN_AREA_TOTAL = 3600.0  
FOCO_CONTENEDOR = 4.7 

def cargar_medidas_reales():
    if os.path.exists(PATH_JSON):
        with open(PATH_JSON, 'r', encoding='utf-8') as f:
            return {str(item["id"]).upper(): item for item in json.load(f)}
    return {}

def main():
    picam2 = Picamera2(camera_num=1)
    picam2.configure(picam2.create_preview_configuration(main={"size": (1280, 720)}))
    picam2.start()
    picam2.set_controls({"AfMode": 0, "LensPosition": FOCO_CONTENEDOR})
    
    db_reales = cargar_medidas_reales()
    
    ids_confirmados = set()    
    area_confirmada = 0.0     
    t_inicio = time.time() 

    print(f"Validador Manual - Comparando contra Medidas Reales")

    try:
        while True:
            frame = cv2.cvtColor(picam2.capture_array(), cv2.COLOR_RGB2BGR)
            frame_visual = frame.copy()
            
            qrs = pyzbar.decode(frame)
            id_en_la_mira = None
            area_de_la_caja_en_mira = 0.0

            for obj in qrs:
                id_txt = obj.data.decode('utf-8').upper()
                
                if id_txt in ids_confirmados:
                    cv2.polylines(frame_visual, [np.array([obj.polygon], np.int32)], True, (0, 255, 0), 4)
                    cv2.putText(frame_visual, f"DENTRO: {id_txt}", (obj.rect.left, obj.rect.top - 10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                    continue 

                info_real = db_reales.get(id_txt)
                if info_real:
                    id_en_la_mira = id_txt
                    w, h = float(info_real["ancho"]), float(info_real["alto"])
                    area_de_la_caja_en_mira = w * h # Medida real del JSON
                    
                    cv2.polylines(frame_visual, [np.array([obj.polygon], np.int32)], True, (0, 255, 255), 4)
                    cv2.putText(frame_visual, f"ESCANEAR: {id_txt} ({w}x{h})", (obj.rect.left, obj.rect.top - 15), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
                    break 

            eficiencia_parcial = ((area_confirmada + area_de_la_caja_en_mira) / BIN_AREA_TOTAL) * 100
            
            cv2.rectangle(frame_visual, (0, 0), (1280, 85), (35, 35, 35), -1)
            cv2.putText(frame_visual, f"EFICIENCIA: {eficiencia_parcial:.2f}%", (30, 60), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 255, 255), 4)
            cv2.putText(frame_visual, f"CAJAS: {len(ids_confirmados)}", (900, 60), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 255, 0), 4)

            cv2.imshow("VALIDADOR MANUAL - DANIEL PERALTA", frame_visual)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord(' '): 
                if id_en_la_mira and id_en_la_mira not in ids_confirmados:
                    ids_confirmados.add(id_en_la_mira)
                    area_confirmada += area_de_la_caja_en_mira
                    print(f"Caja {id_en_la_mira} agregada. Área real: {area_de_la_caja_en_mira} cm2")
            
            elif key == ord('s'): 
                res_manual = {
                    "cajas": len(ids_confirmados),
                    "eficiencia": round((area_confirmada / BIN_AREA_TOTAL) * 100, 2),
                    "ids": list(ids_confirmados),
                    "tiempo": round(time.time() - t_inicio, 2)
                }
                with open(PATH_TEMP_MANUAL, "w") as f:
                    json.dump(res_manual, f, indent=4)
                print(f" Resultado Guardado: {res_manual['eficiencia']}%")
                break
                
            elif key == ord('q'): break

    finally:
        picam2.stop()
        cv2.destroyAllWindows()

if __name__ == "__main__": main()