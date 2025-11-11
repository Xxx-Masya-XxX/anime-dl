import requests
import json
from urllib.parse import urlparse


class RutubePlaylistParser:
    def __init__(self, playlists=None):
        """
        playlists: список URL плейлистов
        """
        self.playlists = playlists or []
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/114.0.0.0 Safari/537.36"
            )
        }

    # -------------------- Извлечение ID --------------------
    @staticmethod
    def get_playlist_id(url):
        """Извлекает ID плейлиста из URL"""
        parsed_url = urlparse(url)
        path_parts = parsed_url.path.strip('/').split('/')
        for part in path_parts:
            if part.isdigit():
                return part
        return None

    # -------------------- Получение информации --------------------
    def get_playlist_info(self, playlist_id):
        """Получает название плейлиста из первой страницы"""
        try:
            url = f'https://rutube.ru/api/playlist/custom/{playlist_id}/videos/?page=1&client=wdp'
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            data = response.json()

            if 'results' in data and data['results']:
                first = data['results'][0]
                if 'title' in first:
                    return first['title']
                elif 'playlist' in first and isinstance(first['playlist'], dict):
                    return first['playlist'].get('title', f'Плейлист {playlist_id}')
                elif 'video' in first and isinstance(first['video'], dict):
                    return first['video'].get('title', f'Плейлист {playlist_id}')
            return f'Плейлист {playlist_id}'
        except:
            return f'Плейлист {playlist_id}'

    # -------------------- Получение видео --------------------
    def get_videos_from_playlist(self, playlist_id):
        """Получает все видео из плейлиста с пагинацией"""
        all_videos = []
        next_url = f'https://rutube.ru/api/playlist/custom/{playlist_id}/videos/?page=1&client=wdp'
        page = 1

        while next_url:
            try:
                response = requests.get(next_url, headers=self.headers)
                response.raise_for_status()
                data = response.json()

                print(f"Получен JSON для плейлиста {playlist_id}, страница {page}")
                print(f"Ключи: {list(data.keys())}")

                if 'results' not in data or not data['results']:
                    print(f'Плейлист {playlist_id}: пуст или без ключа results')
                    break

                all_videos.extend(data['results'])
                print(f'Плейлист {playlist_id}: страница {page} — найдено {len(data["results"])} видео')

                next_url = data.get('next')
                if next_url:
                    page += 1
                else:
                    print(f'Плейлист {playlist_id}: достигнут конец')
                    break

            except requests.exceptions.RequestException as e:
                print(f'Ошибка при запросе к плейлисту {playlist_id}, страница {page}: {e}')
                break
            except json.JSONDecodeError as e:
                print(f'Ошибка JSON для плейлиста {playlist_id}, страница {page}: {e}')
                break

        return all_videos

    # -------------------- Извлечение URL видео --------------------
    @staticmethod
    def extract_video_urls(videos_data):
        """Извлекает ссылки на видео"""
        urls = []

        for i, video in enumerate(videos_data):
            if i == 0:
                print(f"Структура видео: {list(video.keys())}")

            if 'video_url' in video:
                urls.append(video['video_url'])
            elif 'url' in video:
                urls.append(video['url'])
            elif 'video' in video and isinstance(video['video'], dict):
                v = video['video']
                if 'video_url' in v:
                    urls.append(v['video_url'])
                elif 'url' in v:
                    urls.append(v['url'])
            elif 'embed_url' in video:
                urls.append(video['embed_url'])

        return urls

    # -------------------- Основной процесс --------------------
    def run(self, playlist_urls=None):
        """Обрабатывает все плейлисты"""
        urls = playlist_urls or self.playlists
        if not urls:
            print("Список плейлистов пуст!")
            return []

        all_data = []

        for url in urls:
            print(f"\nОбрабатываю плейлист: {url}")
            playlist_id = self.get_playlist_id(url)
            if not playlist_id:
                print(f"Не удалось извлечь ID из URL: {url}")
                continue

            print(f"ID плейлиста: {playlist_id}")

            videos_data = self.get_videos_from_playlist(playlist_id)
            if videos_data:
                title = self.get_playlist_info(playlist_id)
                print(f"Название плейлиста: {title}")

                video_urls = self.extract_video_urls(videos_data)

                # all_data.append({
                #     'title': title,
                #     'urls': video_urls
                # })
                all_data.extend(video_urls)
                print(f'Из "{title}" извлечено {len(video_urls)} ссылок')
            else:
                all_data.append({'title': f'Плейлист {playlist_id}', 'urls': []})
                print(f'Плейлист {playlist_id} пуст или ошибка')

        print(f"\nГотово! Обработано {len(all_data)} плейлистов.")
        
        return all_data


# -------------------- Пример использования --------------------
if __name__ == '__main__':
    playlists = [
        "https://rutube.ru/plst/123456/",
        "https://rutube.ru/plst/7891011/",
    ]

    parser = RutubePlaylistParser(playlists)
    data = parser.run()

    # Можно сохранить результаты, если нужно:
    with open('video_urls.txt', 'w', encoding='utf-8') as f:
        for playlist in data:
            f.write(playlist['title'] + '\n')
            for url in playlist['urls']:
                f.write(url + '\n')
            f.write('\n')
