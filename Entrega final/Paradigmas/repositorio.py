import os
import pyodbc
from modelos import Paciente, Doctor, Horario, Cita, Recepcionista


def conectar():
    """Configurable con variables de entorno: DB_SERVER, DB_NAME, DB_DRIVER, DB_USER, DB_PASSWORD."""
    auth = (f"UID={os.environ['DB_USER']};PWD={os.environ['DB_PASSWORD']};"
            if os.getenv("DB_USER") else "Trusted_Connection=yes;")
    cadena = (f"DRIVER={{{os.getenv('DB_DRIVER', 'ODBC Driver 18 for SQL Server')}}};"
              f"SERVER={os.getenv('DB_SERVER', 'localhost')};"
              f"DATABASE={os.getenv('DB_NAME', 'GestorCitasHospital')};"
              f"{auth}TrustServerCertificate=yes;")
    return pyodbc.connect(cadena)


class Repositorio:
    def __init__(self, conexion=None):
        self.cn = conexion or conectar()

    # ---------- utilidades ----------
    def _consultar(self, sql, *params):
        cur = self.cn.cursor()
        cur.execute(sql, *params)
        filas = cur.fetchall()
        cur.close()
        return filas

    def _bitacora(self, cur, id_usuario, id_cita, accion):
        cur.execute("INSERT INTO Bitacora(id_usuario, id_cita, accion) VALUES(?,?,?)",
                    id_usuario, id_cita, accion)

    # ---------- usuarios ----------
    def _crear_usuario(self, nombre, correo, hash_, rol, sql_extra, extra):
        cur = self.cn.cursor()
        try:
            cur.execute("INSERT INTO Usuario(nombre,correo,contrasena_hash,rol) "
                        "OUTPUT inserted.id_usuario VALUES(?,?,?,?)", nombre, correo, hash_, rol)
            id_ = cur.fetchone()[0]
            if sql_extra:
                cur.execute(sql_extra, id_, *extra)
            self.cn.commit()
            return id_
        except Exception:
            self.cn.rollback()
            raise

    def crear_paciente(self, nombre, correo, hash_, curp, genero):
        return self._crear_usuario(nombre, correo, hash_, "Paciente",
                                   "INSERT INTO Paciente(id_usuario,curp,genero) VALUES(?,?,?)",
                                   (curp, genero))

    def crear_doctor(self, nombre, correo, hash_, especialidad):
        return self._crear_usuario(nombre, correo, hash_, "Doctor",
                                   "INSERT INTO Doctor(id_usuario,especialidad) VALUES(?,?)",
                                   (especialidad,))

    def crear_recepcionista(self, nombre, correo, hash_):
        return self._crear_usuario(nombre, correo, hash_, "Recepcionista", None, ())

    def usuario_por_correo(self, correo):
        filas = self._consultar(
            "SELECT u.id_usuario,u.nombre,u.correo,u.contrasena_hash,u.rol,"
            "p.curp,p.genero,d.especialidad,d.habilitado "
            "FROM Usuario u "
            "LEFT JOIN Paciente p ON p.id_usuario=u.id_usuario "
            "LEFT JOIN Doctor d ON d.id_usuario=u.id_usuario WHERE u.correo=?", correo)
        if not filas:
            return None
        f = filas[0]
        if f.rol == "Paciente":
            return Paciente(f.id_usuario, f.nombre, f.correo, f.contrasena_hash, f.curp, f.genero)
        if f.rol == "Doctor":
            return Doctor(f.id_usuario, f.nombre, f.correo, f.contrasena_hash,
                          f.especialidad, bool(f.habilitado))
        if f.rol == "Recepcionista":
            return Recepcionista(f.id_usuario, f.nombre, f.correo, f.contrasena_hash)
        return None  # Administrador: pendiente en esta versión

    # ---------- doctores y horarios ----------
    def doctores(self):
        filas = self._consultar(
            "SELECT u.id_usuario,u.nombre,u.correo,u.contrasena_hash,d.especialidad,d.habilitado "
            "FROM Doctor d JOIN Usuario u ON u.id_usuario=d.id_usuario ORDER BY d.especialidad,u.nombre")
        return [Doctor(f.id_usuario, f.nombre, f.correo, f.contrasena_hash,
                       f.especialidad, bool(f.habilitado)) for f in filas]

    def horarios_disponibles(self, id_doctor, desde, limite=15):
        filas = self._consultar(
            f"SELECT TOP ({int(limite)}) id_horario,hora_inicio,hora_fin,disponible,id_doctor "
            "FROM Horario WHERE id_doctor=? AND disponible=1 AND hora_inicio>? "
            "ORDER BY hora_inicio", id_doctor, desde)
        return [Horario(f.id_horario, f.hora_inicio, f.hora_fin, bool(f.disponible), f.id_doctor)
                for f in filas]

    def horario_con_doctor(self, id_horario):
        filas = self._consultar(
            "SELECT h.id_horario,h.hora_inicio,h.hora_fin,h.disponible,h.id_doctor,"
            "u.nombre,u.correo,u.contrasena_hash,d.especialidad,d.habilitado "
            "FROM Horario h JOIN Doctor d ON d.id_usuario=h.id_doctor "
            "JOIN Usuario u ON u.id_usuario=d.id_usuario WHERE h.id_horario=?", id_horario)
        if not filas:
            return None
        f = filas[0]
        return (Horario(f.id_horario, f.hora_inicio, f.hora_fin, bool(f.disponible), f.id_doctor),
                Doctor(f.id_doctor, f.nombre, f.correo, f.contrasena_hash,
                       f.especialidad, bool(f.habilitado)))

    def crear_horarios(self, filas):
        """filas: lista de (id_doctor, hora_inicio, hora_fin)."""
        cur = self.cn.cursor()
        cur.executemany("INSERT INTO Horario(id_doctor,hora_inicio,hora_fin) VALUES(?,?,?)", filas)
        self.cn.commit()

    # ---------- citas ----------
    def citas_paciente(self, id_paciente):
        filas = self._consultar(
            "SELECT c.id_cita,c.fecha,c.estado,c.id_horario,c.id_doctor,"
            "h.hora_inicio,h.hora_fin,u.nombre,u.correo,d.especialidad "
            "FROM Cita c JOIN Horario h ON h.id_horario=c.id_horario "
            "JOIN Doctor d ON d.id_usuario=c.id_doctor "
            "JOIN Usuario u ON u.id_usuario=d.id_usuario "
            "WHERE c.id_paciente=? ORDER BY c.fecha", id_paciente)
        return [Cita(f.id_cita, f.fecha, f.estado,
                     Horario(f.id_horario, f.hora_inicio, f.hora_fin, False, f.id_doctor),
                     Doctor(f.id_doctor, f.nombre, f.correo, "", f.especialidad))
                for f in filas]

    def citas_doctor(self, id_doctor):
        filas = self._consultar(
            "SELECT c.id_cita,c.fecha,c.estado,u.nombre FROM Cita c "
            "JOIN Usuario u ON u.id_usuario=c.id_paciente "
            "WHERE c.id_doctor=? ORDER BY c.fecha", id_doctor)
        return [(f.id_cita, f.fecha, f.estado, f.nombre) for f in filas]

    def reservar(self, id_paciente, id_horario):
        """Atómico: marca el horario como ocupado y crea la cita. Devuelve id_cita o None."""
        cur = self.cn.cursor()
        try:
            cur.execute("UPDATE Horario SET disponible=0 "
                        "OUTPUT inserted.id_doctor, inserted.hora_inicio "
                        "WHERE id_horario=? AND disponible=1", id_horario)
            fila = cur.fetchone()
            if not fila:
                self.cn.rollback()
                return None
            cur.execute("INSERT INTO Cita(id_paciente,id_doctor,id_horario,fecha) "
                        "OUTPUT inserted.id_cita VALUES(?,?,?,?)",
                        id_paciente, fila.id_doctor, id_horario, fila.hora_inicio)
            id_cita = cur.fetchone()[0]
            self._bitacora(cur, id_paciente, id_cita, "Cita agendada")
            self.cn.commit()
            return id_cita
        except Exception:
            self.cn.rollback()
            raise

    def cita_de_doctor(self, id_doctor, id_cita):
        """Devuelve (id_cita, id_paciente, fecha, estado, nombre_paciente) o None si no es suya."""
        filas = self._consultar(
            "SELECT c.id_cita,c.id_paciente,c.fecha,c.estado,u.nombre FROM Cita c "
            "JOIN Usuario u ON u.id_usuario=c.id_paciente "
            "WHERE c.id_cita=? AND c.id_doctor=?", id_cita, id_doctor)
        return tuple(filas[0]) if filas else None

    def cancelar_por_doctor(self, id_doctor, id_cita, id_paciente, mensaje):
        """Atómico: cancela la cita, deja bitácora y crea el aviso para el paciente.
        El horario NO se libera (el doctor canceló, no debe poder reservarse de nuevo).
        Devuelve False si la cita ya no estaba activa."""
        cur = self.cn.cursor()
        try:
            cur.execute("UPDATE Cita SET estado='Cancelada' WHERE id_cita=? AND estado='Activa'",
                        id_cita)
            if cur.rowcount == 0:
                self.cn.rollback()
                return False
            self._bitacora(cur, id_doctor, id_cita, "Cita cancelada por el doctor")
            cur.execute("INSERT INTO Notificacion(id_paciente,id_cita,mensaje) VALUES(?,?,?)",
                        id_paciente, id_cita, mensaje)
            self.cn.commit()
            return True
        except Exception:
            self.cn.rollback()
            raise

    # ---------- notificaciones ----------
    def avisos_no_leidos(self, id_paciente):
        filas = self._consultar(
            "SELECT id_notificacion,mensaje,fecha FROM Notificacion "
            "WHERE id_paciente=? AND leida=0 ORDER BY fecha,id_notificacion", id_paciente)
        return [(f.id_notificacion, f.mensaje, f.fecha) for f in filas]

    def marcar_avisos_leidos(self, ids):
        if not ids:
            return
        cur = self.cn.cursor()
        cur.execute("UPDATE Notificacion SET leida=1 WHERE id_notificacion IN (%s)"
                    % ",".join("?" * len(ids)), *ids)
        self.cn.commit()

    # ---------- bitácora general (recepcionista) ----------
    def bitacora_general(self):
        """Una fila por evento: (fecha_evento, id_cita, fecha_cita, paciente, doctor,
        accion, realizado_por, estado_actual_de_la_cita)."""
        filas = self._consultar(
            "SELECT b.fecha,b.id_cita,c.fecha AS fecha_cita,up.nombre AS paciente,"
            "ud.nombre AS doctor,b.accion,ub.nombre AS actor,c.estado "
            "FROM Bitacora b JOIN Usuario ub ON ub.id_usuario=b.id_usuario "
            "LEFT JOIN Cita c ON c.id_cita=b.id_cita "
            "LEFT JOIN Usuario up ON up.id_usuario=c.id_paciente "
            "LEFT JOIN Usuario ud ON ud.id_usuario=c.id_doctor "
            "ORDER BY b.fecha DESC,b.id_bitacora DESC")
        return [tuple(f) for f in filas]

    def cancelar(self, id_paciente, id_cita, id_horario):
        cur = self.cn.cursor()
        try:
            cur.execute("UPDATE Cita SET estado='Cancelada' WHERE id_cita=?", id_cita)
            cur.execute("UPDATE Horario SET disponible=1 WHERE id_horario=?", id_horario)
            self._bitacora(cur, id_paciente, id_cita, "Cita cancelada")
            self.cn.commit()
        except Exception:
            self.cn.rollback()
            raise
