import mysql.connector
from mysql.connector import Error
import json
from flask import g

# Configuración de la base de datos MySQL
# >>> DEBES REEMPLAZAR ESTOS VALORES CON TUS CREDENCIALES REALES <<<
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',  # Si no pusiste contraseña en XAMPP, déjalo vacío
    'database': 'google_forms_desktop'
}

def get_db():
    """
    Establece y retorna la conexión a la base de datos MySQL.
    """
    if 'db' not in g:
        try:
            g.db = mysql.connector.connect(**DB_CONFIG)
            print("Conexión a la base de datos exitosa.")
        except Error as e:
            print(f"Error al conectar a MySQL: {e}")
            g.db = None
    return g.db

def update_db_schema():
    """
    Actualiza el esquema de la base de datos para agregar nuevas columnas si no existen.
    """
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Verificar si la columna timer_config existe en la tabla forms
        cursor.execute("""
            SELECT COUNT(*) 
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_SCHEMA = %s 
            AND TABLE_NAME = 'forms' 
            AND COLUMN_NAME = 'timer_config'
        """, (DB_CONFIG['database'],))
        
        column_exists = cursor.fetchone()[0] > 0
        
        if not column_exists:
            print("Agregando columna timer_config a la tabla forms...")
            cursor.execute("""
                ALTER TABLE forms 
                ADD COLUMN timer_config JSON
            """)
            conn.commit()
            print("Columna timer_config agregada exitosamente.")
        else:
            print("La columna timer_config ya existe en la tabla forms.")
        
        conn.commit()
    except Error as e:
        print(f"Error al actualizar el esquema de la base de datos: {e}")
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()

def init_db():
    """
    Inicializa la base de datos y crea las tablas si no existen.
    """
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Crear la tabla de formularios
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS forms (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                questions_json LONGTEXT NOT NULL,
                timer_config JSON
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)
        
        # Crear la tabla de respuestas
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS responses (
                id INT AUTO_INCREMENT PRIMARY KEY,
                form_id INT NOT NULL,
                answers_json LONGTEXT NOT NULL,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (form_id) REFERENCES forms (id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)
        
        conn.commit()
        print("Tablas de la base de datos verificadas o creadas exitosamente.")
        
        # Actualizar el esquema para asegurar que todas las columnas necesarias existan
        update_db_schema()
        
    except Error as e:
        print(f"Error al inicializar la base de datos: {e}")
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()

def get_recent_forms():
    """Obtiene los formularios más recientes con el conteo de respuestas."""
    db = get_db()
    if not db:
        print("Error: No hay conexión a la base de datos. Retornando lista vacía.")
        return []
    
    cursor = db.cursor()
    # Ejecutamos la consulta para obtener los datos de los formularios
    cursor.execute("SELECT id, name, description, created_at FROM forms ORDER BY created_at DESC")
    forms_raw = cursor.fetchall()

    print(f"DEBUG: Se obtuvieron {len(forms_raw)} filas de formularios de la base de datos.")

    forms = []
    for form_id, form_name, form_description, form_created_at in forms_raw:
        form = {
            'id': form_id,
            'name': form_name,
            'description': form_description,
            'created_at': form_created_at
        }
        
        # Obtenemos el conteo de respuestas para cada formulario
        responses_cursor = db.cursor()
        responses_cursor.execute("SELECT COUNT(*) AS responses_count FROM responses WHERE form_id = %s", (form['id'],))
        responses_count = responses_cursor.fetchone()[0]
        form['responses_count'] = responses_count
        responses_cursor.close()
        
        forms.append(form)

    cursor.close()
    
    print(f"Se encontraron {len(forms)} formularios en la base de datos.")
    
    return forms

def get_form_by_id(form_id):
    """Obtiene un formulario por su ID."""
    db = get_db()
    if not db:
        return None
    
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM forms WHERE id = %s", (form_id,))
    form_data = cursor.fetchone()
    cursor.close()
    
    return form_data

def save_form(form_name, form_description, questions_json_str, timer_config_str='{}'):
    """Guarda un nuevo formulario en la base de datos.
    Recibe la cadena JSON ya serializada."""
    db = get_db()
    if not db:
        print("DEBUG: La conexión a la base de datos no está disponible para guardar el formulario.")
        return None
    
    try:
        cursor = db.cursor()
        print(f"DEBUG: Intentando guardar el formulario '{form_name}'...")
        print(f"DEBUG: timer_config_str recibido: {timer_config_str}")
        print(f"DEBUG: Tipo de timer_config_str: {type(timer_config_str)}")
        
        cursor.execute("INSERT INTO forms (name, description, questions_json, timer_config) VALUES (%s, %s, %s, %s)",
                       (form_name, form_description, questions_json_str, timer_config_str))
        print(f"DEBUG: Consulta de inserción ejecutada con éxito. Filas afectadas: {cursor.rowcount}.")
        db.commit()
        print("DEBUG: Commit realizado con éxito.")
        form_id = cursor.lastrowid
        print(f"DEBUG: Formulario guardado exitosamente con ID: {form_id}.")
        cursor.close()
        
        return form_id
    except Error as e:
        print(f"ERROR: Fallo al guardar el formulario en la base de datos: {e}")
        db.rollback()
        print("DEBUG: Se realizó un rollback debido al error.")
        return None

def save_submission(form_id, answers):
    """Guarda una nueva respuesta de formulario en la base de datos."""
    db = get_db()
    if not db:
        return None
    
    answers_json_str = json.dumps(answers)
    cursor = db.cursor()
    cursor.execute("INSERT INTO responses (form_id, answers_json) VALUES (%s, %s)",
                   (form_id, answers_json_str))
    db.commit()
    cursor.close()
    
def get_submissions(form_id):
    """Obtiene todas las respuestas para un formulario específico."""
    db = get_db()
    if not db:
        return []
        
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT answers_json FROM responses WHERE form_id = %s", (form_id,))
    responses_db = cursor.fetchall()
    cursor.close()
    
    return [json.loads(r['answers_json']) for r in responses_db]
