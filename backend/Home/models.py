from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models import Q, UniqueConstraint

# ------------------------------------------------------------
# 1. Кастомный пользователь (лучше расширять AbstractUser)
# ------------------------------------------------------------
class User(AbstractUser):
    """
    Пользователь системы: может быть учеником, экспертом или админом.
    Используем роль вместо групп для упрощения (для учебного проекта).
    """
    ROLE_CHOICES = [
        ('student', 'Ученик'),
        ('expert', 'Эксперт'),
        ('admin', 'Администратор'),
    ]
    
    email = models.EmailField(unique=True, verbose_name="Email")
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='student',
        verbose_name="Роль"
    )
    first_name = models.CharField(max_length=100, verbose_name="Имя")
    last_name = models.CharField(max_length=100, verbose_name="Фамилия")

    # Админ использует стандартную учётку с ролью 'admin'
    # Убираем username, если хочешь вход по email (опционально)
    # Но для простоты оставим username (можно не использовать)

    def __str__(self):
        return f"{self.last_name} {self.first_name} ({self.get_role_display()})"

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"


# ------------------------------------------------------------
# 2. Конференция
# ------------------------------------------------------------
class Conference(models.Model):
    """
    Научная конференция: может быть несколько в году.
    """
    title = models.CharField(max_length=200, verbose_name="Название")
    description = models.TextField(blank=True, verbose_name="Описание")
    start_date = models.DateField(verbose_name="Дата начала")
    end_date = models.DateField(verbose_name="Дата окончания")
    submissions_open = models.BooleanField(
        default=True,
        verbose_name="Приём заявок открыт?"
    )

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Конференция"
        verbose_name_plural = "Конференции"


# ------------------------------------------------------------
# 3. Команда (проект)
# ------------------------------------------------------------
class Team(models.Model):
    """
    Команда участников (1–3 человека) с проектом.
    Привязана к одной конференции.
    """
    STATUS_CHOICES = [
        ('pending', 'Ожидает проверки'),
        ('approved', 'Одобрен'),
        ('rejected', 'Отклонён'),
    ]

    conference = models.ForeignKey(
        Conference,
        on_delete=models.CASCADE,
        related_name='teams',
        verbose_name="Конференция"
    )
    project_title = models.CharField(max_length=200, verbose_name="Название проекта")
    project_description = models.TextField(verbose_name="Описание проекта")
    section = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Секция / Направление"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name="Статус"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата подачи")

    def __str__(self):
        return f"{self.project_title} ({self.conference.title})"

    class Meta:
        verbose_name = "Команда / Проект"
        verbose_name_plural = "Команды / Проекты"

# ------------------------------------------------------------
# 4. Участник команды
# ------------------------------------------------------------
class TeamMember(models.Model):
    """
    Связь между пользователем (учеником) и командой.
    Один пользователь — только в одной команде на конференцию (ограничение в логике).
    """
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        limit_choices_to=Q(role='student'),  # только ученики могут быть участниками
        verbose_name="Ученик"
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name='members',
        verbose_name="Команда"
    )
    is_leader = models.BooleanField(
        default=False,
        verbose_name="Капитан команды"
    )

    class Meta:
        unique_together = ('user', 'team')  # один ученик — одна запись в команде
        verbose_name = "Участник команды"
        verbose_name_plural = "Участники команд"

    def __str__(self):
        return f"{self.user} в {self.team}"


# ------------------------------------------------------------
# 5. Оценка от эксперта
# ------------------------------------------------------------
class Evaluation(models.Model):
    """
    Оценка проекта экспертом по трём критериям (от 1 до 10).
    """
    expert = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        limit_choices_to=Q(role='expert'),  # только эксперты
        verbose_name="Эксперт"
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name='evaluations',
        verbose_name="Команда"
    )
    scientific_score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        verbose_name="Научность (1–10)"
    )
    originality_score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        verbose_name="Оригинальность (1–10)"
    )
    presentation_score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        verbose_name="Презентация (1–10)"
    )
    comment = models.TextField(blank=True, verbose_name="Комментарий")
    evaluated_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата оценки")

    @property
    def total_score(self):
        """Суммарный балл (можно использовать в админке или шаблонах)"""
        return self.scientific_score + self.originality_score + self.presentation_score

    class Meta:
        constraints = [
            UniqueConstraint(
                fields=['expert', 'team'],
                name='one_evaluation_per_expert_team'
            )
        ]
        verbose_name = "Оценка"
        verbose_name_plural = "Оценки"

    def __str__(self):
        return f"Оценка {self.expert} для {self.team}"


# ------------------------------------------------------------
# 6. Расписание выступлений (опционально, но полезно)
# ------------------------------------------------------------
class Schedule(models.Model):
    """
    Время и место выступления команды.
    """
    team = models.OneToOneField(
        Team,
        on_delete=models.CASCADE,
        related_name='schedule',
        verbose_name="Команда"
    )
    start_time = models.DateTimeField(verbose_name="Время начала доклада")
    room = models.CharField(max_length=100, blank=True, verbose_name="Аудитория")

    def __str__(self):
        return f"{self.team} — {self.start_time} в {self.room or '—'}"

    class Meta:
        verbose_name = "Расписание"
        verbose_name_plural = "Расписание"
