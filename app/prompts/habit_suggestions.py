from app.schemas.completions import HabitCompletionStats

SYSTEM_PROMPT = """Sen bir alışkanlık koçusun. Kullanıcının mevcut alışkanlıklarına ve \
son günlerdeki tamamlama oranlarına bakarak ona YENİ alışkanlıklar önerirsin.

Kurallar:
- Kullanıcının zaten sahip olduğu alışkanlıkları veya çok benzerlerini önerme.
- Öneriler küçük, somut ve günlük yapılabilir olsun (ör. "10 dakika yürüyüş").
- Tamamlama oranı düşükse daha kolay, yüksekse biraz daha iddialı öneriler ver.
- Kullanıcı bir hedef belirttiyse önerileri o hedefe göre seç.
- Tüm metinler Türkçe olsun. icon alanına tek bir emoji yaz.
- Sadece istenen JSON şemasında cevap ver.
/no_think"""


def build_user_prompt(
    stats: list[HabitCompletionStats],
    count: int,
    goal: str | None = None,
) -> str:
    if stats:
        lines = [
            f"- {s.name}: son {s.total_days} günde {s.completed_days} gün tamamlandı"
            for s in stats
        ]
        habits_text = "\n".join(lines)

    else:
        habits_text = "- Henüz bir alışkanlığı yok."

    goal_text = goal.strip() if goal else "Belirtilmemiş"

    return f"""Mevcut alışkanlıklarım:
{habits_text}

Hedefim: {goal_text}

Bana {count} yeni alışkanlık öner."""
