#!/usr/bin/env python
import argparse
import time
from datetime import timedelta
from parsers.cian_parser import CianParser

def format_time(seconds):
    """Форматирует время в читаемый вид"""
    return str(timedelta(seconds=int(seconds)))

def main():
    parser = argparse.ArgumentParser(description='Cian Parser')
    parser.add_argument('--city', type=str, default='moskva', 
                        help='City: moskva, spb, kazan, novosibirsk, ekaterinburg, nnovgorod')
    parser.add_argument('--pages', type=int, default=2, help='Number of pages')
    parser.add_argument('--limit', type=int, default=20, help='Max listings')
    parser.add_argument('--delay', type=float, default=3.0, help='Delay between requests')
    parser.add_argument('--output', type=str, default='data/cian_apartments.csv', help='Output file')
    parser.add_argument('--headless', action='store_true', help='Run in headless mode')
    parser.add_argument('--download-photos', action='store_true', help='Download photos for listings')
    parser.add_argument('--photo-dir', type=str, default='data/photos', help='Directory to save photos')
    
    args = parser.parse_args()
    
    print("=" * 50)
    print("CIAN PARSER")
    print("=" * 50)
    print(f"City: {args.city}")
    print(f"Pages: {args.pages}")
    print(f"Max listings: {args.limit}")
    print(f"Delay: {args.delay}s")
    print(f"Headless: {args.headless}")
    print(f"Download photos: {args.download_photos}")
    if args.download_photos:
        print(f"Photo directory: {args.photo_dir}")
    print("=" * 50)
    
    # Засекаем время начала
    start_time = time.time()
    start_datetime = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"\nStart time: {start_datetime}")
    print("-" * 50)
    
    parser = CianParser(headless=args.headless, delay=args.delay)
    
    try:
        # Этап 1: Поиск объявлений
        search_start = time.time()
        print("Searching listings...")
        urls = parser.search_listings(args.city, args.pages)[:args.limit]
        search_time = time.time() - search_start
        print(f"Found {len(urls)} listings in {format_time(search_time)}")
        
        if not urls:
            print("No listings found!")
            return
        
        # Этап 2: Парсинг каждого объявления
        parse_start = time.time()
        successful = 0
        failed = 0
        
        for i, url in enumerate(urls, 1):
            listing_start = time.time()
            
            print(f"\n[{i}/{len(urls)}] Parsing: {url}")
            data = parser.parse_listing(url)
            
            listing_time = time.time() - listing_start
            
            if data and data.get('price'):
                successful += 1
                parser.data.append(data)
                print(f"  ✓ Success ({listing_time:.1f}s)")
                print(f"    Price: {data['price']:,.0f} ₽")
                if data.get('area_total'):
                    print(f"    Area: {data['area_total']} m²")
                if data.get('photos_count'):
                    print(f"    Photos: {data['photos_count']}")
            else:
                failed += 1
                print(f"  ✗ Failed ({listing_time:.1f}s)")
            
            if i < len(urls):
                parser._random_delay()
        
        parse_time = time.time() - parse_start
        
        # Итоговая статистика
        total_time = time.time() - start_time
        end_datetime = time.strftime("%Y-%m-%d %H:%M:%S")
        
        print("\n" + "=" * 50)
        print("RESULTS")
        print("=" * 50)
        print(f"Start: {start_datetime}")
        print(f"End: {end_datetime}")
        print(f"Total time: {format_time(total_time)}")
        print(f"Search time: {format_time(search_time)}")
        print(f"Parse time: {format_time(parse_time)}")
        print(f"Listings found: {len(urls)}")
        print(f"Successful: {successful}")
        print(f"Failed: {failed}")
        print(f"Success rate: {successful/len(urls)*100:.1f}%")
        print(f"Average time per listing: {parse_time/successful if successful else 0:.1f}s")
        
        if successful > 0:
            # Сохраняем результаты
            parser.save_to_csv(args.output)
            print(f"\nData saved to: {args.output}")
            
            # Скачиваем фото если нужно
            if args.download_photos and parser.data:
                print(f"\nDownloading photos to {args.photo_dir}...")
                parser.download_photos(save_dir=args.photo_dir)
            
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        if parser.data:
            print(f"Saving {len(parser.data)} collected listings...")
            parser.save_to_csv(args.output)
            
    except Exception as e:
        print(f"\nError: {e}")
        
    finally:
        parser.driver.quit()
        print("\nDone!")

if __name__ == "__main__":
    main()