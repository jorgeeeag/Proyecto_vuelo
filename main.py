import os
import sys

# Añadir el directorio actual al path para que encuentre src
sys.path.insert(0, os.path.dirname(__file__))

# Importar desde la estructura de carpetas correcta
from src.io.cargador_csv import CargadorCSV
from src.core.simulador import SimuladorAeropuerto

def main():
    # Rutas a los archivos CSV
    directorio_actual = os.path.dirname(__file__)
    ruta_vuelos = os.path.join(directorio_actual, 'data', 'vuelos.csv')
    ruta_pistas = os.path.join(directorio_actual, 'data', 'pistas.csv')
    
    print("Cargando vuelos y pistas...")
    vuelos = CargadorCSV.cargar_vuelos(ruta_vuelos)
    pistas = CargadorCSV.cargar_pistas(ruta_pistas)
    
    print(f"Vuelos cargados: {len(vuelos)}")
    # Mostrar información detallada de cada vuelo
    for vuelo_id, vuelo in vuelos.items():
        print(f"  - {vuelo_id}: {vuelo.tipo}, eta_etd={vuelo.eta_etd}, combustible={vuelo.combustible}")
    
    print(f"Pistas cargadas: {len(pistas)}")
    for pista_id in pistas:
        print(f"  - {pista_id}")
    
    # Crear simulador
    simulador = SimuladorAeropuerto(vuelos, pistas)
    
    # Ejecutar simulación por 10 minutos
    simulador.ejecutar_simulacion(10)
    
    # Mostrar estado final
    estado = simulador.obtener_estado()
    print("\n--- ESTADO FINAL ---")
    print(f"Minuto: {estado['minuto_actual']}")
    print(f"Emergencias gestionadas: {estado['emergencias']}")
    print(f"Vuelos en cola aterrizaje: {estado['cola_aterrizaje']}")
    print(f"Vuelos en cola despegue: {estado['cola_despegue']}")
    print(f"Vuelos en curso: {estado['en_curso']}")
    print(f"Vuelos completados: {estado['completados']}")

if __name__ == "__main__":
    main()