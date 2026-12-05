CREATE TABLE roles (
    id_rol 		INT AUTO_INCREMENT PRIMARY KEY,
    nombre 		VARCHAR(50) NOT NULL UNIQUE,
    descripcion VARCHAR(255)
);

-- ------------------------------------------------------------
-- 2. PERSONAL  (staff del sistema, solo datos personales)
-- ------------------------------------------------------------
CREATE TABLE personal (
    id_personal INT AUTO_INCREMENT PRIMARY KEY,
    nombres VARCHAR(100) NOT NULL,
    apellido_paterno VARCHAR(100) NOT NULL,
    apellido_materno VARCHAR(100),
    correo VARCHAR(150),
    telefono VARCHAR(30),
    estado ENUM('activo', 'inactivo') DEFAULT 'activo'
);

-- ============================================================
-- 3 FACULTADES
-- ============================================================
CREATE TABLE facultades (
    id_facultad INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(200) NOT NULL UNIQUE,
    codigo VARCHAR(10) UNIQUE,  -- FACULTAD_ID: 0,1,2,3,4,5,6,7,8,9,10,TODO
    estado ENUM('activo', 'inactivo') DEFAULT 'activo'
);
-- ============================================================
-- 4 PROGRAMAS DE ESTUDIO
-- ============================================================
CREATE TABLE programas_estudio (
    id_programa INT AUTO_INCREMENT PRIMARY KEY,
    id_facultad INT NOT NULL,
    nombre VARCHAR(200) NOT NULL,
    codigo VARCHAR(20) UNIQUE,  -- ID_ESC: 4SI, 4CI, etc.
    estado ENUM('activo', 'inactivo') DEFAULT 'activo',
    CONSTRAINT fk_programa_facultad FOREIGN KEY (id_facultad) REFERENCES facultades(id_facultad)
);

-- ===========================================================
-- 5 PLANES DE ESTUDIO/CURRICULAS
-- ============================================================
CREATE TABLE curriculas (
    id_curricula INT AUTO_INCREMENT PRIMARY KEY,
    id_programa INT NOT NULL,
    nombre VARCHAR(50) NOT NULL,      -- '17A4SI', '13A4SI', '26A4SI'
    anio_inicio YEAR NOT NULL,
    anio_fin YEAR NULL,               -- NULL = vigente
    estado ENUM('activo', 'inactivo') DEFAULT 'activo',
    CONSTRAINT fk_curricula_programa FOREIGN KEY (id_programa) REFERENCES programas_estudio(id_programa)
);

-- ============================================================
-- 6. EGRESADOS (usando las nuevas relaciones)
-- ============================================================
CREATE TABLE egresados (
    id_egresado INT AUTO_INCREMENT PRIMARY KEY,
    
    -- Datos personales
    codigo_universitario VARCHAR(10) NULL UNIQUE,
    dni VARCHAR(15) NOT NULL UNIQUE,
    apellido_paterno VARCHAR(80) NOT NULL,
    apellido_materno VARCHAR(80),
    nombres VARCHAR(100) NOT NULL,
    genero CHAR(1) CHECK (genero IN ('M', 'F')),
    fecha_nacimiento DATE,
    
    -- Contacto
    correo_institucional VARCHAR(150),
    correo_personal VARCHAR(150),
    telefono VARCHAR(20),
    domicilio VARCHAR(255),
    distrito VARCHAR(100),
    provincia VARCHAR(100),
    region VARCHAR(100),
    pais VARCHAR(80) NOT NULL DEFAULT 'Perú',
    
    -- Redes sociales
    linkedin VARCHAR(255),
    facebook VARCHAR(255),
    tiktok VARCHAR(100),
    foto VARCHAR(500),
    
    -- Relaciones con datos reales de las tablas que depende
    id_curricula INT NOT NULL,
    
    -- Datos académicos
    anio_ingreso YEAR, -- Solo necesitará el año
    periodo VARCHAR(20),
    anio_egreso YEAR, -- Solo necesitará el año
    
    -- Grados y títulos
    es_bachiller TINYINT(1) NOT NULL DEFAULT 0,
    es_titulado TINYINT(1) NOT NULL DEFAULT 0,
    tiene_maestria TINYINT(1) NOT NULL DEFAULT 0,
    tiene_doctorado TINYINT(1) NOT NULL DEFAULT 0,
    tiene_phd TINYINT(1) NOT NULL DEFAULT 0,
    nivel_maximo ENUM('egresado','bachiller','titulado','maestria','doctorado','phd') NOT NULL DEFAULT 'egresado',
    
    -- Perfil profesional
    titulo_cv VARCHAR(150) NULL,
    perfil_profesional TEXT NULL,
    
    -- Control
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    -- Relacion
    CONSTRAINT fk_egresado_curricula FOREIGN KEY (id_curricula) REFERENCES curriculas(id_curricula)
);

-- ============================================================
-- 7. USUARIOS (REFACTORIZADO)
-- ============================================================
CREATE TABLE usuarios (
    id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    correo VARCHAR(150) NOT NULL UNIQUE,
    contrasena_hash VARCHAR(255) NOT NULL,

    id_egresado INT NULL,
    id_personal INT NULL,

    ultimo_acceso DATETIME NULL,
    estado ENUM('activo', 'inactivo') DEFAULT 'activo',
    
    -- Recuperación de contraseña
    token_recuperacion VARCHAR(255) NULL,
	token_expiracion DATETIME NULL,
	ultimo_cambio_password DATETIME NULL,

    FOREIGN KEY (id_egresado) REFERENCES egresados(id_egresado),
    FOREIGN KEY (id_personal) REFERENCES personal(id_personal)
);

-- ============================================================
-- 8. USUARIO ROLES (Para inicio de sesión en el login)
-- ============================================================
CREATE TABLE usuario_roles (
    id_usuario_rol INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT NOT NULL,
    id_rol INT NOT NULL,
    UNIQUE (id_usuario, id_rol),

    CONSTRAINT fk_uroles_usuarios FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario) ON DELETE CASCADE,
    CONSTRAINT fk_uroles_roles FOREIGN KEY (id_rol) REFERENCES roles(id_rol)
);

-- ============================================================
-- 9. ASIGNACIONES DE PERSONAL (Relaciona al personal con sus roles y ámbito de trabajo)
-- ============================================================
CREATE TABLE asignaciones_personal (
    id_asignacion   INT AUTO_INCREMENT PRIMARY KEY,
    id_personal     INT NOT NULL,
    id_rol          INT NOT NULL,
    id_programa     INT NULL,  -- Solo si el rol está asociado a un programa
    id_facultad     INT NULL,  -- Solo si el rol está asociado a una facultad
    fecha_inicio    DATE NOT NULL,
    fecha_fin       DATE NULL,
    estado 			ENUM('activo', 'inactivo') DEFAULT 'activo',
    
    CONSTRAINT fk_asignacion_personal FOREIGN KEY (id_personal) REFERENCES personal(id_personal) ON DELETE CASCADE,
    CONSTRAINT fk_asignacion_rol FOREIGN KEY (id_rol) REFERENCES roles(id_rol),
    CONSTRAINT fk_asignacion_programa FOREIGN KEY (id_programa) REFERENCES programas_estudio(id_programa),
    CONSTRAINT fk_asignacion_facultad FOREIGN KEY (id_facultad) REFERENCES facultades(id_facultad)
);

-- ------------------------------------------------------------
-- 10. EMPRESAS
-- ------------------------------------------------------------
CREATE TABLE sectores (
    id_sector   INT AUTO_INCREMENT PRIMARY KEY,
    nombre      VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE empresas (
    id_empresa       INT AUTO_INCREMENT PRIMARY KEY,
    ruc              CHAR(11)     	UNIQUE,
    razon_social     VARCHAR(200)	NOT NULL,
    nombre_comercial VARCHAR(200),
    id_sector        INT          	NOT NULL,	-- Reemplaza a VARCHAR sector
    tipo_empresa     VARCHAR(80),				-- SAC, SA, SRL, EIRL, etc.
    direccion        VARCHAR(255),
    distrito         VARCHAR(100),
    provincia        VARCHAR(100),
    region           VARCHAR(100),
    pais             VARCHAR(80)	NOT NULL DEFAULT 'Perú',
    telefono         VARCHAR(20),
    sitio_web        VARCHAR(255),
    estado           ENUM('activa','pendiente') NOT NULL DEFAULT 'activa',
    sugerido_por     INT          	NULL,
    CONSTRAINT fk_empresa_sector FOREIGN KEY (id_sector) REFERENCES sectores(id_sector) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_empresa_egresado FOREIGN KEY (sugerido_por) REFERENCES egresados(id_egresado) ON DELETE SET NULL
);

-- ------------------------------------------------------------
-- 11. EMPLEOS
-- ------------------------------------------------------------
CREATE TABLE empleos (
    id_empleo       INT AUTO_INCREMENT PRIMARY KEY,
    id_egresado     INT          NOT NULL,
    id_empresa      INT          NOT NULL,
    cargo           VARCHAR(150) NOT NULL,
    tipo_contrato   VARCHAR(80),
    funciones 		TEXT NULL,
    fecha_inicio    DATE         NOT NULL,
    fecha_fin       DATE,
    es_actual       TINYINT(1)   NOT NULL DEFAULT 0,
    CONSTRAINT fk_empleo_egresado FOREIGN KEY (id_egresado)   REFERENCES egresados(id_egresado),
    CONSTRAINT fk_empleo_empresa  FOREIGN KEY (id_empresa)    REFERENCES empresas(id_empresa)
);
-- ------------------------------------------------------------
-- 12. FORMACIÓN PROFESIONAL
-- ------------------------------------------------------------
CREATE TABLE trayectoria_academica (
    id_trayectoria  INT AUTO_INCREMENT PRIMARY KEY,
    id_egresado     INT          NOT NULL,
    tipo            ENUM('bachiller','titulado','maestria','doctorado','phd') NOT NULL,
    grado_titulo 	VARCHAR(300) NOT NULL,
    institucion     VARCHAR(200) NOT NULL DEFAULT 'Universidad Nacional Daniel Alcides Carrión',
    fecha_obtencion DATE NOT NULL,
    fuente 			VARCHAR(50) NOT NULL DEFAULT 'SUNEDU',
    CONSTRAINT fk_tray_egresado FOREIGN KEY (id_egresado) REFERENCES egresados(id_egresado)
);

DELIMITER //

CREATE TRIGGER actualizar_nivel_egresado 
AFTER INSERT ON trayectoria_academica
FOR EACH ROW
BEGIN
    UPDATE egresados 
    SET 
        es_bachiller   = IF(NEW.tipo IN ('bachiller','titulado','maestria','doctorado','phd'), 1, es_bachiller),
        es_titulado    = IF(NEW.tipo IN ('titulado','maestria','doctorado','phd'), 1, es_titulado),
        tiene_maestria = IF(NEW.tipo IN ('maestria','doctorado','phd'), 1, tiene_maestria),
        tiene_doctorado= IF(NEW.tipo IN ('doctorado','phd'), 1, tiene_doctorado),
        tiene_phd      = IF(NEW.tipo = 'phd', 1, tiene_phd),
        
        nivel_maximo = CASE 
            WHEN NEW.tipo = 'phd' THEN 'phd'
            WHEN NEW.tipo = 'doctorado' AND nivel_maximo != 'phd' THEN 'doctorado'
            WHEN NEW.tipo = 'maestria'  AND nivel_maximo NOT IN ('doctorado', 'phd') THEN 'maestria'
            WHEN NEW.tipo = 'titulado'  AND nivel_maximo NOT IN ('maestria', 'doctorado', 'phd') THEN 'titulado'
            WHEN NEW.tipo = 'bachiller' AND nivel_maximo = 'egresado' THEN 'bachiller'
            ELSE nivel_maximo
        END
    WHERE id_egresado = NEW.id_egresado;
END//

DELIMITER ;

-- ------------------------------------------------------------
-- 13. CERTIFICADOS Y ESPECIALIZACIONES
-- ------------------------------------------------------------
CREATE TABLE certificados (
    id_certificado      INT AUTO_INCREMENT PRIMARY KEY,
    id_egresado         INT          NOT NULL,
    nombre              VARCHAR(255) NOT NULL,
    institucion_emisora VARCHAR(200) NOT NULL,
    tipo                ENUM('externo','interno') NOT NULL DEFAULT 'externo',
    categoria           ENUM('curso','capacitacion','diplomado','idioma','otro') NOT NULL DEFAULT 'curso',
    nivel_idioma        ENUM('basico','intermedio','avanzado') NULL,
    fecha_emision       DATE,
    url_credencial      VARCHAR(500),
    ruta_archivo        VARCHAR(500) NULL,
    CONSTRAINT fk_cert_egresado FOREIGN KEY (id_egresado) REFERENCES egresados(id_egresado)
);

-- ------------------------------------------------------------
-- 14. OFERTAS LABORALES
-- ------------------------------------------------------------
CREATE TABLE ofertas_laborales (
    id_oferta         INT AUTO_INCREMENT PRIMARY KEY,
    id_creado_por     INT,
    id_empresa        INT          NULL,
    titulo            VARCHAR(255) NOT NULL,
    empresa           VARCHAR(200),
    telefono          VARCHAR(20)  NULL,
    descripcion       TEXT,
    requisitos        TEXT,
    modalidad         VARCHAR(80),
    tipo_oferta       VARCHAR(80)  NULL,
    jornada           VARCHAR(80)  NULL,
    remuneracion      VARCHAR(100) NULL,
    funciones         TEXT         NULL,
    ubicacion         VARCHAR(150),
    ruta_imagen       VARCHAR(500) NULL,
    url_original      TEXT		   NULL,
    fuente            ENUM('manual','automatico') NOT NULL DEFAULT 'manual',
    fecha_publicacion DATE         NOT NULL DEFAULT (CURRENT_DATE),
    fecha_vencimiento DATE         NOT NULL,
    activa            TINYINT(1)   NOT NULL DEFAULT 1,
    CONSTRAINT fk_oferta_personal FOREIGN KEY (id_creado_por) REFERENCES personal(id_personal),
    CONSTRAINT fk_oferta_empresa  FOREIGN KEY (id_empresa)    REFERENCES empresas(id_empresa)
);

-- ============================================================
-- 15. CREACIÓN DE ENCUESTAS
-- ============================================================
CREATE TABLE encuestas (
    id_encuesta INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(200) NOT NULL,
    descripcion TEXT,
    anio YEAR NOT NULL,
    estado ENUM('borrador', 'publicada', 'cerrada') NOT NULL DEFAULT 'borrador',
    fecha_inicio DATE,
    fecha_fin DATE
);

CREATE TABLE preguntas (
    id_pregunta INT AUTO_INCREMENT PRIMARY KEY,
    id_encuesta INT NOT NULL,
    texto TEXT NOT NULL,
    tipo ENUM('texto', 'numero', 'si_no', 'opcion_unica', 'opcion_multiple') NOT NULL,
    orden INT NOT NULL,
    obligatoria TINYINT(1) NOT NULL DEFAULT 0,
    FOREIGN KEY (id_encuesta) REFERENCES encuestas(id_encuesta) ON DELETE CASCADE
);

CREATE TABLE opciones (
    id_opcion INT AUTO_INCREMENT PRIMARY KEY,
    id_pregunta INT NOT NULL,
    texto VARCHAR(255) NOT NULL,
    orden INT NOT NULL,
    FOREIGN KEY (id_pregunta) REFERENCES preguntas(id_pregunta) ON DELETE CASCADE
);

CREATE TABLE respuestas (
    id_respuesta INT AUTO_INCREMENT PRIMARY KEY,
    id_encuesta INT NOT NULL,
    id_egresado INT NULL,
    id_pregunta INT NOT NULL,
    id_opcion INT NULL,              -- Para opcion_unica
    respuesta_texto TEXT NULL,       -- Para texto
    respuesta_numero DECIMAL(10,2) NULL,  -- Para numero
    respuesta_booleana TINYINT(1) NULL,   -- Para si_no
    fecha_respuesta DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (id_encuesta) REFERENCES encuestas(id_encuesta),
    FOREIGN KEY (id_pregunta) REFERENCES preguntas(id_pregunta),
    FOREIGN KEY (id_opcion) REFERENCES opciones(id_opcion),
    FOREIGN KEY (id_egresado) REFERENCES egresados(id_egresado)
);

-- ------------------------------------------------------------
-- 16. HABILIDADES Y APTITUDES
-- ------------------------------------------------------------
CREATE TABLE habilidades (
    id_habilidad INT AUTO_INCREMENT PRIMARY KEY,
    id_egresado  INT NOT NULL,
    nombre       VARCHAR(100) NOT NULL,
    tipo         ENUM('habilidad','interes') NOT NULL DEFAULT 'habilidad',
    CONSTRAINT fk_habilidad_egresado FOREIGN KEY (id_egresado) REFERENCES egresados(id_egresado)
);

-- =============================================================
-- DATOS BASE: actualizados para los roles segun reglamento
-- =============================================================
INSERT INTO roles (nombre, descripcion) VALUES
	('administrador', 'Administra el sistema'),
	('utsag', 'Gestiona el seguimiento institucional de egresados'),
	('coordinador', 'Coordina el seguimiento en una facultad'),
	('docente_responsable', 'Responsable del seguimiento de un programa'),
	('egresado', 'Usuario egresado');
