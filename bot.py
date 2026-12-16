
import telebot
import json
import os
from datetime import datetime

bot = telebot.TeleBot("9228155354:AAFpTnHqNzyTTMPrF2eSoW3Vkgq759Bjymw")

DAYS = [
    "понедельник",
    "вторник",
    "среда",
    "четверг",
    "пятница",
    "суббота",
    "воскресенье"
]

FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "schedule.json"
)

default_schedule = {
    "понедельник": [
        ["08:00", "Математика"],
        ["08:50", "Русский язык"]
    ],
    "вторник": [
        ["08:00", "Английский"],
        ["08:50", "Физика"]
    ],
    "среда": [
        ["08:00", "История"]
    ],
    "четверг": [
        ["08:00", "Биология"]
    ],
    "пятница": [
        ["08:00", "Информатика"]
    ],
    "суббота": [],
    "воскресенье": []
}

def load_schedule():
    if os.path.exists(FILE):
        try:
            with open(FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if all(day in data for day in DAYS):
                return data
        except:
            pass

    save_schedule(default_schedule)
    return default_schedule.copy()

def save_schedule(data):
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

schedule = load_schedule()

# Запоминаем, кто сейчас меняет расписание
editing = {}


@bot.message_handler(commands=["start", "help"])
def start(message):
    bot.send_message(
        message.chat.id,
        "Привет! 📚 Я твой школьный бот!\n\n"
        "📅 Напиши: сегодня, завтра или день недели.\n"
        "⏰ Напиши: следующий урок.\n"
        "✏️ Изменить расписание:\n"
        "/изменить понедельник\n"
        "📖 Всё расписание: /расписание"
    )


@bot.message_handler(commands=["расписание"])
def all_schedule(message):
    result = "📚 ВСЁ РАСПИСАНИЕ\n\n"

    for day in DAYS:
        result += f"📅 {day.capitalize()}:\n"

        if schedule[day]:
            for i, lesson in enumerate(schedule[day], 1):
                result += f"{i}. {lesson[0]} — {lesson[1]}\n"
        else:
            result += "Выходной\n"

        result += "\n"

    bot.send_message(message.chat.id, result)


@bot.message_handler(commands=["изменить"])
def edit_schedule(message):
    parts = message.text.split(maxsplit=1)

    if len(parts) < 2:
        bot.send_message(
            message.chat.id,
            "Напиши день недели.\n"
            "Например: /изменить понедельник"
        )
        return

    day = parts[1].lower().strip()

    if day not in DAYS:
        bot.send_message(message.chat.id, "Такого дня нет!")
        return

    editing[message.chat.id] = day

    bot.send_message(
        message.chat.id,
        f"✏️ Меняем расписание на {day}.\n\n"
        "Отправь новое расписание одним сообщением.\n\n"
        "Пример:\n"
        "08:00 Математика\n"
        "08:50 Русский язык\n"
        "09:40 История\n\n"
        "Если выходной, напиши: выходной\n"
        "Для отмены напиши: отмена"
    )


@bot.message_handler(func=lambda message: True)
def answer(message):
    text = (message.text or "").strip().lower()
    chat_id = message.chat.id

    # Режим изменения расписания
    if chat_id in editing:

        if text == "отмена":
            del editing[chat_id]
            bot.send_message(chat_id, "Изменение отменено.")
            return

        day = editing[chat_id]

        if text == "выходной":
            schedule[day] = []
            save_schedule(schedule)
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
                    "❌ Неправильный формат!\n"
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
                    "❌ Время должно быть в формате 08:00"
                )
                return

            new_lessons.append([time, subject])

        new_lessons.sort(key=lambda x: x[0])

        schedule[day] = new_lessons
        save_schedule(schedule)
        del editing[chat_id]

        bot.send_message(
            chat_id,
            f"✅ Расписание на {day} изменено и сохранено!\n\n"
            + "\n".join(
                f"{i}. {lesson[0]} — {lesson[1]}"
                for i, lesson in enumerate(new_lessons, 1)
            )
        )
        return

    # Сегодня
    if text in ["сегодня", "расписание на сегодня"]:
        day = DAYS[datetime.now().weekday()]

    # Завтра
    elif text == "завтра":
        day = DAYS[(datetime.now().weekday() + 1) % 7]

    # Следующий урок
    elif text in [
        "следующий урок",
        "какой урок следующий",
        "что дальше"
    ]:
        now = datetime.now()
        day = DAYS[now.weekday()]
        current_time = now.strftime("%H:%M")

        for lesson in schedule[day]:
            if lesson[0] > current_time:
                bot.send_message(
                    chat_id,
                    f"⏰ Следующий урок:\n\n"
                    f"📖 {lesson[1]}\n"
                    f"🕒 {lesson[0]}"
                )
                return

        bot.send_message(chat_id, "🎉 На сегодня уроки закончились!")
        return

    elif text in DAYS:
        day = text

    else:
        bot.send_message(
            chat_id,
            "Не понял команду 😅\n"
            "Напиши день недели или «сегодня»."
        )
        return

    # Отправляем расписание
    lessons = schedule[day]

    if not lessons:
        bot.send_message(chat_id, f"🎉 На {day} уроков нет!")
        return

    result = f"📚 Расписание на {day}:\n\n"

    for i, lesson in enumerate(lessons, 1):
        result += f"{i}. {lesson[0]} — {lesson[1]}\n"

    bot.send_message(chat_id, result)


print("Бот запущен!")
bot.infinity_polling(skip_pending=True)


