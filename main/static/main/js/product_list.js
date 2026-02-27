// Обновление таблицы при изменении фильтров
document.addEventListener('DOMContentLoaded', function() {
    const searchInput = document.getElementById('searchInput');
    const supplierSelect = document.getElementById('supplierSelect');
    const sortSelect = document.getElementById('sortSelect');
    
    if (searchInput) {
        searchInput.addEventListener('input', updateTable);
    }
    if (supplierSelect) {
        supplierSelect.addEventListener('change', updateTable);
    }
    if (sortSelect) {
        sortSelect.addEventListener('change', updateTable);
    }
});

function updateTable() {
    const search = document.getElementById('searchInput')?.value || '';
    const supplier = document.getElementById('supplierSelect')?.value || '';
    const sort = document.getElementById('sortSelect')?.value || '';
    
    fetch(`/products/?search=${encodeURIComponent(search)}&supplier=${supplier}&sort=${sort}`, {
        headers: {'X-Requested-With': 'XMLHttpRequest'}
    })
    .then(response => response.text())
    .then(html => {
        document.getElementById('productTable').innerHTML = html;
    })
    .catch(error => console.error('Error:', error));
}

// Открытие модального окна для добавления
function openAddModal() {
    const modalBody = document.getElementById('modalBody');
    modalBody.innerHTML = '<div class="text-center"><div class="spinner-border text-primary" role="status"><span class="visually-hidden">Загрузка...</span></div></div>';
    
    fetch('/product/add/')
        .then(response => response.text())
        .then(html => {
            modalBody.innerHTML = html;
            document.getElementById('modalTitle').innerText = 'Добавление товара';
            const modal = new bootstrap.Modal(document.getElementById('productModal'));
            modal.show();
        })
        .catch(error => {
            modalBody.innerHTML = '<div class="alert alert-danger">Ошибка загрузки формы</div>';
            console.error('Error:', error);
        });
}

// Открытие модального окна для редактирования
function openEditModal(productId) {
    const modalBody = document.getElementById('modalBody');
    modalBody.innerHTML = '<div class="text-center"><div class="spinner-border text-primary" role="status"><span class="visually-hidden">Загрузка...</span></div></div>';
    
    fetch(`/product/edit/${productId}/`)
        .then(response => response.text())
        .then(html => {
            modalBody.innerHTML = html;
            document.getElementById('modalTitle').innerText = 'Редактирование товара';
            const modal = new bootstrap.Modal(document.getElementById('productModal'));
            modal.show();
        })
        .catch(error => {
            modalBody.innerHTML = '<div class="alert alert-danger">Ошибка загрузки формы</div>';
            console.error('Error:', error);
        });
}

// Отправка формы внутри модального окна через AJAX
function submitProductForm(event) {
    event.preventDefault();
    const form = document.getElementById('productForm');
    const formData = new FormData(form);
    
    // Показываем индикатор загрузки
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.textContent;
    submitBtn.disabled = true;
    submitBtn.textContent = 'Сохранение...';
    
    fetch(form.action, {
        method: 'POST',
        body: formData,
        headers: {
            'X-Requested-With': 'XMLHttpRequest',
            'X-CSRFToken': getCookie('csrftoken')
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Закрываем модальное окно
            const modal = bootstrap.Modal.getInstance(document.getElementById('productModal'));
            modal.hide();
            // Обновляем таблицу
            updateTable();
        } else {
            // Отображаем ошибки
            if (data.errors) {
                displayFormErrors(data.errors);
            } else {
                alert('Ошибка при сохранении');
            }
        }
    })
    .catch(error => {
        alert('Ошибка соединения');
        console.error('Error:', error);
    })
    .finally(() => {
        submitBtn.disabled = false;
        submitBtn.textContent = originalText;
    });
}

// Отображение ошибок формы
function displayFormErrors(errors) {
    for (const [field, fieldErrors] of Object.entries(errors)) {
        const input = document.querySelector(`[name="${field}"]`);
        if (input) {
            // Добавляем класс ошибки
            input.classList.add('is-invalid');
            // Создаем или обновляем сообщение об ошибке
            let errorDiv = input.nextElementSibling;
            if (!errorDiv || !errorDiv.classList.contains('invalid-feedback')) {
                errorDiv = document.createElement('div');
                errorDiv.className = 'invalid-feedback';
                input.parentNode.insertBefore(errorDiv, input.nextSibling);
            }
            errorDiv.textContent = fieldErrors[0].message;
        }
    }
}

// Удаление товара
function deleteProduct(productId) {
    if (!confirm('Вы уверены, что хотите удалить товар?')) return;
    
    fetch(`/product/delete/${productId}/`, {
        method: 'DELETE',
        headers: {
            'X-CSRFToken': getCookie('csrftoken'),
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            updateTable();
        } else {
            alert(data.error || 'Ошибка удаления');
        }
    })
    .catch(error => {
        alert('Ошибка соединения');
        console.error('Error:', error);
    });
}

// Вспомогательная функция для получения CSRF токена
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}