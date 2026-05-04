from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import User, Genre, Film, Episode, SubscriptionPlan, UserSubscription, WatchHistory


# ─── AUTH ─────────────────────────────────────────────────────────────────────

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('id', 'email', 'username', 'password', 'password2')

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError({'password': 'Parollar mos kelmadi'})
        return data

    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        return user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = authenticate(username=data['username'], password=data['password'])
        if not user:
            raise serializers.ValidationError('Username yoki parol noto\'g\'ri')
        if not user.is_active:
            raise serializers.ValidationError('Hisob faol emas')
        data['user'] = user
        return data


class UserProfileSerializer(serializers.ModelSerializer):
    has_active_subscription = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = ('id', 'email', 'username', 'avatar', 'bio',
                  'has_active_subscription', 'date_joined',
                  'is_staff')  # ← QO'SHING
        read_only_fields = ('id', 'email', 'date_joined', 'is_staff')


# ─── JANR ─────────────────────────────────────────────────────────────────────

class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ('id', 'name', 'slug')


# ─── FILM ─────────────────────────────────────────────────────────────────────

class FilmListSerializer(serializers.ModelSerializer):
    genres = GenreSerializer(many=True, read_only=True)

    class Meta:
        model = Film
        fields = ('id', 'title', 'slug', 'poster', 'year', 'film_type',
                  'quality', 'is_premium', 'rating', 'views_count', 'genres')


class FilmDetailSerializer(serializers.ModelSerializer):
    genres = GenreSerializer(many=True, read_only=True)
    episodes = serializers.SerializerMethodField()

    class Meta:
        model = Film
        fields = ('id', 'title', 'slug', 'description', 'genres',
                  'poster', 'trailer_url', 'year', 'country', 'director',
                  'duration', 'quality', 'film_type', 'is_premium',
                  'rating', 'views_count', 'video_url', 'episodes', 'created_at')

    def get_episodes(self, obj):
        if obj.film_type == 'series':
            return EpisodeSerializer(obj.episodes.all(), many=True).data
        return []


class FilmCreateUpdateSerializer(serializers.ModelSerializer):
    genre_ids = serializers.ListField(
        child=serializers.IntegerField(), write_only=True, required=False
    )

    class Meta:
        model = Film
        fields = ('id', 'title', 'description', 'genre_ids', 'poster',
                  'trailer_url', 'year', 'country', 'director', 'duration',
                  'quality', 'film_type', 'is_premium', 'is_featured', 'video_url')

    def create(self, validated_data):
        genre_ids = validated_data.pop('genre_ids', [])
        film = Film.objects.create(**validated_data)
        if genre_ids:
            film.genres.set(genre_ids)
        return film

    def update(self, instance, validated_data):
        genre_ids = validated_data.pop('genre_ids', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if genre_ids is not None:
            instance.genres.set(genre_ids)
        return instance


# ─── EPISODE ──────────────────────────────────────────────────────────────────

class EpisodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Episode
        fields = ('id', 'season', 'episode_number', 'title', 'video_url', 'duration')


# ─── SUBSCRIPTION ─────────────────────────────────────────────────────────────
class SubscriptionPlanSerializer(serializers.ModelSerializer):
    days = serializers.ReadOnlyField()  # ← QO'SHING

    class Meta:
        model = SubscriptionPlan
        fields = ('id', 'name', 'period', 'price', 'description', 'features', 'days')


class UserSubscriptionSerializer(serializers.ModelSerializer):
    plan = SubscriptionPlanSerializer(read_only=True)
    is_valid = serializers.ReadOnlyField()
    days_left = serializers.ReadOnlyField()

    class Meta:
        model = UserSubscription
        fields = ('id', 'plan', 'start_date', 'end_date', 'is_active', 'is_valid', 'days_left')


# ─── WATCH HISTORY ────────────────────────────────────────────────────────────

class WatchHistorySerializer(serializers.ModelSerializer):
    film = FilmListSerializer(read_only=True)

    class Meta:
        model = WatchHistory
        fields = ('id', 'film', 'episode', 'watched_at', 'progress', 'completed')