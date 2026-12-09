-- Gestor de citas hospitalario - Esquema para SQL Server
-- Ejecutar completo en SSMS / Azure Data Studio.

IF DB_ID('GestorCitasHospital') IS NULL
    CREATE DATABASE GestorCitasHospital;
GO
USE GestorCitasHospital;
GO

DROP TABLE IF EXISTS Notificacion;
DROP TABLE IF EXISTS Bitacora;
DROP TABLE IF EXISTS Cita;
DROP TABLE IF EXISTS Horario;
DROP TABLE IF EXISTS Doctor;
DROP TABLE IF EXISTS Paciente;
DROP TABLE IF EXISTS Usuario;
GO

CREATE TABLE Usuario (
    id_usuario      INT IDENTITY(1,1) PRIMARY KEY,
    nombre          NVARCHAR(100) NOT NULL,
    correo          NVARCHAR(120) NOT NULL UNIQUE,
    contrasena_hash NVARCHAR(200) NOT NULL,
    rol             VARCHAR(15)   NOT NULL
        CHECK (rol IN ('Paciente','Doctor','Recepcionista','Administrador'))
);

CREATE TABLE Paciente (
    id_usuario INT PRIMARY KEY REFERENCES Usuario(id_usuario),
    curp       CHAR(18)    NOT NULL UNIQUE,
    genero     VARCHAR(15) NOT NULL
);

CREATE TABLE Doctor (
    id_usuario   INT PRIMARY KEY REFERENCES Usuario(id_usuario),
    especialidad VARCHAR(30) NOT NULL
        CHECK (especialidad IN ('Medicina General','Pediatría','Ginecología',
                                'Obstetricia','Neurología','Cardiología','Ortopedia')),
    habilitado   BIT NOT NULL DEFAULT 1
);

-- Cada fila es un bloque concreto (doctor + fecha/hora) que se puede reservar.
CREATE TABLE Horario (
    id_horario  INT IDENTITY(1,1) PRIMARY KEY,
    id_doctor   INT NOT NULL REFERENCES Doctor(id_usuario),
    hora_inicio DATETIME2(0) NOT NULL,
    hora_fin    DATETIME2(0) NOT NULL,
    disponible  BIT NOT NULL DEFAULT 1,
    CONSTRAINT UQ_Horario UNIQUE (id_doctor, hora_inicio),
    CONSTRAINT CK_Horario CHECK (hora_fin > hora_inicio)
);

CREATE TABLE Cita (
    id_cita     INT IDENTITY(1,1) PRIMARY KEY,
    id_paciente INT NOT NULL REFERENCES Paciente(id_usuario),
    id_doctor   INT NOT NULL REFERENCES Doctor(id_usuario),
    id_horario  INT NOT NULL REFERENCES Horario(id_horario),
    fecha       DATETIME2(0) NOT NULL,
    estado      VARCHAR(10) NOT NULL DEFAULT 'Activa'
        CHECK (estado IN ('Activa','Cancelada','Atendida')),
    creada_en   DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()
);

-- Un horario solo puede tener UNA cita activa (las canceladas liberan el horario).
CREATE UNIQUE INDEX UX_Cita_Horario_Activa
    ON Cita(id_horario) WHERE estado = 'Activa';

CREATE TABLE Bitacora (
    id_bitacora INT IDENTITY(1,1) PRIMARY KEY,
    id_usuario  INT NOT NULL REFERENCES Usuario(id_usuario),
    id_cita     INT NULL REFERENCES Cita(id_cita),
    accion      NVARCHAR(200) NOT NULL,
    fecha       DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()
);

-- Avisos para el paciente (p. ej. cuando el doctor cancela su cita).
CREATE TABLE Notificacion (
    id_notificacion INT IDENTITY(1,1) PRIMARY KEY,
    id_paciente     INT NOT NULL REFERENCES Paciente(id_usuario),
    id_cita         INT NULL REFERENCES Cita(id_cita),
    mensaje         NVARCHAR(300) NOT NULL,
    fecha           DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
    leida           BIT NOT NULL DEFAULT 0
);
GO
