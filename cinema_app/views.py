from django.shortcuts import render
from rest_framework import generics, filters, status, permissions
from django.db.models import ProtectedError
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.shortcuts import get_object_or_404
from django.utils import timezone
from datetime import timedelta
from .models import User, Genre, Film, Episode, SubscriptionPlan, UserSubscription, WatchHistory
from .serializers import (
    RegisterSerializer, LoginSerializer, UserProfileSerializer,
    GenreSerializer, FilmListSerializer, FilmDetailSerializer,
    FilmCreateUpdateSerializer, EpisodeSerializer,
    SubscriptionPlanSerializer, UserSubscriptionSerializer,
    WatchHistorySerializer
)


def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_staff


# ─── AUTH ─────────────────────────────────────────────────────────────────────

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = (permissions.AllowAny,)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        tokens = get_tokens_for_user(user)
        return Response({
            'user': UserProfileSerializer(user).data,
            'tokens': tokens,
            'message': 'Muvaffaqiyatli ro\'yxatdan o\'tdingiz!'
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = (permissions.AllowAny,)

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        tokens = get_tokens_for_user(user)
        return Response({
            'user': UserProfileSerializer(user).data,
            'tokens': tokens,
            'message': 'Muvaffaqiyatli kirdingiz!'
        })


class LogoutView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        try:
            refresh_token = request.data.get('refresh')
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            pass
        return Response({'message': 'Muvaffaqiyatli chiqdingiz'})


class ProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = UserProfileSerializer

    def get_object(self):
        return self.request.user


# ─── JANRLAR ──────────────────────────────────────────────────────────────────
class GenreListView(generics.ListCreateAPIView):
    queryset = Genre.objects.all()
    serializer_class = GenreSerializer
    permission_classes = (permissions.AllowAny,) 


# ─── FILMLAR ──────────────────────────────────────────────────────────────────

class FilmListView(generics.ListCreateAPIView):
    queryset = Film.objects.prefetch_related('genres').all()
    filter_backends = (filters.SearchFilter, filters.OrderingFilter)
    search_fields = ('title', 'director', 'description')
    ordering_fields = ('created_at', 'rating', 'views_count', 'year')
    ordering = ('-created_at',)

    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAdminUser()]
        return [permissions.AllowAny()]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return FilmCreateUpdateSerializer
        return FilmListSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        genre = self.request.query_params.get('genre')
        film_type = self.request.query_params.get('type')
        year = self.request.query_params.get('year')
        is_featured = self.request.query_params.get('featured')

        if genre:
            qs = qs.filter(genres__slug=genre)
        if film_type:
            qs = qs.filter(film_type=film_type)
        if year:
            qs = qs.filter(year=year)
        if is_featured == 'true':
            qs = qs.filter(is_featured=True)
        return qs


class FilmDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Film.objects.prefetch_related('genres', 'episodes')
    lookup_field = 'slug'

    def get_permissions(self):
        if self.request.method in ('PUT', 'PATCH', 'DELETE'):
            return [permissions.IsAdminUser()]
        return [permissions.AllowAny()]

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return FilmCreateUpdateSerializer
        return FilmDetailSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        Film.objects.filter(pk=instance.pk).update(
            views_count=instance.views_count + 1
        )
        serializer = self.get_serializer(instance)
        return Response(serializer.data)


class FilmWatchView(APIView):
    """Video URL — obuna tekshiruvi bilan"""

    def get(self, request, slug):
        film = get_object_or_404(Film, slug=slug)

        if film.is_premium:
            if not request.user.is_authenticated:
                return Response(
                    {'detail': 'Tizimga kiring', 'require_login': True},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            if not request.user.has_active_subscription:
                return Response(
                    {'detail': 'Obuna kerak', 'require_subscription': True},
                    status=status.HTTP_402_PAYMENT_REQUIRED
                )

        return Response({
            'title': film.title,
            'video_url': film.video_url,
            'is_premium': film.is_premium,
        })


# ─── SUBSCRIPTION ─────────────────────────────────────────────────────────────

class SubscriptionPlanListView(generics.ListCreateAPIView):
    queryset = SubscriptionPlan.objects.filter(is_active=True)
    serializer_class = SubscriptionPlanSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAdminUser()]
        return [permissions.AllowAny()]


class SubscribeView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        plan_id = request.data.get('plan_id')
        try:
            plan = SubscriptionPlan.objects.get(id=plan_id, is_active=True)
        except SubscriptionPlan.DoesNotExist:
            return Response({'detail': 'Bunday plan mavjud emas'}, status=400)

        UserSubscription.objects.filter(
            user=request.user, is_active=True
        ).update(is_active=False)

        subscription = UserSubscription.objects.create(
            user=request.user,
            plan=plan,
            end_date=timezone.now() + timedelta(days=plan.days),
            is_active=True,
        )
        return Response({
            'message': f'{plan.name} obunasi faollashtirildi!',
            'subscription': UserSubscriptionSerializer(subscription).data
        }, status=status.HTTP_201_CREATED)


class MySubscriptionView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        sub = request.user.subscriptions.filter(is_active=True).first()
        if sub and sub.is_valid:
            return Response(UserSubscriptionSerializer(sub).data)
        return Response({'active': False, 'message': 'Faol obuna yo\'q'})

class SubscriptionPlanDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = SubscriptionPlan.objects.all()
    serializer_class = SubscriptionPlanSerializer


    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
            return Response({"message": "O'chirildi ✅"}, status=status.HTTP_204_NO_CONTENT)
        except ProtectedError:
            return Response(
                {"error": "Bu plan bog‘langan, o‘chirish mumkin emas ❌"},
                status=status.HTTP_400_BAD_REQUEST
            )

# ─── WATCH HISTORY ────────────────────────────────────────────────────────────

class WatchHistoryListView(generics.ListAPIView):
    serializer_class = WatchHistorySerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return WatchHistory.objects.filter(
            user=self.request.user
        ).select_related('film').order_by('-watched_at')


class UpdateProgressView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        film_id = request.data.get('film_id')
        progress = request.data.get('progress', 0)
        completed = request.data.get('completed', False)
        episode_id = request.data.get('episode_id', None)

        if not film_id:
            return Response({'detail': 'film_id kerak'}, status=400)

        try:
            history, _ = WatchHistory.objects.update_or_create(
                user=request.user,
                film_id=film_id,
                episode_id=episode_id,
                defaults={
                    'progress': progress,
                    'completed': completed,
                }
            )
            return Response({'status': 'ok', 'id': history.id})
        except Exception as e:
            return Response({'detail': str(e)}, status=400)

    def delete(self, request):
        WatchHistory.objects.filter(user=request.user).delete()
        return Response({'message': 'Tarix tozalandi'})

# ─── ADMIN STATISTIKA ─────────────────────────────────────────────────────────

class AdminStatsView(APIView):
    permission_classes = (permissions.IsAdminUser,)

    def get(self, request):
        return Response({
            'users': User.objects.count(),
            'films': Film.objects.count(),
            'active_subscriptions': UserSubscription.objects.filter(
                is_active=True, end_date__gt=timezone.now()
            ).count(),
            'premium_films': Film.objects.filter(is_premium=True).count(),
        })

# Create your views here.
