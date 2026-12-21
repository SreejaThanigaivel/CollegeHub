from datetime import datetime
from django.contrib import messages
from django.db import DatabaseError
from django.shortcuts import redirect, render
from django.utils import timezone
from .models import (
    DayHoliday,
    FreeRoom,
    QuizAlert,
    SubscriberEmail,
    TimetableCell,
    TimetableImage,
)

DAYS = [
    ("MON", "Monday"),
    ("TUE", "Tuesday"),
    ("WED", "Wednesday"),
    ("THU", "Thursday"),
    ("FRI", "Friday"),
    ("SAT", "Saturday"),
]

DEFAULT_SLOTS = [
    ("P1", "Period 1"),
    ("P2", "Period 2"),
    ("P3", "Period 3"),
    ("P4", "Period 4"),
    ("P5", "Period 5"),
    ("P6", "Period 6"),
    ("P7", "Period 7"),
    ("P8", "Period 8"),
    ("P9", "Period 9"),
]


def _get_time_slots():
    """
    Always return all 9 default periods so the grid never collapses when the
    database is empty or has only 1-2 saved cells.
    """
    slots = list(DEFAULT_SLOTS)
    known = {code for code, _ in slots}

    db_codes = (
        TimetableCell.objects.exclude(time_slot="")
        .values_list("time_slot", flat=True)
        .distinct()
    )
    for code in db_codes:
        if code not in known:
            slots.append((code, code))
            known.add(code)

    return slots


def timetable_view(request):
    if request.method == "POST" and request.POST.get("action") == "save_cell":
        day_code = request.POST.get("day", "")
        slot_code = request.POST.get("time_slot", "")
        subject = request.POST.get("subject", "").strip()
        room_number = request.POST.get("room_number", "").strip()
        timing = request.POST.get("timing", "").strip()
        break_note = request.POST.get("break_note", "").strip()
        color = request.POST.get("color", "#dbeafe").strip() or "#dbeafe"
        try:
            span = int(request.POST.get("span", 1))
        except ValueError:
            span = 1
        span = 2 if span == 2 else 1

        try:
            TimetableCell.objects.update_or_create(
                day=day_code,
                time_slot=slot_code,
                defaults={
                    "subject": subject,
                    "room_number": room_number,
                    "timing": timing,
                    "break_note": break_note,
                    "span": span,
                    "color": color,
                },
            )

            # Apply the chosen color to every cell with the same subject name
            if subject and color:
                TimetableCell.objects.filter(subject=subject).update(color=color)

            messages.success(request, "Timetable slot updated.")
        except DatabaseError:
            messages.error(request, "Could not update timetable slot.")
        return redirect("timetable")

    time_slots = _get_time_slots()
    cells_by_key = {
        (cell.day, cell.time_slot): cell for cell in TimetableCell.objects.all()
    }
    holidays = {h.day: h for h in DayHoliday.objects.all()}

    grid = []
    for day_code, day_label in DAYS:
        holiday = holidays.get(day_code)

        # Saturday is always a holiday
        if day_code == "SAT" or (holiday and holiday.is_holiday):
            holiday_text = (
                holiday.note if holiday and holiday.note else "Holiday"
            )
            grid.append({
                "day_code": day_code,
                "day_label": day_label,
                "is_holiday": True,
                "holiday_text": holiday_text,
                "cells": [],
            })
            continue

        row_cells = []
        skip_next = False

        for slot_code, slot_label in time_slots:
            if skip_next:
                skip_next = False
                continue

            saved = cells_by_key.get((day_code, slot_code))

            # Only merge-skip when the saved cell has a subject AND span=2
            span = 2 if (saved and saved.span == 2 and saved.subject) else 1
            if span == 2:
                skip_next = True

            row_cells.append({
                "day_code": day_code,
                "day_label": day_label,
                "slot_code": slot_code,
                "slot_label": slot_label,
                "subject": saved.subject if saved else "",
                "room_number": saved.room_number if saved else "",
                "timing": saved.timing if saved else "",
                "raw_timing": saved.timing if saved else "",
                "break_note": saved.break_note if saved else "",
                "span": span,
                "color": saved.color if saved and saved.color else "#dbeafe",
            })

        grid.append({
            "day_code": day_code,
            "day_label": day_label,
            "is_holiday": False,
            "holiday_text": "",
            "cells": row_cells,
        })

    return render(request, "campus_hub/timetable.html", {
        "grid": grid,
        "time_slots": time_slots,
        "slot_count": len(time_slots),
        "active_tab": "timetable",
    })


def quiz_view(request):
    if request.method == "POST":
        action = request.POST.get("action")

        if action == "add_email":
            email = request.POST.get("email", "").strip().lower()
            if email:
                try:
                    _, created = SubscriberEmail.objects.get_or_create(email=email)
                    if created:
                        messages.success(request, f"Added {email}.")
                    else:
                        messages.info(request, f"{email} is already in the list.")
                except DatabaseError:
                    messages.error(request, "Could not save subscriber email.")
            else:
                messages.error(request, "Please enter a valid email address.")
            return redirect("quiz")

        if action == "delete_email":
            email_id = request.POST.get("email_id")
            if email_id:
                SubscriberEmail.objects.filter(pk=email_id).delete()
                messages.success(request, "Removed email.")
            return redirect("quiz")

        if action == "delete_quiz":
            quiz_id = request.POST.get("quiz_id")
            if quiz_id:
                QuizAlert.objects.filter(pk=quiz_id).delete()
                messages.success(request, "Removed quiz reminder.")
            return redirect("quiz")

        if action == "send_quiz":
            subject_name = request.POST.get("subject", "").strip()
            date_str = request.POST.get("quiz_date", "").strip()
            time_str = request.POST.get("open_time", "").strip()

            if not subject_name or not date_str or not time_str:
                messages.error(request, "Subject, date, and time are required.")
                return redirect("quiz")

            try:
                parsed_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            except ValueError:
                messages.error(request, "Invalid quiz date format.")
                return redirect("quiz")

            parsed_time = None
            for fmt in ("%H:%M", "%H:%M:%S", "%I:%M %p"):
                try:
                    parsed_time = datetime.strptime(time_str, fmt).time()
                    break
                except ValueError:
                    continue

            if parsed_time is None:
                messages.error(request, "Invalid quiz time format.")
                return redirect("quiz")

            recipients_count = SubscriberEmail.objects.count()
            formatted_date = parsed_date.strftime("%b %d, %Y")
            formatted_time = parsed_time.strftime("%I:%M %p")

            if recipients_count:
                try:
                    QuizAlert.objects.create(
                        subject=subject_name,
                        quiz_date=parsed_date,
                        open_time=parsed_time,
                        recipients_count=recipients_count,
                        reminder_sent=False,
                    )
                    messages.success(
                        request,
                        f"Quiz scheduled for {formatted_date} at {formatted_time}. "
                        f"Email will go out 10 minutes before.",
                    )
                except DatabaseError:
                    messages.error(request, "Could not save quiz reminder.")
            else:
                messages.error(
                    request,
                    "No stored emails found. Please add at least one email below first.",
                )
            return redirect("quiz")

    subscribers = SubscriberEmail.objects.order_by("-id")
    quizzes = QuizAlert.objects.order_by("-created_at")
    return render(request, "campus_hub/quiz.html", {
        "subscribers": subscribers,
        "emails": subscribers,
        "quizzes": quizzes,
        "today": timezone.localdate().isoformat(),
        "today_str": timezone.localdate().isoformat(),
        "active_tab": "quiz",
    })


def free_rooms_view(request):
    if request.method == "POST":
        action = request.POST.get("action")

        if action == "create":
            room_number = request.POST.get("room_number", "").strip()
            day = request.POST.get("day", "MON")
            timing = request.POST.get("timing", "").strip()
            if room_number and timing:
                FreeRoom.objects.create(room_number=room_number, day=day, timing=timing)
                messages.success(request, f"Added room {room_number}.")
            else:
                messages.error(request, "Room number and timing are required.")
            return redirect("free_rooms")

        if action == "edit":
            room_id = request.POST.get("room_id")
            FreeRoom.objects.filter(pk=room_id).update(
                room_number=request.POST.get("room_number", "").strip(),
                day=request.POST.get("day", "MON"),
                timing=request.POST.get("timing", "").strip(),
            )
            messages.success(request, "Room updated.")
            return redirect("free_rooms")

        if action == "delete":
            room_id = request.POST.get("room_id")
            FreeRoom.objects.filter(pk=room_id).delete()
            messages.success(request, "Room deleted.")
            return redirect("free_rooms")

    rooms = FreeRoom.objects.all()
    return render(request, "campus_hub/free_rooms.html", {
        "rooms": rooms,
        "days": DAYS,
        "active_tab": "free_rooms",
    })


def image_timetables_view(request):
    if request.method == "POST":
        action = request.POST.get("action")

        if action == "upload":
            title = request.POST.get("title", "").strip()
            image = request.FILES.get("image")
            if title and image:
                TimetableImage.objects.create(title=title, image=image)
                messages.success(request, "Image uploaded.")
            else:
                messages.error(request, "Title and image are required.")
            return redirect("image_timetables")

        if action == "delete":
            img_id = request.POST.get("img_id")
            TimetableImage.objects.filter(pk=img_id).delete()
            messages.success(request, "Image deleted.")
            return redirect("image_timetables")

    images = TimetableImage.objects.order_by("-uploaded_at")
    return render(request, "campus_hub/image_timetables.html", {
        "images": images,
        "uploads": images,
        "active_tab": "uploads",
    })