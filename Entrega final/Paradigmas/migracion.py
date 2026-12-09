"""Actualiza una BD que YA tienes (sin borrar nada): crea la tabla Notificacion y
la recepcionista demo. Ejecutar una vez:  python migracion.py
(Si prefieres empezar de cero, corre schema.sql completo y luego seed.py.)"""
from modelos import hashear
from repositorio import Repositorio

CORREO = "recepcion@hospital.com"

repo = Repositorio()
cur = repo.cn.cursor()
cur.execute("""
IF OBJECT_ID('Notificacion', 'U') IS NULL
CREATE TABLE Notificacion (
    id_notificacion INT IDENTITY(1,1) PRIMARY KEY,
    id_paciente     INT NOT NULL REFERENCES Paciente(id_usuario),
    id_cita         INT NULL REFERENCES Cita(id_cita),
    mensaje         NVARCHAR(300) NOT NULL,
    fecha           DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
    leida           BIT NOT NULL DEFAULT 0
)""")
repo.cn.commit()

if repo.usuario_por_correo(CORREO) is None:
    repo.crear_recepcionista("Recepción", CORREO, hashear("123456"))
    print(f"Recepcionista creada: {CORREO} / 123456")
else:
    print("La recepcionista ya existía.")
print("Migración lista.")
