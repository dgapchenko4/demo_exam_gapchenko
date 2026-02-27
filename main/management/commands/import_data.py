import pandas as pd
from django.core.management.base import BaseCommand
from main.models import (Role, User, Supplier, Manufacturer, Category, Unit,
                         Product, PickupPoint, Order, OrderItem)
from datetime import datetime
import os
import shutil
from django.conf import settings

class Command(BaseCommand):
    help = 'Импорт данных из Excel-файлов в БД'

    def handle(self, *args, **options):
        self.stdout.write('Начало импорта данных...')
        
        # Очистка таблиц
        self.stdout.write('Очистка таблиц...')
        OrderItem.objects.all().delete()
        Order.objects.all().delete()
        Product.objects.all().delete()
        User.objects.all().delete()
        PickupPoint.objects.all().delete()
        Role.objects.all().delete()
        Supplier.objects.all().delete()
        Manufacturer.objects.all().delete()
        Category.objects.all().delete()
        Unit.objects.all().delete()
        self.stdout.write(self.style.SUCCESS('Таблицы очищены'))

        # 1. Роли
        self.stdout.write('Импорт ролей...')
        roles = ['Администратор', 'Менеджер', 'Авторизированный клиент']
        for r in roles:
            Role.objects.get_or_create(name=r)

        # 2. Пользователи
        self.stdout.write('Импорт пользователей...')
        try:
            df_users = pd.read_excel('import_data/user_import.xlsx')
            for _, row in df_users.iterrows():
                role = Role.objects.get(name=row['Роль сотрудника'])
                User.objects.create(
                    full_name=row['ФИО'],
                    login=row['Логин'],
                    password=row['Пароль'],
                    role=role
                )
            self.stdout.write(self.style.SUCCESS(f'Импортировано {len(df_users)} пользователей'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Ошибка импорта пользователей: {e}'))

        # 3. Поставщики, производители, категории, единицы
        try:
            df_tovar = pd.read_excel('import_data/Tovar.xlsx')
            
            # Поставщики
            suppliers = set(df_tovar['Поставщик'].dropna())
            for s in suppliers:
                Supplier.objects.get_or_create(name=s)
            self.stdout.write(self.style.SUCCESS(f'Импортировано {len(suppliers)} поставщиков'))
            
            # Производители
            manufacturers = set(df_tovar['Производитель'].dropna())
            for m in manufacturers:
                Manufacturer.objects.get_or_create(name=m)
            self.stdout.write(self.style.SUCCESS(f'Импортировано {len(manufacturers)} производителей'))
            
            # Категории
            categories = set(df_tovar['Категория товара'].dropna())
            for c in categories:
                Category.objects.get_or_create(name=c)
            self.stdout.write(self.style.SUCCESS(f'Импортировано {len(categories)} категорий'))
            
            # Единицы измерения
            units = set(df_tovar['Единица измерения'].dropna())
            for u in units:
                Unit.objects.get_or_create(name=u)
            self.stdout.write(self.style.SUCCESS(f'Импортировано {len(units)} единиц измерения'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Ошибка импорта справочников: {e}'))

        # 4. Товары с копированием фото
        self.stdout.write('Импорт товаров...')
        try:
            imported_products = 0
            # Создаем папку для медиа, если её нет
            os.makedirs(settings.MEDIA_ROOT, exist_ok=True)
            os.makedirs(os.path.join(settings.MEDIA_ROOT, 'products'), exist_ok=True)
            
            for _, row in df_tovar.iterrows():
                if pd.isna(row['Артикул']):
                    continue
                    
                supplier = Supplier.objects.get(name=row['Поставщик'])
                manufacturer = Manufacturer.objects.get(name=row['Производитель'])
                category = Category.objects.get(name=row['Категория товара'])
                unit = Unit.objects.get(name=row['Единица измерения'])
                
                # Обработка фото
                image_path = None
                if pd.notna(row['Фото']):
                    source_file = os.path.join('import_data/images', str(row['Фото']))
                    if os.path.exists(source_file):
                        # Генерируем имя для файла в media
                        filename = f"products/{row['Артикул']}_{row['Фото']}"
                        dest_file = os.path.join(settings.MEDIA_ROOT, filename)
                        
                        # Копируем файл
                        shutil.copy2(source_file, dest_file)
                        image_path = filename
                        self.stdout.write(f'  Скопировано фото: {row["Фото"]}')
                    else:
                        self.stdout.write(self.style.WARNING(f'  Файл не найден: {source_file}'))
                
                # Создаем товар
                product = Product.objects.create(
                    article=row['Артикул'],
                    name=row['Наименование товара'],
                    unit=unit,
                    price=float(row['Цена']) if pd.notna(row['Цена']) else 0,
                    supplier=supplier,
                    manufacturer=manufacturer,
                    category=category,
                    discount=int(row['Действующая скидка']) if pd.notna(row['Действующая скидка']) else 0,
                    quantity_in_stock=int(row['Кол-во на складе']) if pd.notna(row['Кол-во на складе']) else 0,
                    description=row['Описание товара'] if pd.notna(row['Описание товара']) else '',
                    image=image_path
                )
                imported_products += 1
                
            self.stdout.write(self.style.SUCCESS(f'Импортировано {imported_products} товаров'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Ошибка импорта товаров: {e}'))

        # 5. Пункты выдачи
        self.stdout.write('Импорт пунктов выдачи...')
        try:
            df_pickup = pd.read_excel('import_data/Пункты выдачи_import.xlsx', header=None)
            imported_points = 0
            for _, row in df_pickup.iterrows():
                PickupPoint.objects.get_or_create(address=row[0])
                imported_points += 1
            self.stdout.write(self.style.SUCCESS(f'Импортировано {imported_points} пунктов выдачи'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Ошибка импорта пунктов выдачи: {e}'))

        # 6. Заказы
        self.stdout.write('Импорт заказов...')
        try:
            df_orders = pd.read_excel('import_data/Заказ_import.xlsx')
            imported_orders = 0
            for _, row in df_orders.iterrows():
                user = User.objects.filter(full_name=row['ФИО авторизированного клиента']).first()
                if not user:
                    continue
                
                pickup_point = PickupPoint.objects.filter(address__icontains=row['Адрес пункта выдачи']).first()
                if not pickup_point:
                    continue
                
                order = Order.objects.create(
                    order_number=row['Номер заказа'],
                    order_date=pd.to_datetime(row['Дата заказа']),
                    delivery_date=pd.to_datetime(row['Дата доставки']),
                    pickup_point=pickup_point,
                    user=user,
                    pickup_code=str(row['Код для получения']),
                    status=row['Статус заказа']
                )
                imported_orders += 1
                
                # Парсим товары в заказе
                items_str = str(row['Артикул заказа'])
                parts = [p.strip() for p in items_str.split(',')]
                for i in range(0, len(parts), 2):
                    if i+1 < len(parts):
                        article = parts[i]
                        try:
                            quantity = int(parts[i+1])
                            product = Product.objects.filter(article=article).first()
                            if product:
                                OrderItem.objects.create(
                                    order=order,
                                    product=product,
                                    quantity=quantity
                                )
                        except:
                            pass
            self.stdout.write(self.style.SUCCESS(f'Импортировано {imported_orders} заказов'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Ошибка импорта заказов: {e}'))

        self.stdout.write(self.style.SUCCESS('Импорт завершён!'))