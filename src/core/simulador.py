import time
from typing import Dict, List
from .modelos import Vuelo, Pista
from .programador import Programador

class RelojSimulado:
    def __init__(self, ratio_real_simulado: float = 0.1): # Por defecto 5 segundos reales = 1 minuto simulado -> cambiar a 0.1 para pruebas rápidas
        """
        Controla el tiempo de la simulación
        ratio_real_simulado: segundos reales por minuto simulado
        Por defecto: 0.1 segundos reales = 1 minuto simulado (para pruebas rápidas)
        """
        self.ratio = ratio_real_simulado
        self.minuto_actual = 0    # Minuto actual de la simulación
        self.pausado = False      # Control de pausa
        
    def avanzar_minuto(self):
        """Avanza un minuto simulado en el tiempo"""
        if not self.pausado:
            time.sleep(self.ratio)  # Esperar el tiempo real equivalente
            self.minuto_actual += 1 # Incrementar minuto simulado
            
    def avanzar_n_minutos(self, n: int):
        """Avanza N minutos simulados en el tiempo"""
        for _ in range(n):
            self.avanzar_minuto()

class SimuladorAeropuerto:
    def __init__(self, vuelos: Dict[str, Vuelo], pistas: Dict[str, Pista]):
        # Datos de la simulación
        self.vuelos = vuelos                    # Todos los vuelos
        self.pistas = pistas                    # Todas las pistas
        self.reloj = RelojSimulado()           # Reloj de la simulación
        self.eventos = []                       # Registro de eventos
        self.emergencias_gestionadas = 0        # Contador de emergencias
        
    def tick(self):
        """Ejecuta un ciclo completo de simulación (1 minuto)"""
        minuto = self.reloj.minuto_actual
        
        # PASO 1: Actualizar combustible y verificar emergencias
        self._actualizar_combustible()
        
        # PASO 2: Liberar pistas que han terminado su uso
        self._liberar_pistas_completadas()
        
        # PASO 3: Asignar nuevas pistas a vuelos en cola
        self._asignar_pistas()
        
        # PASO 4: Avanzar el reloj de la simulación
        self.reloj.avanzar_minuto()
        
    def _actualizar_combustible(self):
        """Actualiza el combustible de los vuelos y detecta emergencias"""
        minuto = self.reloj.minuto_actual
        
        # Revisar todos los vuelos
        for vuelo in self.vuelos.values():
            # Solo actualizar combustible para aterrizajes que están en cola
            if (vuelo.estado == "EN_COLA" and 
                vuelo.tipo == "ATERRIZAJE" and 
                vuelo.combustible is not None):
                
                # Decrementar combustible en 1 minuto
                vuelo.combustible -= 1
                
                # Verificar si hay emergencia por combustible bajo
                if vuelo.combustible <= 5 and vuelo.prioridad < 2:
                    # Elevar prioridad a emergencia
                    vuelo.prioridad = 2
                    self.emergencias_gestionadas += 1
                    # Registrar evento de emergencia
                    self._registrar_evento(
                        f"EMERGENCIA id_vuelo={vuelo.id} prioridad=2 motivo=combustible<=5"
                    )
    
    def _liberar_pistas_completadas(self):
        """Libera pistas cuyos vuelos han completado su operación"""
        minuto = self.reloj.minuto_actual
        
        # Revisar todas las pistas
        for pista in self.pistas.values():
            # Verificar si la pista estaba ocupada y ya terminó su tiempo
            if (pista.ocupada_hasta is not None and 
                pista.ocupada_hasta <= minuto and 
                pista.vuelo_asignado):
                
                # Obtener el vuelo que estaba usando la pista
                vuelo = self.vuelos[pista.vuelo_asignado]
                
                # Marcar vuelo como completado
                vuelo.estado = "COMPLETADO"
                
                # Registrar evento de completado
                self._registrar_evento(
                    f"COMPLETADO id_vuelo={vuelo.id} pista={pista.id_pista}"
                )
                
                # Liberar la pista
                pista.vuelo_asignado = None
                pista.ocupada_hasta = None
    
    def _asignar_pistas(self):
        """Asigna pistas libres a vuelos según política de prioridad"""
        minuto = self.reloj.minuto_actual
        
        # Obtener asignaciones del programador
        asignaciones = Programador.asignar_pistas(self.vuelos, self.pistas, minuto)
        
        # Procesar cada asignación
        for vuelo, pista in asignaciones:
            # Asignar vuelo a la pista
            pista.vuelo_asignado = vuelo.id
            pista.ocupada_hasta = minuto + pista.tiempo_uso
            
            # Actualizar estado del vuelo
            vuelo.estado = "ASIGNADO"
            vuelo.t_inicio = minuto
            vuelo.t_fin = minuto + pista.tiempo_uso
            
            # Registrar evento de asignación
            self._registrar_evento(
                f"ASIGNACION id_vuelo={vuelo.id} pista={pista.id_pista} tipo={vuelo.tipo}"
            )
    
    def _registrar_evento(self, mensaje: str):
        """Registra un evento en el log interno y lo muestra por pantalla"""
        minuto = self.reloj.minuto_actual
        evento = f"[t={minuto}] {mensaje}"
        self.eventos.append(evento)  # Guardar en lista interna
        print(evento)                # Mostrar por pantalla
    
    def ejecutar_simulacion(self, minutos: int):
        """Ejecuta la simulación por N minutos"""
        print(f"Iniciando simulación por {minutos} minutos...")
        
        # Ejecutar N ciclos de simulación (ticks)
        for _ in range(minutos):
            self.tick()
            
        print("Simulación completada")
    
    def obtener_estado(self) -> Dict:
        """Devuelve el estado actual del sistema para mostrar al usuario"""
        # Contar vuelos en cola de aterrizaje
        vuelos_en_cola_aterrizaje = [
            v.id for v in self.vuelos.values() 
            if v.estado == "EN_COLA" and v.tipo == "ATERRIZAJE"
        ]
        
        # Contar vuelos en cola de despegue
        vuelos_en_cola_despegue = [
            v.id for v in self.vuelos.values() 
            if v.estado == "EN_COLA" and v.tipo == "DESPEGUE"
        ]
        
        # Contar vuelos actualmente asignados a pistas
        vuelos_asignados = [
            v.id for v in self.vuelos.values() 
            if v.estado == "ASIGNADO"
        ]
        
        # Contar vuelos que ya completaron su operación
        vuelos_completados = [
            v.id for v in self.vuelos.values() 
            if v.estado == "COMPLETADO"
        ]
        
        # Obtener estado detallado de cada pista
        estado_pistas = {}
        for pista_id, pista in self.pistas.items():
            estado_pistas[pista_id] = {
                'habilitada': pista.habilitada,
                'ocupada_hasta': pista.ocupada_hasta,
                'vuelo_asignado': pista.vuelo_asignado
            }
        
        # Devolver resumen completo del estado
        return {
            'minuto_actual': self.reloj.minuto_actual,
            'pistas': estado_pistas,
            'cola_aterrizaje': vuelos_en_cola_aterrizaje,
            'cola_despegue': vuelos_en_cola_despegue,
            'en_curso': vuelos_asignados,
            'completados': vuelos_completados,
            'emergencias': self.emergencias_gestionadas
        }