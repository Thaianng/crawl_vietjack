"""
Tiện ích để xem và phân tích dữ liệu đã crawl
"""
import json
from pathlib import Path
import sys

class DataViewer:
    """Class để xem dữ liệu đã crawl"""
    
    def __init__(self, data_dir='vietjack_toan9_full'):
        self.data_dir = Path(data_dir)
        if not self.data_dir.exists():
            print(f"❌ Không tìm thấy folder: {data_dir}")
            sys.exit(1)
        
        # Load summary
        summary_file = self.data_dir / 'summary.json'
        if summary_file.exists():
            with open(summary_file, 'r', encoding='utf-8') as f:
                self.summary = json.load(f)
        else:
            self.summary = None
    
    def show_overview(self):
        """Hiển thị tổng quan"""
        print("=" * 70)
        print(" 📊 TỔNG QUAN DỮ LIỆU")
        print("=" * 70)
        
        if not self.summary:
            print("❌ Không tìm thấy file summary.json")
            return
        
        stats = self.summary.get('statistics', {})
        
        print(f"\n🔗 Nguồn: {self.summary.get('source_url', 'N/A')}")
        print(f"\n📚 Thống kê:")
        print(f"  • Exam-Items (Bài lớn): {stats.get('total_exam_items', 0)}")
        print(f"  • Tests (Bài test): {stats.get('total_tests', 0)}")
        print(f"  • Câu hỏi: {stats.get('total_questions', 0):,}")
        print(f"  • Hình ảnh: {stats.get('total_images', 0)}")
        
        print(f"\n📁 Danh sách Exam-Items:")
        for idx, item in enumerate(self.summary.get('exam_items', []), 1):
            num_tests = len(item.get('tests', []))
            print(f"  {idx}. {item['title']}")
            print(f"     → {num_tests} bài test")
    
    def show_exam_item(self, index):
        """Hiển thị chi tiết một exam-item"""
        if not self.summary:
            print("❌ Không có dữ liệu summary")
            return
        
        exam_items = self.summary.get('exam_items', [])
        
        if index < 1 or index > len(exam_items):
            print(f"❌ Index không hợp lệ. Phải từ 1 đến {len(exam_items)}")
            return
        
        item = exam_items[index - 1]
        
        print("=" * 70)
        print(f" 📚 EXAM-ITEM {index}: {item['title']}")
        print("=" * 70)
        
        tests = item.get('tests', [])
        print(f"\n📝 Danh sách Tests ({len(tests)} bài):")
        
        for test in tests:
            print(f"\n  {test['index']}. {test['title']}")
            print(f"     • URL: {test['url']}")
            print(f"     • Câu hỏi: {test['total_questions']}")
    
    def show_test(self, exam_index, test_index):
        """Hiển thị chi tiết một test"""
        if not self.summary:
            print("❌ Không có dữ liệu summary")
            return
        
        exam_items = self.summary.get('exam_items', [])
        
        if exam_index < 1 or exam_index > len(exam_items):
            print(f"❌ Exam index không hợp lệ")
            return
        
        tests = exam_items[exam_index - 1].get('tests', [])
        
        if test_index < 1 or test_index > len(tests):
            print(f"❌ Test index không hợp lệ")
            return
        
        test = tests[test_index - 1]
        
        print("=" * 70)
        print(f" 📝 TEST: {test['title']}")
        print("=" * 70)
        print(f"\n🔗 URL: {test['url']}")
        print(f"📊 Tổng câu hỏi: {test['total_questions']}")
        
        # Show một vài câu hỏi mẫu
        questions = test.get('questions', [])
        
        if questions:
            print(f"\n📌 Câu hỏi mẫu:")
            for q in questions[:3]:  # Chỉ hiển thị 3 câu đầu
                print(f"\n  Câu {q.get('question_number', '?')}:")
                q_text = q.get('question_text', '')[:100]
                print(f"  {q_text}...")
                
                # Hiển thị công thức nếu có
                formulas = q.get('formulas', [])
                if formulas:
                    print(f"  → {len(formulas)} công thức LaTeX")
                
                # Hiển thị ảnh nếu có
                images = q.get('images', [])
                if images:
                    print(f"  → {len(images)} hình ảnh")
    
    def show_question(self, exam_index, test_index, question_number):
        """Hiển thị chi tiết một câu hỏi"""
        if not self.summary:
            print("❌ Không có dữ liệu summary")
            return
        
        exam_items = self.summary.get('exam_items', [])
        
        if exam_index < 1 or exam_index > len(exam_items):
            print(f"❌ Exam index không hợp lệ")
            return
        
        tests = exam_items[exam_index - 1].get('tests', [])
        
        if test_index < 1 or test_index > len(tests):
            print(f"❌ Test index không hợp lệ")
            return
        
        questions = tests[test_index - 1].get('questions', [])
        
        # Tìm câu hỏi theo question_number
        question = None
        for q in questions:
            if q.get('question_number') == question_number:
                question = q
                break
        
        if not question:
            print(f"❌ Không tìm thấy câu {question_number}")
            return
        
        print("=" * 70)
        print(f" ❓ CÂU HỎI {question_number}")
        print("=" * 70)
        
        print(f"\n📝 Nội dung:")
        print(question.get('question_text', 'N/A'))
        
        # Công thức
        formulas = question.get('formulas', [])
        if formulas:
            print(f"\n📐 Công thức LaTeX ({len(formulas)}):")
            for idx, f in enumerate(formulas, 1):
                print(f"  {idx}. [{f['type']}] {f.get('latex', f.get('content', ''))}")
        
        # Hình ảnh
        images = question.get('images', [])
        if images:
            print(f"\n🖼️  Hình ảnh ({len(images)}):")
            for idx, img in enumerate(images, 1):
                print(f"  {idx}. {img['filename']} - {img.get('alt', 'No alt text')}")
        
        # Đáp án
        answers = question.get('answers', [])
        if answers:
            print(f"\n✅ Đáp án ({len(answers)}):")
            for ans in answers:
                marker = "✓" if ans.get('is_correct') else " "
                print(f"  [{marker}] {ans.get('text', 'N/A')[:100]}")
        
        # Lời giải
        solution = question.get('solution')
        if solution:
            print(f"\n💡 Lời giải:")
            sol_text = solution.get('text', 'N/A')[:200]
            print(f"  {sol_text}...")
    
    def export_formulas(self, output_file='formulas.txt'):
        """Xuất tất cả công thức LaTeX ra file"""
        if not self.summary:
            print("❌ Không có dữ liệu summary")
            return
        
        formulas = []
        
        for item in self.summary.get('exam_items', []):
            for test in item.get('tests', []):
                for q in test.get('questions', []):
                    q_formulas = q.get('formulas', [])
                    for f in q_formulas:
                        formulas.append({
                            'exam': item['title'],
                            'test': test['title'],
                            'question': q.get('question_number'),
                            'type': f['type'],
                            'formula': f.get('latex', f.get('content', ''))
                        })
        
        # Lưu file
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("=" * 70 + "\n")
            f.write(" DANH SÁCH CÔNG THỨC LATEX\n")
            f.write("=" * 70 + "\n\n")
            
            for idx, formula in enumerate(formulas, 1):
                f.write(f"{idx}. [{formula['type']}]\n")
                f.write(f"   Bài: {formula['exam']}\n")
                f.write(f"   Test: {formula['test']}\n")
                f.write(f"   Câu: {formula['question']}\n")
                f.write(f"   Formula: {formula['formula']}\n\n")
        
        print(f"✅ Đã xuất {len(formulas)} công thức vào {output_file}")
    
    def search_keyword(self, keyword):
        """Tìm kiếm câu hỏi theo từ khóa"""
        if not self.summary:
            print("❌ Không có dữ liệu summary")
            return
        
        results = []
        
        for item in self.summary.get('exam_items', []):
            for test in item.get('tests', []):
                for q in test.get('questions', []):
                    q_text = q.get('question_text', '').lower()
                    if keyword.lower() in q_text:
                        results.append({
                            'exam': item['title'],
                            'test': test['title'],
                            'question_number': q.get('question_number'),
                            'question_text': q.get('question_text', '')[:100]
                        })
        
        print(f"\n🔍 Tìm thấy {len(results)} kết quả cho '{keyword}':")
        
        for idx, r in enumerate(results[:10], 1):  # Chỉ hiển thị 10 kết quả đầu
            print(f"\n{idx}. Câu {r['question_number']}")
            print(f"   Bài: {r['exam']}")
            print(f"   Test: {r['test']}")
            print(f"   Nội dung: {r['question_text']}...")
        
        if len(results) > 10:
            print(f"\n... và {len(results) - 10} kết quả khác")


def main():
    """Main function with CLI"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Xem dữ liệu VietJack đã crawl')
    parser.add_argument('--dir', default='vietjack_toan9_full', help='Thư mục chứa dữ liệu')
    parser.add_argument('--overview', action='store_true', help='Hiển thị tổng quan')
    parser.add_argument('--exam', type=int, help='Xem exam-item (index)')
    parser.add_argument('--test', type=int, help='Xem test (cần --exam)')
    parser.add_argument('--question', type=int, help='Xem câu hỏi (cần --exam và --test)')
    parser.add_argument('--export-formulas', metavar='FILE', help='Xuất công thức ra file')
    parser.add_argument('--search', metavar='KEYWORD', help='Tìm kiếm câu hỏi')
    
    args = parser.parse_args()
    
    viewer = DataViewer(args.dir)
    
    if args.overview:
        viewer.show_overview()
    elif args.search:
        viewer.search_keyword(args.search)
    elif args.export_formulas:
        viewer.export_formulas(args.export_formulas)
    elif args.question and args.exam and args.test:
        viewer.show_question(args.exam, args.test, args.question)
    elif args.test and args.exam:
        viewer.show_test(args.exam, args.test)
    elif args.exam:
        viewer.show_exam_item(args.exam)
    else:
        # Mặc định: hiển thị tổng quan
        viewer.show_overview()


if __name__ == "__main__":
    main()
