"""
VietJack Full Crawler V3 - Chapter Structure
Cấu trúc phân cấp: Chapter → Exam-Item → Test → Questions
"""
import requests
from bs4 import BeautifulSoup
import json
import time
import os
import re
from urllib.parse import urljoin, urlparse
from pathlib import Path

class VietJackFullCrawlerV2:
    def __init__(self, output_dir='vietjack_data'):
        """Khởi tạo crawler"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'vi-VN,vi;q=0.9,en;q=0.8',
            'Referer': 'https://khoahoc.vietjack.com/',
        })
        
        self.base_url = "https://khoahoc.vietjack.com"
        self.stats = {
            'total_exam_items': 0,
            'total_tests': 0,
            'total_questions': 0,
            'total_images': 0
        }
    
    def get_page(self, url, retry=3):
        """Lấy nội dung trang web"""
        for i in range(retry):
            try:
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return response
            except Exception as e:
                print(f"  ⚠ Lỗi lần {i+1}/{retry}: {e}")
                time.sleep(2)
        return None
    
    def sanitize_filename(self, filename):
        """Làm sạch tên file/folder"""
        filename = re.sub(r'[<>:"/\\|?*]', '', filename)
        filename = filename.replace(' ', '_')
        if len(filename) > 100:
            filename = filename[:100]
        return filename
    
    def download_image(self, img_url, save_dir):
        """Download hình ảnh và lưu vào folder"""
        try:
            if not img_url.startswith('http'):
                img_url = urljoin(self.base_url, img_url)
            
            response = self.session.get(img_url, timeout=10)
            response.raise_for_status()
            
            filename = os.path.basename(urlparse(img_url).path)
            if not filename:
                filename = f"image_{hash(img_url)}.jpg"
            
            filepath = save_dir / filename
            with open(filepath, 'wb') as f:
                f.write(response.content)
            
            self.stats['total_images'] += 1
            return filename
            
        except Exception as e:
            print(f"    ⚠ Lỗi download ảnh {img_url}: {e}")
            return None
    
    def extract_formula(self, element):
        """Trích xuất công thức toán (LaTeX/MathJax)"""
        formulas = []
        text = element.get_text() if element else ""
        
        # Inline math: \(...\)
        inline_pattern = r'\\\((.*?)\\\)'
        inline_matches = re.findall(inline_pattern, text)
        formulas.extend([{'type': 'inline', 'latex': m} for m in inline_matches])
        
        # Display math: \[...\]
        display_pattern = r'\\\[(.*?)\\\]'
        display_matches = re.findall(display_pattern, text)
        formulas.extend([{'type': 'display', 'latex': m} for m in display_matches])
        
        # MathJax elements
        if element:
            math_elements = element.find_all(['span', 'div'], class_=lambda x: x and 'math' in str(x).lower())
            for math_elem in math_elements:
                formulas.append({
                    'type': 'mathjax',
                    'content': math_elem.get_text(strip=True)
                })
        
        return formulas
    
    def extract_images(self, element, save_dir):
        """Trích xuất và download tất cả hình ảnh"""
        images = []
        if not element:
            return images
            
        img_tags = element.find_all('img')
        
        for img in img_tags:
            img_src = img.get('src') or img.get('data-src')
            if img_src:
                filename = self.download_image(img_src, save_dir)
                if filename:
                    images.append({
                        'filename': filename,
                        'url': img_src,
                        'alt': img.get('alt', '')
                    })
        
        return images
    
    def parse_question_v2(self, quiz_item, test_dir):
        """
        Parse câu hỏi ĐÚNG CẤU TRÚC - Tách riêng question và answer
        
        Cấu trúc VietJack:
        - quiz-answer-left: Chứa câu hỏi + các đáp án (A, B, C, D)
        - quiz-answer-right: Chứa lời giải
        """
        try:
            question_data = {}
            img_dir = test_dir / 'images'
            img_dir.mkdir(exist_ok=True)
            
            # === PHẦN 1: LẤY CÂU HỎI (quiz-answer-left) ===
            question_left = quiz_item.find('div', class_='quiz-answer-left')
            if not question_left:
                return None
            
            # Lấy nội dung câu hỏi (trong .question hoặc .title-question)
            question_elem = question_left.find(['div', 'h4'], class_=lambda x: x and 'question' in str(x).lower())
            if question_elem:
                question_text = question_elem.get_text(separator=' ', strip=True)
                question_html = str(question_elem)
                
                question_data['question'] = {
                    'text': question_text,
                    'html': question_html,
                    'formulas': self.extract_formula(question_elem),
                    'images': self.extract_images(question_elem, img_dir)
                }
            else:
                return None
            
            # === PHẦN 2: LẤY CÁC ĐÁP ÁN (A, B, C, D) ===
            answers = []
            answer_container = question_left.find('div', class_='answer-check')
            
            if answer_container:
                option_choices = answer_container.find_all('div', class_='option-choices')
                
                for option in option_choices:
                    # Lấy nội dung đáp án
                    option_content = option.find('div', class_='option-content')
                    if not option_content:
                        continue
                    
                    answer_text = option_content.get_text(strip=True)
                    answer_html = str(option_content)
                    
                    # Kiểm tra đáp án đúng (data-answer="Y")
                    is_correct = option.get('data-answer') == 'Y'
                    
                    answer_item = {
                        'text': answer_text,
                        'html': answer_html,
                        'is_correct': is_correct,
                        'formulas': self.extract_formula(option_content),
                        'images': self.extract_images(option_content, img_dir)
                    }
                    
                    answers.append(answer_item)
            
            question_data['answers'] = answers
            
            # === PHẦN 3: LẤY LỜI GIẢI (quiz-answer-right) ===
            answer_right = quiz_item.find('div', class_='quiz-answer-right')
            if answer_right:
                # Tìm phần lời giải
                solution_elem = answer_right.find(['div', 'p'], class_=lambda x: x and any(k in str(x).lower() for k in ['result', 'reason', 'hint']))
                
                if not solution_elem:
                    # Nếu không tìm thấy, lấy toàn bộ nội dung bên phải
                    solution_elem = answer_right
                
                if solution_elem:
                    solution_text = solution_elem.get_text(separator=' ', strip=True)
                    solution_html = str(solution_elem)
                    
                    question_data['solution'] = {
                        'text': solution_text,
                        'html': solution_html,
                        'formulas': self.extract_formula(solution_elem),
                        'images': self.extract_images(solution_elem, img_dir)
                    }
            
            return question_data
            
        except Exception as e:
            print(f"      ⚠ Lỗi parse câu hỏi: {e}")
            return None
    
    def crawl_single_test(self, test_url, test_title, test_dir):
        """Crawl một bài test chi tiết"""
        print(f"      📝 {test_title[:60]}...")
        
        response = self.get_page(test_url)
        if not response:
            return []
        
        soup = BeautifulSoup(response.content, 'html.parser')
        questions = []
        
        try:
            # Tìm tất cả quiz-answer-item (mỗi item là 1 câu hỏi)
            quiz_items = soup.find_all('div', class_='quiz-answer-item')
            
            print(f"        → Tìm thấy {len(quiz_items)} câu hỏi")
            
            for idx, quiz_item in enumerate(quiz_items, 1):
                q_data = self.parse_question_v2(quiz_item, test_dir)
                if q_data and q_data.get('question'):
                    q_data['question_number'] = idx
                    questions.append(q_data)
                    self.stats['total_questions'] += 1
            
            print(f"        ✓ Parse thành công {len(questions)} câu hỏi")
            
        except Exception as e:
            print(f"        ✗ Lỗi: {e}")
        
        return questions
    
    def crawl_exam_item(self, exam_item_elem, parent_dir, item_index):
        """Crawl một exam-item (bài lớn)"""
        try:
            # Lấy tiêu đề bài
            title_elem = exam_item_elem.find('a', attrs={'data-toggle': 'collapse'})
            if not title_elem:
                return None
            
            item_title = title_elem.get_text(strip=True)
            print(f"\n  📚 Bài {item_index}: {item_title}")
            
            # Tạo folder cho bài này
            folder_name = f"{item_index:02d}_{self.sanitize_filename(item_title)}"
            item_dir = parent_dir / folder_name
            item_dir.mkdir(exist_ok=True)
            
            item_data = {
                'title': item_title,
                'index': item_index,
                'tests': []
            }
            
            # Tìm div chứa các test con
            collapse_id = title_elem.get('href', '').replace('#', '')
            test_container = exam_item_elem.find('div', id=collapse_id)
            
            if not test_container:
                print(f"    ⚠ Không tìm thấy test container")
                return item_data
            
            # Lấy tất cả các test con
            test_items = test_container.find_all('li', class_='exam-item')
            print(f"    → Tìm thấy {len(test_items)} bài test")
            
            for test_idx, test_item in enumerate(test_items, 1):
                try:
                    # Lấy link và title của test
                    test_link = test_item.find('a', class_='url-main')
                    if not test_link:
                        continue
                    
                    test_url = test_link.get('href')
                    test_title = test_link.get('title') or test_link.get_text(strip=True)
                    
                    if not test_url.startswith('http'):
                        test_url = urljoin(self.base_url, test_url)
                    
                    # Tạo folder cho test này
                    test_folder = f"{test_idx:02d}_{self.sanitize_filename(test_title[:50])}"
                    test_dir = item_dir / test_folder
                    test_dir.mkdir(exist_ok=True)
                    
                    # Crawl test
                    questions = self.crawl_single_test(test_url, test_title, test_dir)
                    
                    test_data = {
                        'index': test_idx,
                        'title': test_title,
                        'url': test_url,
                        'questions': questions,
                        'total_questions': len(questions)
                    }
                    
                    item_data['tests'].append(test_data)
                    self.stats['total_tests'] += 1
                    
                    # Lưu test data vào file JSON
                    with open(test_dir / 'test_data.json', 'w', encoding='utf-8') as f:
                        json.dump(test_data, f, ensure_ascii=False, indent=2)
                    
                    # Delay
                    time.sleep(1)
                    
                except Exception as e:
                    print(f"      ✗ Lỗi crawl test {test_idx}: {e}")
                    continue
            
            # Lưu item data
            with open(item_dir / 'item_info.json', 'w', encoding='utf-8') as f:
                json.dump(item_data, f, ensure_ascii=False, indent=2)
            
            self.stats['total_exam_items'] += 1
            
            return item_data
            
        except Exception as e:
            print(f"  ✗ Lỗi crawl exam-item: {e}")
            return None
    
    def crawl_all(self, url, max_chapters=None, max_items_per_chapter=None):
        """Crawl tất cả chapters và exam-items"""
        print("=" * 70)
        print(" 🚀 VIETJACK FULL CRAWLER V2 - CHAPTER STRUCTURE")
        print("=" * 70)
        print(f" URL: {url}")
        print(f" Output: {self.output_dir}/")
        print("=" * 70)
        
        # Lấy trang chính
        response = self.get_page(url)
        if not response:
            print("❌ Không thể lấy trang chính!")
            return
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Tìm tất cả chapter-item
        all_chapters = soup.find_all('div', class_='chapter-item')
        
        print(f"\n✓ Tìm thấy {len(all_chapters)} chapter")
        
        if max_chapters:
            all_chapters = all_chapters[:max_chapters]
            print(f"⚠ Giới hạn crawl {max_chapters} chapter đầu tiên")
        
        # Crawl từng chapter
        all_data = []
        
        for chapter_idx, chapter in enumerate(all_chapters, 1):
            print(f"\n{'█'*70}")
            print(f" 📚 CHAPTER {chapter_idx}/{len(all_chapters)}")
            print(f"{'█'*70}")
            
            # Lấy tên chapter
            chapter_head = chapter.find('div', class_='chapter-head')
            chapter_title = "Unknown Chapter"
            if chapter_head:
                title_elem = chapter_head.find(['h2', 'h3', 'a'])
                if title_elem:
                    chapter_title = title_elem.get_text(strip=True)
            
            print(f" {chapter_title}")
            
            # Tạo folder cho chapter
            chapter_folder_name = f"{chapter_idx:02d}_{self.sanitize_filename(chapter_title)}"
            chapter_dir = self.output_dir / chapter_folder_name
            chapter_dir.mkdir(exist_ok=True)
            
            # Tìm tất cả exam-item trong chapter này
            exam_items = chapter.find_all('li', class_='exam-item')
            
            # Lọc chỉ lấy exam-item cấp 1 (có data-toggle="collapse")
            main_exam_items = []
            for item in exam_items:
                collapse_link = item.find('a', attrs={'data-toggle': 'collapse'})
                if collapse_link:
                    main_exam_items.append(item)
            
            print(f" ✓ Tìm thấy {len(main_exam_items)} exam-item trong chapter này")
            
            if max_items_per_chapter:
                main_exam_items = main_exam_items[:max_items_per_chapter]
                print(f" ⚠ Giới hạn {max_items_per_chapter} exam-item đầu tiên")
            
            # Crawl từng exam-item trong chapter
            chapter_data = {
                'chapter_index': chapter_idx,
                'chapter_title': chapter_title,
                'exam_items': []
            }
            
            for item_idx, exam_item in enumerate(main_exam_items, 1):
                print(f"\n{'═'*70}")
                print(f" EXAM-ITEM {item_idx}/{len(main_exam_items)}")
                print(f"{'═'*70}")
                
                item_data = self.crawl_exam_item(exam_item, chapter_dir, item_idx)
                if item_data:
                    chapter_data['exam_items'].append(item_data)
            
            # Lưu chapter data
            with open(chapter_dir / 'chapter_info.json', 'w', encoding='utf-8') as f:
                json.dump(chapter_data, f, ensure_ascii=False, indent=2)
            
            all_data.append(chapter_data)
        
        # Lưu tổng hợp
        summary_file = self.output_dir / 'summary.json'
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump({
                'source_url': url,
                'total_chapters': len(all_data),
                'chapters': all_data,
                'statistics': self.stats
            }, f, ensure_ascii=False, indent=2)
        
        self.print_summary()
        
        return all_data
    
    def print_summary(self):
        """In thống kê"""
        print(f"\n{'='*70}")
        print(" 📊 THỐNG KÊ CRAWL")
        print(f"{'='*70}")
        print(f"  • Tổng số Chapter (Chương): {self.stats.get('total_chapters', 0)}")
        print(f"  • Tổng số Exam-Item (Bài lớn): {self.stats['total_exam_items']}")
        print(f"  • Tổng số Test (Bài test): {self.stats['total_tests']}")
        print(f"  • Tổng số Câu hỏi: {self.stats['total_questions']}")
        print(f"  • Tổng số Hình ảnh: {self.stats['total_images']}")
        print(f"  • Thư mục output: {self.output_dir}/")
        print(f"{'='*70}\n")


def main():
    """Hàm main"""
    url = "https://khoahoc.vietjack.com/trac-nghiem/Lop-9/mon-Toan?type=test&book=1"
    
    # Tạo crawler với folder output
    crawler = VietJackFullCrawlerV2(output_dir='vietjack_toan9_full')
    crawler.crawl_all(url, max_chapters=None, max_items_per_chapter=None)


if __name__ == "__main__":
    main()
