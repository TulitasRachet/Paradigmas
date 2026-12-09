from datetime import datetime
from modelos import Paciente, Doctor, Recepcionista
from repositorio import Repositorio
from servicio import ServicioCitas, ErrorNegocio

servicio = ServicioCitas(Repositorio())


def fmt(f):
    return f.strftime("%Y-%m-%d %H:%M")


def pedir_entero(msg):
    try:
        return int(input(msg))
    except ValueError:
        print("Error: ingresa un número válido.")
        return None


# ---------- acciones ----------
def ver_doctores_y_horarios():
    doctores = servicio.listar_doctores()
    print("\n--- DOCTORES ---")
    for d in doctores:
        estado = "" if d.habilitado else " (NO DISPONIBLE)"
        print(f"{d.id}. {d.nombre} - {d.especialidad}{estado}")
    id_doc = pedir_entero("ID del doctor para ver horarios (0 = volver): ")
    if not id_doc:
        return None
    horarios = servicio.horarios_disponibles(id_doc, datetime.now())
    if not horarios:
        print("No hay horarios disponibles para ese doctor.")
        return None
    print("\n--- HORARIOS DISPONIBLES ---")
    for h in horarios:
        print(f"[{h.id}] {fmt(h.hora_inicio)} - {h.hora_fin.strftime('%H:%M')}")
    return horarios


def registrarse():
    print("\n-- Registro de paciente --")
    try:
        servicio.registrar_paciente(input("Nombre: "), input("CURP: "), input("Correo: "),
                                    input("Contraseña: "), input("Género: "))
        print("Registro exitoso. Ya puedes iniciar sesión.")
    except ErrorNegocio as e:
        print(f"Error: {e}")


def iniciar_sesion():
    usuario = servicio.iniciar_sesion(input("Correo: "), input("Contraseña: "))
    if not usuario:
        print("Credenciales inválidas (o rol sin acceso en esta versión).")
    return usuario


def agendar(paciente):
    horarios = ver_doctores_y_horarios()
    if not horarios:
        return
    id_h = pedir_entero("ID del horario a reservar (0 = cancelar): ")
    if not id_h:
        return
    try:
        id_cita = servicio.agendar_cita(paciente, id_h, datetime.now())
        print(f"--> ¡Cita registrada con éxito con el ID {id_cita}!")
    except ErrorNegocio as e:
        print(f"Error: {e}")


def mostrar_citas(paciente):
    citas = servicio.mis_citas(paciente)
    if not citas:
        print("\n[Aviso] No tienes citas registradas.")
        return citas
    print("\n--- MIS CITAS ---")
    for c in citas:
        print(f"ID: {c.id} | {fmt(c.fecha)} | {c.doctor.nombre} ({c.doctor.especialidad}) | {c.estado}")
    return citas


def cancelar(paciente):
    if not mostrar_citas(paciente):
        return
    id_cita = pedir_entero("\nID de la cita a cancelar: ")
    if id_cita is None:
        return
    try:
        print(servicio.cancelar_cita(paciente, id_cita, datetime.now()))
    except ErrorNegocio as e:
        print(f"Error: {e}")


def mostrar_avisos(paciente):
    for _, mensaje, fecha in servicio.leer_avisos(paciente):
        print(f"\n[AVISO {fmt(fecha)}] {mensaje}")


def mostrar_agenda(doctor):
    agenda = servicio.agenda_doctor(doctor)
    print(f"\n== Agenda de {doctor.nombre} ==")
    if not agenda:
        print("No tienes citas.")
    for id_cita, fecha, estado, paciente in agenda:
        print(f"ID: {id_cita} | {fmt(fecha)} | {paciente} | {estado}")
    return agenda


def cancelar_como_doctor(doctor):
    if not mostrar_agenda(doctor):
        return
    id_cita = pedir_entero("\nID de la cita a cancelar: ")
    if id_cita is None:
        return
    try:
        print(servicio.cancelar_cita_doctor(doctor, id_cita, datetime.now()))
    except ErrorNegocio as e:
        print(f"Error: {e}")


def mostrar_bitacora(recepcionista):
    try:
        filas = servicio.bitacora_general(recepcionista)
    except ErrorNegocio as e:
        print(f"Error: {e}")
        return
    print("\n--- BITÁCORA DE CITAS ---")
    if not filas:
        print("Aún no hay registros.")
    for f_evento, id_cita, f_cita, paciente, doctor, accion, actor, estado in filas:
        print(f"{fmt(f_evento)} | Cita {id_cita} ({fmt(f_cita) if f_cita else '-'}) | "
              f"Paciente: {paciente} | Doctor: {doctor} | {accion} (por {actor}) | Estado: {estado}")


# ---------- menús ----------
def menu_paciente(paciente):
    while True:
        mostrar_avisos(paciente)
        print(f"\n== Menú de {paciente.nombre} ==")
        print("1. Consultar doctores y horarios\n2. Agendar cita\n3. Ver mis citas\n"
              "4. Cancelar cita\n5. Cerrar sesión")
        op = input("Opción: ").strip()
        if op == "1":
            ver_doctores_y_horarios()
        elif op == "2":
            agendar(paciente)
        elif op == "3":
            mostrar_citas(paciente)
        elif op == "4":
            cancelar(paciente)
        elif op == "5":
            paciente.cerrar_sesion()
            return
        else:
            print("Opción no válida.")


def menu_doctor(doctor):
    while True:
        print(f"\n== Menú de {doctor.nombre} ==")
        print("1. Ver mi agenda\n2. Cancelar una cita\n3. Cerrar sesión")
        op = input("Opción: ").strip()
        if op == "1":
            mostrar_agenda(doctor)
        elif op == "2":
            cancelar_como_doctor(doctor)
        elif op == "3":
            doctor.cerrar_sesion()
            return
        else:
            print("Opción no válida.")


def menu_recepcionista(recepcionista):
    while True:
        print(f"\n== Recepción: {recepcionista.nombre} ==")
        print("1. Ver bitácora de citas\n2. Cerrar sesión")
        op = input("Opción: ").strip()
        if op == "1":
            mostrar_bitacora(recepcionista)
        elif op == "2":
            recepcionista.cerrar_sesion()
            return
        else:
            print("Opción no válida.")


def main():
    print("--- SISTEMA DE GESTIÓN HOSPITALARIA ---")
    while True:
        print("\n1. Consultar doctores y horarios\n2. Iniciar sesión\n3. Registrarse\n4. Salir")
        op = input("Opción: ").strip()
        if op == "1":
            ver_doctores_y_horarios()
        elif op == "2":
            u = iniciar_sesion()
            if isinstance(u, Paciente):
                menu_paciente(u)
            elif isinstance(u, Doctor):
                menu_doctor(u)
            elif isinstance(u, Recepcionista):
                menu_recepcionista(u)
        elif op == "3":
            registrarse()
        elif op == "4":
            print("Saliendo del programa.")
            break
        else:
            print("Opción no válida.")


if __name__ == "__main__":
    main()
