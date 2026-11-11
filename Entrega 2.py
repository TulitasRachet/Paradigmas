from datetime import datetime, timedelta

class Usuario:
    def __init__(self, id_usuario, nombre, correo, contrasena):
        self.id = id_usuario
        self.nombre = nombre
        self.correo = correo
        self.contrasena = contrasena

    def iniciar_sesion(self, correo, contrasena):
        return self.correo == correo and self.contrasena == contrasena

    def cerrar_sesion(self):
        print(f"Sesión cerrada para el usuario: {self.nombre}")


class Horario:
    def __init__(self, id_horario, hora_inicio, hora_fin, disponible=True):
        self.id = id_horario
        self.hora_inicio = hora_inicio
        self.hora_fin = hora_fin
        self.disponible = disponible


class Cita:
    def __init__(self, id_cita, fecha, estado, horario, doctor):
        self.id = id_cita
        self.fecha = fecha
        self.estado = estado  # Siempre iniciará como "Activa"
        self.horario = horario
        self.doctor = doctor

    def es_cancelable(self, fecha_actual):
        # Regla: Al menos 24 horas exactas de anticipación
        # Se calcula la diferencia en segundos y se convierte a horas
        diff_horas = (self.fecha - fecha_actual).total_seconds() / 3600
        return diff_horas >= 24.0

    def actualizar_estado(self, nuevo_estado):
        self.estado = nuevo_estado


class Doctor(Usuario):
    def __init__(self, id_usuario, nombre, correo, contrasena, especialidad):
        super().__init__(id_usuario, nombre, correo, contrasena)
        self.especialidad = especialidad
        self.horarios = []

    def agregar_horario(self, horario):
        self.horarios.append(horario)


class Paciente(Usuario):
    def __init__(self, id_usuario, nombre, correo, contrasena, curp, genero):
        super().__init__(id_usuario, nombre, correo, contrasena)
        self.curp = curp
        self.genero = genero
        self.citas = []

    def agendar_cita_manual(self, doctor, horario, fecha_actual):
        fecha_maxima = fecha_actual + timedelta(days=365 * 5) # Límite de 5 años
        
        while True:
            try:
                # Entrada unificada de fecha y hora
                fecha_str = input("Ingresa la fecha y hora de la cita (formato AAAA-MM-DD HH:MM): ")
                fecha_cita = datetime.strptime(fecha_str, "%Y-%m-%d %H:%M")
                
                # Caso P03: Citas mayores a 5 años
                if fecha_cita > fecha_maxima:
                    print("Error: Vuelve a pedir la cita (excede los 5 años).")
                    continue
                
                print(f"La cita se guarda exitosamente. Lo guarda normalmente como: {fecha_str}")
                break
            except ValueError:
                # Casos P07: Día inexistente o formato incorrecto
                print("Error: Ese día no existe o el formato es incorrecto.")
                return None

        # Autoincremento de ID para el paciente
        nuevo_id = max([c.id for c in self.citas], default=0) + 1
        estado = "Activa" # Estado inicial forzado

        nueva_cita = Cita(nuevo_id, fecha_cita, estado, horario, doctor)
        self.citas.append(nueva_cita)
        horario.disponible = False
        print(f"--> ¡Cita registrada con éxito con el ID {nuevo_id}!\n")
        return nueva_cita

    def gestionar_cancelacion_manual(self, id_a_cancelar, fecha_actual):
        cita_objetivo = next((c for c in self.citas if c.id == id_a_cancelar), None)
        
        # Caso P09: Búsqueda de ID inexistente
        if cita_objetivo is None:
            print("El programa detecta que ese id no existe y pide otro.")
            return

        # Caso P01: Si el estado de la cita es "cancelado" no se puede cancelar
        if cita_objetivo.estado.lower() == "cancelada":
            print("No se puede cancelar.")
            return

        # Caso P10: Si la fecha de la cita ya pasó no se puede cancelar
        if cita_objetivo.fecha < fecha_actual:
            print("Esta cita ya fue atendida.")
            return

        # Reglas P02, P05, P06 (Validación matemática estricta de 24 horas)
        if cita_objetivo.es_cancelable(fecha_actual):
            cita_objetivo.actualizar_estado("Cancelada")
            cita_objetivo.horario.disponible = True
            
            diff_horas = (cita_objetivo.fecha - fecha_actual).total_seconds() / 3600
            
            if 24.0 <= diff_horas < 25.0:
                # Caso P02: Cancelación con exactamente 24h de anticipación
                print("Se cancela correctamente.") 
            else:
                # Caso P06: Cancelación con más de 24h
                print("Lo cancela normalmente.") 
        else:
            # Caso P05: Rechazo por tener menos de 24h
            print("No lo cancela.") 

    def mostrar_citas(self):
        if not self.citas:
            print("\n[Aviso] No hay citas registradas en el sistema actualmente.")
            return
        print("\n--- LISTA DE CITAS REGISTRADAS ---")
        for c in self.citas:
            print(f"ID: {c.id} | Fecha: {c.fecha.strftime('%Y-%m-%d %H:%M')} | Estado: {c.estado}")
        print("-" * 45)


if __name__ == "__main__":
    doc = Doctor(1, "Dr. Ricardo", "ricardo@hospital.com", "pass", "Medicina General")
    
    # Generación dinámica de 24 horarios consecutivos para pruebas prácticas (de 00:00 a 23:59)
    for i in range(24):
        hora_inicio = f"{i:02d}:00"
        hora_fin = f"{(i + 1):02d}:00" if i < 23 else "23:59"
        doc.agregar_horario(Horario(101 + i, hora_inicio, hora_fin))

    paciente = Paciente(1, "Ximena Sofía", "ximena@escom.ipn.mx", "secret", "BOHS0410...", "Femenino")

    print(f"--- SISTEMA DE GESTIÓN HOSPITALARIA (MVP POO) ---")

    while True:
        # Se calcula la hora actual en tiempo real en cada ciclo
        hoy = datetime.now()
        
        print(f"\nFecha actual del sistema: {hoy.strftime('%Y-%m-%d %H:%M')}")
        print("MENÚ DE OPERACIONES:")
        print("1. Registrar nueva cita (Prueba de formatos, años bisiestos y límite de 5 años)")
        print("2. Cancelar cita (Prueba de reglas de 24h, estados y fechas pasadas)")
        print("3. Ver mis citas registradas")
        print("4. Salir")
        
        opcion = input("\nSelecciona una opción: ").strip()

        if opcion == "1":
            print("\n-- Registro de Cita --")
            horario_libre = next((h for h in doc.horarios if h.disponible), None)
            if not horario_libre:
                print("No hay horarios disponibles en este momento.")
                continue
                
            paciente.agendar_cita_manual(doc, horario_libre, hoy)

        elif opcion == "2":
            paciente.mostrar_citas()
            if paciente.citas:
                try:
                    id_a_cancelar = int(input("\nIngresa el ID de la cita que deseas cancelar: "))
                    paciente.gestionar_cancelacion_manual(id_a_cancelar, hoy)
                except ValueError:
                    print("Error: Ingresa un ID numérico válido.")

        elif opcion == "3":
            paciente.mostrar_citas()

        elif opcion == "4":
            print("Saliendo del programa.")
            break
        else:
            print("Opción no válida. Por favor, selecciona un número del 1 al 4.")