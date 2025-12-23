"""
VietJack Batch Crawler - Crawl hàng loạt từ file JSON
Tự động crawl tất cả môn và bypass VIP
"""
import json
import time
from pathlib import Path
from crawl_vietjack_full import VietJackFullCrawlerV2
from crawl_vietjack_bypass_simple import VietJackSimpleBypass

class VietJackBatchCrawler:
    def __init__(self, links_file='vietjack_links_clean.json', output_base='data'):
        """Khởi tạo batch crawler"""
        self.links_file = links_file
        self.output_base = Path(output_base)
        self.output_base.mkdir(exist_ok=True)
        
        self.stats = {
            'total_classes': 0,
            'total_subjects': 0,
            'completed': 0,
            'failed': 0,
            'bypassed': 0
        }
    
    def load_links(self):
        """Đọc file links"""
        print("=" * 70)
        print(" 📖 ĐỌC FILE LINKS")
        print("=" * 70)
        
        with open(self.links_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"✓ Tìm thấy {data['total_classes']} lớp")
        print(f"✓ Tổng cộng {data['total_subjects']} môn")
        
        return data
    
    def sanitize_folder_name(self, name):
        """Làm sạch tên folder"""
        import re
        name = re.sub(r'[<>:"/\\|?*]', '', name)
        name = name.replace(' ', '_')
        name = name.replace('•', '')
        if len(name) > 50:
            name = name[:50]
        return name
    
    def crawl_subject(self, class_name, subject_name, url):
        """Crawl một môn học"""
        print(f"\n{'='*70}")
        print(f"📚 {class_name} - {subject_name}")
        print(f"{'='*70}")
        print(f"URL: {url}")
        
        try:
            # Tạo folder cho môn này
            class_folder = self.sanitize_folder_name(class_name)
            subject_folder = self.sanitize_folder_name(subject_name)
            output_dir = self.output_base / class_folder / subject_folder
            
            # Tạo folder nếu chưa có
            output_dir.mkdir(parents=True, exist_ok=True)
            
            print(f"Output: {output_dir}/")
            
            # Crawl data
            crawler = VietJackFullCrawlerV2(output_dir=str(output_dir))
            crawler.crawl_all(url, max_chapters=None, max_items_per_chapter=None)
            
            # Đếm số file test_data.json
            test_files = list(output_dir.rglob('test_data.json'))
            print(f"\n✓ Đã crawl {len(test_files)} tests")
            
            # Bypass VIP tự động
            if test_files:
                print(f"\n{'─'*70}")
                print(" 🔓 BYPASS VIP BLOCKS")
                print(f"{'─'*70}")
                
                bypass = VietJackSimpleBypass()
                
                for idx, test_file in enumerate(test_files, 1):
                    print(f"\n[{idx}/{len(test_files)}] {test_file.parent.name}")
                    
                    # Đọc file
                    with open(test_file, 'r', encoding='utf-8') as f:
                        test_data = json.load(f)
                    
                    questions = test_data.get('questions', [])
                    blocked_count = 0
                    
                    # Đếm số câu bị block
                    for q in questions:
                        solution_text = q.get('solution', {}).get('text', '')
                        if 'VIP' in solution_text or 'đăng ký' in solution_text:
                            blocked_count += 1
                    
                    if blocked_count > 0:
                        print(f"  → Tìm thấy {blocked_count} câu bị block")
                        bypass.fix_blocked_questions(test_file)
                        self.stats['bypassed'] += blocked_count
                    else:
                        print(f"  ✓ Không có câu nào bị block")
                
                print(f"\n✓ Hoàn thành bypass cho {subject_name}")
            
            self.stats['completed'] += 1
            return True
            
        except Exception as e:
            print(f"\n❌ Lỗi crawl {subject_name}: {e}")
            self.stats['failed'] += 1
            return False
    
    def crawl_class(self, class_data, max_subjects=None):
        """Crawl tất cả môn trong một lớp"""
        class_name = class_data['class_name']
        subjects = class_data['subjects']
        
        print(f"\n{'█'*70}")
        print(f" 📚 {class_name} - {len(subjects)} môn")
        print(f"{'█'*70}")
        
        if max_subjects:
            subjects = subjects[:max_subjects]
            print(f"⚠ Giới hạn {max_subjects} môn đầu tiên")
        
        for idx, subject in enumerate(subjects, 1):
            print(f"\n{'─'*70}")
            print(f" MÔN {idx}/{len(subjects)}")
            print(f"{'─'*70}")
            
            self.crawl_subject(
                class_name,
                subject['subject_name'],
                subject['url']
            )
            
            # Delay giữa các môn
            time.sleep(2)
    
    def crawl_all(self, filter_class=None, max_subjects_per_class=None):
        """Crawl tất cả môn học"""
        print("=" * 70)
        print(" 🚀 VIETJACK BATCH CRAWLER")
        print("=" * 70)
        print(f" Links file: {self.links_file}")
        print(f" Output: {self.output_base}/")
        print("=" * 70)
        
        # Đọc links
        data = self.load_links()
        
        self.stats['total_classes'] = data['total_classes']
        self.stats['total_subjects'] = data['total_subjects']
        
        # Lọc lớp nếu cần
        classes = data['classes']
        if filter_class:
            classes = [c for c in classes if filter_class in c['class_name']]
            print(f"\n⚠ Lọc chỉ crawl: {filter_class}")
        
        # Crawl từng lớp
        for class_data in classes:
            self.crawl_class(class_data, max_subjects=max_subjects_per_class)
        
        # Tổng kết
        self.print_summary()
    
    def print_summary(self):
        """In tổng kết"""
        print(f"\n{'='*70}")
        print(" 📊 TỔNG KẾT BATCH CRAWL")
        print(f"{'='*70}")
        print(f"  • Tổng môn: {self.stats['total_subjects']}")
        print(f"  • Hoàn thành: {self.stats['completed']}")
        print(f"  • Thất bại: {self.stats['failed']}")
        print(f"  • Đã bypass VIP: {self.stats['bypassed']} câu")
        print(f"  • Thư mục output: {self.output_base}/")
        print(f"{'='*70}\n")


def main():
    """Hàm main"""
    
    # ===== CẤU HÌNH CRAWL =====
    
    # Tạo batch crawler
    crawler = VietJackBatchCrawler(
        links_file='vietjack_links_clean.json',
        output_base='vietjack_data'
    )
    
    # ===== CHỌN CHẾ ĐỘ CRAWL =====
    
    # Chế độ 1: TEST - Crawl 1 môn từ Lớp 9
    # crawler.crawl_class({'class_name': 'Lớp 9', 'subjects': [...]}, max_subjects=1)
    
    # Chế độ 2: Crawl toàn bộ Lớp 9
    crawler.crawl_all(filter_class='Lớp 9', max_subjects_per_class=None)
    
    # Chế độ 3: Crawl TẤT CẢ các lớp (uncomment để dùng)
    # crawler.crawl_all(filter_class=None, max_subjects_per_class=None)
    
    # Chế độ 4: Crawl từng lớp cụ thể
    # for class_name in ['Lớp 9', 'Lớp 10', 'Lớp 11', 'Lớp 12']:
    #     crawler.crawl_all(filter_class=class_name, max_subjects_per_class=None)
    
    print("\n✨ Hoàn thành tất cả!")


if __name__ == "__main__":
    main()
