from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from atlas.models import Cuisine, Dish, Recipe, Restaurant, Submission

RECIPE = {
    'kind': 'recipe', 'name': 'Weeknight Carbonara', 'dish': 'carbonara', 'cuisine': 'italian',
    'ingredients': 'eggs, guanciale', 'instructions': 'Toss off the heat.',
}


class SubmissionTests(TestCase):
    def setUp(self):
        cache.clear()  # resets the rate limit
        self.italian = Cuisine.objects.create(name='Italian')
        self.carbonara = Dish.objects.create(name='Carbonara', cuisine=self.italian)

    def submit(self, **data):
        return self.client.post('/api/submissions/', data, content_type='application/json')

    def review(self, action, *submissions):
        admin = get_user_model().objects.filter(username='boss').first()
        admin = admin or get_user_model().objects.create_superuser('boss', password='x')
        self.client.force_login(admin)
        return self.client.post(
            reverse('admin:atlas_submission_changelist'),
            {'action': action, '_selected_action': [s.pk for s in submissions]},
            follow=True,
        )

    def test_submission_is_hidden_until_approved(self):
        self.assertEqual(self.submit(**RECIPE).status_code, 201)
        submission = Submission.objects.get()
        self.assertEqual(submission.status, 'pending')
        self.assertEqual(self.client.get('/api/recipes/').json(), [])

        self.review('approve', submission)
        self.assertEqual(self.client.get('/api/recipes/').json()[0]['title'], RECIPE['name'])
        # Existing dish and cuisine are reused despite different capitalisation.
        self.assertEqual(Recipe.objects.get().dish, self.carbonara)
        self.assertEqual(Cuisine.objects.count(), 1)

    def test_approving_twice_publishes_once(self):
        self.submit(**RECIPE)
        submission = Submission.objects.get()
        self.review('approve', submission)
        self.assertContains(self.review('approve', submission), 'already reviewed')
        self.assertEqual(Recipe.objects.count(), 1)

    def test_rejected_submission_is_not_published(self):
        self.submit(kind='dish', name='Pho', cuisine='Vietnamese')
        self.review('reject', Submission.objects.get())
        self.assertEqual(Submission.objects.get().status, 'rejected')
        self.assertFalse(Dish.objects.filter(name='Pho').exists())

    def test_approve_dish_and_restaurant(self):
        self.submit(kind='dish', name='Pho', cuisine='Vietnamese')
        self.submit(kind='restaurant', name='Pho House', cuisine='Vietnamese', location='Oakland')
        self.review('approve', *Submission.objects.all())
        self.assertEqual(Dish.objects.get(name='Pho').cuisine.name, 'Vietnamese')
        self.assertEqual(Restaurant.objects.get().location, 'Oakland')

    def test_country_comes_from_the_cuisine(self):
        self.italian.country = 'Italy'
        self.italian.save()
        self.submit(**RECIPE)
        self.assertNotContains(self.review('approve', Submission.objects.get()), 'Set a country')
        for path in ('recipes', 'dishes', 'cuisines'):
            self.assertEqual(self.client.get(f'/api/{path}/').json()[0]['country'], 'Italy')

    def test_reviewer_is_told_when_a_new_cuisine_has_no_country(self):
        self.submit(kind='dish', name='Pho', cuisine='Vietnamese')
        self.assertContains(self.review('approve', Submission.objects.get()), 'Set a country')

    def test_missing_fields_are_reported(self):
        response = self.submit(kind='recipe', name='X', cuisine='Italian', dish='  ')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {'dish', 'ingredients', 'instructions'})

    def test_submitter_cannot_approve_or_read_the_queue(self):
        self.submit(**RECIPE, status='approved')
        self.assertEqual(Submission.objects.get().status, 'pending')
        self.assertEqual(self.client.get('/api/submissions/').status_code, 405)

    def test_admin_pages_load(self):
        self.submit(**RECIPE)
        submission = Submission.objects.get()
        self.review('reject', submission)
        self.assertEqual(self.client.get(reverse('admin:atlas_submission_change', args=[submission.pk])).status_code, 200)

    def test_rate_limit(self):
        codes = [self.submit(kind='dish', name='Pho', cuisine='Vietnamese').status_code for _ in range(31)]
        self.assertEqual(codes, [201] * 30 + [429])
