import telebot
from telebot import types
from config import TOKEN


# Библиотека для создания и управления Telegram-ботом
import telebot

# Библиотека для отправки HTTP-запросов и получения содержимого сайтов
import requests

# Класс для разбора HTML-кода и поиска элементов на странице
from bs4 import BeautifulSoup

# Функция для преобразования относительных ссылок в абсолютные
from urllib.parse import urljoin

# Импорт секретного токена Telegram-бота из файла config.py
from config import TOKEN

# Модуль для создания кнопок, клавиатур и других элементов Telegram
from telebot import types

# Функция для запуска и автоматического управления браузером
from playwright.sync_api import sync_playwright

bot = telebot.TeleBot(TOKEN)


class Person:
    def __init__(self):
        self.step = 'name'
        self.name = None
        self.age = None
        self.course = None
        self.group = None


users = {}


@bot.message_handler(commands=['start'])
def start(message):
    chat_id = message.chat.id
    users[chat_id] = Person()
    bot.send_message(
        chat_id, 'Привет! Я твой помощник СФУ. Как тебя зовут?',
        reply_markup=types.ReplyKeyboardRemove(),
    )


@bot.message_handler(content_types=['text'])
def handle_message(message):
    chat_id = message.chat.id
    text = message.text.strip()
    person = users.get(chat_id)

    if person is None:
        bot.send_message(chat_id, 'Напиши /start, чтобы начать.')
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
        bot.send_message(chat_id, 'Какая у тебя группа?')

    elif person.step == 'group':
        person.group = text
        person.step = 'done'
        keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
        keyboard.add(types.KeyboardButton('Узнать расписание'))
        bot.send_message(
            chat_id,
            f'Спасибо! Твои данные:\nИмя: {person.name}\n'
            f'Возраст: {person.age}\nКурс: {person.course}\n'
            f'Группа: {person.group}',
            reply_markup=keyboard,
        )

    elif person.step == 'done' and text == 'Узнать расписание':
        bot.send_message(chat_id, 'Расписание пока не подключено.')


bot.infinity_polling()