from rest_framework import mixins, serializers, viewsets
from rest_framework.throttling import AnonRateThrottle

from atlas.models import Cuisine, Dish, Recipe, Submission


class RecipeSerializer(serializers.ModelSerializer):
    dish = serializers.CharField(source='dish.name')
    cuisine = serializers.CharField(source='dish.cuisine.name')
    country = serializers.CharField(source='dish.cuisine.country')

    class Meta:
        model = Recipe
        fields = ['id', 'title', 'dish', 'cuisine', 'country', 'ingredients', 'instructions']


class DishSerializer(serializers.ModelSerializer):
    cuisine = serializers.CharField(source='cuisine.name')
    country = serializers.CharField(source='cuisine.country')
    recipes = serializers.SlugRelatedField(slug_field='title', many=True, read_only=True)

    class Meta:
        model = Dish
        fields = ['id', 'name', 'cuisine', 'country', 'recipes']


class CuisineSerializer(serializers.ModelSerializer):
    dishes = serializers.SlugRelatedField(slug_field='name', many=True, read_only=True)

    class Meta:
        model = Cuisine
        fields = ['id', 'name', 'country', 'dishes']


class RecipeViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Recipe.objects.select_related('dish__cuisine')
    serializer_class = RecipeSerializer


class DishViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Dish.objects.select_related('cuisine').prefetch_related('recipes')
    serializer_class = DishSerializer


class CuisineViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Cuisine.objects.prefetch_related('dishes')
    serializer_class = CuisineSerializer


class SubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Submission
        fields = ['kind', 'name', 'cuisine', 'dish', 'ingredients', 'instructions', 'location']

    def validate(self, attrs):
        needed = Submission.EXTRA_FIELDS[attrs['kind']]
        missing = [f for f in needed if not attrs.get(f)]
        if missing:
            raise serializers.ValidationError({f: ['This field is required.'] for f in missing})
        return {k: v for k, v in attrs.items() if k in ('kind', 'name', 'cuisine', *needed)}


class SubmissionThrottle(AnonRateThrottle):
    scope = 'submissions'
    rate = '30/hour'


class SubmissionViewSet(mixins.CreateModelMixin, viewsets.GenericViewSet):
    """Create only: submissions can be sent in, but only read in the admin."""

    queryset = Submission.objects.all()
    serializer_class = SubmissionSerializer
    authentication_classes = []
    throttle_classes = [SubmissionThrottle]
