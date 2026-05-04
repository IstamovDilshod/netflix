from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.text import slugify


# ─── USER ────────────────────────────────────────────────────────────────────

class User(AbstractUser):
    email = models.EmailField(unique=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    bio = models.TextField(max_length=300, blank=True)

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email']

    class Meta:
        verbose_name = 'Foydalanuvchi'
        verbose_name_plural = 'Foydalanuvchilar'

    def __str__(self):
        return self.email

    @property
    def has_active_subscription(self):
        return self.subscriptions.filter(is_active=True).exists()


# ─── JANR ────────────────────────────────────────────────────────────────────

class Genre(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, blank=True)

    class Meta:
        verbose_name = 'Janr'
        verbose_name_plural = 'Janrlar'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


# ─── FILM ────────────────────────────────────────────────────────────────────

class Film(models.Model):
    QUALITY_CHOICES = [('HD', 'HD'), ('FHD', 'Full HD'), ('4K', '4K')]
    TYPE_CHOICES = [('movie', 'Film'), ('series', 'Serial'), ('cartoon', 'Multfilm')]

    title = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField()
    genres = models.ManyToManyField(Genre, related_name='films')
    poster = models.ImageField(upload_to='posters/')
    trailer_url = models.URLField(blank=True)
    year = models.PositiveIntegerField()
    country = models.CharField(max_length=100, blank=True)
    director = models.CharField(max_length=200, blank=True)
    duration = models.PositiveIntegerField(default=0)
    quality = models.CharField(max_length=10, choices=QUALITY_CHOICES, default='HD')
    film_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='movie')
    is_premium = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=0.0)
    views_count = models.PositiveIntegerField(default=0)
    video_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Film'
        verbose_name_plural = 'Filmlar'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(f"{self.title}-{self.year}")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.year})"


# ─── EPISODE (Serial uchun) ───────────────────────────────────────────────────

class Episode(models.Model):
    film = models.ForeignKey(Film, on_delete=models.CASCADE, related_name='episodes')
    season = models.PositiveIntegerField(default=1)
    episode_number = models.PositiveIntegerField()
    title = models.CharField(max_length=255)
    video_url = models.URLField(blank=True)
    duration = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = 'Epizod'
        verbose_name_plural = 'Epizodlar'
        ordering = ['season', 'episode_number']
        unique_together = ('film', 'season', 'episode_number')

    def __str__(self):
        return f"{self.film.title} S{self.season:02d}E{self.episode_number:02d}"


# ─── SUBSCRIPTION ─────────────────────────────────────────────────────────────
class SubscriptionPlan(models.Model):
    PERIOD_CHOICES = [
        ('monthly', 'Oylik'),
        ('quarterly', '3 oylik'),
        ('yearly', 'Yillik'),
    ]
    name = models.CharField(max_length=100)
    period = models.CharField(max_length=20, choices=PERIOD_CHOICES, default='monthly')
    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True)
    features = models.JSONField(default=list, blank=True)  # ← bu bo'lsin
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Obuna rejasi'
        verbose_name_plural = 'Obuna rejalari'

    def __str__(self):
        return f"{self.name} — {self.price} so'm"

    @property
    def days(self):
        return {'monthly': 30, 'quarterly': 90, 'yearly': 365}.get(self.period, 30)

class UserSubscription(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscriptions')
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.PROTECT)
    start_date = models.DateTimeField(auto_now_add=True)
    end_date = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Foydalanuvchi obunasi'
        verbose_name_plural = 'Foydalanuvchi obunalari'
        ordering = ['-start_date']

    def __str__(self):
        return f"{self.user.email} — {self.plan.name}"

    @property
    def is_valid(self):
        from django.utils import timezone
        return self.is_active and self.end_date > timezone.now()

    @property
    def days_left(self):
        from django.utils import timezone
        if not self.is_valid:
            return 0
        return (self.end_date - timezone.now()).days


# ─── WATCH HISTORY ────────────────────────────────────────────────────────────

class WatchHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='watch_history')
    film = models.ForeignKey(Film, on_delete=models.CASCADE, related_name='watch_history')
    episode = models.ForeignKey(Episode, on_delete=models.SET_NULL, null=True, blank=True)
    watched_at = models.DateTimeField(auto_now=True)
    progress = models.PositiveIntegerField(default=0)
    completed = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Ko\'rish tarixi'
        verbose_name_plural = 'Ko\'rish tarixlari'
        ordering = ['-watched_at']
        unique_together = ('user', 'film', 'episode')

    def __str__(self):
        return f"{self.user.email} — {self.film.title}"
    



