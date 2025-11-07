import csv
from typing import Dict
from ..core.modelos import Vuelo, Pista

class CargadorCSV:
    @staticmethod
    def cargar_vuelos(ruta_archivo: str) -> Dict[str, Vuelo]:
        """Carga los vuelos desde CSV con comas y eta/etd separados"""
        vuelos = {}
        
        try:
            with open(ruta_archivo, 'r', encoding='utf-8') as archivo:
                lector = csv.DictReader(archivo)  # Por defecto usa comas
                
                for fila in lector:
                    # Procesar combustible (puede estar vacío para despegues)
                    combustible = fila.get('combustible', '').strip()
                    combustible = int(combustible) if combustible else None
                    
                    # CALCULAR eta_etd: usar eta para ATERRIZAJE y etd para DESPEGUE
                    tipo_vuelo = fila['tipo'].strip().upper()
                    if tipo_vuelo == 'ATERRIZAJE':
                        # Para aterrizajes, usar el valor de eta (dejar etd vacío)
                        eta_etd = int(fila['eta']) if fila['eta'].strip() else 0
                    else:
                        # Para despegues, usar el valor de etd (dejar eta vacío)
                        eta_etd = int(fila['etd']) if fila['etd'].strip() else 0
                    
                    # Crear objeto Vuelo
                    vuelo = Vuelo(
                        id=fila['id_vuelo'].strip(),     # Usar id_vuelo
                        tipo=tipo_vuelo,
                        eta_etd=eta_etd,                # Valor calculado
                        prioridad=int(fila.get('prioridad', 0)),
                        combustible=combustible,
                        estado=fila.get('estado', 'EN_COLA')
                    )
                    
                    vuelos[vuelo.id] = vuelo
                    
        except FileNotFoundError:
            print(f"Error: No se encontró el archivo {ruta_archivo}")
        except Exception as e:
            print(f"Error al cargar vuelos: {e}")
            
        return vuelos

    @staticmethod
    def cargar_pistas(ruta_archivo: str) -> Dict[str, Pista]:
        """Carga las pistas - se mantiene igual"""
        pistas = {}
        
        try:
            with open(ruta_archivo, 'r', encoding='utf-8') as archivo:
                lector = csv.DictReader(archivo)
                
                for fila in lector:
                    pista = Pista(
                        id_pista=fila['id_pista'].strip(),
                        categoria=fila['categoria'].strip(),
                        tiempo_uso=int(fila['tiempo_uso']),
                        habilitada=bool(int(fila.get('habilitada', 1)))
                    )
                    
                    pistas[pista.id_pista] = pista
                    
        except FileNotFoundError:
            print(f"Error: No se encontró el archivo {ruta_archivo}")
        except Exception as e:
            print(f"Error al cargar pistas: {e}")
            
        return pistas