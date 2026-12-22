from django.shortcuts import render

from atlas.models import Cuisine, Dish, Recipe


def home(request):
    return render(request, 'atlas/home.html', {
        'recipes': Recipe.objects.select_related('dish__cuisine'),
        'dishes': Dish.objects.select_related('cuisine').prefetch_related('recipes'),
        'cuisines': Cuisine.objects.prefetch_related('dishes'),
    })
