# Airport-sim: Archivos completos para copiar en el repo

Abajo tienes **cada fichero** con su contenido listo para copiar a las rutas indicadas en el repo `airport-sim/`. Copiad y pegad los bloques en los archivos respectivos en vuestro proyecto.

---

## .github/workflows/python-app.yml
```yaml
name: Python application

on:
  push:
    branches: [ dev, main ]
  pull_request:
    branches: [ dev, main ]

jobs:
  build:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v3
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
    - name: Run tests
      run: |
        pytest -q
```

---

## .vscode/launch.json
```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: Run simulator",
      "type": "python",
      "request": "launch",
      "program": "${workspaceFolder}/src/__main__.py",
      "console": "integratedTerminal"
    }
  ]
}
```

---

## .gitignore
```
__pycache__/
*.pyc
.venv/
.env
logs/
estado.csv
```

---

## requirements.txt
```
pytest
```

---

## README.md
```markdown
# Airport Simulator

Scaffold minimal para trabajar en Visual Studio Code con Python y GitHub.

## Cómo ejecutar (local)

1. Clona el repo y crea virtualenv:
```bash
python -m venv .venv
# Windows
.\.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```
2. Instala dependencias:
```bash
pip install -r requirements.txt
```
3. Ejecuta la aplicación:
```bash
python -m src.__main__
```
4. Ejecuta tests:
```bash
pytest -q
```

## Estructura
- `src/` código fuente
- `data/` CSV de ejemplo
- `logs/` logs generados por la simulación
- `tests/` pruebas con pytest

## Nota
Este scaffold es punto de partida. Adaptad y extendid según lo necesitéis.
```

---

## src/__main__.py
```python
from cli.cli import main_menu
from core.simulator import Simulator
from io.io import load_vuelos, load_pistas
import os


def main():
    vuelos_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'vuelos.csv')
    pistas_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'pistas.csv')

    vuelos = load_vuelos(vuelos_path)
    pistas = load_pistas(pistas_path)

    sim = Simulator(vuelos=vuelos, pistas=pistas)
    main_menu(sim)


if __name__ == '__main__':
    main()
```

---

## src/core/scheduler.py
```python
"""Scheduler: política simple de selección de vuelos para asignar a pistas.

Prioridad:
 1. prioridad == 2 (emergencia)
 2. aterrizajes con menor combustible
 3. mayor atraso respecto a ETA/ETD (minute - eta_etd)
 4. desempate alfabético por id
"""
from typing import Dict, List, Tuple


def select_assignments(vuelos: Dict[str, dict], pistas: Dict[str, dict], minute: int) -> List[Tuple[str, str]]:
    """Devuelve lista de (id_vuelo, id_pista) para asignar en este minuto.

    - vuelos: dict[id] -> dict con campos mínimos: tipo, eta_etd, prioridad, combustible, estado
    - pistas: dict[id] -> dict con campos: habilitada (0/1), ocupada_hasta (int or None)
    """
    # Obtener pistas libres y habilitadas
    free_pistas = [pid for pid, p in pistas.items() if p.get('habilitada', 1) == 1 and (p.get('ocupada_hasta') is None or p.get('ocupada_hasta') <= minute)]
    if not free_pistas:
        return []

    # Construir lista de candidatos (vuelos en cola)
    candidates = []
    for vid, v in vuelos.items():
        if v.get('estado') != 'EN_COLA':
            continue
        cand = {
            'id': vid,
            'tipo': v.get('tipo'),
            'prioridad': int(v.get('prioridad', 0) or 0),
            'combustible': None if v.get('combustible') in (None, '', '-') else int(v.get('combustible')),
            'eta_etd': int(v.get('eta_etd') or 0)
        }
        # calcular atraso (mayor atraso => mayor prioridad)
        cand['atraso'] = minute - cand['eta_etd']
        candidates.append(cand)

    if not candidates:
        return []

    # Ordenar candidatos por la política (compound key)
    def sort_key(c):
        # Emergencia primero (prioridad desc), después si es aterrizaje usar combustible asc (menor primero)
        # Luego mayor atraso (desc), luego id alfabético asc
        pri = c['prioridad']
        combustible_key = c['combustible'] if c['combustible'] is not None else 999999
        # Nota: queremos menor combustible primero -> combustible_key asc
        return (-pri, combustible_key if c['tipo'] == 'ATERRIZAJE' else 999999, -c['atraso'], c['id'])

    candidates.sort(key=sort_key)

    assignments = []
    # asignar hasta min(len(free_pistas), len(candidates)) parejas
    for pid, cand in zip(free_pistas, candidates):
        assignments.append((cand['id'], pid))

    return assignments
```

---

## src/core/simulator.py
```python
"""Simulador básico.

El simulador coordina:
 - reloj virtual (minute)
 - llamadas al scheduler
 - actualización de combustible
 - ocupación y liberación de pistas
 - escritura de eventos mediante la función append_event pasada (evitar dependencias fuertes)
"""
from typing import Dict
from core import scheduler as scheduler_mod
import os

LOGS_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'logs')
if not os.path.exists(LOGS_DIR):
    os.makedirs(LOGS_DIR, exist_ok=True)


class Simulator:
    def __init__(self, vuelos: Dict[str, dict], pistas: Dict[str, dict], append_event_fn=None):
        self.minute = 0
        self.vuelos = vuelos
        self.pistas = pistas
        self.append_event = append_event_fn  # función para escribir eventos; si None, import io en demanda
        if self.append_event is None:
            # import tardío para evitar bucles
            from io.io import append_event
            self.append_event = append_event

        # registrar carga inicial
        self.append_event(f"[t=0] CARGA_INICIAL vuelos={len(vuelos)} pistas={len(pistas)}")
        for vid, v in vuelos.items():
            self.append_event(f"[t=0] EN_COLA id_vuelo={vid} tipo={v.get('tipo')}")

    def tick(self):
        """Avanza 1 minuto: actualizar combustible, asignar pistas, liberar pistas, logs."""
        self.minute += 1
        minute = self.minute

        # 1) decrementar combustible para vuelos en cola (solo aterrizajes)
        for vid, v in self.vuelos.items():
            if v.get('estado') == 'EN_COLA' and v.get('tipo') == 'ATERRIZAJE':
                if v.get('combustible') not in (None, '', '-'):
                    try:
                        v['combustible'] = int(v['combustible']) - 1
                        if v['combustible'] <= 5 and int(v.get('prioridad', 0) or 0) < 2:
                            v['prioridad'] = 2
                            self.append_event(f"[t={minute}] EMERGENCIA id_vuelo={vid} prioridad=2 motivo=combustible<=5")
                    except ValueError:
                        pass

        # 2) liberar pistas que han terminado en este minuto (ocupada_hasta < = minute)
        for pid, p in self.pistas.items():
            if p.get('ocupada_hasta') is not None and p.get('ocupada_hasta') <= minute:
                vid = p.get('vuelo_asignado')
                if vid:
                    # marcar vuelo completado
                    self.vuelos[vid]['estado'] = 'COMPLETADO'
                    # registrar evento
                    self.append_event(f"[t={minute}] COMPLETADO id_vuelo={vid} pista={pid}")
                    # limpiar pista
                    p['vuelo_asignado'] = None
                    p['ocupada_hasta'] = None

        # 3) solicitar asignaciones al scheduler
        assigns = scheduler_mod.select_assignments(self.vuelos, self.pistas, minute)
        for vid, pid in assigns:
            # doble chequeo: pista libre y vuelo en cola
            p = self.pistas.get(pid)
            v = self.vuelos.get(vid)
            if not p or not v:
                continue
            if p.get('habilitada', 1) == 0:
                continue
            if p.get('ocupada_hasta') is not None and p.get('ocupada_hasta') > minute:
                continue
            if v.get('estado') != 'EN_COLA':
                continue

            # asignar
            uso = int(p.get('tiempo_uso', 1))
            p['vuelo_asignado'] = vid
            p['ocupada_hasta'] = minute + uso
            v['estado'] = 'ASIGNADO'
            v['t_inicio'] = minute
            v['t_fin'] = minute + uso
            self.append_event(f"[t={minute}] ASIGNACION id_vuelo={vid} pista={pid} tipo={v.get('tipo')}")

    def advance(self, n: int):
        for _ in range(n):
            self.tick()

    def get_state(self):
        """Devuelve resumen para CLI: pistas, colas y vuelos en curso."""
        pistas = {pid: {'habilitada': p.get('habilitada'), 'ocupada_hasta': p.get('ocupada_hasta'), 'vuelo_asignado': p.get('vuelo_asignado')} for pid, p in self.pistas.items()}
        cola_at = [vid for vid, v in self.vuelos.items() if v.get('estado') == 'EN_COLA' and v.get('tipo') == 'ATERRIZAJE']
        cola_de = [vid for vid, v in self.vuelos.items() if v.get('estado') == 'EN_COLA' and v.get('tipo') == 'DESPEGUE']
        en_curso = [vid for vid, v in self.vuelos.items() if v.get('estado') == 'ASIGNADO']
        return {'minute': self.minute, 'pistas': pistas, 'cola_aterrizaje': cola_at, 'cola_despegue': cola_de, 'en_curso': en_curso}
```

---

## src/io/io.py
```python
"""Funciones de I/O: carga de CSV y manejo de logs.
"""
import csv
import os
from typing import Dict

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
DATA_DIR = os.path.join(ROOT, 'data')
LOGS_DIR = os.path.join(ROOT, 'logs')
if not os.path.exists(LOGS_DIR):
    os.makedirs(LOGS_DIR, exist_ok=True)

EVENTS_LOG = os.path.join(LOGS_DIR, 'eventos.log')
INFORME_LOG = os.path.join(LOGS_DIR, 'informe.log')


def load_vuelos(path: str) -> Dict[str, dict]:
    vuelos = {}
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            vid = row.get('id') or row.get('id_vuelo')
            if not vid:
                continue
            # normalizar campos mínimos
            vuelos[vid] = {
                'id': vid,
                'tipo': row.get('tipo', 'ATERRIZAJE').strip().upper(),
                'eta_etd': int(row.get('eta_etd') or row.get('eta') or row.get('etd') or 0),
                'prioridad': int(row.get('prioridad') or 0) if (row.get('prioridad') not in (None, '')) else 0,
                'combustible': (row.get('combustible') if row.get('combustible') not in (None, '') else None),
                'estado': row.get('estado') or 'EN_COLA'
            }
    return vuelos


def load_pistas(path: str) -> Dict[str, dict]:
    pistas = {}
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            pid = row.get('id_pista') or row.get('id')
            if not pid:
                continue
            pistas[pid] = {
                'id_pista': pid,
                'categoria': row.get('categoria'),
                'tiempo_uso': int(row.get('tiempo_uso') or 1),
                'habilitada': int(row.get('habilitada') or 1),
                'ocupada_hasta': None,
                'vuelo_asignado': None
            }
    return pistas


def append_event(line: str) -> None:
    with open(EVENTS_LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def generate_informe(sim_state: dict, vuelos: Dict[str, dict], pistas: Dict[str, dict]) -> None:
    """Genera un informe simplificado y lo escribe en informe.log"""
    total_atendidos = sum(1 for v in vuelos.values() if v.get('estado') == 'COMPLETADO')
    tiempo_sim = sim_state.get('minute', 0)
    # tiempo medio de espera (simplemente media de t_inicio-eta_etd para completados)
    waits = []
    for v in vuelos.values():
        if v.get('estado') == 'COMPLETADO' and v.get('t_inicio') is not None:
            waits.append(max(0, v.get('t_inicio') - int(v.get('eta_etd') or 0)))
    tiempo_medio = sum(waits) / len(waits) if waits else 0.0

    uso = {pid: 0 for pid in pistas}
    for v in vuelos.values():
        if v.get('estado') == 'COMPLETADO' and v.get('t_inicio') is not None:
            # no guardamos pista en vuelo, así que omitimos contaje exacto; este es ejemplo
            pass

    with open(INFORME_LOG, 'w', encoding='utf-8') as f:
        f.write('RESUMEN\n')
        f.write(f'- Tiempo simulado (min): {tiempo_sim}\n')
        f.write(f'- Vuelos atendidos: {total_atendidos}\n')
        f.write(f'- Tiempo medio de espera (min): {tiempo_medio:.1f}\n')
        f.write('- Uso de pistas: (no detallado en esta versión)\n')
```

---

## src/cli/cli.py
```python
"""Menú de consola mínimo.
"""
from core.simulator import Simulator
import sys


def main_menu(sim: Simulator):
    print('Airport Simulator - CLI (versión mínima)')
    while True:
        s = sim.get_state()
        print('\n[t={}] Pistas ocupadas: {} | En curso: {} | Cola aterrizaje: {} | Cola despegue: {}'.format(
            s['minute'], {pid: p['ocupada_hasta'] for pid, p in s['pistas'].items()}, s['en_curso'], s['cola_aterrizaje'], s['cola_despegue']))
        print('\nOpciones:')
        print(' 1) Avanzar 1 minuto')
        print(' 2) Avanzar N minutos')
        print(' 3) Ver estado detallado')
        print(' 4) Generar informe')
        print(' 5) Guardar estado y salir')
        print(' 0) Salir sin guardar')
        choice = input('> ')
        if choice == '1':
            sim.tick()
        elif choice == '2':
            try:
                n = int(input('¿Cuántos minutos? '))
                sim.advance(n)
            except ValueError:
                print('Número no válido')
        elif choice == '3':
            from pprint import pprint
            pprint(sim.get_state())
        elif choice == '4':
            from io.io import generate_informe
            generate_informe(sim.get_state(), sim.vuelos, sim.pistas)
            print('Informe generado: logs/informe.log')
        elif choice == '5':
            # Guardar estado: vamos a crear estado.csv en la raíz
            import csv
            with open('estado.csv', 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['id', 'tipo', 'eta_etd', 'prioridad', 'combustible', 'estado', 't_inicio', 't_fin'])
                for v in sim.vuelos.values():
                    writer.writerow([v.get('id'), v.get('tipo'), v.get('eta_etd'), v.get('prioridad'), v.get('combustible'), v.get('estado'), v.get('t_inicio'), v.get('t_fin')])
            print('Estado guardado en estado.csv. Saliendo...')
            sys.exit(0)
        elif choice == '0':
            print('Saliendo sin guardar...')
            sys.exit(0)
        else:
            print('Opción no válida')
```

---

## data/vuelos.csv
```csv
id,tipo,eta_etd,prioridad,combustible,estado
IB101,ATERRIZAJE,1,0,15,EN_COLA
IB202,ATERRIZAJE,1,0,10,EN_COLA
UX303,DESPEGUE,1,0,,EN_COLA
VY404,DESPEGUE,5,0,,EN_COLA
AF505,ATERRIZAJE,5,0,5,EN_COLA
```

---

## data/pistas.csv
```csv
id_pista,categoria,tiempo_uso,habilitada
R1,larga,3,1
R2,estandar,3,1
```

---

## logs/eventos.log
```
# Este fichero se irá rellenando al ejecutar la simulación.
```

---

## logs/informe.log
```
# Informe generado por la simulación.
```

---

## tests/test_scheduler.py
```python
from core.scheduler import select_assignments


def test_select_priority_emergency():
    vuelos = {
        'V1': {'tipo': 'ATERRIZAJE', 'eta_etd': 1, 'prioridad': 0, 'combustible': 10, 'estado': 'EN_COLA'},
        'V2': {'tipo': 'ATERRIZAJE', 'eta_etd': 1, 'prioridad': 2, 'combustible': 3, 'estado': 'EN_COLA'},
    }
    pistas = {'R1': {'habilitada': 1, 'ocupada_hasta': None}}
    assigns = select_assignments(vuelos, pistas, minute=1)
    assert assigns[0][0] == 'V2'


def test_select_tiebreak_alpha():
    vuelos = {
        'A1': {'tipo': 'DESPEGUE', 'eta_etd': 1, 'prioridad': 0, 'combustible': None, 'estado': 'EN_COLA'},
        'B1': {'tipo': 'DESPEGUE', 'eta_etd': 1, 'prioridad': 0, 'combustible': None, 'estado': 'EN_COLA'},
    }
    pistas = {'R1': {'habilitada': 1, 'ocupada_hasta': None}}
    assigns = select_assignments(vuelos, pistas, minute=2)
    assert assigns[0][0] == 'A1'
```

---

## tests/test_integration.py
```python
from core.simulator import Simulator
from io.io import load_vuelos, load_pistas
import os

ROOT = os.path.join(os.path.dirname(__file__), '..')


def test_integration_simple(tmp_path):
    vuelos = load_vuelos(os.path.join(ROOT, 'data', 'vuelos.csv'))
    pistas = load_pistas(os.path.join(ROOT, 'data', 'pistas.csv'))
    sim = Simulator(vuelos=vuelos, pistas=pistas)
    # avanzar 2 minutos y comprobar que hay asignaciones
    sim.advance(2)
    state = sim.get_state()
    # tras 2 minutos alguien debería estar ASIGNADO o COMPLETADO
    any_assigned_or_completed = any(v.get('estado') in ('ASIGNADO', 'COMPLETADO') for v in sim.vuelos.values())
    assert any_assigned_or_completed
```

---

### Notas finales
- Copiad y pegad cada bloque en su archivo correspondiente.\
- Cread la estructura de carpetas tal y como aparece en el scaffold (src/core, src/io, src/cli, data, logs, tests).\
- Haced commit en la rama `dev` y subid a GitHub.\
- Si queréis, genero también ahora las plantillas de Issues y Pull Request para pegar en GitHub.

¿Queréis que genere las issues/PR templates ahora (12 issues listos para pegar)?

