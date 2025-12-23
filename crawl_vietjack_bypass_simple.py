"""
VietJack Simple Bypass - Crawl từng câu hỏi riêng lẻ
Không cần Selenium, chỉ dùng requests
"""
import requests
from bs4 import BeautifulSoup
import json
import time
import re
from pathlib import Path

class VietJackSimpleBypass:
    def __init__(self):
        """Khởi tạo crawler"""
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'vi-VN,vi;q=0.9,en;q=0.8',
            'Referer': 'https://khoahoc.vietjack.com/',
        })
        
        self.stats = {
            'total_questions': 0,
            'bypassed': 0,
            'failed': 0,
            'already_ok': 0
        }
    
    def extract_question_id_from_html(self, html_content):
        """Trích xuất question ID từ HTML"""
        # Tìm link dạng /question/1570236
        match = re.search(r'/question/(\d+)', str(html_content))
        if match:
            return match.group(1)
        return None
    
    def extract_formulas(self, element):
        """Trích xuất công thức LaTeX"""
        formulas = []
        text = str(element)
        
        # Tìm inline formulas \(...\)
        inline_pattern = r'\\\((.*?)\\\)'
        for match in re.finditer(inline_pattern, text):
            formulas.append({
                'type': 'inline',
                'latex': match.group(1)
            })
        
        # Tìm display formulas \[...\]
        display_pattern = r'\\\[(.*?)\\\]'
        for match in re.finditer(display_pattern, text):
            formulas.append({
                'type': 'display',
                'latex': match.group(1)
            })
        
        return formulas
    
    def get_full_question_data(self, question_id):
        """Lấy dữ liệu đầy đủ của câu hỏi bằng cách truy cập link riêng"""
        try:
            url = f'https://khoahoc.vietjack.com/question/{question_id}'
            
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Tìm phần lời giải
            result_div = soup.find('div', class_='result')
            if result_div:
                # Kiểm tra xem còn bị block không
                buy_vip = result_div.find('div', class_='buy-vip')
                if buy_vip:
                    print(f"    ❌ Vẫn bị block VIP")
                    self.stats['failed'] += 1
                    return None
                
                # Lấy text và HTML
                solution_text = result_div.get_text(separator=' ', strip=True)
                solution_html = str(result_div)
                
                # Trích xuất formulas
                formulas = self.extract_formulas(result_div)
                
                self.stats['bypassed'] += 1
                
                return {
                    'text': solution_text,
                    'html': solution_html,
                    'formulas': formulas,
                    'images': []
                }
            else:
                print(f"    ⚠️ Không tìm thấy phần result")
                self.stats['failed'] += 1
            
            return None
            
        except Exception as e:
            print(f"    ⚠️ Lỗi: {e}")
            self.stats['failed'] += 1
            return None
    
    def fix_blocked_questions(self, test_data_file):
        """Sửa các câu hỏi bị block trong file JSON"""
        print(f"\n{'='*70}")
        print(f"🔧 FIX: {test_data_file.parent.name}/{test_data_file.name}")
        print(f"{'='*70}")
        
        # Đọc file JSON
        with open(test_data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        questions = data.get('questions', [])
        fixed_count = 0
        
        for i, question in enumerate(questions, 1):
            solution = question.get('solution', {})
            solution_text = solution.get('text', '')
            
            # Kiểm tra xem có bị block không
            if 'VIP' in solution_text or 'đăng ký' in solution_text or 'Nâng cấp' in solution_text:
                print(f"  Câu {i}: 🔒 BỊ BLOCK - Đang bypass...", end='')
                
                # Tìm question ID từ HTML
                question_html = question.get('question', {}).get('html', '')
                question_id = self.extract_question_id_from_html(question_html)
                
                if question_id:
                    # Lấy dữ liệu đầy đủ
                    full_solution = self.get_full_question_data(question_id)
                    
                    if full_solution:
                        # Cập nhật lời giải
                        question['solution'] = full_solution
                        fixed_count += 1
                        print(f" ✅ OK")
                    else:
                        print(f" ❌ FAILED")
                else:
                    print(f" ⚠️ No ID")
                    self.stats['failed'] += 1
            else:
                # print(f"  Câu {i}: ✓ OK")
                self.stats['already_ok'] += 1
        
        # Lưu lại file nếu có thay đổi
        if fixed_count > 0:
            backup_file = test_data_file.parent / f"{test_data_file.stem}_backup.json"
            
            # Backup file cũ (nếu chưa có backup)
            if not backup_file.exists():
                import shutil
                shutil.copy(test_data_file, backup_file)
                print(f"  📦 Backup: {backup_file.name}")
            
            # Lưu file mới
            with open(test_data_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            print(f"  ✅ Fixed {fixed_count} câu")
        else:
            print(f"  ✓ Không có câu nào bị block")
        
        self.stats['total_questions'] += len(questions)
        
        return fixed_count
    
    def fix_all_blocked_in_folder(self, folder_path):
        """Tìm và fix tất cả file bị block trong folder"""
        folder = Path(folder_path)
        
        print(f"\n{'█'*70}")
        print(f"🔍 QUÉT FOLDER: {folder}")
        print(f"{'█'*70}\n")
        
        # Tìm tất cả test_data.json
        test_files = list(folder.rglob('test_data.json'))
        print(f"✓ Tìm thấy {len(test_files)} file test_data.json\n")
        
        total_fixed = 0
        
        for idx, test_file in enumerate(test_files, 1):
            print(f"\n[{idx}/{len(test_files)}]")
            fixed = self.fix_blocked_questions(test_file)
            total_fixed += fixed
            
            time.sleep(0.5)  # Delay nhẹ giữa các file
        
        print(f"\n{'='*70}")
        print(f"📊 TỔNG KẾT")
        print(f"{'='*70}")
        print(f"  • Tổng file kiểm tra: {len(test_files)}")
        print(f"  • Tổng câu hỏi: {self.stats['total_questions']}")
        print(f"  • Đã có sẵn: {self.stats['already_ok']}")
        print(f"  • Đã bypass: {self.stats['bypassed']}")
        print(f"  • Thất bại: {self.stats['failed']}")
        print(f"{'='*70}\n")


def main():
    """Hàm main"""
    
    print("="*70)
    print(" 🚀 VIETJACK SIMPLE VIP BYPASS (No Selenium)")
    print("="*70)
    print(" Phương pháp: Crawl từng câu hỏi riêng lẻ qua /question/{id}")
    print("="*70)
    print()
    
    # Tạo crawler
    crawler = VietJackSimpleBypass()
    
    # Fix tất cả file trong folder
    folder = 'vietjack_toan9_full'
    crawler.fix_all_blocked_in_folder(folder)
    
    print("\n✨ Hoàn thành!")


if __name__ == "__main__":
    main()
