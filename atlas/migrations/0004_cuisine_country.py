from django.db import migrations, models

COUNTRIES = {"Italian": "Italy", "Indian": "India", "Chinese": "China"}


def set_countries(apps, schema_editor):
    Cuisine = apps.get_model("atlas", "Cuisine")
    for name, country in COUNTRIES.items():
        Cuisine.objects.filter(name=name).update(country=country)


class Migration(migrations.Migration):

    dependencies = [
        ("atlas", "0003_restaurant_submission"),
    ]

    operations = [
        migrations.AddField(
            model_name="cuisine",
            name="country",
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.RunPython(set_countries, migrations.RunPython.noop),
    ]
