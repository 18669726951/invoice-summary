
import os
import re
import csv
import sys
from pathlib import Path

try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

try:
    from pdfplumber import open as pdf_open
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False


def extract_text_from_pdf(pdf_path):
    """从PDF文件中提取文本内容"""
    text = ""
    if PyPDF2:
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                for page in reader.pages:
                    text += page.extract_text() + "\n"
        except Exception as e:
            print(f"使用PyPDF2读取PDF时出错: {e}")
    
    if not text and PDFPLUMBER_AVAILABLE:
        try:
            with pdf_open(pdf_path) as pdf:
                for page in pdf.pages:
                    text += page.extract_text() + "\n"
        except Exception as e:
            print(f"使用pdfplumber读取PDF时出错: {e}")
    
    return text


def extract_invoice_values(text):
    """从文本中提取发票金额信息"""
    values = {
        '不含税金额': '',
        '税额': '',
        '总价': '',
        '税率': ''
    }
    
    # 匹配金额的正则表达式
    amount_pattern = r'[\d,]+\.?\d*'
    
    # 常见的不含税金额关键词
    net_amount_keywords = [
        r'(?:不含税|金额|价款|销售额|合计金额)[\s：:]*([\d,]+\.?\d*)',
        r'(?:价税|合计)[\s：:]*不含税[\s：:]*([\d,]+\.?\d*)',
        r'(?:小计|金额)[\s：:]*([\d,]+\.?\d*)',
    ]
    
    # 常见的税额关键词
    tax_keywords = [
        r'(?:税额|税金|增值税)[\s：:]*([\d,]+\.?\d*)',
        r'(?:税|税额)[\s：:]*([\d,]+\.?\d*)',
    ]
    
    # 常见的总价/价税合计关键词
    total_keywords = [
        r'(?:价税合计|总计|总额|合计)[\s：:]*([\d,]+\.?\d*)',
        r'(?:小写|¥|￥)[\s：:]*([\d,]+\.?\d*)',
        r'(?:合计|总金额)[\s：:]*([\d,]+\.?\d*)',
    ]
    
    # 常见的税率关键词
    rate_keywords = [
        r'(?:税率|税点)[\s：:]*([\d]+%)',
        r'([\d]+%)\s*(?:税率|征收率)',
    ]
    
    # 提取不含税金额
    for pattern in net_amount_keywords:
        matches = re.findall(pattern, text)
        if matches:
            values['不含税金额'] = matches[-1].replace(',', '')
            break
    
    # 提取税额
    for pattern in tax_keywords:
        matches = re.findall(pattern, text)
        if matches:
            values['税额'] = matches[-1].replace(',', '')
            break
    
    # 提取总价
    for pattern in total_keywords:
        matches = re.findall(pattern, text)
        if matches:
            values['总价'] = matches[-1].replace(',', '')
            break
    
    # 提取税率
    for pattern in rate_keywords:
        matches = re.findall(pattern, text)
        if matches:
            values['税率'] = matches[-1]
            break
    
    # 如果没有找到，尝试查找所有金额进行推断
    if not all(values.values()):
        all_amounts = re.findall(amount_pattern, text)
        all_amounts = [a for a in all_amounts if a and len(a) &gt; 1]
        if all_amounts:
            # 尝试根据常见金额大小关系进行推断
            amounts = sorted([float(a.replace(',', '')) for a in all_amounts if a.replace(',', '').replace('.', '').isdigit()], reverse=True)
            if len(amounts) &gt;= 3:
                values['总价'] = str(amounts[0])
                values['税额'] = str(amounts[1])
                values['不含税金额'] = str(amounts[2])
    
    return values


def update_invoice_summary(csv_path, invoices_data):
    """更新发票汇总表"""
    updated_rows = []
    fieldnames = None
    
    # 读取现有的CSV
    with open(csv_path, 'r', encoding='utf-8-sig') as csvfile:
        reader = csv.DictReader(csvfile)
        fieldnames = reader.fieldnames
        for row in reader:
            file_path = row.get('文件路径', '')
            if file_path in invoices_data:
                # 更新数据
                row.update(invoices_data[file_path])
            updated_rows.append(row)
    
    # 写回CSV
    with open(csv_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(updated_rows)


def main():
    base_dir = Path(__file__).parent
    csv_path = base_dir / '发票汇总表.csv'
    
    if not csv_path.exists():
        print(f"找不到发票汇总表: {csv_path}")
        return
    
    print("开始处理发票...")
    
    invoices_data = {}
    processed_count = 0
    
    # 读取CSV获取所有发票文件路径
    with open(csv_path, 'r', encoding='utf-8-sig') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            file_path = row.get('文件路径', '')
            if file_path and Path(file_path).exists() and file_path.lower().endswith('.pdf'):
                print(f"处理: {Path(file_path).name}")
                text = extract_text_from_pdf(file_path)
                if text:
                    values = extract_invoice_values(text)
                    invoices_data[file_path] = values
                    processed_count += 1
                    print(f"  提取到: 不含税金额={values['不含税金额']}, 税额={values['税额']}, 总价={values['总价']}, 税率={values['税率']}")
    
    if invoices_data:
        update_invoice_summary(csv_path, invoices_data)
        print(f"\n完成! 已处理 {processed_count} 张发票")
        print(f"更新了发票汇总表: {csv_path}")
    else:
        print("没有找到可处理的发票或提取失败")


if __name__ == '__main__':
    if not (PyPDF2 or PDFPLUMBER_AVAILABLE):
        print("需要安装PDF处理库!")
        print("请运行: pip install PyPDF2 pdfplumber")
        print("如果需要OCR功能，还可以安装: pip install pytesseract pillow")
    else:
        main()

