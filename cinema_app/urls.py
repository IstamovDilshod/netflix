from django.urls import path
from .views import (
    RegisterView, LoginView, LogoutView, ProfileView,
    GenreListView,
    FilmListView, FilmDetailView, FilmWatchView, SubscriptionPlanDetailView,
    SubscriptionPlanListView, SubscribeView, MySubscriptionView,
    WatchHistoryListView, UpdateProgressView,
    AdminStatsView, 
)

urlpatterns = [ 
    # Auth
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('profile/', ProfileView.as_view(), name='profile'),

    # Janrlar
    path('genres/', GenreListView.as_view(), name='genre-list'),

    # Filmlar
    path('films/', FilmListView.as_view(), name='film-list'),
    path('films/<slug:slug>/', FilmDetailView.as_view(), name='film-detail'),
    path('films/<slug:slug>/watch/', FilmWatchView.as_view(), name='film-watch'),

    # Subscription
    path('subscriptions/', SubscriptionPlanListView.as_view(), name='subscription-plans'),
    path('subscriptions/plans/', SubscriptionPlanListView.as_view()),
    path('subscriptions/subscribe/', SubscribeView.as_view(), name='subscribe'),
    path('subscriptions/my/', MySubscriptionView.as_view(), name='my-subscription'),
    path('subscriptions/plans/<int:pk>/', SubscriptionPlanDetailView.as_view()),


    # Tarix
    path('history/', WatchHistoryListView.as_view(), name='watch-history'),
    path('history/progress/', UpdateProgressView.as_view(), name='update-progress'),
    path('history/clear/', UpdateProgressView.as_view(), name='clear-history'),

    # Admin
    path('admin/stats/', AdminStatsView.as_view(), name='admin-stats'),
]