import pdfplumber
import csv
import re
from pathlib import Path, PureWindowsPath

def extract_from_pdf(pdf_path):
    """Extract invoice data from the PDF."""
    try:
        with pdfplumber.open(str(pdf_path)) as pdf:
            text = ""
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    text += t + "\n"
    except Exception as e:
        return {'不含税金额': '', '税额': '', '总价': '', '税率': ''}
    
    # Find 合计 line: e.g. "合 计 ¥216197.00 ¥19457.73"
    # Amount before tax, then tax amount
    heji_pattern = r'合\s*计\s*[¥￥]?([\d,]+\.\d{2})\s*[¥￥]?([\d,]+\.\d{2})'
    heji_match = re.search(heji_pattern, text)
    
    # Find 价税合计: e.g. "价税合计（大写） 贰拾叁万... （小写）¥235654.73"
    jiaoshui_pattern = r'小写[）\)]\s*[¥￥]?([\d,]+\.\d{2})'
    jiaoshui_match = re.search(jiaoshui_pattern, text)
    
    # Find tax rate from rate/fee column header area
    rate_pattern = r'税率[ /\\]?征收率[\s\S]{0,200}?(\d+%)'
    rate_match = re.search(rate_pattern, text)
    
    result = {'不含税金额': '', '税额': '', '总价': '', '税率': ''}
    
    if heji_match:
        result['不含税金额'] = heji_match.group(1).replace(',', '')
        result['税额'] = heji_match.group(2).replace(',', '')
    
    if jiaoshui_match:
        result['总价'] = jiaoshui_match.group(1).replace(',', '')
    
    if rate_match:
        result['税率'] = rate_match.group(1)
    
    return result

def main():
    base_dir = Path(__file__).parent
    
    csv_path = base_dir / '发票汇总表.csv'
    rows = []
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for row in reader:
            rows.append(row)
    
    success = 0
    fail = 0
    for idx, row in enumerate(rows):
        file_path = row.get('文件路径', '')
        if not file_path:
            continue
        
        pwp = PureWindowsPath(file_path)
        pdf_filename = pwp.name
        folder_name = pwp.parent.name
        
        fp = base_dir / folder_name / pdf_filename
        if not fp.exists():
            found = list(base_dir.rglob(pdf_filename))
            if found:
                fp = found[0]
            else:
                fail += 1
                print(f"[{idx+1}/{len(rows)}] NOT FOUND: {pdf_filename}")
                continue
        
        values = extract_from_pdf(fp)
        row['不含税金额'] = values['不含税金额']
        row['税额'] = values['税额']
        row['总价'] = values['总价']
        row['税率'] = values['税率']
        
        if values['不含税金额']:
            success += 1
            print(f"[{idx+1}/{len(rows)}] ✓ {pdf_filename[:50]}: 不含税={values['不含税金额']}, 税额={values['税额']}, 总价={values['总价']}, 税率={values['税率']}")
        else:
            fail += 1
            print(f"[{idx+1}/{len(rows)}] ✗ FAILED: {pdf_filename}")
    
    with open(csv_path, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    
    print(f"\n完成! 成功: {success}, 失败: {fail}")

if __name__ == '__main__':
    main()
