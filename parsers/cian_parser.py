from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import time
import random
import re
from datetime import datetime
import json
from typing import List, Dict, Optional, Tuple
import os
import urllib.request
from urllib.parse import urlparse

class CianParser:
    def __init__(self, headless: bool = False, delay: float = 3.0):
        self.delay = delay
        self.base_url = "https://www.cian.ru"
        
        self.options = Options()
        self.options.add_argument("--window-size=1920,1080")
        self.options.add_argument("--disable-blink-features=automation")
        self.options.add_argument("--no-sandbox")
        self.options.add_argument("--disable-dev-shm-usage")
        self.options.add_experimental_option("excludeSwitches", ["enable-automation"])
        self.options.add_experimental_option('useAutomationExtension', False)
        self.options.add_argument("user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        if headless:
            self.options.add_argument("--headless=new")
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=self.options)
        self.wait = WebDriverWait(self.driver, 15)
        self.data = []
    
    def __del__(self):
        try:
            self.driver.quit()
        except:
            pass
    
    def _random_delay(self, multiplier: float = 1.0):
        time.sleep(random.uniform(self.delay * 0.8, self.delay * 1.2) * multiplier)
    
    def _scroll(self):
        for _ in range(random.randint(2, 4)):
            self.driver.execute_script(f"window.scrollBy(0, {random.randint(300, 700)});")
            self._random_delay(0.3)
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    
    def search_listings(self, city: str = 'moskva', max_pages: int = 2) -> List[str]:
        region_ids = {'moskva': 1, 'spb': 2, 'kazan': 95, 'novosibirsk': 84, 'ekaterinburg': 90, 'nnovgorod': 86}
        region_id = region_ids.get(city, 1)
        urls = []
        
        for page in range(1, max_pages + 1):
            search_url = f"{self.base_url}/cat.php?deal_type=sale&engine_version=2&offer_type=flat&region={region_id}&p={page}"
            
            try:
                self.driver.get(search_url)
                time.sleep(2)
                self._scroll()
                
                found_urls = set()
                listings = self.driver.find_elements(By.CSS_SELECTOR, 'article[data-name="CardComponent"] a[data-name="CardTitle"]')
                
                if not listings:
                    listings = self.driver.find_elements(By.CSS_SELECTOR, 'div[data-testid="offer-card"] a[data-testid="offer-title"]')
                
                if not listings:
                    all_links = self.driver.find_elements(By.TAG_NAME, 'a')
                    for link in all_links:
                        href = link.get_attribute('href')
                        if href and re.search(r'/sale/flat/\d+/', href):
                            found_urls.add(href)
                
                for listing in listings:
                    href = listing.get_attribute('href')
                    if href:
                        found_urls.add(href)
                
                urls.extend(list(found_urls))
                
                if page < max_pages:
                    self._random_delay()
            except Exception as e:
                print(f"Error on page {page}: {e}")
        
        return list(set(urls))
    
    def _extract_json_data(self) -> Optional[Dict]:
        try:
            scripts = self.driver.find_elements(By.TAG_NAME, 'script')
            for script in scripts:
                content = script.get_attribute('innerHTML')
                if not content or len(content) < 100:
                    continue
                
                patterns = [
                    r'window\.__initialState__\s*=\s*({.*?});',
                    r'window\.__DATA__\s*=\s*({.*?});',
                    r'<script[^>]*type="application/json"[^>]*>([\s\S]*?)</script>',
                ]
                
                for pattern in patterns:
                    match = re.search(pattern, content, re.DOTALL)
                    if match:
                        try:
                            json_str = re.sub(r'undefined|new Date\([^)]+\)', 'null', match.group(1))
                            return json.loads(json_str)
                        except:
                            continue
        except:
            pass
        return None
    
    def _get_from_json(self, json_data: Dict, path: List[str], default=None):
        try:
            value = json_data
            for key in path:
                if isinstance(value, dict):
                    value = value.get(key)
                    if value is None:
                        return default
                else:
                    return default
            return value
        except:
            return default
    
    def _extract_price(self) -> Optional[float]:
        """
        Извлечение цены с использованием точного селектора
        """
        # 1. Точный селектор с полным классом
        exact_selectors = [
            'span.xa15a2ab7--_7735e--color_text-primary-default.xa15a2ab7--_2697e--lineHeight_9u.xa15a2ab7--_2697e--fontWeight_bold.xa15a2ab7--_2697e--fontSize_28px.xa15a2ab7--_17731--display_block.xa15a2ab7--dc75cc--text',
            'span[class*="color_text-primary-default"][class*="fontSize_28px"][class*="fontWeight_bold"]',
        ]
        
        for selector in exact_selectors:
            try:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for elem in elements:
                    text = elem.text
                    if '₽' in text:
                        clean_text = text.replace('\xa0', ' ').replace('&nbsp;', ' ')
                        numbers = re.findall(r'[\d\s]+', clean_text)
                        if numbers:
                            price_str = max(numbers, key=len)
                            price = float(re.sub(r'[^\d]', '', price_str))
                            
                            if 500000 <= price <= 1000000000:
                                print(f"  ✓ Price found by exact selector: {price:,.0f} ₽")
                                return price
            except Exception as e:
                continue
        
        # 2. Fallback: поиск по частичным классам
        try:
            fallback_selectors = [
                'span[class*="color_text-primary-default"]',
                'span[class*="fontSize_28px"]',
                'span[class*="fontWeight_bold"]',
                'span[itemprop="price"]',
                'span[data-testid="price"]',
            ]
            
            for selector in fallback_selectors:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for elem in elements:
                    text = elem.text
                    if '₽' in text or 'руб' in text:
                        clean_text = text.replace('\xa0', ' ').replace('&nbsp;', ' ')
                        numbers = re.findall(r'[\d\s]+', clean_text)
                        if numbers:
                            price_str = max(numbers, key=len)
                            price = float(re.sub(r'[^\d]', '', price_str))
                            if 500000 <= price <= 1000000000:
                                print(f"  ✓ Price found by fallback: {price:,.0f} ₽")
                                return price
        except:
            pass
        
        print("  ✗ No price found")
        return None
    
    def _extract_area(self) -> Dict:
        result = {}
        try:
            page_text = self.driver.find_element(By.TAG_NAME, 'body').text
            patterns = [
                r'Общая площадь[:\s]+(\d+(?:[.,]\d+)?)\s*м',
                r'Площадь[:\s]+(\d+(?:[.,]\d+)?)\s*м',
                r'(\d+(?:[.,]\d+)?)\s*м²',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, page_text, re.IGNORECASE)
                if match:
                    area = float(match.group(1).replace(',', '.'))
                    if 10 <= area <= 500:
                        result['area_total'] = area
                        break
        except:
            pass
        return result
    
    def _extract_floor(self) -> Dict:
        result = {}
        try:
            page_text = self.driver.find_element(By.TAG_NAME, 'body').text
            match = re.search(r'Этаж[:\s]+(\d+)\s*(?:из|/)\s*(\d+)', page_text, re.IGNORECASE)
            if match:
                result['floor'] = int(match.group(1))
                result['floors_total'] = int(match.group(2))
        except:
            pass
        return result
    
    def _extract_rooms(self) -> Optional[int]:
        try:
            page_text = self.driver.find_element(By.TAG_NAME, 'body').text
            match = re.search(r'(\d+)[ -]комнат', page_text, re.IGNORECASE)
            if match:
                rooms = int(match.group(1))
                if 1 <= rooms <= 10:
                    return rooms
        except:
            pass
        return None
    
    def _extract_coordinates(self, json_data: Optional[Dict]) -> Optional[Tuple[float, float]]:
        if json_data:
            lat = self._get_from_json(json_data, ['offerData', 'offer', 'geo', 'lat'])
            lng = self._get_from_json(json_data, ['offerData', 'offer', 'geo', 'lng'])
            if lat and lng:
                try:
                    return (float(lat), float(lng))
                except:
                    pass
        return None
    
    def _extract_address(self) -> Optional[str]:
        try:
            addr = self.driver.find_elements(By.CSS_SELECTOR, 'div[data-testid="address"]')
            if addr:
                return addr[0].text.strip()
        except:
            pass
        return None
    
    def _extract_description(self) -> Optional[str]:
        try:
            desc = self.driver.find_elements(By.CSS_SELECTOR, 'div[data-testid="description"]')
            if desc:
                return desc[0].text.strip()[:500]
        except:
            pass
        return None
    
    def _extract_photos(self) -> List[str]:
        """Извлекает ссылки на фото из разных источников"""
        photos = []
        
        # 1. Пробуем найти фото в галерее
        try:
            # Ждем загрузки галереи
            time.sleep(1)
            
            # Ищем все изображения в галерее
            gallery_selectors = [
                'div[data-testid="gallery"] img',
                'div[class*="Gallery"] img',
                'img[src*="cian.ru"]',
                'img[class*="photo"]',
            ]
            
            for selector in gallery_selectors:
                imgs = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for img in imgs[:10]:  # Максимум 10 фото
                    src = img.get_attribute('src')
                    if src and 'cian.ru' in src:
                        # Убираем параметры размера для получения оригинального фото
                        src = re.sub(r'-\d+x\d+\.', '.', src)
                        if src not in photos:
                            photos.append(src)
        except Exception as e:
            print(f"  Gallery extraction error: {e}")
        
        # 2. Если не нашли, ищем все изображения на странице
        if not photos:
            try:
                all_imgs = self.driver.find_elements(By.TAG_NAME, 'img')
                for img in all_imgs:
                    src = img.get_attribute('src')
                    if src and 'cian.ru' in src and 'logo' not in src.lower():
                        if src not in photos:
                            photos.append(src)
            except:
                pass
        
        return list(dict.fromkeys(photos))[:10]  # Убираем дубликаты
    
    def download_photos(self, save_dir: str = 'data/photos', max_photos: int = 5):
        """
        Скачивает фотографии для всех собранных объявлений
        """
        if not self.data:
            print("No data to download photos")
            return
        
        os.makedirs(save_dir, exist_ok=True)
        total_photos = 0
        
        for item in self.data:
            if not item.get('photos'):
                continue
            
            offer_id = item['id']
            photo_urls = item['photos'].split('|') if isinstance(item['photos'], str) else []
            
            if not photo_urls:
                continue
            
            # Создаём папку для объявления
            offer_dir = os.path.join(save_dir, str(offer_id))
            os.makedirs(offer_dir, exist_ok=True)
            
            downloaded = 0
            for i, photo_url in enumerate(photo_urls[:max_photos]):
                try:
                    # Определяем расширение
                    ext = os.path.splitext(urlparse(photo_url).path)[1]
                    if not ext or len(ext) > 5 or ext not in ['.jpg', '.jpeg', '.png', '.webp']:
                        ext = '.jpg'
                    
                    filename = os.path.join(offer_dir, f"{i+1}{ext}")
                    
                    # Скачиваем фото
                    urllib.request.urlretrieve(photo_url, filename)
                    downloaded += 1
                    total_photos += 1
                    
                    # Небольшая задержка между скачиваниями
                    time.sleep(0.3)
                    
                except Exception as e:
                    print(f"  Error downloading {photo_url}: {e}")
            
            if downloaded > 0:
                print(f"  Downloaded {downloaded} photos for {offer_id}")
        
        print(f"\nTotal photos downloaded: {total_photos}")
    
    def _extract_metro(self) -> Optional[Tuple[Optional[str], Optional[int]]]:
        try:
            page_text = self.driver.find_element(By.TAG_NAME, 'body').text
            metro_match = re.search(r'м\.\s*([^,\n]+)', page_text)
            if metro_match:
                station = metro_match.group(1).strip()
                dist_match = re.search(r'(\d+)\s*мин', page_text)
                distance = int(dist_match.group(1)) if dist_match else None
                return (station, distance)
        except:
            pass
        return None
    
    def parse_listing(self, url: str) -> Optional[Dict]:
        try:
            print(f"\nParsing: {url}")
            
            self.driver.get(url)
            time.sleep(3)
            self._scroll()
            
            offer_id = re.search(r'/(\d+)/', url)
            offer_id = offer_id.group(1) if offer_id else str(hash(url))
            
            json_data = self._extract_json_data()
            
            data = {
                'id': offer_id,
                'url': url,
                'source': 'cian',
                'parsed_at': datetime.now().isoformat()
            }
            
            # Цена
            price = self._extract_price()
            if price:
                data['price'] = price
            
            # Площадь
            area_data = self._extract_area()
            data.update(area_data)
            
            # Этаж
            floor_data = self._extract_floor()
            data.update(floor_data)
            
            # Комнаты
            rooms = self._extract_rooms()
            if rooms:
                data['rooms'] = rooms
            
            # Координаты (только из JSON)
            coords = self._extract_coordinates(json_data)
            if coords:
                data['latitude'], data['longitude'] = coords
            
            # Адрес
            address = self._extract_address()
            if address:
                data['address'] = address
            
            # Описание
            description = self._extract_description()
            if description:
                data['description'] = description
            
            # Фото (ВАЖНО: теперь всегда собираем ссылки)
            photos = self._extract_photos()
            if photos:
                data['photos'] = '|'.join(photos)
                data['photos_count'] = len(photos)
            else:
                data['photos'] = None
                data['photos_count'] = 0
            
            # Метро
            metro = self._extract_metro()
            if metro:
                data['metro_station'], data['metro_distance'] = metro
            
            # Цена за м²
            if data.get('price') and data.get('area_total'):
                data['price_per_m2'] = round(data['price'] / data['area_total'], 2)
            
            return data
            
        except Exception as e:
            print(f"Error parsing {url}: {e}")
            return None
    
    def collect(self, city: str = 'moskva', max_pages: int = 2, max_listings: int = 20):
        urls = self.search_listings(city, max_pages)[:max_listings]
        print(f"\nFound {len(urls)} listings")
        
        successful = 0
        failed = 0
        
        for i, url in enumerate(urls, 1):
            print(f"\n--- Listing {i}/{len(urls)} ---")
            data = self.parse_listing(url)
            if data and data.get('price'):
                self.data.append(data)
                successful += 1
                print(f"  ✓ Success (price: {data['price']:,.0f} ₽, photos: {data.get('photos_count', 0)})")
            else:
                failed += 1
                print(f"  ✗ Failed (no price)")
            
            if i < len(urls):
                self._random_delay()
        
        print(f"\nResults: {successful} successful, {failed} failed")
        return self.data
    
    def save_to_csv(self, filename: str = 'data/cian_apartments.csv'):
        if not self.data:
            return
        
        df = pd.DataFrame(self.data)
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        
        # Статистика
        print(f"\nSaved {len(df)} listings to {filename}")
        if 'price' in df.columns:
            valid_prices = df['price'].dropna()
            if len(valid_prices) > 0:
                print(f"Price range: {valid_prices.min():,.0f} - {valid_prices.max():,.0f} ₽")
                print(f"Average price: {valid_prices.mean():,.0f} ₽")
        
        if 'photos_count' in df.columns:
            total_photos = df['photos_count'].sum()
            print(f"Total photos: {total_photos}")
        
        return df