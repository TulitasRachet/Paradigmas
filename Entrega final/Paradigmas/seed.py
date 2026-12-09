"""Pobla la BD con un doctor por especialidad, un paciente demo y horarios de los próximos 30 días
(lunes a viernes, 08:00-18:00, bloques de 1 hora). Ejecutar una sola vez después de schema.sql."""
from datetime import datetime, timedelta
from modelos import ESPECIALIDADES, hashear
from repositorio import Repositorio

repo = Repositorio()
hash_demo = hashear("123456")

filas = []
hoy = datetime.now().replace(minute=0, second=0, microsecond=0)
for i, esp in enumerate(ESPECIALIDADES, start=1):
    id_doc = repo.crear_doctor(f"Dr. {esp}", f"doctor{i}@hospital.com", hash_demo, esp)
    for d in range(1, 31):
        dia = (hoy + timedelta(days=d)).replace(hour=0)
        if dia.weekday() >= 5:
            continue
        for h in range(8, 18):
            ini = dia.replace(hour=h)
            filas.append((id_doc, ini, ini + timedelta(hours=1)))
repo.crear_horarios(filas)

repo.crear_paciente("Ximena Sofía", "ximena@escom.ipn.mx", hash_demo,
                    "BOHX041013MDFNRMA1", "Femenino")
repo.crear_recepcionista("Recepción", "recepcion@hospital.com", hash_demo)
print(f"Listo: {len(ESPECIALIDADES)} doctores y {len(filas)} horarios creados.")
print("Paciente demo: ximena@escom.ipn.mx / 123456  |  Doctores: doctor1@hospital.com ... / 123456")
print("Recepcionista: recepcion@hospital.com / 123456")
