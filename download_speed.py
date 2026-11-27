import argparse
import sys
from http.client import HTTPException
from time import perf_counter
from urllib.parse import urlsplit
from urllib.request import urlopen


REQUEST_COUNT = 10


def download_size(url: str) -> int:
    size = 0
    with urlopen(url, timeout=30) as response:
        while chunk := response.read(64 * 1024):
            size += len(chunk)

        expected = response.headers.get("Content-Length")
        if expected is not None and not response.chunked and size != int(expected):
            raise OSError(f"Получено {size} Б из заявленных {expected} Б")
    return size


def main() -> int:
    parser = argparse.ArgumentParser(description="Измерить скорость скачивания по HTTP(S)")
    parser.add_argument("url", help="Прямая ссылка на файл")
    args = parser.parse_args()

    try:
        address = urlsplit(args.url)
        if address.scheme not in {"http", "https"} or not address.hostname:
            parser.error("Укажите полный URL с http:// или https://")
    except ValueError as error:
        parser.error(str(error))

    total_bytes = 0
    total_seconds = 0.0
    for number in range(1, REQUEST_COUNT + 1):
        start = perf_counter()
        try:
            total_bytes += download_size(args.url)
        except (OSError, HTTPException, ValueError) as error:
            print(f"Запрос {number} из {REQUEST_COUNT} завершился ошибкой: {error}", file=sys.stderr)
            return 1
        total_seconds += perf_counter() - start

    print(f"Среднее время запроса: {total_seconds / REQUEST_COUNT:.3f} с")
    print(f"Всего скачано: {total_bytes} Б")
    print(f"Скорость: {total_bytes * 8 / total_seconds / 1_000_000:.3f} Мбит/с")
    return 0


if __name__ == "__main__":
    sys.exit(main())
