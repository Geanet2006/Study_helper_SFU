"""Запрашивает страницу только при вызове get_schedule()."""
import re  # Ищет время занятий в тексте таблицы.
from urllib.parse import urljoin, urlsplit  # Собирают ссылку и проверяют адрес сайта.

import requests  # Загружает страницы СФУ.
from bs4 import BeautifulSoup  # Находит ссылки и таблицы в HTML.

URL = 'https://edu.sfu-kras.ru/timetable'
GROUP = 'КИ26-16/2Б'


def load_page(url):
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    return BeautifulSoup(response.content, 'html.parser', from_encoding='utf-8'), response.url


def get_schedule(group):
    page, address = load_page(URL)
    for link in page.select('a[href]'):
        if ''.join(link.stripped_strings).replace(' ', '') != GROUP:
            continue
        target = urljoin(address, link['href'])
        parts = urlsplit(target)
        if parts.scheme != 'https' or parts.hostname != 'edu.sfu-kras.ru':
            continue
        if target.split('#')[0] == address.split('#')[0]:
            continue
        page, address = load_page(target)
        break
    else:
        return (f'В списке ссылок не нашла {GROUP}. Открой сайт и введи группу '
                f'в поле поиска.\n{URL}')

    # Поддерживаются обычные HTML-таблицы с указанием времени.
    rows = []
    for table in page.find_all('table'):
        if table.find('table') or not re.search(r'\b\d{1,2}[:.]\d{2}\b', table.get_text(' ')):
            continue
        for row in table.find_all('tr'):
            cells = [cell.get_text(' ', strip=True) for cell in row.find_all(['td', 'th'])]
            if any(cells):
                rows.append(' | '.join(cells))
    if not rows:
        return f'Нашла ссылку для {GROUP}, но не смогла прочитать таблицу.\n{address}'
    return f'📅 {GROUP}\n' + '\n'.join(rows) + f'\n\nИсточник: {address}'
