document.addEventListener('DOMContentLoaded', function() {
    const questionsContainer = document.getElementById('questions-container');
    const addQuestionBtn = document.getElementById('add-question-btn');
    const formBuilderForm = document.getElementById('form-builder-form');
    const formNameInput = document.getElementById('form_name_final');
    const formDescriptionInput = document.getElementById('form_description_final');
    const formQuestionsJsonInput = document.getElementById('form_questions_json');
    const formNameDisplay = document.getElementById('form-name-display');
    const formDescriptionDisplay = document.getElementById('form-description-display');
    
    // Función para actualizar el título y la descripción en tiempo real
    function updateHeaderDisplay() {
        formNameDisplay.textContent = formBuilderForm.querySelector('#form-name-input').value || 'Formulario sin título';
        formDescriptionDisplay.textContent = formBuilderForm.querySelector('#form-description-input').value || 'Descripción del formulario';
    }

    // Inicializar el constructor de formularios con una pregunta
    let questionCounter = 0;
    
    function addQuestion(type = 'text_short', label = '', options = [], imageUrl = null) {
        const questionId = questionCounter++;
        const questionCard = document.createElement('div');
        questionCard.classList.add('question-card');
        questionCard.dataset.questionId = questionId;

        const optionsHtml = options.map(option => `<div class="option-item">
                                                        <input type="text" class="form-input option-input" value="${option}">
                                                        <button type="button" class="btn btn-icon remove-option-btn" title="Eliminar opción">
                                                            <span class="material-icons">delete_outline</span>
                                                        </button>
                                                    </div>`).join('');

        const cardHtml = `
            <div class="question-header">
                <input type="text" class="form-input question-label" placeholder="Título de la pregunta" value="${label}" required>
                <div class="question-actions">
                    <div class="dropdown-type">
                        <select class="form-select question-type-select">
                            <option value="text_short" ${type === 'text_short' ? 'selected' : ''}>Respuesta corta</option>
                            <option value="text_long" ${type === 'text_long' ? 'selected' : ''}>Párrafo</option>
                            <option value="select_one" ${type === 'select_one' ? 'selected' : ''}>Opción múltiple</option>
                            <option value="checkboxes" ${type === 'checkboxes' ? 'selected' : ''}>Casillas de verificación</option>
                            <option value="dropdown" ${type === 'dropdown' ? 'selected' : ''}>Desplegable</option>
                            <option value="file_upload" ${type === 'file_upload' ? 'selected' : ''}>Subida de archivo</option>
                            <option value="date" ${type === 'date' ? 'selected' : ''}>Fecha</option>
                            <option value="time" ${type === 'time' ? 'selected' : ''}>Hora</option>
                        </select>
                    </div>
                    <button type="button" class="btn btn-icon duplicate-question-btn" title="Duplicar">
                        <span class="material-icons">content_copy</span>
                    </button>
                    <button type="button" class="btn btn-icon delete-question-btn" title="Eliminar">
                        <span class="material-icons">delete_outline</span>
                    </button>
                </div>
            </div>
            <div class="question-body">
                <div class="image-upload-area">
                    <input type="file" class="image-upload-input" accept="image/*" style="display: none;">
                    <button type="button" class="btn btn-secondary-small add-image-btn">
                        <span class="material-icons">image</span> Añadir imagen
                    </button>
                    <button type="button" class="btn btn-secondary-small remove-image-btn" style="display: none;">
                        <span class="material-icons">clear</span> Eliminar imagen
                    </button>
                    <div class="image-preview" style="display: ${imageUrl ? 'flex' : 'none'};">
                        <img src="${imageUrl || ''}" alt="Preview" class="question-image-preview">
                    </div>
                </div>
                <div class="options-container" style="display: ${['select_one', 'checkboxes', 'dropdown'].includes(type) ? 'block' : 'none'};">
                    ${optionsHtml}
                    <button type="button" class="btn btn-secondary add-option-btn">Añadir opción</button>
                </div>
            </div>
        `;
        questionCard.innerHTML = cardHtml;
        questionsContainer.appendChild(questionCard);

        if (imageUrl) {
            questionCard.querySelector('.add-image-btn').style.display = 'none';
            questionCard.querySelector('.remove-image-btn').style.display = 'inline-flex';
        }
        
        return questionCard;
    }

    // Event listeners para el constructor de formularios
    questionsContainer.addEventListener('change', function(e) {
        if (e.target.classList.contains('question-type-select')) {
            const questionCard = e.target.closest('.question-card');
            updateOptionsVisibility(questionCard, e.target.value);
        }
    });

    questionsContainer.addEventListener('click', function(e) {
        const card = e.target.closest('.question-card');
        const button = e.target.closest('.btn-icon');

        if (e.target.closest('.duplicate-question-btn')) {
            duplicateQuestion(card);
        } else if (e.target.closest('.delete-question-btn')) {
            removeQuestion(card);
        } else if (e.target.closest('.add-option-btn')) {
            const optionsContainer = e.target.closest('.options-container');
            addOption(optionsContainer);
        } else if (e.target.closest('.remove-option-btn')) {
            e.target.closest('.option-item').remove();
        } else if (e.target.closest('.add-image-btn')) {
            const input = card.querySelector('.image-upload-input');
            input.click();
        } else if (e.target.closest('.remove-image-btn')) {
            const previewContainer = card.querySelector('.image-preview');
            const previewImage = card.querySelector('.question-image-preview');
            const fileInput = card.querySelector('.image-upload-input');

            previewImage.src = '';
            previewContainer.style.display = 'none';
            fileInput.value = ''; // Reset the file input
            
            // Limpiar los datos de imagen
            delete card.dataset.imageData;
            delete card.dataset.imageName;
            
            card.querySelector('.add-image-btn').style.display = 'inline-flex';
            e.target.closest('.remove-image-btn').style.display = 'none';
        }
    });

    questionsContainer.addEventListener('change', function(e) {
        if (e.target.classList.contains('image-upload-input')) {
            const file = e.target.files[0];
            const card = e.target.closest('.question-card');
            const previewContainer = card.querySelector('.image-preview');
            const previewImage = card.querySelector('.question-image-preview');

            if (file) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    previewImage.src = e.target.result;
                    previewContainer.style.display = 'flex';
                    card.querySelector('.add-image-btn').style.display = 'none';
                    card.querySelector('.remove-image-btn').style.display = 'inline-flex';
                    
                    // Guardar los datos de la imagen en el card para uso posterior
                    card.dataset.imageData = e.target.result;
                    card.dataset.imageName = file.name;
                };
                reader.readAsDataURL(file);
            }
        }
    });

    addQuestionBtn.addEventListener('click', () => addQuestion());
    formBuilderForm.addEventListener('submit', handleFormSubmit);
    
    // Funciones auxiliares para el constructor de formularios
    function updateOptionsVisibility(card, type) {
        const optionsContainer = card.querySelector('.options-container');
        if (['select_one', 'checkboxes', 'dropdown'].includes(type)) {
            optionsContainer.style.display = 'block';
        } else {
            optionsContainer.style.display = 'none';
        }
    }

    function removeQuestion(card) {
        card.remove();
    }

    function duplicateQuestion(card) {
        const type = card.querySelector('.question-type-select').value;
        const label = card.querySelector('.question-label').value;
        const options = Array.from(card.querySelectorAll('.option-input')).map(input => input.value);
        const imageData = card.dataset.imageData;
        const imageName = card.dataset.imageName;

        const newCard = addQuestion(type, label, options, imageData ? card.querySelector('.question-image-preview').src : null);
        
        // Si hay datos de imagen, copiarlos al nuevo card
        if (imageData) {
            newCard.dataset.imageData = imageData;
            newCard.dataset.imageName = imageName;
        }
    }

    function addOption(optionsContainer) {
        const optionItem = document.createElement('div');
        optionItem.classList.add('option-item');
        optionItem.innerHTML = `
            <input type="text" class="form-input option-input" placeholder="Opción" required>
            <button type="button" class="btn btn-icon remove-option-btn" title="Eliminar opción">
                <span class="material-icons">delete_outline</span>
            </button>
        `;
        optionsContainer.insertBefore(optionItem, optionsContainer.lastElementChild);
    }
    
    // Manejar el envío del formulario
    function handleFormSubmit(e) {
        e.preventDefault();

        const questions = [];
        const questionCards = document.querySelectorAll('.question-card');

        questionCards.forEach(card => {
            const label = card.querySelector('.question-label').value;
            const type = card.querySelector('.question-type-select').value;
            const imageData = card.dataset.imageData;
            const imageName = card.dataset.imageName;
            const options = [];
            
            if (['select_one', 'checkboxes', 'dropdown'].includes(type)) {
                card.querySelectorAll('.option-input').forEach(input => {
                    if (input.value.trim() !== '') {
                        options.push(input.value);
                    }
                });
            }
            
            const questionData = {
                label: label,
                type: type,
                options: options
            };
            
            // Si hay datos de imagen, agregarlos
            if (imageData) {
                questionData.imageData = imageData;
                questionData.imageName = imageName;
            }
            
            questions.push(questionData);
        });
        
        // Asignar los valores a los campos ocultos
        formNameInput.value = formBuilderForm.querySelector('#form-name-input').value;
        formDescriptionInput.value = formBuilderForm.querySelector('#form-description-input').value;
        formQuestionsJsonInput.value = JSON.stringify(questions);
        
        // Enviar el formulario
        formBuilderForm.submit();
    }


    // Lógica para mostrar/ocultar el modal de bienvenida
    const welcomeModal = document.getElementById('welcome-modal');
    const closeModalBtn = document.getElementById('close-modal-btn');
    const formNameInputModal = document.getElementById('form-name-input');
    const formDescriptionInputModal = document.getElementById('form-description-input');
    
    // Muestra el modal al cargar la página
    if (welcomeModal) {
        welcomeModal.style.display = 'block';
    }

    // Cierra el modal y enfoca el primer campo de entrada
    if (closeModalBtn) {
        closeModalBtn.addEventListener('click', () => {
            welcomeModal.style.display = 'none';
            formNameInputModal.focus();
        });
    }

    // También cierra el modal si el usuario hace clic fuera de él
    window.onclick = function(event) {
        if (event.target == welcomeModal) {
            welcomeModal.style.display = "none";
        }
    }


    // Inicializar la página con una pregunta y actualizar el encabezado
    addQuestion();
    updateHeaderDisplay();
});

