# 🏢 CIAN Apartment Parser

<div align="center">
  
  ![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
  ![Selenium](https://img.shields.io/badge/Selenium-4.15%2B-green)
  ![DVC](https://img.shields.io/badge/DVC-3.33%2B-orange)
  ![License](https://img.shields.io/badge/License-MIT-yellow)
  ![CIAN](https://img.shields.io/badge/Platform-CIAN.ru-red)
  
  **Парсер объявлений о продаже квартир с сайта CIAN.ru с версионированием данных**
  
  [Установка](#установка) •
  [Использование](#использование) •
  [Данные](#данные) •
  [DVC](#dvc-управление-данными) •
  [Примеры](#примеры) •
  [FAQ](#faq)
  
</div>

---

## 📋 О проекте

**CIAN Apartment Parser** — это мощный инструмент для сбора структурированных данных об объявлениях о продаже квартир с сайта [CIAN.ru](https://www.cian.ru). Проект использует Selenium для обхода динамической загрузки данных и DVC для версионирования больших датасетов.

### ✨ Возможности

- ✅ **Сбор ссылок** на объявления со страниц поиска
- ✅ **Парсинг цен** с точным определением (исправлена ошибка с малыми числами)
- ✅ **Извлечение характеристик**: площадь, этаж, этажность, комнаты
- ✅ **Координаты** объявлений (широта/долгота)
- ✅ **Адрес и метро** с расстоянием
- ✅ **Описание** объявления
- ✅ **Фотографии** (скачивание опционально)
- ✅ **Версионирование данных** через DVC
- ✅ **Headless режим** для фоновой работы
- ✅ **Детальная статистика** и замер времени

### 📊 Собираемые данные

| Поле | Тип | Описание | Пример |
|------|-----|----------|--------|
| `id` | int | Уникальный ID объявления | 12345678 |
| `price` | float | Цена в рублях | 12500000.0 |
| `area_total` | float | Общая площадь (м²) | 65.5 |
| `area_living` | float | Жилая площадь (м²) | 45.2 |
| `area_kitchen` | float | Площадь кухни (м²) | 12.3 |
| `floor` | int | Этаж | 7 |
| `floors_total` | int | Всего этажей | 16 |
| `rooms` | int | Количество комнат | 2 |
| `latitude` | float | Широта | 55.7658 |
| `longitude` | float | Долгота | 37.6056 |
| `address` | str | Полный адрес | ул. Тверская, д. 5 |
| `metro_station` | str | Станция метро | Пушкинская |
| `metro_distance` | int | Расстояние до метро (мин) | 5 |
| `description` | str | Описание | "Светлая квартира..." |
| `photos` | str | Ссылки на фото (через \|) | url1\|url2\|url3 |
| `photos_count` | int | Количество фото | 10 |
| `price_per_m2` | float | Цена за м² | 190839 |
| `source` | str | Источник | cian |
| `parsed_at` | datetime | Время парсинга | 2024-01-15T14:30:25 |

---

## 🚀 Установка

### Предварительные требования

- Python 3.8 или выше
- Chrome браузер
- Git
- uv (рекомендуется) или pip

### Пошаговая установка с uv

```bash
# 1. Клонируем репозиторий
git clone https://github.com/yourusername/cian-parser.git
cd cian-parser

# 2. Устанавливаем uv (если не установлен)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 3. Создаем виртуальное окружение и устанавливаем зависимости
uv sync

# 4. Активируем окружение
source .venv/bin/activate  # для Mac/Linux
# или
.venv\Scripts\activate  # для Windows

# 5. Проверяем установку
python -c "from parsers.cian_parser import CianParser; print('✓ Успешно установлено!')"
