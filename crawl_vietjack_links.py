"""
VietJack Links Crawler - Crawl tất cả link môn học theo lớp
Tự động lọc trùng và tổ chức lại theo lớp
"""
import requests
from bs4 import BeautifulSoup
import json
from pathlib import Path
import re
from collections import defaultdict

class VietJackLinksCrawler:
    def __init__(self, output_file='vietjack_all_links.json'):
        """Khởi tạo crawler"""
        self.output_file = output_file
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'vi-VN,vi;q=0.9,en;q=0.8',
        })
        self.base_url = "https://khoahoc.vietjack.com"
    
    def get_page(self, url, retry=3):
        """Lấy nội dung trang web"""
        for i in range(retry):
            try:
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return response
            except Exception as e:
                print(f"  ⚠ Lỗi lần {i+1}/{retry}: {e}")
                import time
                time.sleep(2)
        return None
    
    def crawl_class_page(self, class_url, class_name):
        """Crawl trang lớp học để lấy danh sách môn"""
        print(f"\n{'='*70}")
        print(f"📚 {class_name}")
        print(f"{'='*70}")
        print(f"URL: {class_url}")
        
        response = self.get_page(class_url)
        if not response:
            print("  ❌ Không thể lấy trang")
            return None
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        class_data = {
            'class_name': class_name,
            'class_url': class_url,
            'subjects': []
        }
        
        # Tìm tất cả link môn học (link chứa /trac-nghiem/ và /Lop-X/mon-)
        subject_links = soup.find_all('a', href=lambda x: x and '/trac-nghiem/' in x and '/mon-' in x)
        
        # Lọc trùng lặp
        seen_urls = set()
        
        for link in subject_links:
            href = link.get('href')
            subject_name = link.get_text(strip=True)
            
            if not href or not subject_name or href in seen_urls:
                continue
            
            # Chuẩn hóa URL
            if not href.startswith('http'):
                href = self.base_url + href if href.startswith('/') else self.base_url + '/' + href
            
            seen_urls.add(href)
            
            subject_data = {
                'subject_name': subject_name,
                'url': href
            }
            
            class_data['subjects'].append(subject_data)
            print(f"  ✓ {subject_name}")
        
        print(f"  → Tổng: {len(class_data['subjects'])} môn")
        
        return class_data if class_data['subjects'] else None
    
    def crawl_all_links(self, start_url):
        """Crawl tất cả link môn học từ menu"""
        print("=" * 70)
        print(" 🔍 VIETJACK LINKS CRAWLER")
        print("=" * 70)
        print(f" URL: {start_url}")
        print("=" * 70)
        
        # Lấy trang chính
        response = self.get_page(start_url)
        if not response:
            print("❌ Không thể lấy trang!")
            return None
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Tìm tất cả link lớp (/Lop-X)
        all_classes = []
        
        # Tìm các link lớp
        class_links = soup.find_all('a', href=lambda x: x and '/Lop-' in x)
        
        print(f"\n✓ Tìm thấy {len(class_links)} links chứa /Lop-")
        
        # Lọc để chỉ lấy link khóa học chính (không phải trắc nghiệm)
        seen_classes = {}
        
        for link in class_links:
            href = link.get('href')
            class_name = link.get_text(strip=True)
            
            # Chỉ lấy link khóa học chính (/khoa-hoc/Lop-X)
            if '/khoa-hoc/Lop-' not in href:
                continue
            
            # Chuẩn hóa URL
            if not href.startswith('http'):
                href = self.base_url + href if href.startswith('/') else self.base_url + '/' + href
            
            # Tránh trùng
            if href not in seen_classes:
                seen_classes[href] = class_name
        
        print(f"\n✓ Tìm thấy {len(seen_classes)} lớp học")
        
        # Crawl từng trang lớp
        for class_url, class_name in seen_classes.items():
            class_data = self.crawl_class_page(class_url, class_name)
            if class_data:
                all_classes.append(class_data)
        
        # Tổng kết
        total_subjects = sum(len(c['subjects']) for c in all_classes)
        
        print(f"\n{'='*70}")
        print(f"📊 TỔNG KẾT")
        print(f"{'='*70}")
        print(f"  • Tổng số lớp: {len(all_classes)}")
        print(f"  • Tổng số môn: {total_subjects}")
        print(f"{'='*70}\n")
        
        return {
            'total_classes': len(all_classes),
            'total_subjects': total_subjects,
            'classes': all_classes
        }
    
    def save_to_json(self, data):
        """Lưu dữ liệu ra JSON"""
        if not data:
            print("⚠ Không có dữ liệu để lưu")
            return
        
        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ Đã lưu vào: {self.output_file}")
    
    def save_to_txt(self, data, filename='vietjack_all_links.txt'):
        """Lưu dữ liệu ra text dễ đọc"""
        if not data:
            return
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("=" * 70 + "\n")
            f.write("DANH SÁCH TẤT CẢ LINK MÔN HỌC VIETJACK\n")
            f.write("=" * 70 + "\n\n")
            
            for class_data in data['classes']:
                f.write(f"\n{'='*70}\n")
                f.write(f"📚 {class_data['class_name']}\n")
                f.write(f"{'='*70}\n")
                f.write(f"Tổng số môn: {len(class_data['subjects'])}\n\n")
                
                for idx, subject in enumerate(class_data['subjects'], 1):
                    f.write(f"{idx}. {subject['subject_name']}\n")
                    f.write(f"   {subject['url']}\n\n")
            
            f.write(f"\n{'='*70}\n")
            f.write(f"TỔNG KẾT\n")
            f.write(f"{'='*70}\n")
            f.write(f"Tổng số lớp: {data['total_classes']}\n")
            f.write(f"Tổng số môn: {data['total_subjects']}\n")
        
        print(f"✅ Đã lưu vào: {filename}")
    
    def extract_class_from_url(self, url):
        """Trích xuất tên lớp từ URL"""
        # Tìm pattern /Lop-X/ hoặc /lop-X/
        match = re.search(r'/[Ll]op-(\d+)/', url, re.IGNORECASE)
        if match:
            return f"Lớp {match.group(1)}"
        
        # Kiểm tra xem có phải link đại học không
        if '/dai-hoc/' in url.lower() or 'DH-' in url:
            return "Đại học"
        
        return "Khác"
    
    def extract_subject_from_url(self, url):
        """Trích xuất tên môn từ URL"""
        # Tìm pattern /mon-XXX
        match = re.search(r'/mon-([^/?]+)', url)
        if match:
            subject = match.group(1)
            # Capitalize và thay - bằng space
            subject = subject.replace('-', ' ').title()
            return subject
        
        return "Không xác định"
    
    def deduplicate_and_reorganize(self, data):
        """Lọc trùng và tổ chức lại theo lớp dựa trên URL"""
        
        print(f"\n{'='*70}")
        print(" 🔧 DEDUPLICATE & REORGANIZE")
        print(f"{'='*70}")
        
        print(f"\n📊 DỮ LIỆU GốC:")
        print(f"  • Tổng lớp: {data['total_classes']}")
        print(f"  • Tổng môn: {data['total_subjects']}")
        
        # Tạo set để lọc trùng (dùng URL làm key)
        seen_urls = set()
        unique_subjects = []
        
        # Lặp qua tất cả môn
        for cls in data['classes']:
            for subject in cls['subjects']:
                url = subject['url']
                if url not in seen_urls:
                    seen_urls.add(url)
                    unique_subjects.append({
                        'subject_name': subject['subject_name'],
                        'url': url,
                        'original_class': cls['class_name']
                    })
        
        print(f"\n🔍 SAU KHI LỌC TRÙNG:")
        print(f"  • Tổng URLs duy nhất: {len(unique_subjects)}")
        print(f"  • Đã loại bỏ: {data['total_subjects'] - len(unique_subjects)} links trùng")
        
        # Tổ chức lại theo lớp dựa trên URL
        classes_dict = defaultdict(list)
        
        for subject in unique_subjects:
            url = subject['url']
            class_name = self.extract_class_from_url(url)
            
            # Thêm thông tin môn từ URL nếu thiếu
            if not subject['subject_name'] or len(subject['subject_name']) < 3:
                subject['subject_name'] = self.extract_subject_from_url(url)
            
            classes_dict[class_name].append({
                'subject_name': subject['subject_name'],
                'url': url
            })
        
        # Sắp xếp các lớp theo thứ tự
        def sort_key(class_name):
            if class_name == "Đại học":
                return 99
            elif class_name == "Khác":
                return 100
            else:
                # Lớp X
                match = re.search(r'\d+', class_name)
                return int(match.group()) if match else 101
        
        sorted_classes = sorted(classes_dict.keys(), key=sort_key)
        
        # Tạo dữ liệu mới
        new_classes = []
        total_subjects = 0
        
        print(f"\n📚 TỔ CHỨC LẠI THEO LỚP:")
        
        for class_name in sorted_classes:
            subjects = classes_dict[class_name]
            
            # Sắp xếp môn theo tên
            subjects.sort(key=lambda x: x['subject_name'])
            
            new_classes.append({
                'class_name': class_name,
                'total_subjects': len(subjects),
                'subjects': subjects
            })
            
            total_subjects += len(subjects)
            print(f"  • {class_name}: {len(subjects)} môn")
        
        # Tạo dữ liệu output
        output_data = {
            'total_classes': len(new_classes),
            'total_subjects': total_subjects,
            'total_unique_urls': len(seen_urls),
            'duplicates_removed': data['total_subjects'] - len(unique_subjects),
            'classes': new_classes
        }
        
        return output_data


def main():
    """Hàm main"""
    # URL trang chính VietJack
    start_url = "https://khoahoc.vietjack.com/"
    
    # Tạo crawler
    crawler = VietJackLinksCrawler(output_file='vietjack_all_links_raw.json')
    
    # BƯỚC 1: Crawl tất cả links
    print("BƯỚC 1: CRAWL TẤT CẢ LINKS")
    data = crawler.crawl_all_links(start_url)
    
    if not data:
        print("❌ Không crawl được dữ liệu!")
        return
    
    # Lưu file raw
    crawler.save_to_json(data)
    
    # BƯỚC 2: Lọc trùng và tổ chức lại
    print(f"\n{'='*70}")
    print("BƯỚC 2: LỌC TRÙNG VÀ TỔ CHỨC LẠI")
    print(f"{'='*70}")
    
    clean_data = crawler.deduplicate_and_reorganize(data)
    
    # BƯỚC 3: Lưu file clean
    print(f"\n{'='*70}")
    print("BƯỚC 3: LƯU FILE CLEAN")
    print(f"{'='*70}")
    
    clean_json = 'vietjack_links_clean.json'
    clean_txt = 'vietjack_links_clean.txt'
    
    # Lưu JSON
    with open(clean_json, 'w', encoding='utf-8') as f:
        json.dump(clean_data, f, ensure_ascii=False, indent=2)
    print(f"✅ Đã lưu: {clean_json}")
    
    # Lưu TXT
    with open(clean_txt, 'w', encoding='utf-8') as f:
        f.write("=" * 70 + "\n")
        f.write("DANH SÁCH LINKS ĐÃ LỌC TRÙNG - TỔ CHỨC THEO LỚP\n")
        f.write("=" * 70 + "\n\n")
        
        f.write(f"Tổng số lớp: {clean_data['total_classes']}\n")
        f.write(f"Tổng số môn (unique): {clean_data['total_subjects']}\n")
        f.write(f"Đã loại bỏ: {clean_data['duplicates_removed']} links trùng\n\n")
        
        for cls in clean_data['classes']:
            f.write(f"\n{'='*70}\n")
            f.write(f"📚 {cls['class_name']} ({cls['total_subjects']} môn)\n")
            f.write(f"{'='*70}\n\n")
            
            for idx, subject in enumerate(cls['subjects'], 1):
                f.write(f"{idx}. {subject['subject_name']}\n")
                f.write(f"   {subject['url']}\n\n")
    
    print(f"✅ Đã lưu: {clean_txt}")
    
    # Tổng kết
    print(f"\n{'='*70}")
    print("📊 TỔNG KẾT")
    print(f"{'='*70}")
    print(f"  • Tổng lớp: {clean_data['total_classes']}")
    print(f"  • Tổng môn (unique): {clean_data['total_subjects']}")
    print(f"  • Đã loại bỏ trùng: {clean_data['duplicates_removed']}")
    print(f"{'='*70}\n")
    
    print("\n✨ Hoàn thành!")
    print("\n📁 Files đã tạo:")
    print("  • vietjack_all_links_raw.json   - Dữ liệu gốc (chưa lọc)")
    print("  • vietjack_links_clean.json     - Dữ liệu đã lọc trùng (JSON)")
    print("  • vietjack_links_clean.txt      - Dữ liệu đã lọc trùng (Text)")
    print("\n💡 Sử dụng file vietjack_links_clean.json để crawl data!")


if __name__ == "__main__":
    main()
