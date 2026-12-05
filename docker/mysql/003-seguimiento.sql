
CREATE TABLE IF NOT EXISTS padron_seguimiento (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	codigo VARCHAR(10) NOT NULL, 
	dni VARCHAR(15) NOT NULL, 
	nombres VARCHAR(100) NOT NULL, 
	apellidos VARCHAR(180) NOT NULL, 
	correo VARCHAR(150) NOT NULL, 
	estado VARCHAR(2) NOT NULL, 
	programa VARCHAR(255) NOT NULL, 
	actualizado DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (codigo)
)

;


CREATE TABLE IF NOT EXISTS importacion_seguimiento (
	id VARCHAR(64) NOT NULL, 
	autor INTEGER NOT NULL, 
	filas TEXT NOT NULL, 
	creado DATETIME NOT NULL, 
	aplicado BOOL NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(autor) REFERENCES usuarios (id_usuario)
)

;


CREATE TABLE IF NOT EXISTS formacion_seguimiento (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	id_usuario INTEGER NOT NULL, 
	tipo VARCHAR(30) NOT NULL, 
	nombre VARCHAR(255) NOT NULL, 
	institucion VARCHAR(200) NOT NULL, 
	horas INTEGER NOT NULL, 
	fecha DATE NOT NULL, 
	enlace VARCHAR(500), 
	revision VARCHAR(20) NOT NULL, 
	actualizado DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(id_usuario) REFERENCES usuarios (id_usuario)
)

;


CREATE TABLE IF NOT EXISTS control_seguimiento (
	id_usuario INTEGER NOT NULL, 
	confirmado DATETIME NOT NULL, 
	PRIMARY KEY (id_usuario), 
	FOREIGN KEY(id_usuario) REFERENCES usuarios (id_usuario)
)

;


CREATE TABLE IF NOT EXISTS aviso_comunidad (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	titulo VARCHAR(180) NOT NULL, 
	contenido TEXT NOT NULL, 
	destinatario VARCHAR(20) NOT NULL, 
	enlace VARCHAR(500), 
	imagen VARCHAR(500), 
	vence DATE, 
	activo BOOL NOT NULL, 
	creado DATETIME NOT NULL, 
	autor INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(autor) REFERENCES usuarios (id_usuario)
)

;


CREATE TABLE IF NOT EXISTS auditoria_seguimiento (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	autor INTEGER NOT NULL, 
	accion VARCHAR(200) NOT NULL, 
	fecha DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(autor) REFERENCES usuarios (id_usuario)
)

;