import asyncio
import aiohttp
import json
import re


class RutubePlaylistScraper:
    def __init__(self, authors=None):
        """
        authors: список ID или ссылок авторов
        """
        self.authors = authors or []
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/114.0.0.0 Safari/537.36"
            )
        }

    # ---------- Вспомогательные ----------
    @staticmethod
    def extract_author_id(author_input):
        """Извлекает чистый ID автора из строки или URL"""
        if str(author_input).isdigit():
            return str(author_input)

        patterns = [
            r'rutube\.ru/channel/(\d+)',
            r'rutube\.ru/tracks/user/(\d+)',
            r'rutube\.ru/user/(\d+)',
            r'/(\d+)/?$'
        ]
        for pattern in patterns:
            match = re.search(pattern, str(author_input))
            if match:
                return match.group(1)
        return str(author_input)

    # ---------- Работа с Rutube API ----------
    async def get_playlists(self, session, author_id):
        """Получает все плейлисты конкретного автора асинхронно"""
        playlists = []
        page = 1
        clean_id = self.extract_author_id(author_id)

        if not clean_id.isdigit():
            print(f"Неверный ID автора: {author_id}")
            return []

        print(f"Обрабатываем автора ID: {clean_id}")
import asyncio
import aiohttp
import json
import re


class RutubePlaylistScraper:
    def __init__(self, authors=None):
        """
        authors: список ID или ссылок авторов
        """
        self.authors = authors or []
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/114.0.0.0 Safari/537.36"
            )
        }

    @staticmethod
    def extract_author_id(author_input):
        """Извлекает чистый ID автора из строки или URL"""
        if str(author_input).isdigit():
            return str(author_input)

        patterns = [
            r'rutube\.ru/channel/(\d+)',
            r'rutube\.ru/tracks/user/(\d+)',
            r'rutube\.ru/user/(\d+)',
            r'/(\d+)/?$'
        ]
        for pattern in patterns:
            match = re.search(pattern, str(author_input))
            if match:
                return match.group(1)
        return str(author_input)

    async def get_playlists(self, session, author_id):
        """Получает все плейлисты конкретного автора асинхронно"""
        playlists = []
        page = 1
        clean_id = self.extract_author_id(author_id)

        if not clean_id.isdigit():
            print(f"Неверный ID автора: {author_id}")
            return []

        print(f"Обрабатываем автора ID: {clean_id}")

        while True:
            url = f"https://rutube.ru/api/playlist/user/{clean_id}?client=wdp&page={page}"
            try:
                async with session.get(url) as response:
                    if response.status != 200:
                        print(f"Ошибка HTTP {response.status} для автора {clean_id}, страница {page}")
                        break

                    data = await response.json()
                    current = data.get('results', [])
                    print(f"Автор {clean_id}, страница {page}: {len(current)} плейлистов")

                    for playlist in current:
                        playlists.append({
                            'author_id': clean_id,
                            'title': playlist.get('title', ''),
                            'thumbnail_url': playlist.get('thumbnail_url', ''),
                            'url': f"https://rutube.ru/plst/{playlist.get('id')}/" if playlist.get('id') else '',
                        })

                    if not data.get('next'):
                        print(f"Автор {clean_id}: все страницы обработаны")
                        break

                    page += 1

            except aiohttp.ClientError as e:
                print(f"Ошибка при запросе автора {clean_id}, страница {page}: {e}")
                break
            except json.JSONDecodeError as e:
                print(f"Ошибка парсинга JSON автора {clean_id}, страница {page}: {e}")
                break
            except Exception as e:
                print(f"Неожиданная ошибка автора {clean_id}, страница {page}: {e}")
                break

        return playlists

    async def run_async(self, authors_list=None):
        """Собирает все плейлисты с переданных авторов асинхронно"""
        authors = authors_list or self.authors

        if not authors:
            print("Список авторов пуст!")
            return []

        print(f"Найдено авторов для обработки: {len(authors)}")
        print("ID/ссылки авторов:", authors)

        all_playlists = []

        async with aiohttp.ClientSession(headers=self.headers) as session:
            tasks = [self.get_playlists(session, author) for author in authors]
            results = await asyncio.gather(*tasks)

        for author_playlists in results:
            if author_playlists:
                all_playlists.extend(author_playlists)

        print(f"\nГотово! Всего собрано {len(all_playlists)} плейлистов.")
        return all_playlists

    def run(self, authors_list=None):
        """Синхронная обёртка для использования в не-async коде"""
        return asyncio.run(self.run_async(authors_list))


# ------------------ Пример использования ------------------
if __name__ == '__main__':
    authors = [
        "123456",
        "987654",
        "5555"
    ]

    scraper = RutubePlaylistScraper(authors)

    # Вариант 1: Синхронный вызов (для использования в обычном коде)
    playlists = scraper.run()

    # Вариант 2: Асинхронный вызов (если вы уже внутри async функции)
    # playlists = await scraper.run_async()

    # Сохранение в файл
    if playlists:
        try:
            with open("playlists.json", "w", encoding="utf-8") as f:
                json.dump(playlists, f, ensure_ascii=False, indent=2)
            print(f"Плейлисты сохранены в playlists.json")
        except Exception as e:
            print(f"Ошибка при сохранении: {e}")