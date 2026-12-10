"""
Geliştirme için örnek veri: son 20 günün alışkanlık ve tamamlama kayıtları.

Çalıştır:  uv run python -m app.seed
Her çalıştırmada SEED_USER_ID'nin verisini silip baştan oluşturur.
"""

import random
from datetime import date, timedelta

from sqlalchemy import delete, select

import app.models  # noqa: F401  -> modeller Base'e kaydolsun
from app.core.db import Base, SessionLocal, engine
from app.models.habit import Habit
from app.models.habit_completion import HabitCompletion

SEED_USER_ID = 1
DAYS = 20
rng = random.Random(42)  # sabit seed -> her çalıştırmada aynı veri


# Her alışkanlığın bir "davranış profili" var: gün indeksine (0 = 20 gün önce,
# 19 = bugün) ve haftanın gününe göre o gün tamamlanma olasılığı.
def every_day(p):
    return lambda i, d: p


def weekdays_only(p):
    return lambda i, d: p if d.weekday() < 5 else 0.1


def on_days(weekdays, p):
    return lambda i, d: p if d.weekday() in weekdays else 0.05


def trend(start, end):  # olasılık 20 gün boyunca start'tan end'e kayar
    return lambda i, d: start + (end - start) * i / (DAYS - 1)


HABITS = [
    # (ad, ikon, renk, açıklama, arşivli mi, profil)
    (
        "Su iç (2 litre)",
        "💧",
        "#2196F3",
        "Gün boyunca 2 litre su",
        False,
        every_day(0.9),
    ),
    (
        "Kitap oku (20 sayfa)",
        "📚",
        "#795548",
        "Yatmadan önce 20 sayfa",
        False,
        every_day(0.6),
    ),
    (
        "Sabah yürüyüşü",
        "🚶",
        "#4CAF50",
        "30 dakika tempolu yürüyüş",
        False,
        weekdays_only(0.75),
    ),
    (
        "Spor salonu",
        "🏋️",
        "#F44336",
        "Pzt / Çar / Cum antrenman",
        False,
        on_days({0, 2, 4}, 0.85),
    ),
    (
        "Meditasyon",
        "🧘",
        "#9C27B0",
        "10 dakika nefes egzersizi",
        False,
        trend(0.7, 0.1),
    ),  # motivasyon düşüyor
    (
        "İngilizce kelime",
        "🇬🇧",
        "#FF9800",
        "Günde 15 yeni kelime",
        False,
        trend(0.2, 0.9),
    ),  # toparlanıyor
    (
        "Şeker yememek",
        "🍬",
        "#E91E63",
        "Arşivlendi, istatistiğe girmemeli",
        True,
        every_day(0.3),
    ),
]


def seed() -> None:
    Base.metadata.create_all(bind=engine)  # tablolar yoksa oluştur
    today = date.today()
    start = today - timedelta(days=DAYS - 1)

    with SessionLocal() as session:
        # Önce bu kullanıcının eski verisini temizle. Toplu delete() ORM cascade'ini
        # tetiklemediği için önce completions'ı, sonra habits'i siliyoruz.
        old_ids = session.scalars(
            select(Habit.id).where(Habit.user_id == SEED_USER_ID)
        ).all()
        if old_ids:
            session.execute(
                delete(HabitCompletion).where(HabitCompletion.habit_id.in_(old_ids))
            )
            session.execute(delete(Habit).where(Habit.id.in_(old_ids)))

        summary = []
        for name, icon, color, description, archived, profile in HABITS:
            habit = Habit(
                user_id=SEED_USER_ID,
                name=name,
                icon=icon,
                color=color,
                description=description,
                archived=archived,
            )
            session.add(habit)
            session.flush()  # habit.id'yi almak için

            done_days = []
            for i in range(DAYS):
                day = start + timedelta(days=i)
                if rng.random() < profile(i, day):
                    done_days.append(day)
            session.add_all(
                HabitCompletion(habit_id=habit.id, completion_date=d) for d in done_days
            )

            last7 = sum(1 for d in done_days if d > today - timedelta(days=7))
            summary.append((name, len(done_days), last7, archived))

        session.commit()

    print(f"{start} → {today} arası, user_id={SEED_USER_ID}\n")
    print(f"{'Alışkanlık':<24}{'20 gün':>8}{'Son 7':>8}")
    for name, total, last7, archived in summary:
        tag = "  (arşiv)" if archived else ""
        print(f"{name:<24}{total:>8}{last7:>8}{tag}")


if __name__ == "__main__":
    seed()
