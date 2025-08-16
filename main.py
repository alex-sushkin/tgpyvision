import random

import pyautogui
import time
from enum import Enum
import cv2
import numpy as np
from easyocr import Reader

class TelegramAction(Enum):
    OPEN = "open"
    CLOSE = "close"
    MINIMIZE = "minimize"
    READ = "read"
    WRITE = "write"
    SEARCH = "search"
    SCROLL_UP = "scroll_up"
    HELP = "help"
    EXIT = "exit"
    ACTIVATE = "activate"


class TelegramController:
    def __init__(self):
        # Добавляем координаты области сообщений
        # Конфигурация координат (настройте под свой экран)
        self.coords = {
            'icon': (263, 750),
            'input_field': (500, 1000),
            'search_field': (300, 150),
            'window_body': (663, 750),  # Любая точка внутри окна
            'window_header': (100, 50),
            'chat_area': (407, 165, 849, 966)  # (x1, y1, x2, y2)
        }

        self.current_chat = None
        self.is_open = False

        # Инициализируем OCR-ридер
        self.reader = Reader(['ru', 'en'], gpu=True)  # gpu=True если есть видеокарта

    # def _preprocess_image(self, image):
    #     """Обработка изображения для улучшения распознавания"""
    #     gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    #     return cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]

    def _preprocess_image(self, img):
        # Автоматическая детекция темы
        if np.mean(img) < 128:  # Тёмная тема
            img = cv2.bitwise_not(img)

        # Улучшение контраста
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        limg = cv2.merge((clahe.apply(l), a, b))
        return cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)

    def read_messages(self):
        """Чтение последних сообщений в чате"""
        if not self.is_open or not self.current_chat:
            return "Сначала откройте Telegram и выберите чат"

        try:
            # Захват области чата
            x1, y1, x2, y2 = self.coords['chat_area']
            screenshot = pyautogui.screenshot(region=(x1, y1, x2 - x1, y2 - y1))

            # Конвертация в формат OpenCV
            img = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)

            # Предобработка изображения
            processed_img = self._preprocess_image(img)

            # Распознавание текста (возвращает список кортежей)
            results = self.reader.readtext(processed_img, paragraph=True)

            # Новый формат обработки результатов
            messages = []
            for item in results:
                if len(item) == 3:  # (bbox, text, confidence)
                    _, text, _ = item
                elif len(item) == 2:  # (bbox, text)
                    _, text = item
                else:
                    continue

                if len(text.strip()) > 1:
                    messages.append(text.strip())

            return "\n".join(messages[-5:]) if messages else "Сообщения не найдены"

        except Exception as e:
            return f"Ошибка чтения: {str(e)}"

    def execute_action(self, action: TelegramAction, payload: str = None):
        """Основной метод для выполнения действий"""
        try:
            if action == TelegramAction.OPEN:
                return self.open_telegram()
            elif action == TelegramAction.CLOSE:
                return self.close_telegram()
            elif action == TelegramAction.MINIMIZE:
                return self.minimize_window()
            elif action == TelegramAction.READ:
                return self.read_messages()
            elif action == TelegramAction.WRITE:
                return self.write_message(payload)
            elif action == TelegramAction.SEARCH:
                return self.search_dialog(payload)
            elif action == TelegramAction.SCROLL_UP:
                return self.scroll_chat()
            elif action == TelegramAction.HELP:
                return self.show_help()
            elif action == TelegramAction.ACTIVATE:
                return self._activate_window()
        except Exception as e:
            print(f"Ошибка: {str(e)}")

    def _activate_window(self):
        """Активирует окно Telegram кликом по его области"""
        try:
            # Кликнуть по заголовку окна
            pyautogui.click(*self.coords['window_header'])
            time.sleep(0.3)
        except Exception as e:
            print(f"Ошибка активации окна: {str(e)}")

    def open_telegram(self):
        """Открытие Telegram"""
        if self.is_open:
            return "Telegram уже открыт"

        pyautogui.doubleClick(*self.coords['icon'])
        time.sleep(3)
        self.is_open = True
        return "Telegram успешно открыт"

    def close_telegram(self):
        """Закрытие Telegram"""
        pyautogui.click(*self.coords['window_header'])
        pyautogui.hotkey('alt', 'f4')
        self.is_open = False
        return "Telegram закрыт"

    def minimize_window(self):
        """Сворачивание окна"""
        pyautogui.click(*self.coords['window_header'])
        pyautogui.hotkey('win', 'down')
        return "Окно свернуто"

    def search_dialog(self, username: str):
        """Поиск диалога"""
        print(username)
        if not self.is_open:
            return "Сначала откройте Telegram"
        self._activate_window()  # <-- Активация окна!
        pyautogui.hotkey('ctrl', 'f')
        self.write_human(username)
        time.sleep(1)
        pyautogui.press('enter')
        self.current_chat = username
        return f"Переход в чат с {username}"

    def write_message(self, text: str):
        print(text)
        """Написание сообщения"""
        if not self.current_chat:
            return "Сначала выберите чат через поиск"
        self._activate_window()  # <-- Активация окна!
        pyautogui.click(*self.coords['input_field'])
        time.sleep(0.5)
        self.write_human(text)
        pyautogui.press('enter')
        return f"Сообщение отправлено: {text}"

    def write_human(self, text: str):
        self._activate_window()

        # Имитация человеческого ввода
        pyautogui.click(*self.coords['input_field'])
        time.sleep(random.uniform(0.1, 0.3))

        for char in text:
            pyautogui.write(char, interval=random.uniform(0.05, 0.2))
            if random.random() < 0.1:  # 10% шанс на ошибку и исправление
                pyautogui.press('backspace')
                time.sleep(0.1)
                pyautogui.write(char)

        time.sleep(0.5)
        pyautogui.press('enter')

    def scroll_chat(self):
        """Прокрутка чата"""
        self._activate_window()  # <-- Активация окна!
        pyautogui.scroll(5)  # Прокрутка вверх
        return "Чат пролистнут"

    def show_help(self):
        """Вывод справки"""
        return "\n".join([
            "Доступные команды:",
            "open - открыть Telegram",
            "close - закрыть Telegram",
            "minimize - свернуть окно",
            "search [ник] - найти диалог",
            "write [текст] - написать сообщение",
            "read - прочитать сообщения",
            "scroll_up - пролистать чат вверх",
            "help - показать справку",
            "exit - выход из программы"
        ])


def main():
    controller = TelegramController()
    print("Telegram Controller v0.1")

    while True:
        command = input("> ").strip().lower().split(' ', 1)
        action = command[0]
        payload = command[1] if len(command) > 1 else None

        if action == TelegramAction.EXIT.value:
            print("Завершение работы")
            break

        try:
            action_enum = TelegramAction(action)
            result = controller.execute_action(action_enum, payload)
            print(result)
        except ValueError:
            print(f"Неизвестная команда: {action}. Введите 'help' для списка команд")


if __name__ == "__main__":
    main()
