from datetime import datetime, timedelta
import os
import sys
from pathlib import Path
import django
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "college_portal.settings")
django.setup()

from campus_hub.models import QuizAlert, SubscriberEmail  # noqa: E402


def main():
    now = timezone.localtime()
    recipients = list(SubscriberEmail.objects.values_list("email", flat=True))
    if not recipients:
        return

    quizzes = QuizAlert.objects.filter(reminder_sent=False, quiz_date=now.date())
    for quiz in quizzes:
        quiz_dt = timezone.make_aware(
            datetime.combine(quiz.quiz_date, quiz.open_time),
            timezone.get_current_timezone(),
        )
        send_at = quiz_dt - timedelta(minutes=10)
        if send_at <= now <= quiz_dt:
            formatted_time = quiz.open_time.strftime("%I:%M %p")
            formatted_date = quiz.quiz_date.strftime("%b %d, %Y")
            send_mail(
                subject=f"Quiz in 10 mins: {quiz.subject} ({formatted_time})",
                message=(
                    f"Hello,\n\n"
                    f"Reminder: '{quiz.subject}' starts in 10 minutes "
                    f"({formatted_date} at {formatted_time}).\n\n"
                    f"- College Portal"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=recipients,
                fail_silently=False,
            )
            quiz.reminder_sent = True
            quiz.recipients_count = len(recipients)
            quiz.save(update_fields=["reminder_sent", "recipients_count"])


if __name__ == "__main__":
    main()
