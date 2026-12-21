from django.db import models
from django.utils import timezone

DAYS_OF_WEEK = [
    ("MON", "Monday"),
    ("TUE", "Tuesday"),
    ("WED", "Wednesday"),
    ("THU", "Thursday"),
    ("FRI", "Friday"),
    ("SAT", "Saturday"),
]

DEFAULT_TIME_SLOTS = [
    ("08:00-09:00", "8:00 - 9:00"),
    ("09:00-10:00", "9:00 - 10:00"),
    ("10:00-11:00", "10:00 - 11:00"),
    ("11:00-12:00", "11:00 - 12:00"),
    ("12:00-13:00", "12:00 - 1:00"),
    ("13:00-14:00", "1:00 - 2:00"),
    ("14:00-15:00", "2:00 - 3:00"),
    ("15:00-16:00", "3:00 - 4:00"),
    ("16:00-17:00", "4:00 - 5:00"),
]


class TimeSlotConfig(models.Model):
    slot_code = models.CharField(max_length=15, unique=True)
    label = models.CharField(max_length=40)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.label} ({self.slot_code})"


class DayHoliday(models.Model):
    day = models.CharField(max_length=3, choices=DAYS_OF_WEEK, unique=True)
    is_holiday = models.BooleanField(default=False)
    note = models.CharField(max_length=120, blank=True, default="")

    def __str__(self):
        return f"{self.get_day_display()} - {'Holiday' if self.is_holiday else 'Working'}"


class TimetableCell(models.Model):
    day = models.CharField(max_length=3, choices=DAYS_OF_WEEK)
    time_slot = models.CharField(max_length=15)
    subject = models.CharField(max_length=100, blank=True, default="")
    room_number = models.CharField(max_length=30, blank=True, default="")
    timing = models.CharField(max_length=50, blank=True, default="")
    break_note = models.CharField(max_length=60, blank=True, default="")
    span = models.PositiveSmallIntegerField(
        choices=[(1, "1 Hr"), (2, "2 Hrs (Merge)")], default=1
    )
    color = models.CharField(max_length=7, default="#eff6ff")

    class Meta:
        unique_together = ("day", "time_slot")

    def __str__(self):
        return f"{self.get_day_display()} {self.time_slot} - {self.subject or 'Gap'}"


class SubscriberEmail(models.Model):
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=100, blank=True, default="")

    def __str__(self):
        return self.email


class QuizAlert(models.Model):
    subject = models.CharField(max_length=150)
    quiz_date = models.DateField(default=timezone.localdate)
    open_time = models.TimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    recipients_count = models.PositiveIntegerField(default=0)
    reminder_sent = models.BooleanField(default=False)

    class Meta:
        ordering = ["-quiz_date", "-open_time", "-created_at"]

    def __str__(self):
        return f"{self.subject} on {self.quiz_date} at {self.open_time.strftime('%I:%M %p')}"


class FreeRoom(models.Model):
    room_number = models.CharField(max_length=50)
    day = models.CharField(max_length=3, choices=DAYS_OF_WEEK, default="MON")
    timing = models.CharField(max_length=100)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.room_number} ({self.get_day_display()} | {self.timing})"


class TimetableImage(models.Model):
    title = models.CharField(max_length=150)
    image = models.ImageField(upload_to="timetables/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title