from django import forms
from .models import Product, Category, Manufacturer, Supplier, Unit
from PIL import Image
import os
from django.conf import settings

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['article', 'name', 'category', 'description', 'manufacturer',
                  'supplier', 'price', 'unit', 'quantity_in_stock', 'discount', 'image']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # заполняем выпадающие списки
        self.fields['category'].queryset = Category.objects.all()
        self.fields['manufacturer'].queryset = Manufacturer.objects.all()
        self.fields['supplier'].queryset = Supplier.objects.all()
        self.fields['unit'].queryset = Unit.objects.all()

    def clean_price(self):
        price = self.cleaned_data['price']
        if price < 0:
            raise forms.ValidationError('Цена не может быть отрицательной')
        return price

    def clean_quantity_in_stock(self):
        qty = self.cleaned_data['quantity_in_stock']
        if qty < 0:
            raise forms.ValidationError('Количество не может быть отрицательным')
        return qty

    def save(self, commit=True):
        instance = super().save(commit=False)
        # обработка изображения
        if 'image' in self.files:
            image_file = self.files['image']
            # открываем с помощью PIL
            img = Image.open(image_file)
            # изменяем размер до 300x200 с сохранением пропорций (обрезка)
            img.thumbnail((300, 200), Image.Resampling.LANCZOS)
            # создаем имя файла на основе артикула
            ext = os.path.splitext(image_file.name)[1]
            filename = f"{instance.article}_{instance.pk}{ext}" if instance.pk else f"{instance.article}_new{ext}"
            filepath = os.path.join(settings.MEDIA_ROOT, 'products', filename)
            # удаляем старое изображение, если оно есть и мы его заменяем
            if instance.pk and instance.image:
                old_path = instance.image.path
                if os.path.exists(old_path) and old_path != filepath:
                    os.remove(old_path)
            # сохраняем новое изображение
            img.save(filepath)
            instance.image = f"products/{filename}"
        if commit:
            instance.save()
        return instance