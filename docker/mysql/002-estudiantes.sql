CREATE TABLE IF NOT EXISTS estudiantes (
 id_estudiante INT AUTO_INCREMENT PRIMARY KEY,
 id_usuario INT NOT NULL UNIQUE,
 codigo_universitario VARCHAR(10) NOT NULL UNIQUE,
 nombres VARCHAR(100) NOT NULL,
 apellidos VARCHAR(180) NOT NULL,
 programa VARCHAR(255),
 curricula VARCHAR(50),
 FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);
INSERT INTO roles (nombre, descripcion)
SELECT 'estudiante', 'Estudiante AL validado con UNDAC'
WHERE NOT EXISTS (SELECT 1 FROM roles WHERE nombre = 'estudiante');
