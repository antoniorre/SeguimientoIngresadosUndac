# app/auth/forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Optional, ValidationError, Regexp

def password_bytes(form, field):
    if len(field.data.encode('utf-8')) > 72:
        raise ValidationError('La contraseña no puede superar 72 bytes.')


class LoginForm(FlaskForm):
    identificador = StringField('Correo institucional o usuario', validators=[DataRequired(), Length(max=150)])
    contrasena = PasswordField('Contraseña', validators=[DataRequired(), password_bytes])
    submit     = SubmitField('Ingresar')

class PersonalLoginForm(LoginForm):
    rol = SelectField("Rol del personal", validators=[DataRequired()])
    identificador = StringField('Correo del personal', validators=[DataRequired(), Email()])

class VerificarForm(FlaskForm):
    codigo_universitario = StringField('Código universitario', validators=[DataRequired(), Regexp(r'^[0-9]{10}$', message='El código debe tener exactamente 10 dígitos')])
    dni                  = StringField('DNI', validators=[DataRequired(), Length(min=8, max=15)])
    submit               = SubmitField('Verificar')

class CompletarRegistroForm(FlaskForm):
    correo     = StringField('Correo', validators=[DataRequired(), Email()])
    contrasena = PasswordField('Contraseña', validators=[DataRequired(), Length(min=12, message='Mínimo 12 caracteres'), password_bytes])
    confirmar  = PasswordField('Confirmar contraseña', validators=[DataRequired(), EqualTo('contrasena', message='Las contraseñas no coinciden')])
    submit     = SubmitField('Crear cuenta')

class CambiarContrasenaForm(FlaskForm):
    contrasena_actual = PasswordField('Contraseña actual', validators=[DataRequired(), password_bytes])
    nueva             = PasswordField('Nueva contraseña', validators=[DataRequired(), Length(min=12), password_bytes])
    confirmar         = PasswordField('Confirmar nueva contraseña', validators=[DataRequired(), EqualTo('nueva', message='Las contraseñas no coinciden')])
    submit            = SubmitField('Actualizar contraseña')