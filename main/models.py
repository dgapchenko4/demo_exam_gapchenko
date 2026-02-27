from django.db import models
from django.core.validators import MinValueValidator

# Create your models here.

class Role(models.Model):
    """Роли пользователей: Администратор, Менеджер, Авторизованный клиент"""
    name = models.CharField(max_length=50, unique=True, verbose_name='Название роли')

    class Meta:
        verbose_name = 'Роль'
        verbose_name_plural = 'Роли'

    def __str__(self):
        return self.name


class User(models.Model):
    """Пользователи системы (сотрудники и клиенты)"""
    full_name = models.CharField(max_length=255, verbose_name='ФИО')
    login = models.EmailField(unique=True, verbose_name='Логин (email)')
    password = models.CharField(max_length=128, verbose_name='Пароль')  # в демо храним открыто
    role = models.ForeignKey(Role, on_delete=models.PROTECT, verbose_name='Роль')

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return f"{self.full_name} ({self.role})"


class Supplier(models.Model):
    """Поставщики товаров"""
    name = models.CharField(max_length=100, unique=True, verbose_name='Поставщик')

    class Meta:
        verbose_name = 'Поставщик'
        verbose_name_plural = 'Поставщики'

    def __str__(self):
        return self.name


class Manufacturer(models.Model):
    """Производители товаров"""
    name = models.CharField(max_length=100, unique=True, verbose_name='Производитель')

    class Meta:
        verbose_name = 'Производитель'
        verbose_name_plural = 'Производители'

    def __str__(self):
        return self.name


class Category(models.Model):
    """Категории товаров (женская/мужская обувь и т.д.)"""
    name = models.CharField(max_length=100, unique=True, verbose_name='Категория')

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'

    def __str__(self):
        return self.name


class Unit(models.Model):
    """Единицы измерения (шт.)"""
    name = models.CharField(max_length=20, unique=True, verbose_name='Единица измерения')

    class Meta:
        verbose_name = 'Единица измерения'
        verbose_name_plural = 'Единицы измерения'

    def __str__(self):
        return self.name


class Product(models.Model):
    """Товары (обувь)"""
    article = models.CharField(max_length=20, unique=True, verbose_name='Артикул')
    name = models.CharField(max_length=255, verbose_name='Наименование товара')
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, verbose_name='Единица измерения')
    price = models.DecimalField(max_digits=10, decimal_places=2,
                                validators=[MinValueValidator(0)], verbose_name='Цена')
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, verbose_name='Поставщик')
    manufacturer = models.ForeignKey(Manufacturer, on_delete=models.PROTECT, verbose_name='Производитель')
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name='Категория товара')
    discount = models.PositiveIntegerField(default=0, verbose_name='Действующая скидка (%)')
    quantity_in_stock = models.PositiveIntegerField(default=0, verbose_name='Кол-во на складе')
    description = models.TextField(blank=True, verbose_name='Описание товара')
    image = models.ImageField(upload_to='products/', blank=True, null=True, verbose_name='Фото')

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'

    def __str__(self):
        return f"{self.article} - {self.name}"
    
    def get_discounted_price(self):
        """Возвращает цену с учётом скидки"""
        return self.price * (100 - self.discount) / 100


class PickupPoint(models.Model):
    """Пункты выдачи заказов (адреса)"""
    address = models.CharField(max_length=255, unique=True, verbose_name='Адрес пункта выдачи')

    class Meta:
        verbose_name = 'Пункт выдачи'
        verbose_name_plural = 'Пункты выдачи'

    def __str__(self):
        return self.address


class Order(models.Model):
    """Заказы"""
    STATUS_CHOICES = [
        ('Новый', 'Новый'),
        ('Завершен', 'Завершен'),
        # другие статусы при необходимости
    ]
    order_number = models.PositiveIntegerField(unique=True, verbose_name='Номер заказа')
    order_date = models.DateTimeField(verbose_name='Дата заказа')
    delivery_date = models.DateTimeField(verbose_name='Дата доставки')
    pickup_point = models.ForeignKey(PickupPoint, on_delete=models.PROTECT, verbose_name='Адрес пункта выдачи')
    user = models.ForeignKey(User, on_delete=models.PROTECT, verbose_name='ФИО авторизированного клиента')
    pickup_code = models.CharField(max_length=20, verbose_name='Код для получения')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Новый', verbose_name='Статус заказа')

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'

    def __str__(self):
        return f"Заказ №{self.order_number}"


class OrderItem(models.Model):
    """Состав заказа (товары в заказе)"""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name='Заказ')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name='Товар')
    quantity = models.PositiveIntegerField(verbose_name='Количество')

    class Meta:
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Позиции заказов'

    def __str__(self):
        return f"{self.product.article} x {self.quantity}"