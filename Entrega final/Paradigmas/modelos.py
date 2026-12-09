import hashlib
import hmac
import os
from datetime import timedelta

ESPECIALIDADES = ("Medicina General", "Pediatría", "Ginecología",
                  "Obstetricia", "Neurología", "Cardiología", "Ortopedia")


# ---------- Funciones puras (parte funcional del proyecto) ----------
def hashear(contrasena, sal=None):
    sal = sal or os.urandom(16).hex()
    h = hashlib.pbkdf2_hmac("sha256", contrasena.encode(), bytes.fromhex(sal), 100_000).hex()
    return f"{sal}${h}"


def verificar(contrasena, almacenado):
    sal = almacenado.split("$")[0]
    return hmac.compare_digest(hashear(contrasena, sal), almacenado)


# Regla de negocio: al menos 24 horas de anticipación
es_cancelable = lambda fecha_cita, fecha_actual: (fecha_cita - fecha_actual) >= timedelta(days=1)


# ---------- Clases ----------
class Usuario:
    def __init__(self, id_usuario, nombre, correo, contrasena_hash):
        self.id = id_usuario
        self.nombre = nombre
        self.correo = correo
        self.contrasena_hash = contrasena_hash

    def iniciar_sesion(self, correo, contrasena):
        return self.correo == correo and verificar(contrasena, self.contrasena_hash)

    def cerrar_sesion(self):
        print(f"Sesión cerrada para el usuario: {self.nombre}")


class Horario:
    def __init__(self, id_horario, hora_inicio, hora_fin, disponible=True, id_doctor=None):
        self.id = id_horario
        self.hora_inicio = hora_inicio
        self.hora_fin = hora_fin
        self.disponible = disponible
        self.id_doctor = id_doctor


class Doctor(Usuario):
    def __init__(self, id_usuario, nombre, correo, contrasena_hash, especialidad, habilitado=True):
        super().__init__(id_usuario, nombre, correo, contrasena_hash)
        self.especialidad = especialidad
        self.habilitado = habilitado


class Recepcionista(Usuario):
    """Solo consulta la bitácora de citas; no agenda ni cancela."""


class Cita:
    def __init__(self, id_cita, fecha, estado, horario, doctor):
        self.id = id_cita
        self.fecha = fecha
        self.estado = estado
        self.horario = horario
        self.doctor = doctor

    def es_cancelable(self, fecha_actual):
        return es_cancelable(self.fecha, fecha_actual)


class Paciente(Usuario):
    def __init__(self, id_usuario, nombre, correo, contrasena_hash, curp, genero):
        super().__init__(id_usuario, nombre, correo, contrasena_hash)
        self.curp = curp
        self.genero = genero
