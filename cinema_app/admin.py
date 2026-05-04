from django.contrib import admin
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Genre, Film, Episode, SubscriptionPlan, UserSubscription, WatchHistory


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'username', 'is_active', 'is_staff', 'date_joined')
    list_filter = ('is_active', 'is_staff')
    search_fields = ('email', 'username')
    ordering = ('-date_joined',)
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Qo\'shimcha', {'fields': ('avatar', 'bio')}),
    )


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Film)
class FilmAdmin(admin.ModelAdmin):
    list_display = ('title', 'year', 'film_type', 'is_premium', 'is_featured', 'views_count', 'rating')
    list_filter = ('film_type', 'is_premium', 'is_featured', 'year')
    search_fields = ('title', 'director')
    prepopulated_fields = {'slug': ('title',)}
    filter_horizontal = ('genres',)
    list_editable = ('is_premium', 'is_featured')


@admin.register(Episode)
class EpisodeAdmin(admin.ModelAdmin):
    list_display = ('film', 'season', 'episode_number', 'title', 'duration')
    list_filter = ('season',)
    search_fields = ('film__title', 'title')


@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'period', 'price', 'is_active')
    list_editable = ('is_active',)


@admin.register(UserSubscription)
class UserSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'plan', 'start_date', 'end_date', 'is_active')
    list_filter = ('is_active', 'plan')
    search_fields = ('user__email',)


@admin.register(WatchHistory)
class WatchHistoryAdmin(admin.ModelAdmin):
    list_display = ('user', 'film', 'watched_at', 'progress', 'completed')
    list_filter = ('completed',)
    search_fields = ('user__email', 'film__title')
# Register your models here.
