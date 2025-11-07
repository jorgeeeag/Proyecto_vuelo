from dataclasses import dataclass
from typing import Optional

@dataclass
class Vuelo:
    # Datos básicos del vuelo
    id: str                    # Identificador único del vuelo (ej: "IB101")
    tipo: str                  # "ATERRIZAJE" o "DESPEGUE"
    eta_etd: int              # Minuto simulado previsto de llegada/salida
    prioridad: int            # Nivel de urgencia: 0=normal, 1=alta, 2=emergencia
    combustible: Optional[int] # Minutos de autonomía (solo para aterrizajes)
    estado: str               # Estado actual: "EN_COLA", "ASIGNADO", "COMPLETADO"
    t_inicio: Optional[int] = None  # Minuto cuando comenzó la operación
    t_fin: Optional[int] = None     # Minuto cuando terminó la operación
    
    def __post_init__(self):
        """Validación y normalización después de crear el objeto"""
        # Convertir tipo a mayúsculas para consistencia
        self.tipo = self.tipo.upper()
        
        # Validar que el tipo sea correcto
        if self.tipo not in ["ATERRIZAJE", "DESPEGUE"]:
            raise ValueError(f"Tipo de vuelo inválido: {self.tipo}")
        
        # Validar que la prioridad sea 0, 1 o 2
        if self.prioridad not in [0, 1, 2]:
            raise ValueError(f"Prioridad inválida: {self.prioridad}")
        
        # Los vuelos de despegue no deben tener combustible
        if self.tipo == "DESPEGUE" and self.combustible is not None:
            self.combustible = None

@dataclass
class Pista:
    # Datos de la pista de aterrizaje/despegue
    id_pista: str              # Identificador de pista (ej: "R1", "R2")
    categoria: str             # Tipo: "corta", "estandar", "larga"
    tiempo_uso: int           # Minutos que permanece ocupada por operación
    habilitada: bool          # True = operativa, False = fuera de servicio
    ocupada_hasta: Optional[int] = None    # Hasta qué minuto está ocupada
    vuelo_asignado: Optional[str] = None   # ID del vuelo que la está usando
    
    def esta_libre(self, minuto_actual: int) -> bool:
        """Verifica si la pista está disponible en el minuto actual"""
        # La pista está libre si está habilitada Y no está ocupada O ya terminó su ocupación
        return (self.habilitada and 
                (self.ocupada_hasta is None or self.ocupada_hasta <= minuto_actual))