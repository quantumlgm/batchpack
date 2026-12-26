<div align="right">
  <a href="https://github.com/quantumlgm/batchpack/blob/main/README.md">English</a> | <b>Русский</b>
</div>

<img src="https://raw.githubusercontent.com/quantumlgm/batchpack/main/docs/assets/logo.png" alt="batchpack logo" width="120" />

# batchpack

[![GitHub Repo stars](https://img.shields.io/github/stars/quantumlgm/batchpack?style=flat&label=Stars)](https://github.com/quantumlgm/batchpack)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://github.com/quantumlgm/batchpack/blob/main/LICENSE)
[![CI](https://github.com/quantumlgm/batchpack/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/quantumlgm/batchpack/actions/workflows/ci.yml)
[![Статус](https://img.shields.io/badge/status-in%20development-orange)](https://github.com/quantumlgm/batchpack)
[![Последний коммит](https://img.shields.io/github/last-commit/quantumlgm/batchpack)](https://github.com/quantumlgm/batchpack/commits/main)


**batchpack** (`bp`) — быстрая CLI-утилита для пакетной обработки изображений с продуманным UX. Работает «из коробки» с разумными настройками по умолчанию, позволяя гибко управлять форматами, пресетами сжатия, качеством, директориями вывода и параллельной обработкой.

> **Документация:** Подробные руководства, справочник команд и примеры использования доступны в **[Документации Batchpack](https://quantumlgm.github.io/batchpack/ru)**

![batchpack demo](https://raw.githubusercontent.com/quantumlgm/batchpack/main/docs/assets/demo.gif)

## Возможности

- **Удобный UX без лишних сложностей** — чистый вывод в терминал, прогресс-бары, машиночитаемый вывод `--json` и понятные команды без громоздких флагов.
- **Пакетная обработка** — конвертация и сжатие как отдельных файлов, так и целых папок с рекурсивным обходом и параллельной обработкой через `--jobs`, с сохранением относительной структуры подпапок при выводе в отдельную директорию.
- **Умные пресеты и гибкий контроль** — используйте готовые пресеты сжатия для быстрого результата, выбирайте форматы и директории вывода, задавайте `--quality 1–100` или `--lossless` и управляйте перезаписью файлов с помощью `--force`.
- **Поддержка популярных форматов** — работа с `jpeg`, `png`, `webp`, `avif`, `gif`, `ico`, `bmp` и `tiff`, включая псевдонимы `.jpg`/`.jfif`/`.tif` и изменение размера анимированных GIF/WebP/AVIF.
- **Гибкий resize и очистка метаданных** — изменение размера с пресетами, привязкой кадрирования, режимом `--no-upscale` и конвертацией на лету, а также удаление метаданных с сохранением ICC-профиля по умолчанию или его удалением через `--strip-icc`; просмотр сведений об отдельных файлах и целых директориях.

## Установка

Установите `batchpack` глобально с помощью [`uv`](https://astral.sh) (рекомендуется) или [`pipx`](https://pypa.io):

```bash
uv tool install batchpack
```

Или через `pipx`:

```bash
pipx install batchpack
```

## Быстрый старт

Конвертация одного изображения или целой папки в WebP:

```bash
bp convert photo.jpg webp
bp convert ./images webp --recursive
```

Оптимизация изображений с помощью встроенных пресетов сжатия (`gently`, `hard`, `extra`):

```bash
bp optimize ./images hard
```

Выполните `bp --help` или `bp <команда> --help`, чтобы посмотреть все доступные аргументы и флаги прямо в терминале.

## Документация

Подробные инструкции, описание параметров и примеры использования доступны в **[Документации](https://quantumlgm.github.io/batchpack/ru)**

## Лицензия

GNU General Public License v3.0

[![Please Star](https://img.shields.io/badge/Please_Star_this_repo-%E2%AD%90-yellow?style=for-the-badge&logo=github)](https://github.com/quantumlgm/batchpack)
