import re
from datetime import time, timedelta
import pyodbc
from modelos import es_cancelable, hashear, ESPECIALIDADES, Recepcionista

HORA_APERTURA = 8
HORA_CIERRE = time(18, 0)
LIMITE_ANIOS = 5
RE_CURP = re.compile(r"^[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d$")
RE_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ErrorNegocio(Exception):
    """Se lanza cuando se viola una regla de negocio; el mensaje es apto para el usuario."""


class ServicioCitas:
    def __init__(self, repo):
        self.repo = repo

    # ---------- sesión / registro ----------
    def registrar_paciente(self, nombre, curp, correo, contrasena, genero):
        curp, correo = curp.strip().upper(), correo.strip().lower()
        if not nombre.strip():
            raise ErrorNegocio("El nombre es obligatorio.")
        if not RE_CURP.match(curp):
            raise ErrorNegocio("La CURP no tiene un formato válido (18 caracteres).")
        if not RE_CORREO.match(correo):
            raise ErrorNegocio("El correo no es válido.")
        if len(contrasena) < 6:
            raise ErrorNegocio("La contraseña debe tener al menos 6 caracteres.")
        try:
            return self.repo.crear_paciente(nombre.strip(), correo, hashear(contrasena), curp, genero)
        except pyodbc.IntegrityError:
            raise ErrorNegocio("Ya existe un usuario con ese correo o esa CURP.")

    def iniciar_sesion(self, correo, contrasena):
        correo = correo.strip().lower()
        usuario = self.repo.usuario_por_correo(correo)
        return usuario if usuario and usuario.iniciar_sesion(correo, contrasena) else None

    # ---------- consultas públicas (no requieren sesión) ----------
    def listar_doctores(self):
        return self.repo.doctores()

    def horarios_disponibles(self, id_doctor, ahora):
        return self.repo.horarios_disponibles(id_doctor, ahora)

    # ---------- agendar ----------
    @staticmethod
    def _es_laboral(horario):
        ini = horario.hora_inicio
        return (ini.weekday() < 5 and ini.hour >= HORA_APERTURA
                and horario.hora_fin.time() <= HORA_CIERRE)

    def agendar_cita(self, paciente, id_horario, ahora):
        datos = self.repo.horario_con_doctor(id_horario)
        if not datos:
            raise ErrorNegocio("El horario seleccionado no existe.")
        horario, doctor = datos

        if not doctor.habilitado:
            raise ErrorNegocio("El doctor no está disponible por el momento.")
        if not horario.disponible:
            raise ErrorNegocio("Ese horario ya está ocupado.")
        if horario.hora_inicio <= ahora:
            raise ErrorNegocio("No se pueden agendar citas en el pasado.")
        if horario.hora_inicio > ahora + timedelta(days=365 * LIMITE_ANIOS):  # P03
            raise ErrorNegocio("Error: excede los 5 años. Elige otra fecha.")
        if not self._es_laboral(horario):
            raise ErrorNegocio("No se pueden agendar citas en horario no laboral.")

        activas = [c for c in self.repo.citas_paciente(paciente.id)
                   if c.estado == "Activa" and c.fecha > ahora]
        if any(c.doctor.especialidad == doctor.especialidad for c in activas):
            raise ErrorNegocio(f"Ya tienes una cita activa en {doctor.especialidad}.")
        if any(c.fecha == horario.hora_inicio for c in activas):
            raise ErrorNegocio("Ya tienes otra cita en ese mismo horario.")

        try:
            id_cita = self.repo.reservar(paciente.id, id_horario)
        except pyodbc.IntegrityError:
            id_cita = None
        if id_cita is None:
            raise ErrorNegocio("Ese horario acaba de ser ocupado. Elige otro.")
        return id_cita

    # ---------- cancelar ----------
    def cancelar_cita(self, paciente, id_cita, ahora):
        cita = next((c for c in self.repo.citas_paciente(paciente.id) if c.id == id_cita), None)
        if cita is None:                                   # P09
            raise ErrorNegocio("Ese ID no existe. Ingresa otro.")
        if cita.estado == "Cancelada":                     # P01
            raise ErrorNegocio("No se puede cancelar: la cita ya está cancelada.")
        if cita.fecha < ahora:                             # P10
            raise ErrorNegocio("Esta cita ya fue atendida.")
        if not es_cancelable(cita.fecha, ahora):           # P05
            raise ErrorNegocio("No se puede cancelar con menos de 24 horas de anticipación.")
        self.repo.cancelar(paciente.id, cita.id, cita.horario.id)   # P02 / P06
        return "Cita cancelada correctamente."

    def cancelar_cita_doctor(self, doctor, id_cita, ahora):
        """El doctor puede cancelar en cualquier momento (sin la regla de 24 h) y se avisa al paciente."""
        cita = self.repo.cita_de_doctor(doctor.id, id_cita)
        if cita is None:
            raise ErrorNegocio("Ese ID no corresponde a una cita tuya.")
        _, id_paciente, fecha, estado, nombre_paciente = cita
        if estado == "Cancelada":
            raise ErrorNegocio("No se puede cancelar: la cita ya está cancelada.")
        if estado == "Atendida" or fecha < ahora:
            raise ErrorNegocio("Esta cita ya pasó, no se puede cancelar.")
        mensaje = (f"Tu cita del {fecha:%d/%m/%Y %H:%M} con {doctor.nombre} "
                   f"({doctor.especialidad}) fue cancelada por el doctor.")
        if not self.repo.cancelar_por_doctor(doctor.id, id_cita, id_paciente, mensaje):
            raise ErrorNegocio("No se puede cancelar: la cita ya no está activa.")
        return f"Cita cancelada. Se avisó a {nombre_paciente}."

    def mis_citas(self, paciente):
        return self.repo.citas_paciente(paciente.id)

    def agenda_doctor(self, doctor):
        return self.repo.citas_doctor(doctor.id)

    # ---------- avisos al paciente ----------
    def leer_avisos(self, paciente):
        """Devuelve los avisos nuevos [(id, mensaje, fecha)] y los marca como leídos."""
        avisos = self.repo.avisos_no_leidos(paciente.id)
        self.repo.marcar_avisos_leidos([a[0] for a in avisos])
        return avisos

    # ---------- recepcionista ----------
    def bitacora_general(self, usuario):
        if not isinstance(usuario, Recepcionista):
            raise ErrorNegocio("Solo la recepcionista puede consultar la bitácora general.")
        return self.repo.bitacora_general()
