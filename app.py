from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import db_logic
import json
import os

app = Flask(__name__)
app.secret_key = 'tu-clave-secreta-aqui' # ¡CAMBIA ESTO!

# Permitir archivos de hasta 20MB
app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024  # 20MB

# Lógica para crear la imagen de placeholder si no existe
if not os.path.exists('static'):
    os.makedirs('static')
if not os.path.exists('static/placeholder_image.png'):
    try:
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new('RGB', (800, 450), color = '#E5E7EB')
        d = ImageDraw.Draw(img)
        try:
            fnt = ImageFont.truetype("arial.ttf", 40)
        except IOError:
            fnt = ImageFont.load_default()
        d.text((400, 225), "Imagen no disponible", fill=(107, 114, 128), anchor="mm", font=fnt)
        img.save("static/placeholder_image.png")
    except ImportError:
        print("Advertencia: No se encontró la librería 'Pillow'. Las imágenes de placeholder no se generarán.")


@app.route('/')
def dashboard():
    """Muestra la página de inicio con los formularios recientes."""
    forms = db_logic.get_recent_forms()
    return render_template('dashboard.html', forms=forms)

@app.route('/form/build')
def form_builder_page():
    """Muestra la página del constructor de formularios."""
    return render_template('form_builder.html')

@app.route('/form/fill/<int:form_id>')
def form_filler_page(form_id):
    """Muestra la página para que los usuarios llenen un formulario."""
    form_data = db_logic.get_form_by_id(form_id)
    if not form_data:
        flash("Formulario no encontrado.", "danger")
        return redirect(url_for('dashboard'))
    
    # Procesar configuración del temporizador
    timer_config = {}
    if form_data.get('timer_config'):
        try:
            timer_config = json.loads(form_data['timer_config'])
        except (json.JSONDecodeError, TypeError):
            timer_config = {}
    
    form_details = {
        'id': form_data['id'],
        'name': form_data['name'],
        'description': form_data['description'],
        'questions': json.loads(form_data['questions_json']),
        'timer_config': timer_config
    }
    
    return render_template('form_filler.html', form=form_details)


@app.route('/form/save', methods=['POST'])
def save_form():
    """Guarda un nuevo formulario creado por el usuario."""
    try:
        form_name = request.form['form_name_final']
        form_description = request.form.get('form_description_final', '')
        questions_json_str = request.form['form_questions_json']
        timer_config_str = request.form.get('form_timer_config', '{}')

        print(f"DEBUG: Form data received:")
        print(f"  - form_name: {form_name}")
        print(f"  - form_description: {form_description}")
        print(f"  - timer_config_str: {timer_config_str}")
        print(f"  - timer_config_str type: {type(timer_config_str)}")

        # Procesar las preguntas para manejar las imágenes
        questions_data = json.loads(questions_json_str)
        
        # Crear directorio para imágenes si no existe
        images_dir = os.path.join('static', 'uploads', 'images')
        if not os.path.exists(images_dir):
            os.makedirs(images_dir)
        
        # Procesar cada pregunta que tenga imagen
        for question in questions_data:
            if question.get('type') == 'image' and question.get('imageData'):
                # Generar nombre único para la imagen
                import uuid
                import base64
                
                # Extraer la extensión del nombre original o usar .png por defecto
                original_name = question.get('imageName', 'image.png')
                file_extension = os.path.splitext(original_name)[1] or '.png'
                if not file_extension.startswith('.'):
                    file_extension = '.' + file_extension
                
                # Generar nombre único
                unique_filename = f"{uuid.uuid4().hex}{file_extension}"
                image_path = os.path.join(images_dir, unique_filename)
                
                # Decodificar y guardar la imagen
                try:
                    # Extraer los datos base64 (remover el prefijo data:image/...;base64,)
                    image_data = question['imageData']
                    if ',' in image_data:
                        image_data = image_data.split(',', 1)[1]
                    
                    # Decodificar y guardar
                    with open(image_path, 'wb') as f:
                        f.write(base64.b64decode(image_data))
                    
                    # Actualizar la pregunta con la ruta de la imagen
                    question['image_url'] = f'/static/uploads/images/{unique_filename}'
                    # Remover los datos base64 para no guardarlos en la base de datos
                    del question['imageData']
                    del question['imageName']
                    
                except Exception as e:
                    print(f"Error processing image: {e}")
                    # Si hay error, usar imagen de placeholder
                    question['image_url'] = '/static/placeholder_image.png'
                    if 'imageData' in question:
                        del question['imageData']
                    if 'imageName' in question:
                        del question['imageName']
        
        # Convertir de vuelta a JSON
        questions_json_str = json.dumps(questions_data)

        # Pasamos directamente la cadena JSON a la función de la base de datos
        form_id = db_logic.save_form(form_name, form_description, questions_json_str, timer_config_str)

        flash('Formulario guardado exitosamente.', 'success')
        return redirect(url_for('dashboard'))
    except Exception as e:
        flash(f'Error al guardar el formulario: {e}', 'danger')
        print(f"Error saving form: {e}")
        return redirect(url_for('form_builder_page'))

@app.route('/submission/save/<int:form_id>', methods=['POST'])
def save_submission(form_id):
    """Guarda las respuestas de un usuario para un formulario específico y las valida."""
    try:
        form_data = db_logic.get_form_by_id(form_id)
        if not form_data:
            flash("Formulario no encontrado al intentar guardar la respuesta.", "danger")
            return redirect(url_for('dashboard'))
        
        form_questions = json.loads(form_data['questions_json'])
        answers = []
        
        for idx, question in enumerate(form_questions):
            field_name = f'question_{idx}'
            user_answers = request.form.getlist(field_name) if question.get('type') == 'checkboxes' else [request.form.get(field_name, '')]

            is_correct = False
            correct_answer = question.get('correct_answer')
            if correct_answer is not None:
                if question.get('type') == 'checkboxes':
                    is_correct = sorted(user_answers) == sorted(correct_answer)
                else:
                    is_correct = user_answers and user_answers[0] == correct_answer
            
            answers.append({
                'user_answers': user_answers,
                'is_correct': is_correct if correct_answer is not None else None
            })

        db_logic.save_submission(form_id, answers)

        flash('Respuestas enviadas correctamente.', 'success')
        return redirect(url_for('dashboard'))
    except Exception as e:
        flash(f'Error al enviar respuestas: {e}', 'danger')
        print(f"Error saving submission: {e}")
        return redirect(url_for('form_filler_page', form_id=form_id))

def clean_for_json(obj):
    """Función recursiva para limpiar objetos y hacerlos JSON serializables"""
    # Casos especiales que sabemos que son problemáticos
    if obj is None:
        return None
    
    # Intentar serializar directamente primero
    try:
        json.dumps(obj)
        return obj
    except (TypeError, ValueError):
        pass
    
    # Si falla, aplicar limpieza recursiva
    if isinstance(obj, dict):
        cleaned_dict = {}
        for k, v in obj.items():
            try:
                cleaned_dict[str(k)] = clean_for_json(v)
            except Exception as e:
                cleaned_dict[str(k)] = f"Error: {str(e)}"
        return cleaned_dict
    elif isinstance(obj, list):
        cleaned_list = []
        for item in obj:
            try:
                cleaned_list.append(clean_for_json(item))
            except Exception as e:
                cleaned_list.append(f"Error: {str(e)}")
        return cleaned_list
    elif isinstance(obj, (str, int, float, bool)):
        # Tipos básicos que deberían ser serializables
        return obj
    elif hasattr(obj, '__call__'):
        # Si es una función o método
        try:
            return f"Function: {obj.__name__ if hasattr(obj, '__name__') else str(obj)}"
        except:
            return "Function: <unknown>"
    elif hasattr(obj, 'values') and callable(getattr(obj, 'values', None)):
        # Si es un dict_values, dict_keys, etc.
        try:
            return list(obj)
        except:
            return []
    elif hasattr(obj, '__iter__') and not isinstance(obj, (str, bytes, bytearray)):
        # Si es cualquier otro iterable
        try:
            return list(obj)
        except:
            return []
    elif hasattr(obj, '__dict__'):
        # Si es un objeto con atributos
        try:
            return {k: clean_for_json(v) for k, v in obj.__dict__.items()}
        except:
            return f"Object: {type(obj).__name__}"
    else:
        # Para cualquier otro tipo
        try:
            return str(obj)
        except:
            return f"Object: {type(obj).__name__}"

def process_responses(form_data, submissions):
    questions = json.loads(form_data['questions_json'])
    processed = []
    total_responses = len(submissions)

    for idx, question in enumerate(questions):
        q_type = question.get('type')
        q_label = question.get('label', '')
        q_title = question.get('title', '')
        q_options = question.get('options', [])
        q_correct = question.get('correct_answer', None)

        if q_type == 'text_input':
            answers = [resp[idx]['user_answers'][0] for resp in submissions if resp[idx]['user_answers'][0]]
            question_data = {
                'type': q_type,
                'label': q_label,
                'answers': answers,
                'total_responses': total_responses
            }
            # Si la pregunta tiene una imagen, agregarla
            if question.get('image_url'):
                question_data['image_url'] = question['image_url']
            processed.append(question_data)
        elif q_type == 'text_short' or q_type == 'text_long':
            # Manejar tipos de texto que pueden venir del constructor
            answers = [resp[idx]['user_answers'][0] for resp in submissions if resp[idx]['user_answers'][0]]
            question_data = {
                'type': 'text_input',  # Normalizar a text_input
                'label': q_label,
                'answers': answers,
                'total_responses': total_responses
            }
            # Si la pregunta tiene una imagen, agregarla
            if question.get('image_url'):
                question_data['image_url'] = question['image_url']
            processed.append(question_data)
        elif q_type in ['select_one', 'dropdown', 'checkboxes']:
            # Conteo de opciones
            option_counts = {opt: 0 for opt in q_options}
            correct_count = 0
            for resp in submissions:
                user_ans = resp[idx]['user_answers']
                if q_type == 'checkboxes':
                    for ans in user_ans:
                        if ans in option_counts:
                            option_counts[ans] += 1
                    # Correctas
                    if q_correct is not None and sorted(user_ans) == sorted(q_correct):
                        correct_count += 1
                else:
                    ans = user_ans[0] if user_ans else ''
                    if ans in option_counts:
                        option_counts[ans] += 1
                    # Correctas
                    if q_correct is not None and ans == q_correct:
                        correct_count += 1
            # Asegurar que los valores sean listas de enteros y completamente serializables
            try:
                values_list = [int(val) for val in list(option_counts.values())]
                labels_list = [str(label) for label in list(option_counts.keys())]
                
                # Validar que los datos sean serializables
                test_data = {
                    'type': str(q_type),
                    'label': str(q_label),
                    'labels': labels_list,
                    'values': values_list,
                    'correct_answer': q_correct,
                    'correct_count': int(correct_count),
                    'total_responses': int(total_responses)
                }
                
                # Probar serialización y asegurar que no hay funciones
                json.dumps(test_data)
                
                # Limpiar los datos para asegurar que sean JSON serializables
                test_data = clean_for_json(test_data)
                
                # Si la pregunta tiene una imagen, agregarla
                if question.get('image_url'):
                    test_data['image_url'] = question['image_url']
                
                processed.append(test_data)
            except Exception as e:
                print(f"Error procesando pregunta {idx}: {e}")
                # Fallback: crear datos mínimos
                processed.append({
                    'type': 'error',
                    'label': str(q_label),
                    'info': f'Error procesando datos: {str(e)}',
                    'total_responses': int(total_responses)
                })
        elif q_type == 'image':
            # Usar la URL real de la imagen si existe, sino usar placeholder
            image_url = question.get('image_url', '/static/placeholder_image.png')
            processed.append({
                'type': q_type,
                'title': q_title,
                'image_url': image_url,
                'total_responses': total_responses
            })
        else:
            processed.append({
                'type': q_type,
                'label': q_label,
                'info': 'Tipo de pregunta no soportado',
                'total_responses': total_responses
            })
    return processed

@app.route('/form/<int:form_id>/responses')
def view_form_responses(form_id):
    form_details = db_logic.get_form_by_id(form_id)
    if not form_details:
        flash("Formulario no encontrado.", "danger")
        return redirect(url_for('dashboard'))
    
    submissions = db_logic.get_submissions(form_id)
    total_responses = len(submissions)
    processed_data = process_responses(form_details, submissions)
    
    # Limpiar todos los datos para asegurar que sean JSON serializables
    processed_data = clean_for_json(processed_data)
    
    # Debugging detallado para identificar el problema específico
    print("=== DEBUGGING INICIADO ===")
    for i, item in enumerate(processed_data):
        print(f"DEBUG: Item {i} type: {type(item)}")
        print(f"DEBUG: Item {i} content: {item}")
        
        # Verificar cada campo del item individualmente
        for key, value in item.items():
            print(f"  - {key}: {type(value)} = {value}")
            try:
                json.dumps(value)
                print(f"    ✓ {key} is serializable")
            except Exception as e:
                print(f"    ✗ {key} is NOT serializable: {e}")
                print(f"      Value repr: {repr(value)}")
                if hasattr(value, '__dict__'):
                    print(f"      __dict__: {value.__dict__}")
                if hasattr(value, '__class__'):
                    print(f"      __class__: {value.__class__}")
                if hasattr(value, '__bases__'):
                    print(f"      __bases__: {value.__bases__}")
        
        try:
            json.dumps(item)
            print(f"✓ Item {i} is JSON serializable")
        except Exception as e:
            print(f"✗ Item {i} is still NOT JSON serializable: {e}")
            # Crear un item de fallback completamente limpio
            processed_data[i] = {
                'type': 'error',
                'label': f'Error en pregunta {i}',
                'info': f'Error de serialización: {str(e)}',
                'total_responses': total_responses
            }
    print("=== DEBUGGING TERMINADO ===")
    
    # Validación adicional para asegurar que los datos sean serializables
    try:
        # Intentar serializar los datos para verificar que no hay problemas
        json.dumps(processed_data)
    except (TypeError, ValueError) as e:
        print(f"Error de serialización: {e}")
        flash("Error al procesar los datos del formulario.", "danger")
        return redirect(url_for('dashboard'))
    
    # Validación final: asegurar que todos los campos críticos sean listas válidas
    for item in processed_data:
        if 'values' in item:
            if not isinstance(item['values'], list):
                item['values'] = []
            else:
                # Limpiar cada elemento de la lista values
                item['values'] = [clean_for_json(val) for val in item['values']]
        
        if 'labels' in item:
            if not isinstance(item['labels'], list):
                item['labels'] = []
            else:
                # Limpiar cada elemento de la lista labels
                item['labels'] = [clean_for_json(label) for label in item['labels']]
        
        if 'answers' in item:
            if not isinstance(item['answers'], list):
                item['answers'] = []
            else:
                # Limpiar cada elemento de la lista answers
                item['answers'] = [clean_for_json(answer) for answer in item['answers']]
    
    # Validación final de serialización antes de renderizar
    print("=== VALIDACIÓN FINAL ===")
    try:
        # Intentar serializar cada item individualmente
        for i, item in enumerate(processed_data):
            print(f"Validando item {i}...")
            json.dumps(item)
            print(f"✓ Item {i} es serializable")
        print("✓ Todos los datos son serializables antes de renderizar")
    except Exception as e:
        print(f"✗ Error final de serialización: {e}")
        print(f"Error type: {type(e)}")
        print(f"Error args: {e.args}")
        # Si hay problemas, crear datos de fallback completamente limpios
        processed_data = [{
            'type': 'error',
            'label': 'Error al procesar datos',
            'info': 'Los datos no pudieron ser procesados correctamente',
            'total_responses': total_responses
        }]
    
    # Validación final: asegurar que no hay funciones o métodos en los datos
    print("=== LIMPIEZA FINAL ===")
    for i, item in enumerate(processed_data):
        if isinstance(item, dict):
            for key, value in list(item.items()):
                if hasattr(value, '__call__'):
                    print(f"⚠️  Encontrada función en item {i}, key {key}: {value}")
                    item[key] = f"Function: {value.__name__ if hasattr(value, '__name__') else str(value)}"
                elif hasattr(value, 'values') and callable(getattr(value, 'values', None)):
                    print(f"⚠️  Encontrado dict_values en item {i}, key {key}: {value}")
                    item[key] = list(value)
    
    # Validación final más agresiva: convertir todo a tipos básicos
    print("=== CONVERSIÓN FINAL A TIPOS BÁSICOS ===")
    def force_serializable(obj):
        """Forzar conversión a tipos serializables"""
        if obj is None:
            return None
        elif isinstance(obj, (str, int, float, bool)):
            return obj
        elif isinstance(obj, list):
            return [force_serializable(item) for item in obj]
        elif isinstance(obj, dict):
            return {str(k): force_serializable(v) for k, v in obj.items()}
        elif hasattr(obj, '__call__'):
            return f"Function: {obj.__name__ if hasattr(obj, '__name__') else str(obj)}"
        elif hasattr(obj, 'values') and callable(getattr(obj, 'values', None)):
            return list(obj)
        elif hasattr(obj, '__iter__') and not isinstance(obj, (str, bytes, bytearray)):
            return list(obj)
        else:
            return str(obj)
    
    # Aplicar conversión forzada a todos los datos
    processed_data = force_serializable(processed_data)
    
    # Validación final: asegurar que los datos son completamente serializables
    print("=== VALIDACIÓN FINAL DE SERIALIZACIÓN ===")
    try:
        # Intentar serializar los datos completos
        json.dumps(processed_data)
        print("✓ Datos completamente serializables")
    except Exception as e:
        print(f"✗ Error en serialización final: {e}")
        # Si aún hay problemas, crear datos de fallback completamente limpios
        processed_data = [{
            'type': 'error',
            'label': 'Error al procesar datos',
            'info': 'Los datos no pudieron ser procesados correctamente',
            'total_responses': total_responses
        }]
    
    print("=== RENDERIZANDO TEMPLATE ===")
    return render_template('data_viewer.html', form=form_details, processed_data=processed_data, zip=zip)


if __name__ == '__main__':
    db_logic.init_db() 
    app.run(debug=True)
