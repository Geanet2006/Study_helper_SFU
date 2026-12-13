"""Запускай этот файл. В config.py оставь свой TOKEN."""
import os  # Определяет операционную систему.
import tempfile  # Находит папку временных файлов пользователя.
from pathlib import Path  # Собирает путь к файлу блокировки.

import telebot  # Получает сообщения Telegram и отправляет ответы.
from telebot import types  # Создаёт клавиатуру с кнопками.
from requests.exceptions import RequestException  # Ошибки загрузки страницы СФУ.
from schedule import get_schedule  # Получает расписание из соседнего файла.

BUTTON = 'Узнать расписание'


class Person:
    def __init__(self):
        self.step = 'name'
        self.name = None
        self.age = None
        self.course = None
        self.group = None


# Анкеты хранятся в памяти до остановки программы.
users = {}


def lock_instance(file):
    # Система сама снимает блокировку при закрытии файла или процесса.
    if os.name == 'nt':
        import msvcrt  # Блокирует один байт файла в Windows.
        msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl  # Блокирует файл в Linux и macOS.
        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)


def create_bot(token):
    bot = telebot.TeleBot(token)

    @bot.message_handler(commands=['start'])
    def start(message):
        chat_id = message.chat.id
        if message.chat.type != 'private':
            bot.send_message(chat_id, 'Для регистрации напиши мне в личные сообщения.')
            return
        users[chat_id] = Person()
        bot.send_message(chat_id, 'Привет! Я твой помощник СФУ. Как тебя зовут?',
                         reply_markup=types.ReplyKeyboardRemove())

    def show_schedule(chat_id, group):
        bot.send_message(chat_id, f'🔍 Ищу расписание группы {group}…')
        try:
            text = get_schedule(group)
        except RequestException as error:
            print('Ошибка сайта СФУ:', error)
            text = 'Не удалось загрузить расписание. Попробуй позже.\nhttps://edu.sfu-kras.ru/timetable'

        # Делим длинный ответ на сообщения, по возможности между строками.
        while len(text) > 3500:
            end = text.rfind('\n', 1, 3501)
            if end < 1:
                end = 3500
            bot.send_message(chat_id, text[:end])
            text = text[end:].lstrip()
        if text:
            bot.send_message(chat_id, text)

    @bot.message_handler(content_types=['text'])
    def handle_message(message):
        chat_id = message.chat.id
        text = message.text.strip()
        person = users.get(chat_id)

        if message.chat.type != 'private':
            return
        if person is None:
            bot.send_message(chat_id, 'Напиши /start, чтобы начать.')
            return

        if text in (BUTTON, '/schedule', '📅 Расписание'):
            if person.step == 'done':
                # Здесь вызываем функцию и передаём группу из анкеты.
                show_schedule(chat_id, person.group)
            else:
                bot.send_message(chat_id, 'Сначала закончи анкету или начни заново через /start.')
            return

        if not text or len(text) > 100:
            bot.send_message(chat_id, 'Введи ответ длиной от 1 до 100 символов.')
            return

        if person.step == 'name':
            person.name = text
            person.step = 'age'
            bot.send_message(chat_id, 'Сколько тебе лет?')

        elif person.step == 'age':
            person.age = text
            person.step = 'course'
            bot.send_message(chat_id, 'На каком ты курсе?')

        elif person.step == 'course':
            person.course = text
            person.step = 'group'
            bot.send_message(chat_id, 'Какая у тебя группа? Например, КИ26/16/2Б.')

        elif person.step == 'group':
            person.group = text
            person.step = 'done'
            keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
            keyboard.add(types.KeyboardButton(BUTTON))
            bot.send_message(
                chat_id,
                f'Спасибо! Твои данные:\nИмя: {person.name}\n'
                f'Возраст: {person.age}\nКурс: {person.course}\n'
                f'Группа: {person.group}',
                reply_markup=keyboard,
            )
        else:
            bot.send_message(chat_id, 'Нажми «Узнать расписание» или введи /start для новой анкеты.')

    return bot


def main():
    from config import TOKEN  # Берём токен из твоего config.py только при запуске.
    token = TOKEN.strip()
    bot_id = token.split(':', 1)[0]
    if not bot_id.isdigit() or ':' not in token:
        raise SystemExit('Проверь значение TOKEN в config.py.')

    path = Path(tempfile.gettempdir()) / f'akira_{bot_id}.lock'
    with path.open('a+b') as file:
        file.seek(0)
        try:
            lock_instance(file)
        except (PermissionError, BlockingIOError):
            print('Akira уже запущена. Останови предыдущий запуск в PyCharm.')
            return

        bot = create_bot(token)
        print('Запускаю Akira. Для остановки нажми Ctrl+C.')
        # При конфликте останавливаем опрос, чтобы не повторять ошибку 409.
        bot.polling(non_stop=False)
        print('Опрос завершён. Если выше ошибка 409, останови другие копии бота с этим токеном.')


if __name__ == '__main__':
    main()
