from flask import Flask, render_template, request, redirect, url_for, session, jsonify , current_app

from mysql.connector import Error
import base64
import mysql.connector
from datetime import date

app = Flask(__name__)
app.secret_key="tu_puta_madre"




@app.context_processor
def inject_user():
    """Inyecta nombre y estatus del usuario en todas las plantillas."""
    return {
        'nombre': session.get('nombre'),
        'estatus': session.get('estatus'),
        'usuario_email': session.get('usuario')
    }

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',      
    'password': '',      
    'database': 'Proyecto_db'
}
def inciar_conexion():
    return mysql.connector.connect(**DB_CONFIG)
def confirmar_contra():
    password=request.form['contraseña']
    passverification=request.form['confirmar_contraseña']
    if password==passverification:
        return True
    else:
        return False
    
@app.route('/limitar_usuario', methods=['POST'])
def limitar_usuario():
    if 'usuario' in session:
        return '', 204
    else:
        return redirect(url_for('ver_animales', mostrar_notif=1))

@app.route('/limitar_usuario2', methods=['POST'])
def limitar_usuario2():
    if 'usuario' in session:
        return '', 204
    else:
        return redirect(url_for('rescate', mostrar_notif=1))
#primera pagina que se inicia
@app.route("/", methods=["GET", "POST"])
def Proyecto():
    if 'usuario' in session and session.get('estatus') == 'admin':
        return render_template('admin.html')
    else:
        return render_template("index.html")

def confirmar_contra(password, passverification):
    return password == passverification

@app.route('/registrarse', methods=['POST'])
def guardar():
    valor = "usuario"
    nombre = request.form['nombre']
    email = request.form['email']
    telefono = request.form['telefono']
    contraseña = request.form['contraseña']
    confirmar_contraseña = request.form['confirmar_contraseña']

    if '@' not in email:
        return render_template('register.html', mensaje='⚠️ El correo debe contener un símbolo @ válido.')

    if not confirmar_contra(contraseña, confirmar_contraseña):
        return render_template('register.html', mensaje='⚠️ Las contraseñas no coinciden.')

    conexion = inciar_conexion()
    cursor = conexion.cursor()
    cursor.execute('SELECT id FROM usuarios WHERE email = %s', (email,))
    existente = cursor.fetchone()

    if existente:
        cursor.close()
        conexion.close()
        return render_template('register.html', mensaje='⚠️ Este correo ya está registrado. Intenta con otro.')

    cursor.execute(
        'INSERT INTO usuarios (nombre, email, contraseña, telefono, estatus) VALUES (%s, %s, %s, %s, %s)',
        (nombre, email, contraseña, telefono, valor)
    )
    conexion.commit()
    cursor.close()
    conexion.close()

    return redirect('/login')
    
#inicio de sesion
@app.route('/iniciar_sesion', methods=['POST'])
def iniciar_sesion():
    email = request.form['email']
    contraseña = request.form['contraseña']

    conexion = inciar_conexion()
    cursor = conexion.cursor()
    cursor.execute(
        'SELECT nombre, contraseña, estatus, id, telefono FROM usuarios WHERE email = %s',
        (email,)
    )
    resultado = cursor.fetchone()

    cursor.close()
    conexion.close()

    if resultado:
        nombre_usuario = resultado[0]
        contraseña_guardada = resultado[1]
        estatus = resultado[2]
        user_id = resultado[3]  
        telefono=resultado[4]
        if contraseña == contraseña_guardada:
            session['id'] = user_id 
            session['usuario'] = email  
            session['nombre'] = nombre_usuario
            session['estatus'] = estatus
            session['telefono'] = telefono

            if estatus == "usuario":
                return redirect('/index')
            elif estatus == "admin":
                return redirect('/admin')
            else:
                return "Estatus desconocido. Contacta al administrador."
        else:
            return "⚠️ Contraseña incorrecta. Intenta nuevamente."
    else:
        return "Usuario no encontrado. Verifica tu correo electrónico."


#cerrar sesion
@app.route('/Cerrar_sesion')
def Cerrar_sesion():
    session.clear()
    return redirect('/')

############################################################


# 🐾 Guardar animal
@app.route('/guardar', methods=['POST'])
def guardar_animal():
    nombre = request.form['nombre']
    especie = request.form['especie']
    sexo = request.form['sexo']
    estado_salud = request.form['estado_salud']
    fecha_rescate = request.form['fecha_rescate']
    ubicacion_actual = request.form['ubicacion_actual']
    estado = request.form['estado']
    descripcion = request.form['descripcion']

    # 🖼 Obtener imagen
    foto = request.files['foto']
    foto_blob = foto.read() if foto else None

    conexion = inciar_conexion()
    cursor = conexion.cursor()
    sql = """INSERT INTO animales 
             (nombre, especie, sexo, estado_salud, fecha_rescate, ubicacion_actual, estado, foto_blob, descripcion)
             VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""
    valores = (nombre, especie, sexo, estado_salud, fecha_rescate, ubicacion_actual, estado, foto_blob, descripcion)
    cursor.execute(sql, valores)
    conexion.commit()
    cursor.close()
    conexion.close()

    return redirect('/animales')


# 🐾 Mostrar animales
@app.route('/animales')
def mostrar_animales():
    conexion = inciar_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT id_animal, nombre, especie, sexo, estado_salud, estado, descripcion, foto_blob FROM animales")
    animales = cursor.fetchall()
    cursor.close()
    conexion.close()

    # Convertir los bytes en base64
    for animal in animales:
        if animal['foto_blob']:
            animal['foto_blob'] = base64.b64encode(animal['foto_blob']).decode('utf-8')
        else:
            animal['foto_blob'] = None

    return render_template('ver_animales.html', animales=animales)


# 👤 Panel admin
@app.route('/admin')
def admin_panel():
    if 'usuario' in session and session.get('estatus') == 'admin':
        return render_template('admin.html')
    else:
        return redirect('/')


# 📦 API de animales
@app.route('/api/animales')
def api_animales():
    conexion = inciar_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT id_animal, nombre, especie, sexo, estado_salud, estado, descripcion, foto_blob FROM animales")

    animales = []
    for fila in cursor.fetchall():
        foto = base64.b64encode(fila['foto_blob']).decode('utf-8') if fila['foto_blob'] else None
        animales.append({
            'id_animal': fila['id_animal'],
            'nombre': fila['nombre'],
            'especie': fila['especie'],
            'sexo': fila['sexo'],
            'estado_salud': fila['estado_salud'],
            'estado': fila['estado'],
            'descripcion': fila['descripcion'],
            'foto_blob': f"data:image/jpeg;base64,{foto}" if foto else None
        })

    cursor.close()
    conexion.close()
    return jsonify(animales)


# 🐶 Formulario de adopción
@app.route('/adoptar/<int:id_animal>', methods=['GET', 'POST'])
def adoptar_animal(id_animal):
    conexion = inciar_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT * FROM animales WHERE id_animal = %s", (id_animal,))
    animal = cursor.fetchone()

    # 🖼 Convertir imagen a base64
    if animal and animal['foto_blob']:
        animal['foto_base64'] = base64.b64encode(animal['foto_blob']).decode('utf-8')
    else:
        animal['foto_base64'] = None

    # ⚠️ Si el animal ya está adoptado, no se permite adoptar
    if animal and animal['estado'].lower() == 'adoptado':
        cursor.close()
        conexion.close()
        return render_template('form_adopcion.html', animal=animal, adoptado=True, date=date)

    if request.method == 'POST':
        nombre = request.form['nombre']
        telefono = request.form['telefono']
        correo = request.form['correo']
        direccion = request.form['direccion']
        fecha_solicitud = request.form['fecha_solicitud']

        # Guardar adoptante
        cursor.execute("""
            INSERT INTO adoptantes (nombre, telefono, correo, direccion, fecha_solicitud)
            VALUES (%s, %s, %s, %s, %s)
        """, (nombre, telefono, correo, direccion, fecha_solicitud))
        conexion.commit()

        # Actualizar estado del animal a "Adoptado"
        cursor.execute("UPDATE animales SET estado = 'Adoptado' WHERE id_animal = %s", (id_animal,))
        conexion.commit()

        cursor.close()
        conexion.close()
        return redirect('/animales')

    cursor.close()
    conexion.close()
    return render_template('form_adopcion.html', animal=animal, adoptado=False, date=date)





###################################################################################
@app.route('/api/usuarios_ver')
def usuarios_ver():
    conexion = inciar_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT id, nombre,email, contraseña, telefono, estatus FROM usuarios")

    usuarios = []
    for fila in cursor.fetchall():
        usuarios.append({
            'id': fila['id'],
            'nombre': fila['nombre'],
            'email': fila['email'],
            'contraseña': fila['contraseña'],
            'telefono': fila['telefono'],
            'estatus': fila['estatus']
        })

    cursor.close()
    conexion.close()
    return jsonify(usuarios)

@app.route('/api/animales_ver')
def animales_ver():
    conexion = inciar_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT id_animal, nombre,especie, sexo, estado_salud, fecha_rescate,ubicacion_actual,estado,descripcion FROM animales")

    animaless = []
    for fila in cursor.fetchall():
        animaless.append({
            'id_animal': fila['id_animal'],
            'nombre': fila['nombre'],
            'especie': fila['especie'],
            'sexo': fila['sexo'],
            'estado_salud': fila['estado_salud'],
            'fecha_rescate': fila['fecha_rescate'],
            'ubicacion_actual': fila['ubicacion_actual'],
            'estado': fila['estado'],
            'descripcion': fila['descripcion']
        })

    cursor.close()
    conexion.close()
    return jsonify(animaless)

@app.route('/api/rescates_ver')
def rescates_ver():
    conexion = inciar_conexion()  # Asegúrate de que el nombre de la función esté bien escrito
    cursor = conexion.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT 
            id_reporte,
            nombre_reportante,
            telefono_reportante,
            email_reportante,
            id_usuario,
            descripcion,
            ubicacion_visto,
            fecha_reporte
        FROM reportes_rescate
    """)

    reportes = []
    for fila in cursor.fetchall():
        reportes.append({
            'id_reporte': fila['id_reporte'],
            'nombre_reportante': fila['nombre_reportante'],
            'telefono_reportante': fila['telefono_reportante'],
            'email_reportante': fila['email_reportante'],
            'id_usuario': fila['id_usuario'],
            'descripcion': fila['descripcion'],
            'ubicacion_visto': fila['ubicacion_visto'],
            'fecha_reporte': fila['fecha_reporte']
        })

    cursor.close()
    conexion.close()
    return jsonify(reportes)

#################################################################################
# 🌍 PÁGINA PRINCIPAL
@app.route('/rescate')
def ver_rescate():
    return render_template('/rescate.html')

# 📩 GUARDAR REPORTE
@app.route('/guardar_reporte', methods=['POST'])
def guardar_reporte():
    nombre_reportante = session.get('nombre')
    telefono_reportante = session.get('telefono')
    email_reportante = session.get('usuario')
    descripcion = request.form.get('descripcion')
    ubicacion_visto = request.form.get('ubicacion_visto')
    foto = request.files.get('foto_animal')
    foto_data = foto.read() if foto else None

    conexion = inciar_conexion()
    cursor = conexion.cursor()
    sql = """
        INSERT INTO reportes_rescate 
        (nombre_reportante, telefono_reportante, email_reportante, descripcion, ubicacion_visto, foto_animal)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    cursor.execute(sql, (nombre_reportante, telefono_reportante, email_reportante, descripcion, ubicacion_visto, foto_data))
    conexion.commit()
    cursor.close()
    conexion.close()
    return redirect('/rescate')

# 📜 API - TODOS LOS REPORTES
@app.route('/api/reportes_rescate')
def api_reportes_rescate():
    conexion = inciar_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("""
        SELECT id_reporte, nombre_reportante, telefono_reportante, email_reportante,
               descripcion, ubicacion_visto, fecha_reporte, foto_animal
        FROM reportes_rescate
        ORDER BY fecha_reporte DESC
    """)
    reportes = cursor.fetchall()
    cursor.close()
    conexion.close()

    for r in reportes:
        if r['foto_animal']:
            r['foto_blob'] = "data:image/jpeg;base64," + base64.b64encode(r['foto_animal']).decode('utf-8')
        else:
            r['foto_blob'] = None
        del r['foto_animal']

    return jsonify(reportes)

# ✅ Verificar sesión
@app.route('/verificar_sesion')
def verificar_sesion():
    if 'usuario' in session:
        return jsonify({"sesion_activa": True})
    return jsonify({"sesion_activa": False})

# ✅ Mis reportes
@app.route('/mis_reportes')
def mis_reportes():
    if 'usuario' not in session:
        return redirect('/login')
    return render_template('mis_reportes.html')

# ✅ API de mis reportes
@app.route('/api/mis_reportes')
def api_mis_reportes():
    if 'usuario' not in session:
        return jsonify([])
    usuario = session['usuario']
    conexion = inciar_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("""
        SELECT id_reporte, nombre_reportante, telefono_reportante, email_reportante,
               descripcion, ubicacion_visto, fecha_reporte, foto_animal
        FROM reportes_rescate
        WHERE email_reportante = %s
        ORDER BY fecha_reporte DESC
    """, (usuario,))
    reportes = cursor.fetchall()
    cursor.close()
    conexion.close()

    for r in reportes:
        if r['foto_animal']:
            r['foto_blob'] = "data:image/jpeg;base64," + base64.b64encode(r['foto_animal']).decode('utf-8')
        else:
            r['foto_blob'] = None
        del r['foto_animal']

    return jsonify(reportes)

# ✅ Eliminar reporte
@app.route('/eliminar_reporte/<int:id>', methods=['POST'])
def eliminar_reporte(id):
    if 'usuario' not in session:
        return jsonify({"error": "no autorizado"}), 403

    conexion = inciar_conexion()
    cursor = conexion.cursor()
    cursor.execute("DELETE FROM reportes_rescate WHERE id_reporte=%s AND email_reportante=%s",
                   (id, session['usuario']))
    conexion.commit()
    cursor.close()
    conexion.close()
    return jsonify({"ok": True})
# ✅ Editar reporte
@app.route('/editar_reporte', methods=['POST'])
def editar_reporte():
    if 'usuario' not in session:
        return jsonify({"error": "no autorizado"}), 403

    id_reporte = request.form.get('id_reporte')
    ubicacion = request.form.get('ubicacion_visto')
    descripcion = request.form.get('descripcion')
    foto = request.files.get('foto_animal')

    conexion = inciar_conexion()
    cursor = conexion.cursor()

    if foto and foto.filename:
        foto_data = foto.read()
        cursor.execute("""
            UPDATE reportes_rescate
            SET ubicacion_visto=%s, descripcion=%s, foto_animal=%s
            WHERE id_reporte=%s AND email_reportante=%s
        """, (ubicacion, descripcion, foto_data, id_reporte, session['usuario']))
    else:
        cursor.execute("""
            UPDATE reportes_rescate
            SET ubicacion_visto=%s, descripcion=%s
            WHERE id_reporte=%s AND email_reportante=%s
        """, (ubicacion, descripcion, id_reporte, session['usuario']))

    conexion.commit()
    cursor.close()
    conexion.close()
    return jsonify({"ok": True})

#################################################################################

#############################################################################
@app.route('/guardar-animal2', methods=['POST'])
def guardar_animal2():
    nombre = request.form['nombre']
    especie = request.form['especie']
    sexo = request.form['sexo']
    estado_salud = request.form['estado_salud']
    fecha_rescate = request.form['fecha_rescate']
    ubicacion_actual = request.form['ubicacion_actual']
    estado = request.form['estado']
    descripcion = request.form['descripcion']
    foto = request.files['foto']
    foto_blob = foto.read() if foto else None
    conexion = inciar_conexion()
    cursor = conexion.cursor()
    cursor.execute("""
        INSERT INTO animales (nombre, especie, sexo, estado_salud, fecha_rescate, ubicacion_actual, estado, foto_blob, descripcion)
        VALUES (%s, %s, %s, %s, %s, %s, %s,%s, %s)
    """, (nombre, especie, sexo, estado_salud, fecha_rescate, ubicacion_actual, foto_blob, estado, descripcion))
    conexion.commit()
    cursor.close()
    conexion.close()
    return redirect('/admin')

@app.route('/obtener-animal', methods=['POST'])
def obtener_animales():
    conexion = inciar_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("""
        SELECT id_animal, nombre, descripcion, especie, estado_salud, sexo, estado, ubicacion_actual 
        FROM animales 
        WHERE estado = 'En adopcion'
    """)
    animales = cursor.fetchall()
    conexion.close()
    return animales
    

@app.route('/actualizar-animal', methods=['POST'])
def actualizar_animal():
    id = request.form['id']
    nombre = request.form.get('nombre')
    especie = request.form.get('especie')
    sexo = request.form.get('sexo')
    estado_salud = request.form.get('estado_salud')
    fecha_rescate = request.form.get('fecha_rescate')
    ubicacion_actual = request.form.get('ubicacion_actual')
    estado = request.form.get('estado')
    descripcion = request.form.get('descripcion')

    conexion = inciar_conexion()
    cursor = conexion.cursor()

    sql = "UPDATE animales SET "
    valores = []
    campos = []

    if nombre:
        campos.append("nombre=%s")
        valores.append(nombre)
    if especie:
        campos.append("especie=%s")
        valores.append(especie)
    if sexo:
        campos.append("sexo=%s")
        valores.append(sexo)
    if estado_salud:
        campos.append("estado_salud=%s")
        valores.append(estado_salud)
    if fecha_rescate:
        campos.append("fecha_rescate=%s")
        valores.append(fecha_rescate)
    if ubicacion_actual:
        campos.append("ubicacion_actual=%s")
        valores.append(ubicacion_actual)
    if estado:
        campos.append("estado=%s")
        valores.append(estado)
    if descripcion:
        campos.append("descripcion=%s")
        valores.append(descripcion)

    if campos:
        sql += ", ".join(campos) + " WHERE id_animal=%s"
        valores.append(id)
        cursor.execute(sql, valores)

    conexion.commit()
    cursor.close()
    conexion.close()
    return redirect('/admin')


@app.route('/borrar-animal', methods=['POST'])
def borrar_animal():
    id = request.form['id']
    conexion = inciar_conexion()
    cursor = conexion.cursor()
    cursor.execute("DELETE FROM animales WHERE id_animal=%s", (id,))
    conexion.commit()
    cursor.close()
    conexion.close()
    return redirect('/admin')
@app.route('/guardar-usuario', methods=['POST'])
def guardar_usuario():
    nombre = request.form['nombre']
    correo = request.form['correo']
    telefono = request.form['Telefono']
    estatus = request.form['rol']
    contraseña = request.form['Contraseña']
    conexion = inciar_conexion()
    cursor = conexion.cursor()
    cursor.execute("""
        INSERT INTO usuarios (nombre, email, telefono, estatus, contraseña)
        VALUES (%s, %s, %s, %s, %s)
    """, (nombre, correo, telefono, estatus, contraseña))
    conexion.commit()
    cursor.close()
    conexion.close()
    return redirect('/admin')

@app.route('/actualizar-usuario', methods=['POST'])
def actualizar_usuario():
    id = request.form['id']
    nombre = request.form.get('nombre')
    correo = request.form.get('correo')
    telefono = request.form.get('telefono')
    estatus = request.form.get('rol')
    contraseña = request.form.get('contraseña')

    conexion = inciar_conexion()
    cursor = conexion.cursor()

    sql = "UPDATE usuarios SET "
    valores = []
    campos = []

    if nombre:
        campos.append("nombre=%s")
        valores.append(nombre)
    if correo:
        campos.append("email=%s")
        valores.append(correo)
    if telefono:
        campos.append("telefono=%s")
        valores.append(telefono)
    if estatus:
        campos.append("estatus=%s")
        valores.append(estatus)
    if contraseña:
        campos.append("contraseña=%s")
        valores.append(contraseña)

    if campos:
        sql += ", ".join(campos) + " WHERE id=%s"
        valores.append(id)
        cursor.execute(sql, valores)

    conexion.commit()
    cursor.close()
    conexion.close()
    return redirect('/admin')


@app.route('/borrar-usuario', methods=['POST'])
def borrar_usuario():
    id = request.form['id']
    conexion = inciar_conexion()
    cursor = conexion.cursor()
    cursor.execute("DELETE FROM usuarios WHERE id=%s", (id,))
    conexion.commit()
    cursor.close()
    conexion.close()
    return redirect('/admin')

@app.route('/guardar-publicacion', methods=['POST'])
def guardar_publicacion():
    descripcion = request.form['descripcion']
    ubicacion_visto = request.form['ubicacion_visto']

    foto = request.files.get('foto_animal')
    foto_data = foto.read() if foto else None  # convierte a bytes para LONGBLOB

    id_usuario = session.get('id')  
    email_reportante = session.get('usuario') 
    telefono_reportante = session.get('telefono')
    nombre_reportante= session.get('nombre')
    conexion = inciar_conexion()
    cursor = conexion.cursor()
    
    cursor.execute("""
        INSERT INTO reportes_rescate 
        (nombre_reportante, telefono_reportante, email_reportante, id_usuario, descripcion, ubicacion_visto, foto_animal)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (
        nombre_reportante,
        telefono_reportante,
        email_reportante,
        id_usuario,
        descripcion,
        ubicacion_visto,
        foto_data
    ))
    
    conexion.commit()
    cursor.close()
    conexion.close()
    
    return redirect('/admin')


@app.route('/actualizar-publicacion', methods=['POST'])
def actualizar_publicacion():
    # obtener id de forma tolerante
    id_reporte = request.form.get('id_reporte') or request.form.get('id')
    if not id_reporte:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
            return jsonify({'error': 'id_reporte ausente'}), 400
        return redirect('/admin')

    # debug log temporal (opcional, elimina en producción)
    current_app.logger.debug("actualizar_publicacion request.form: %s", dict(request.form))

    # campos editables (sin foto)
    campos = []
    valores = []

    # lista de pares campo_form -> columna_bd
    mapping = [
        ('nombre_reportante', 'nombre_reportante'),
        ('descripcion', 'descripcion'),
        ('ubicacion_visto', 'ubicacion_visto'),
        ('fecha_reporte', 'fecha_reporte'),
        ('id_animal', 'id_animal')
    ]

    for form_key, db_col in mapping:
        if form_key in request.form:
            campos.append(f"{db_col}=%s")
            valores.append(request.form.get(form_key))

    if not campos:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
            return jsonify({'error': 'No se recibieron campos para actualizar'}), 400
        return redirect('/admin')

    sql = "UPDATE reportes_rescate SET " + ", ".join(campos) + " WHERE id_reporte=%s"
    valores.append(id_reporte)

    conexion = None
    cursor = None
    try:
        conexion = inciar_conexion()
        cursor = conexion.cursor()
        cursor.execute(sql, valores)
        conexion.commit()
    except Exception as e:
        current_app.logger.exception("Error al actualizar publicación")
        try:
            if conexion:
                conexion.rollback()
        except Exception:
            pass
        try:
            if cursor: cursor.close()
        except Exception:
            pass
        try:
            if conexion: conexion.close()
        except Exception:
            pass
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
            return jsonify({'error': 'Error al actualizar en la base de datos', 'detail': str(e)}), 500
        return redirect('/admin')
    finally:
        try:
            if cursor: cursor.close()
        except Exception:
            pass
        try:
            if conexion: conexion.close()
        except Exception:
            pass

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
        # devolver el objeto actualizado mínimo para sincronizar UI
        updated = {'id_reporte': id_reporte}
        # opcional: devolver las claves actualizadas
        for form_key, _ in mapping:
            if form_key in request.form:
                updated[form_key] = request.form.get(form_key)
        return jsonify(updated), 200

    return redirect('/admin')


@app.route('/borrar-publicacion', methods=['POST'])
def borrar_publicacion():
    id = request.form['id']
    conexion = inciar_conexion()
    cursor = conexion.cursor()
    cursor.execute("DELETE FROM reportes_rescate WHERE id_reporte=%s", (id,))
    conexion.commit()
    cursor.close()
    conexion.close()
    return redirect('/admin')

###########################################################################


#renderizado de html
##########################  usuario  ####################################
@app.route('/login')
def login_r():
    return render_template('login.html')
@app.route('/register')
def register_r():
    return render_template('register.html')
@app.route('/donaciones')
def donaciones():
    return render_template('donaciones.html')
@app.route('/adopcion')
def adopcion():
    return render_template('adopcion.html')

@app.route('/adopcion_form')
def adopcion_form():
    return render_template('adopcion_form.html')

@app.route('/index')
def index():
    return render_template('index.html')

@app.route('/ver_animales.html')
def ver_animales():
    return render_template('ver_animales.html')

@app.route('/rescate')
def rescate():
    return render_template('rescate.html')

##################   administrador  ##########################
@app.route('/admin')
def admin():
    return render_template('admin.html')
@app.route('/nuevo-animal')
def nuevo_animal():
    return render_template('nuevo_animal.html')

@app.route('/editar-animal')
def editar_animal():
    return render_template('editar_animal.html')

@app.route('/eliminar-animal')
def eliminar_animal():
    return render_template('eliminar_animal.html')

# Usuarios
@app.route('/nuevo-usuario')
def nuevo_usuario():
    return render_template('nuevo_usuario.html')

@app.route('/editar-usuario')
def editar_usuario():
    return render_template('editar_usuario.html')

@app.route('/eliminar-usuario')
def eliminar_usuario():
    return render_template('eliminar_usuario.html')

# Publicaciones
@app.route('/nueva-publicacion')
def nueva_publicacion():
    return render_template('nueva_publicacion.html')

@app.route('/editar-publicacion')
def editar_publicacion():
    return render_template('editar_publicacion.html')

@app.route('/eliminar-publicacion')
def eliminar_publicacion():
    return render_template('eliminar_publicacion.html')

if __name__ == "__main__": 
    app.run(debug=True)
###########################################################################
#                    Funciones para rescates                              #
###########################################################################




