"""Interfaz gráfica (tkinter) del Sistema de Gestión Hospitalaria.

Reutiliza SIN cambios las capas existentes (modelos, repositorio, servicio):
la interfaz solo llama a ServicioCitas, igual que lo hacía main.py en consola.

Ejecutar:  python interfaz.py
"""
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from modelos import Doctor, Paciente, Recepcionista
from repositorio import Repositorio
from servicio import ErrorNegocio, ServicioCitas

COLOR = "#0F766E"        # verde azulado del encabezado y botones
FONDO = "#F3F6F8"
GENEROS = ("Femenino", "Masculino", "Otro")


def fmt(fecha):
    return fecha.strftime("%d/%m/%Y  %H:%M")


# =====================================================================
#  Ventana principal: guarda el servicio y cambia entre pantallas
# =====================================================================
class App(tk.Tk):
    def __init__(self, servicio):
        super().__init__()
        self.servicio = servicio
        self.title("Sistema de Gestión Hospitalaria")
        self.geometry("1000x620")
        self.minsize(900, 560)
        self._estilos()
        self.contenedor = ttk.Frame(self)
        self.contenedor.pack(fill="both", expand=True)
        self.mostrar_inicio()

    def _estilos(self):
        self.configure(bg=FONDO)
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", font=("Segoe UI", 11), background=FONDO)
        s.configure("TLabel", background=FONDO)
        s.configure("TFrame", background=FONDO)
        s.configure("TLabelframe", background=FONDO)
        s.configure("TLabelframe.Label", background=FONDO, foreground=COLOR,
                    font=("Segoe UI", 11, "bold"))
        s.configure("TNotebook", background=FONDO)
        s.configure("TNotebook.Tab", padding=(18, 8), font=("Segoe UI", 11, "bold"))
        s.configure("Treeview", rowheight=28, font=("Segoe UI", 10))
        s.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        s.map("Treeview", background=[("selected", COLOR)], foreground=[("selected", "white")])
        s.configure("Accion.TButton", background=COLOR, foreground="white",
                    font=("Segoe UI", 11, "bold"), padding=(14, 8))
        s.map("Accion.TButton", background=[("active", "#115E59"), ("disabled", "#9CA3AF")])
        s.configure("Peligro.TButton", background="#B91C1C", foreground="white",
                    font=("Segoe UI", 11, "bold"), padding=(14, 8))
        s.map("Peligro.TButton", background=[("active", "#991B1B")])
        s.configure("Banda.TFrame", background=COLOR)
        s.configure("Banda.TLabel", background=COLOR, foreground="white")

    # ---------- navegación ----------
    def _cambiar(self, pantalla, *args):
        for w in self.contenedor.winfo_children():
            w.destroy()
        pantalla(self.contenedor, self, *args).pack(fill="both", expand=True)

    def mostrar_inicio(self):
        self._cambiar(PantallaInicio)

    def mostrar_usuario(self, usuario):
        if isinstance(usuario, Paciente):
            self._cambiar(PantallaPaciente, usuario)
        elif isinstance(usuario, Doctor):
            self._cambiar(PantallaDoctor, usuario)
        elif isinstance(usuario, Recepcionista):
            self._cambiar(PantallaRecepcionista, usuario)

    def cerrar_sesion(self, usuario):
        usuario.cerrar_sesion()          # método de la clase Usuario (modelos.py)
        self.mostrar_inicio()

    # ---------- manejo de errores en un solo lugar ----------
    def intentar(self, accion, *args):
        """Ejecuta una función del servicio y muestra los errores de forma amable.
        Devuelve (True, resultado) si salió bien o (False, None) si falló."""
        try:
            return True, accion(*args)
        except ErrorNegocio as e:                       # regla de negocio violada
            messagebox.showwarning("No se pudo completar", str(e))
        except Exception as e:                          # BD caída, etc.
            messagebox.showerror("Error del sistema", f"Ocurrió un problema inesperado:\n{e}")
        return False, None


def encabezado(padre, titulo, subtitulo="", al_salir=None):
    banda = ttk.Frame(padre, style="Banda.TFrame", padding=(20, 14))
    ttk.Label(banda, text=titulo, style="Banda.TLabel",
              font=("Segoe UI", 18, "bold")).pack(side="left")
    if al_salir:
        ttk.Button(banda, text="Cerrar sesión", command=al_salir).pack(side="right")
    if subtitulo:
        ttk.Label(banda, text=subtitulo, style="Banda.TLabel",
                  font=("Segoe UI", 11)).pack(side="right", padx=16)
    return banda


def tabla(padre, columnas, anchos, alto=10):
    """Crea un Treeview con scroll. columnas: nombres; anchos: pixeles."""
    marco = ttk.Frame(padre)
    arbol = ttk.Treeview(marco, columns=columnas, show="headings", height=alto,
                         selectmode="browse")
    for c, a in zip(columnas, anchos):
        arbol.heading(c, text=c)
        arbol.column(c, width=a, anchor="w")
    barra = ttk.Scrollbar(marco, orient="vertical", command=arbol.yview)
    arbol.configure(yscrollcommand=barra.set)
    arbol.pack(side="left", fill="both", expand=True)
    barra.pack(side="right", fill="y")
    return marco, arbol


# =====================================================================
#  Pantalla de inicio (sin sesión): login, registro y consulta pública
# =====================================================================
class PantallaInicio(ttk.Frame):
    def __init__(self, padre, app):
        super().__init__(padre)
        self.app = app
        encabezado(self, "🏥  Sistema de Gestión Hospitalaria",
                   "Agenda tus citas en línea").pack(fill="x")
        libreta = ttk.Notebook(self)
        libreta.pack(fill="both", expand=True, padx=20, pady=20)
        self.libreta = libreta

        self.pestana_login = self._crear_login(libreta)
        libreta.add(self.pestana_login, text="Iniciar sesión")
        libreta.add(self._crear_registro(libreta), text="Registrarse")
        libreta.add(PanelDoctores(libreta, app), text="Consultar doctores y horarios")

    # ---------- iniciar sesión ----------
    def _crear_login(self, libreta):
        marco = ttk.Frame(libreta, padding=40)
        caja = ttk.Frame(marco)
        caja.place(relx=0.5, rely=0.45, anchor="center")
        ttk.Label(caja, text="Correo").grid(row=0, column=0, sticky="w", pady=6)
        self.correo = ttk.Entry(caja, width=34)
        self.correo.grid(row=0, column=1, padx=12)
        ttk.Label(caja, text="Contraseña").grid(row=1, column=0, sticky="w", pady=6)
        self.clave = ttk.Entry(caja, width=34, show="•")
        self.clave.grid(row=1, column=1, padx=12)
        ttk.Button(caja, text="Entrar", style="Accion.TButton",
                   command=self.entrar).grid(row=2, column=0, columnspan=2, pady=18)
        ttk.Label(caja, text="Demo:  ximena@escom.ipn.mx  /  123456",
                  foreground="#6B7280").grid(row=3, column=0, columnspan=2)
        self.clave.bind("<Return>", lambda _e: self.entrar())
        self.correo.bind("<Return>", lambda _e: self.clave.focus())
        return marco

    def entrar(self):
        correo, clave = self.correo.get(), self.clave.get()
        if not correo.strip() or not clave:
            messagebox.showwarning("Faltan datos", "Escribe tu correo y tu contraseña.")
            return
        ok, usuario = self.app.intentar(self.app.servicio.iniciar_sesion, correo, clave)
        if not ok:
            return
        if usuario is None:
            messagebox.showwarning("Acceso denegado",
                                   "Credenciales inválidas (o rol sin acceso en esta versión).")
            return
        self.app.mostrar_usuario(usuario)

    # ---------- registro ----------
    def _crear_registro(self, libreta):
        marco = ttk.Frame(libreta, padding=30)
        caja = ttk.Frame(marco)
        caja.place(relx=0.5, rely=0.45, anchor="center")
        campos = [("Nombre completo", "nombre"), ("CURP (18 caracteres)", "curp"),
                  ("Correo", "correo"), ("Contraseña (mín. 6)", "clave")]
        self.reg = {}
        for i, (texto, clave) in enumerate(campos):
            ttk.Label(caja, text=texto).grid(row=i, column=0, sticky="w", pady=6)
            e = ttk.Entry(caja, width=34, show="•" if clave == "clave" else "")
            e.grid(row=i, column=1, padx=12)
            self.reg[clave] = e
        ttk.Label(caja, text="Género").grid(row=4, column=0, sticky="w", pady=6)
        self.genero = ttk.Combobox(caja, values=GENEROS, state="readonly", width=31)
        self.genero.current(0)
        self.genero.grid(row=4, column=1, padx=12)
        ttk.Button(caja, text="Crear cuenta", style="Accion.TButton",
                   command=self.registrar).grid(row=5, column=0, columnspan=2, pady=18)
        return marco

    def registrar(self):
        r = self.reg
        ok, _ = self.app.intentar(self.app.servicio.registrar_paciente,
                                  r["nombre"].get(), r["curp"].get(), r["correo"].get(),
                                  r["clave"].get(), self.genero.get())
        if ok:
            messagebox.showinfo("Registro exitoso", "Cuenta creada. Ya puedes iniciar sesión.")
            self.correo.delete(0, "end")
            self.correo.insert(0, r["correo"].get().strip().lower())
            for e in r.values():
                e.delete(0, "end")
            self.libreta.select(self.pestana_login)
            self.clave.focus()


# =====================================================================
#  Panel reutilizable: doctores -> horarios -> (agendar)
#  Con paciente=None es la consulta pública; con paciente permite agendar.
# =====================================================================
class PanelDoctores(ttk.Frame):
    def __init__(self, padre, app, paciente=None, al_agendar=None):
        super().__init__(padre, padding=14)
        self.app, self.paciente, self.al_agendar = app, paciente, al_agendar

        izq = ttk.LabelFrame(self, text="1. Elige un doctor", padding=10)
        izq.pack(side="left", fill="both", expand=True, padx=(0, 8))
        marco, self.arbol_doc = tabla(izq, ("ID", "Nombre", "Especialidad", "Estado"),
                                      (40, 170, 140, 110))
        marco.pack(fill="both", expand=True)
        self.arbol_doc.bind("<<TreeviewSelect>>", lambda _e: self.cargar_horarios())

        der = ttk.LabelFrame(self, text="2. Horarios disponibles", padding=10)
        der.pack(side="left", fill="both", expand=True, padx=(8, 0))
        marco, self.arbol_hor = tabla(der, ("ID", "Fecha y hora"), (50, 260))
        marco.pack(fill="both", expand=True)
        self.aviso = ttk.Label(der, text="Selecciona un doctor para ver sus horarios.",
                               foreground="#6B7280")
        self.aviso.pack(anchor="w", pady=(8, 0))

        if paciente:
            self.arbol_hor.bind("<Double-1>", lambda _e: self.agendar())
            ttk.Button(der, text="Agendar cita en el horario seleccionado",
                       style="Accion.TButton", command=self.agendar).pack(fill="x", pady=(10, 0))
        else:
            ttk.Label(der, text="Inicia sesión como paciente para agendar.",
                      foreground=COLOR).pack(anchor="w")
        self.cargar_doctores()

    def cargar_doctores(self):
        self.arbol_doc.delete(*self.arbol_doc.get_children())
        ok, doctores = self.app.intentar(self.app.servicio.listar_doctores)
        for d in (doctores if ok else []):
            estado = "Disponible" if d.habilitado else "NO DISPONIBLE"
            self.arbol_doc.insert("", "end", iid=str(d.id),
                                  values=(d.id, d.nombre, d.especialidad, estado))

    def cargar_horarios(self):
        self.arbol_hor.delete(*self.arbol_hor.get_children())
        sel = self.arbol_doc.selection()
        if not sel:
            return
        ok, horarios = self.app.intentar(self.app.servicio.horarios_disponibles,
                                         int(sel[0]), datetime.now())
        if not ok:
            return
        for h in horarios:
            self.arbol_hor.insert("", "end", iid=str(h.id),
                                  values=(h.id, f"{fmt(h.hora_inicio)} - {h.hora_fin:%H:%M}"))
        self.aviso.config(text="" if horarios else "No hay horarios disponibles para ese doctor.")

    def agendar(self):
        sel = self.arbol_hor.selection()
        if not sel:
            messagebox.showinfo("Falta elegir", "Selecciona un horario de la lista.")
            return
        texto = self.arbol_hor.item(sel[0], "values")[1]
        if not messagebox.askyesno("Confirmar cita", f"¿Agendar la cita para:\n\n{texto}?"):
            return
        ok, id_cita = self.app.intentar(self.app.servicio.agendar_cita,
                                        self.paciente, int(sel[0]), datetime.now())
        if ok:
            messagebox.showinfo("Cita registrada", f"¡Cita registrada con éxito!\nID de cita: {id_cita}")
            if self.al_agendar:
                self.al_agendar()
        self.cargar_horarios()      # refresca: el horario ocupado ya no aparece


# =====================================================================
#  Panel: mis citas (ver y cancelar)
# =====================================================================
class PanelCitas(ttk.Frame):
    def __init__(self, padre, app, paciente):
        super().__init__(padre, padding=14)
        self.app, self.paciente = app, paciente
        marco, self.arbol = tabla(self, ("ID", "Fecha y hora", "Doctor", "Especialidad", "Estado"),
                                  (50, 170, 220, 160, 100), alto=12)
        marco.pack(fill="both", expand=True)
        self.arbol.tag_configure("Cancelada", foreground="#9CA3AF")
        self.arbol.tag_configure("Activa", foreground="#047857")
        self.vacio = ttk.Label(self, text="", foreground="#6B7280")
        self.vacio.pack(anchor="w", pady=6)
        botones = ttk.Frame(self)
        botones.pack(fill="x")
        ttk.Button(botones, text="Actualizar", command=self.cargar).pack(side="left")
        ttk.Button(botones, text="Cancelar cita seleccionada", style="Peligro.TButton",
                   command=self.cancelar).pack(side="right")
        self.cargar()

    def cargar(self):
        self.arbol.delete(*self.arbol.get_children())
        ok, citas = self.app.intentar(self.app.servicio.mis_citas, self.paciente)
        citas = citas if ok else []
        for c in citas:
            self.arbol.insert("", "end", iid=str(c.id), tags=(c.estado,),
                              values=(c.id, fmt(c.fecha), c.doctor.nombre,
                                      c.doctor.especialidad, c.estado))
        self.vacio.config(text="" if citas else "No tienes citas registradas.")
        self.after(150, self.mostrar_avisos)

    def mostrar_avisos(self):
        """Avisa al paciente si un doctor canceló alguna de sus citas."""
        ok, avisos = self.app.intentar(self.app.servicio.leer_avisos, self.paciente)
        if ok and avisos:
            messagebox.showinfo("Aviso sobre tus citas",
                                "\n\n".join(f"{fmt(f)}\n{m}" for _, m, f in avisos))

    def cancelar(self):
        sel = self.arbol.selection()
        if not sel:
            messagebox.showinfo("Falta elegir", "Selecciona una cita de la lista.")
            return
        if not messagebox.askyesno("Confirmar", "¿Seguro que quieres cancelar esta cita?"):
            return
        ok, mensaje = self.app.intentar(self.app.servicio.cancelar_cita,
                                        self.paciente, int(sel[0]), datetime.now())
        if ok:
            messagebox.showinfo("Cancelación", mensaje)
        self.cargar()


# =====================================================================
#  Pantallas por rol
# =====================================================================
class PantallaPaciente(ttk.Frame):
    def __init__(self, padre, app, paciente):
        super().__init__(padre)
        encabezado(self, "🏥  Panel del paciente", f"Bienvenido/a, {paciente.nombre}",
                   lambda: app.cerrar_sesion(paciente)).pack(fill="x")
        libreta = ttk.Notebook(self)
        libreta.pack(fill="both", expand=True, padx=20, pady=20)
        self.citas = PanelCitas(libreta, app, paciente)
        libreta.add(PanelDoctores(libreta, app, paciente, al_agendar=self.citas.cargar),
                    text="Agendar cita")
        libreta.add(self.citas, text="Mis citas")
        libreta.bind("<<NotebookTabChanged>>", lambda _e: self.citas.cargar())


class PantallaDoctor(ttk.Frame):
    def __init__(self, padre, app, doctor):
        super().__init__(padre)
        encabezado(self, "🩺  Agenda del doctor", f"{doctor.nombre} · {doctor.especialidad}",
                   lambda: app.cerrar_sesion(doctor)).pack(fill="x")
        self.app, self.doctor = app, doctor
        cuerpo = ttk.Frame(self, padding=20)
        cuerpo.pack(fill="both", expand=True)
        marco, self.arbol = tabla(cuerpo, ("ID cita", "Fecha y hora", "Paciente", "Estado"),
                                  (70, 190, 280, 110), alto=14)
        marco.pack(fill="both", expand=True)
        self.arbol.tag_configure("Cancelada", foreground="#9CA3AF")
        self.arbol.tag_configure("Activa", foreground="#047857")
        self.vacio = ttk.Label(cuerpo, text="", foreground="#6B7280")
        self.vacio.pack(anchor="w", pady=6)
        botones = ttk.Frame(cuerpo)
        botones.pack(fill="x")
        ttk.Button(botones, text="Actualizar", command=self.cargar).pack(side="left")
        ttk.Button(botones, text="Cancelar cita seleccionada", style="Peligro.TButton",
                   command=self.cancelar).pack(side="right")
        self.cargar()

    def cargar(self):
        self.arbol.delete(*self.arbol.get_children())
        ok, agenda = self.app.intentar(self.app.servicio.agenda_doctor, self.doctor)
        agenda = agenda if ok else []
        for id_cita, fecha, estado, paciente in agenda:
            self.arbol.insert("", "end", iid=str(id_cita), tags=(estado,),
                              values=(id_cita, fmt(fecha), paciente, estado))
        self.vacio.config(text="" if agenda else "No tienes citas.")

    def cancelar(self):
        sel = self.arbol.selection()
        if not sel:
            messagebox.showinfo("Falta elegir", "Selecciona una cita de la lista.")
            return
        if not messagebox.askyesno("Confirmar",
                                   "¿Cancelar esta cita?\nSe le avisará al paciente."):
            return
        ok, mensaje = self.app.intentar(self.app.servicio.cancelar_cita_doctor,
                                        self.doctor, int(sel[0]), datetime.now())
        if ok:
            messagebox.showinfo("Cancelación", mensaje)
        self.cargar()


class PantallaRecepcionista(ttk.Frame):
    """Solo lectura: bitácora de todas las citas (activas, canceladas y atendidas)."""
    TODAS = "Todas"

    def __init__(self, padre, app, recepcionista):
        super().__init__(padre)
        self.app, self.recepcionista, self.filas = app, recepcionista, []
        encabezado(self, "🗂️  Bitácora de citas", f"Recepción · {recepcionista.nombre}",
                   lambda: app.cerrar_sesion(recepcionista)).pack(fill="x")
        cuerpo = ttk.Frame(self, padding=20)
        cuerpo.pack(fill="both", expand=True)
        barra = ttk.Frame(cuerpo)
        barra.pack(fill="x", pady=(0, 8))
        ttk.Label(barra, text="Estado de la cita:").pack(side="left")
        self.filtro = ttk.Combobox(barra, values=(self.TODAS, "Activa", "Cancelada", "Atendida"),
                                   state="readonly", width=12)
        self.filtro.current(0)
        self.filtro.pack(side="left", padx=8)
        self.filtro.bind("<<ComboboxSelected>>", lambda _e: self.mostrar())
        ttk.Button(barra, text="Actualizar", command=self.cargar).pack(side="right")
        marco, self.arbol = tabla(
            cuerpo, ("Fecha evento", "Cita", "Fecha cita", "Paciente", "Doctor",
                     "Acción", "Realizó", "Estado"),
            (130, 45, 130, 140, 140, 170, 130, 80), alto=16)
        marco.pack(fill="both", expand=True)
        self.arbol.tag_configure("Cancelada", foreground="#9CA3AF")
        self.arbol.tag_configure("Activa", foreground="#047857")
        self.vacio = ttk.Label(cuerpo, text="", foreground="#6B7280")
        self.vacio.pack(anchor="w", pady=6)
        self.cargar()

    def cargar(self):
        ok, filas = self.app.intentar(self.app.servicio.bitacora_general, self.recepcionista)
        self.filas = filas if ok else []
        self.mostrar()

    def mostrar(self):
        self.arbol.delete(*self.arbol.get_children())
        quiero = self.filtro.get()
        n = 0
        for f_ev, id_cita, f_cita, pac, doc, accion, actor, estado in self.filas:
            if quiero != self.TODAS and estado != quiero:
                continue
            self.arbol.insert("", "end", tags=(estado,),
                              values=(fmt(f_ev), id_cita, fmt(f_cita) if f_cita else "-",
                                      pac, doc, accion, actor, estado))
            n += 1
        self.vacio.config(text="" if n else "No hay registros para mostrar.")


# =====================================================================
def main():
    try:
        servicio = ServicioCitas(Repositorio())     # abre la conexión a SQL Server
    except Exception as e:
        raiz = tk.Tk()
        raiz.withdraw()
        messagebox.showerror(
            "No se pudo conectar a la base de datos",
            f"Revisa que SQL Server esté encendido y que ya ejecutaste schema.sql y seed.py.\n\n{e}")
        return
    App(servicio).mainloop()


if __name__ == "__main__":
    main()