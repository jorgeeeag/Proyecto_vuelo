from typing import Dict, List, Tuple, Optional
from .modelos import Vuelo, Pista

class Programador:
    @staticmethod
    def seleccionar_vuelo_para_pista(
        vuelos_en_cola: List[Vuelo], 
        pista: Pista, 
        minuto_actual: int
    ) -> Optional[Vuelo]:
        """Selecciona el mejor vuelo para una pista según la política de prioridad"""
        
        # Si no hay vuelos en cola, no hay nada que asignar
        if not vuelos_en_cola:
            return None
            
        # Filtrar vuelos compatibles con la pista (aquí todos son compatibles)
        vuelos_compatibles = Programador._filtrar_vuelos_compatibles(vuelos_en_cola, pista)
        
        # Si no hay vuelos compatibles, no asignar nada
        if not vuelos_compatibles:
            return None
            
        # Ordenar los vuelos según la política de prioridad
        vuelos_ordenados = sorted(
            vuelos_compatibles,
            key=lambda v: Programador._clave_ordenacion(v, minuto_actual)
        )
        
        # Devolver el vuelo con mayor prioridad (primero de la lista ordenada)
        return vuelos_ordenados[0]

    @staticmethod
    def _filtrar_vuelos_compatibles(vuelos: List[Vuelo], pista: Pista) -> List[Vuelo]:
        """Filtra vuelos compatibles con la pista (puede extenderse según categorías)"""
        # Por ahora, todas las pistas aceptan todos los vuelos
        # En una versión extendida, se podría filtrar por categoría de pista vs tipo de avión
        return vuelos

    @staticmethod
    def _clave_ordenacion(vuelo: Vuelo, minuto_actual: int) -> tuple:
        """Define la clave de ordenación según la política de prioridad"""
        
        # 1. PRIORIDAD: Emergencias primero (prioridad 2)
        # Usamos valor negativo para orden descendente (mayor prioridad primero)
        prioridad_key = -vuelo.prioridad
        
        # 2. COMBUSTIBLE: Para aterrizajes, menor combustible primero
        if vuelo.tipo == "ATERRIZAJE" and vuelo.combustible is not None:
            combustible_key = vuelo.combustible  # Menor valor = mayor prioridad
        else:
            combustible_key = float('inf')  # Valor alto para despegues (menor prioridad)
            
        # 3. ATRASO: Mayor atraso primero (más tiempo esperando)
        atraso = max(0, minuto_actual - vuelo.eta_etd)  # Minutos de retraso
        atraso_key = -atraso  # Negativo para orden descendente
        
        # 4. ID ALFABÉTICO: Para desempate, orden alfabético por ID
        id_key = vuelo.id
        
        # La tupla define el orden de prioridad:
        return (prioridad_key, combustible_key, atraso_key, id_key)

    @staticmethod
    def asignar_pistas(
        vuelos: Dict[str, Vuelo],
        pistas: Dict[str, Pista], 
        minuto_actual: int
    ) -> List[Tuple[Vuelo, Pista]]:
        """Asigna vuelos a pistas libres según la política de prioridad"""
        asignaciones = []  # Lista para guardar las asignaciones realizadas
        
        # Obtener todos los vuelos que están esperando en cola
        vuelos_en_cola = [
            vuelo for vuelo in vuelos.values() 
            if vuelo.estado == "EN_COLA"
        ]
        
        # Obtener todas las pistas que están libres en este minuto
        pistas_libres = [
            pista for pista in pistas.values() 
            if pista.esta_libre(minuto_actual)
        ]
        
        # Para cada pista libre, encontrar el mejor vuelo para asignar
        for pista in pistas_libres:
            vuelo_seleccionado = Programador.seleccionar_vuelo_para_pista(
                vuelos_en_cola, pista, minuto_actual
            )
            
            # Si se encontró un vuelo adecuado, hacer la asignación
            if vuelo_seleccionado:
                asignaciones.append((vuelo_seleccionado, pista))
                # Remover el vuelo asignado de la lista para no asignarlo otra vez
                vuelos_en_cola = [v for v in vuelos_en_cola if v.id != vuelo_seleccionado.id]
        
        return asignaciones