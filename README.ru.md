<div align="right">
  <a href="README.md">English</a> | <b>Русский</b>
</div>

<img src="docs/assets/logo.png" alt="batchpack logo" width="120" />

# batchpack

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://github.com/quantumlgm/batchpack/blob/main/LICENSE)
[![CI](https://shields.io)](https://github.com)
[![MVP Status](https://shields.io)](https://github.com/quantumlgm/batchpack)
[![Last Commit](https://img.shields.io/github/last-commit/quantumlgm/batchpack)](https://github.com/quantumlgm/batchpack/commits/main)

**batchpack** (`bp`) — быстрая CLI-утилита для пакетной обработки изображений с продуманным UX. Работает «из коробки» с разумными настройками по умолчанию, позволяя гибко управлять форматами, пресетами сжатия и директориями вывода.

> **Документация:** Подробные руководства, справочник команд и параметры настройки доступны в **[Документации Batchpack](https://github.io)**

<div align="center">
  <img src="docs/assets/demo.gif" alt="batchpack demo" width="800" />
</div>

## Возможности

- **Удобный UX без лишних сложностей** — чистый вывод в терминал, прогресс-бары и понятные команды без громоздких флагов.
- **Пакетная обработка** — конвертация и сжатие как отдельных файлов, так и целых папок с рекурсивным обходом.
- **Умные пресеты и ручной контроль** — используйте готовые профили сжатия для быстрого результата или настраивайте качество, форматы и перезапись файлов вручную.
- **Поддержка популярных форматов** — работа с `jpeg`, `png`, `webp`, `avif`, `ico`, `bmp` и `tiff`.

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

Подробные инструкции, описание параметров и примеры использования доступны в **[Документации](https://github.io)**:

- [Быстрый старт](https://github.io)
- [Справочник команд](https://github.io)
- [English Documentation](https://github.io)

## Лицензия

GNU General Public License v3.0
