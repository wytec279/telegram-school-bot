
import telebot
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

# Токен берётся из секретов хостинга
TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("Не найден BOT_TOKEN!")

bot = telebot.TeleBot(TOKEN)

# Часовой пояс Екатеринбурга
TZ = ZoneInfo("Asia/Yekaterinburg")

DAYS = [
    "понедельник",
    "вторник",
    "среда",
    "четверг",
    "пятница",
    "суббота",
    "воскресенье"
]

# Файл сохранения расписания
FILE = "schedule.json"

# Начальное расписание
default_schedule = {
    "понедельник": [
        ["08:00", "Математика"],
        ["08:50", "Русский язык"],
        ["09:40", "История"]
    ],
    "вторник": [
        ["08:00", "Английский"],
        ["08:50", "Физика"]
    ],
    "среда": [
        ["08:00", "Биология"],
        ["08:50", "Математика"]
    ],
    "четверг": [
        ["08:00", "Информатика"],
        ["08:50", "География"]
    ],
    "пятница": [
        ["08:00", "Физкультура"],
        ["08:50", "Русский язык"]
    ],
    "суббота": [],
    "воскресенье": []
}


def save_schedule():
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(
            schedule,
            f,
            ensure_ascii=False,
            indent=4
        )


def load_schedule():
    if os.path.exists(FILE):
        try:
            with open(FILE, "r", encoding="utf-8") as f:
                data = json.load(f)

            if all(day in data for day in DAYS):
                return data
        except (ValueError, OSError):
            pass

    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(
            default_schedule,
            f,
            ensure_ascii=False,
            indent=4
        )

    return {day: list(default_schedule[day]) for day in DAYS}


schedule = load_schedule()

# Кто сейчас меняет расписание
editing = {}


def show_day(day):
    lessons = schedule[day]

    if not lessons:
        return f"🎉 На {day} уроков нет!"

    result = f"📚 Расписание на {day}:\n\n"

    for i, lesson in enumerate(lessons, 1):
        result += f"{i}. {lesson[0]} — {lesson[1]}\n"

    return result


def next_lesson():
    now = datetime.now(TZ)
    day = DAYS[now.weekday()]
    current_time = now.strftime("%H:%M")

    for lesson in schedule[day]:
        if lesson[0] > current_time:
            return (
                "⏰ Следующий урок:\n\n"
                f"📖 {lesson[1]}\n"
                f"🕒 {lesson[0]}"
            )

    return "🎉 На сегодня уроки закончились!"


@bot.message_handler(commands=["start", "help"])
def start(message):
    bot.send_message(
        message.chat.id,
        "Привет! 📚 Я твой школьный бот!\n\n"
        "📅 Напиши: сегодня, завтра или день недели.\n"
        "📖 Напиши: расписание.\n"
        "⏰ Напиши: следующий урок.\n"
        "✏️ Изменить день: /edit понедельник\n"
        "❌ Отменить изменение: отмена"
    )


@bot.message_handler(commands=["edit"])
def edit(message):
    parts = message.text.split(maxsplit=1)

    if len(parts) < 2:
        bot.send_message(
            message.chat.id,
            "Напиши, какой день изменить.\n"
            "Например: /edit понедельник"
        )
        return

    day = parts[1].lower().strip()

    if day not in DAYS:
        bot.send_message(message.chat.id, "Такого дня нет!")
        return

    editing[message.chat.id] = day

    bot.send_message(
        message.chat.id,
        f"✏️ Изменяем {day}.\n\n"
        "Отправь новое расписание одним сообщением.\n\n"
        "Пример:\n"
        "08:00 Математика\n"
        "08:50 Физика\n"
        "09:40 История\n\n"
        "Если выходной, напиши: выходной\n"
        "Для отмены напиши: отмена"
    )


@bot.message_handler(func=lambda message: True)
def answer(message):
    if not message.text:
        return

    chat_id = message.chat.id
    text = message.text.strip().lower()

    # Режим изменения расписания
    if chat_id in editing:

        if text == "отмена":
            del editing[chat_id]
            bot.send_message(chat_id, "Изменение отменено.")
            return

        day = editing[chat_id]

        if text == "выходной":
            schedule[day] = []
            save_schedule()
            del editing[chat_id]

            bot.send_message(
                chat_id,
                f"✅ {day.capitalize()} теперь выходной!"
            )
            return

        new_lessons = []

        for line in message.text.splitlines():
            parts = line.strip().split(maxsplit=1)

            if len(parts) != 2:
                bot.send_message(
                    chat_id,
                    "❌ Ошибка формата!\n"
                    "Пример: 08:00 Математика"
                )
                return

            time = parts[0]
            subject = parts[1]

            try:
                datetime.strptime(time, "%H:%M")
            except ValueError:
                bot.send_message(
                    chat_id,
                    "❌ Неправильное время!\n"
                    "Используй формат 08:00"
                )
                return

            new_lessons.append([time, subject])

        new_lessons.sort(key=lambda x: x[0])

        schedule[day] = new_lessons
        save_schedule()

        del editing[chat_id]

        bot.send_message(
            chat_id,
            "✅ Расписание сохранено!\n\n"
            + show_day(day)
        )
        return

    # Расписание на сегодня
    if text in ["сегодня", "расписание на сегодня"]:
        day = DAYS[datetime.now(TZ).weekday()]
        bot.send_message(chat_id, show_day(day))
        return

    # Расписание на завтра
    if text == "завтра":
        day = DAYS[(datetime.now(TZ).weekday() + 1) % 7]
        bot.send_message(chat_id, show_day(day))
        return

    # Следующий урок
    if text in [
        "следующий урок",
        "какой урок следующий",
        "какой следующий урок",
        "что дальше"
    ]:
        bot.send_message(chat_id, next_lesson())
        return

    # Всё расписание
    if text in ["расписание", "всё расписание"]:
        result = "📚 ВСЁ РАСПИСАНИЕ\n\n"

        for day in DAYS:
            result += show_day(day) + "\n\n"

        bot.send_message(chat_id, result)
        return

    # Выбранный день
    if text in DAYS:
        bot.send_message(chat_id, show_day(text))
        return

    bot.send_message(
        chat_id,
        "❓ Не понял команду.\n"
        "Напиши день недели, сегодня, завтра "
        "или следующий урок."
    )


print("Школьный бот запущен!")

bot.infinity_polling(skip_pending=True)

