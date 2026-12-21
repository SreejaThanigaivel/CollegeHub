from django.contrib import admin
from .models import (
    TimetableCell,
    SubscriberEmail,
    QuizAlert,
    FreeRoom,
    TimetableImage,
    DayHoliday,
    TimeSlotConfig,
)

admin.site.register(TimetableCell)
admin.site.register(SubscriberEmail)
admin.site.register(QuizAlert)
admin.site.register(FreeRoom)
admin.site.register(TimetableImage)
admin.site.register(DayHoliday)
admin.site.register(TimeSlotConfig)