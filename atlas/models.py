from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone
from pygments.lexers import get_all_lexers
from pygments.styles import get_all_styles 

DISHES = ['Spaghetti', 'Butter Chicken', 'Mapo Tofu']
COUNTRY_CHOICES = ((0, 'Italy'), (1, 'India'), (2, 'China'))

class Atlas(models.Model):
    created = models.DateTimeField(auto_now_add=True)
    dishes = models.BooleanField(
        choices = COUNTRY_CHOICES, default='python', max_length=100
    )

class Meta:
    ordering = ['created']


class Cuisine(models.Model):
    name = models.CharField(max_length=100, unique=True)
    # Dishes and recipes get their country from here. Blank until a reviewer sets it.
    country = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Dish(models.Model):
    name = models.CharField(max_length=100)
    cuisine = models.ForeignKey(Cuisine, on_delete=models.PROTECT, related_name='dishes')

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'dishes'
        constraints = [
            models.UniqueConstraint(fields=['name', 'cuisine'], name='unique_dish_per_cuisine'),
        ]

    def __str__(self):
        return self.name


class Recipe(models.Model):
    title = models.CharField(max_length=100)
    dish = models.ForeignKey(Dish, on_delete=models.CASCADE, related_name='recipes')
    ingredients = models.TextField()
    instructions = models.TextField()
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created']

    def __str__(self):
        return self.title


class Restaurant(models.Model):
    name = models.CharField(max_length=100)
    cuisine = models.ForeignKey(Cuisine, on_delete=models.PROTECT, related_name='restaurants')
    location = models.CharField(max_length=200)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Submission(models.Model):
    """Something a user sent in. Nothing is published until it is approved."""

    class Kind(models.TextChoices):
        RECIPE = 'recipe'
        DISH = 'dish'
        RESTAURANT = 'restaurant'

    class Status(models.TextChoices):
        PENDING = 'pending'
        APPROVED = 'approved'
        REJECTED = 'rejected'

    # Fields each kind needs, besides name and cuisine.
    EXTRA_FIELDS = {
        Kind.RECIPE: ['dish', 'ingredients', 'instructions'],
        Kind.DISH: [],
        Kind.RESTAURANT: ['location'],
    }

    kind = models.CharField(max_length=20, choices=Kind.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    name = models.CharField(max_length=100)
    cuisine = models.CharField(max_length=100)
    dish = models.CharField(max_length=100, blank=True)
    ingredients = models.TextField(max_length=5000, blank=True)
    instructions = models.TextField(max_length=10000, blank=True)
    location = models.CharField(max_length=200, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    reviewed = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created']

    def __str__(self):
        return self.name

    def clean(self):
        missing = [f for f in self.EXTRA_FIELDS.get(self.kind, []) if not getattr(self, f).strip()]
        if missing:
            raise ValidationError({f: 'This field is required.' for f in missing})

    def approve(self):
        """Publish this submission, reusing any cuisine or dish that already exists."""
        with transaction.atomic():
            self._mark(self.Status.APPROVED)
            cuisine = (
                Cuisine.objects.filter(name__iexact=self.cuisine).first()
                or Cuisine.objects.create(name=self.cuisine)
            )
            if self.kind == self.Kind.RESTAURANT:
                Restaurant.objects.create(name=self.name, cuisine=cuisine, location=self.location)
                return
            dish_name = self.dish if self.kind == self.Kind.RECIPE else self.name
            dish = (
                cuisine.dishes.filter(name__iexact=dish_name).first()
                or cuisine.dishes.create(name=dish_name)
            )
            if self.kind == self.Kind.RECIPE:
                dish.recipes.create(
                    title=self.name, ingredients=self.ingredients, instructions=self.instructions,
                )

    def reject(self):
        self._mark(self.Status.REJECTED)

    def _mark(self, status):
        # Filtering on pending stops a double click from publishing twice.
        now = timezone.now()
        updated = Submission.objects.filter(pk=self.pk, status=self.Status.PENDING).update(
            status=status, reviewed=now,
        )
        if not updated:
            raise ValueError('This submission has already been reviewed.')
        self.status, self.reviewed = status, now


SAMPLE_RECIPES = [
    {
        'title': 'Spaghetti with Tomato and Basil',
        'dish': 'Spaghetti',
        'cuisine': 'Italian',
        'ingredients': 'spaghetti, tomatoes, garlic, olive oil, basil, parmesan',
        'instructions': (
            'Boil the spaghetti until al dente. Cook the garlic in olive oil, '
            'add the tomatoes and simmer for 20 minutes. Toss with the pasta '
            'and top with basil and parmesan.'
        ),
    },
    {
        'title': 'Classic Butter Chicken',
        'dish': 'Butter Chicken',
        'cuisine': 'Indian',
        'ingredients': 'chicken, yogurt, garam masala, butter, onion, garlic, ginger, tomato puree, cream',
        'instructions': (
            'Marinate the chicken in yogurt and garam masala, then brown it in '
            'butter and set aside. Cook the onion, garlic and ginger, add the '
            'tomato puree and simmer. Return the chicken, stir in the cream '
            'and simmer until cooked through.'
        ),
    },
    {
        'title': 'Mapo Tofu with Pork',
        'dish': 'Mapo Tofu',
        'cuisine': 'Chinese',
        'ingredients': 'soft tofu, ground pork, doubanjiang, garlic, ginger, stock, cornstarch, Sichuan pepper, scallions',
        'instructions': (
            'Brown the pork, then fry the doubanjiang, garlic and ginger until '
            'fragrant. Add the stock and cubed tofu and simmer for 5 minutes. '
            'Thicken with a cornstarch slurry and finish with Sichuan pepper '
            'and scallions.'
        ),
    },
]
