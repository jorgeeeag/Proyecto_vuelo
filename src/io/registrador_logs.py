import os
from datetime import datetime
from typing import Dict, List
from ..core.modelos import Vuelo, Pista

class RegistradorLogs:
    def __init__(self, directorio_logs: str = "logs"):
        self.directorio_logs = directorio_logs
        self._crear_directorio_logs()
        
    def _crear_directorio_logs(self):
        if not os.path.exists(self.directorio_logs):
            os.makedirs(self.directorio_logs)
    
    def registrar_evento(self, evento: str):
        ruta_eventos = os.path.join(self.directorio_logs, "eventos.log")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(ruta_eventos, 'a', encoding='utf-8') as archivo:
            archivo.write(f"{timestamp} - {evento}\n")
    
    def generar_informe(self, estado_simulacion: Dict, vuelos: List[Vuelo], pistas: List[Pista]):
        ruta_informe = os.path.join(self.directorio_logs, "informe.log")
        with open(ruta_informe, 'w', encoding='utf-8') as archivo:
            archivo.write("=== INFORME DE SIMULACIÓN ===\n\n")
            archivo.write(f"Tiempo simulado (min): {estado_simulacion['minuto_actual']}\n")
            archivo.write(f"Vuelos atendidos: {len(estado_simulacion['completados'])}\n")
            archivo.write(f"Emergencias gestionadas: {estado_simulacion['emergencias']}\n\n")
            archivo.write("=== DETALLE DE VUELOS ===\n")
            for vuelo in vuelos:
                archivo.write(f"- {vuelo.id} ({vuelo.tipo}): {vuelo.estado}")
                if vuelo.t_inicio and vuelo.t_fin:
                    archivo.write(f" [t_inicio={vuelo.t_inicio}, t_fin={vuelo.t_fin}]")
                archivo.write("\n")