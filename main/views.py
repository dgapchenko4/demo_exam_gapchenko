from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from django.db import models
from .models import User, Product, Supplier, OrderItem, Category, Manufacturer, Unit
from .forms import ProductForm
import os
from django.conf import settings
import json

# Create your views here.

def login_view(request):
    """Страница входа. При успехе сохраняем в сессии user_id, role, full_name."""
    if request.method == 'POST':
        login = request.POST.get('login')
        password = request.POST.get('password')
        try:
            user = User.objects.get(login=login, password=password)
            request.session['user_id'] = user.id
            request.session['role'] = user.role.name
            request.session['full_name'] = user.full_name
            return redirect('product_list')
        except User.DoesNotExist:
            messages.error(request, 'Неверный логин или пароль')
    return render(request, 'main/login.html')


def guest_login(request):
    """Вход как гость (без авторизации)"""
    request.session.flush()  # очищаем возможную старую сессию
    request.session['role'] = 'Гость'
    request.session['full_name'] = 'Гость'
    return redirect('product_list')


def logout_view(request):
    """Выход из системы"""
    request.session.flush()
    return redirect('login')


def product_list(request):
    """Отображение списка товаров с учётом роли и фильтрации/сортировки/поиска"""
    role = request.session.get('role', 'Гость')
    
    # Получаем все товары с связанными данными для оптимизации запросов
    products = Product.objects.select_related('category', 'supplier', 'manufacturer', 'unit').all()

    # Фильтрация только для менеджера и администратора
    if role in ['Менеджер', 'Администратор']:
        # поиск (по текстовым полям)
        search = request.GET.get('search', '')
        if search:
            products = products.filter(
                models.Q(article__icontains=search) |
                models.Q(name__icontains=search) |
                models.Q(description__icontains=search) |
                models.Q(category__name__icontains=search) |
                models.Q(manufacturer__name__icontains=search) |
                models.Q(supplier__name__icontains=search)
            )
        
        # фильтр по поставщику
        supplier_id = request.GET.get('supplier')
        if supplier_id and supplier_id.isdigit():
            products = products.filter(supplier_id=int(supplier_id))
        
        # сортировка по количеству
        sort = request.GET.get('sort')
        if sort == 'quantity_asc':
            products = products.order_by('quantity_in_stock')
        elif sort == 'quantity_desc':
            products = products.order_by('-quantity_in_stock')
    else:
        # Гость и авторизованный клиент видят все товары без фильтров и сортировки
        pass

    # Для всех ролей передаём список поставщиков (для выпадающего списка фильтра)
    suppliers = Supplier.objects.all().order_by('name')

    # Для администратора добавим форму для добавления товара (модальное окно)
    form = ProductForm() if role == 'Администратор' else None

    # Проверяем, это AJAX запрос или обычный
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        # Возвращаем только таблицу для AJAX
        return render(request, 'main/product_table.html', {
            'products': products,
            'role': role,
        })

    context = {
        'products': products,
        'role': role,
        'full_name': request.session.get('full_name', ''),
        'suppliers': suppliers,
        'form': form,
        'current_search': request.GET.get('search', ''),
        'current_supplier': request.GET.get('supplier', ''),
        'current_sort': request.GET.get('sort', ''),
    }
    return render(request, 'main/product_list.html', context)


@require_http_methods(['GET', 'POST'])
def product_form(request, pk=None):
    """Обработка формы добавления/редактирования товара (возвращает HTML для модального окна)"""
    # Проверяем права доступа
    if request.session.get('role') != 'Администратор':
        return JsonResponse({'error': 'Доступ запрещён'}, status=403)

    # Получаем товар для редактирования или создаём новый
    if pk:
        product = get_object_or_404(Product, pk=pk)
        form = ProductForm(instance=product)
    else:
        product = None
        form = ProductForm()

    # Обработка POST запроса (сохранение формы)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            return JsonResponse({'success': True})
        else:
            # возвращаем ошибки в формате JSON
            errors = form.errors.get_json_data()
            return JsonResponse({'success': False, 'errors': errors})

    # GET запрос - возвращаем HTML формы
    return render(request, 'main/product_form_content.html', {'form': form, 'product': product})


@require_http_methods(['DELETE'])
def product_delete(request, pk):
    """Удаление товара (только администратор)"""
    # Проверяем права доступа
    if request.session.get('role') != 'Администратор':
        return JsonResponse({'error': 'Доступ запрещён'}, status=403)

    # Получаем товар
    product = get_object_or_404(Product, pk=pk)
    
    # проверяем, есть ли товар в заказах
    if OrderItem.objects.filter(product=product).exists():
        return JsonResponse({
            'error': 'Товар присутствует в заказах и не может быть удалён'
        }, status=400)

    # удаляем изображение из файловой системы
    if product.image:
        try:
            # Получаем полный путь к файлу
            image_path = os.path.join(settings.MEDIA_ROOT, str(product.image))
            if os.path.exists(image_path):
                os.remove(image_path)
        except Exception as e:
            # Логируем ошибку, но не прерываем удаление
            print(f"Ошибка при удалении файла: {e}")

    # Удаляем товар из базы данных
    product.delete()
    return JsonResponse({'success': True})