
import os
import re
import csv
from datetime import datetime

def parse_invoice_info(filepath):
    filename = os.path.basename(filepath)
    foldername = os.path.basename(os.path.dirname(filepath))
    
    # 提取文件夹中的信息
    folder_date = ""
    folder_person = ""
    
    # 解析文件夹名称
    folder_match = re.match(r'(\d+\.\d+\.\d+)(.*)', foldername)
    if folder_match:
        folder_date = folder_match.group(1)
        folder_person = folder_match.group(2).strip('-').strip()
    
    # 解析文件名
    # 文件名格式通常为：[描述]dzfp_[发票号码]_[公司名称]_[时间].pdf
    description = ""
    invoice_number = ""
    company_name = ""
    invoice_time = ""
    
    # 分离描述和发票编号等信息
    filename_no_ext = os.path.splitext(filename)[0]
    
    # 尝试匹配模式
    # 模式1: [描述]dzfp_[号码]_[公司]_[时间]
    pattern1 = re.match(r'(.*?)dzfp_(\d+)_(.*?)_(\d+)$', filename_no_ext)
    
    if pattern1:
        description = pattern1.group(1).strip()
        invoice_number = pattern1.group(2)
        company_name = pattern1.group(3)
        invoice_time = pattern1.group(4)
    else:
        # 模式2: dzfp_[号码]_[公司]_[时间] (无描述)
        pattern2 = re.match(r'dzfp_(\d+)_(.*?)_(\d+)$', filename_no_ext)
        if pattern2:
            invoice_number = pattern2.group(1)
            company_name = pattern2.group(2)
            invoice_time = pattern2.group(3)
        else:
            description = filename_no_ext
    
    # 格式化时间
    formatted_date = ""
    if invoice_time and len(invoice_time) &gt;= 8:
        try:
            dt = datetime.strptime(invoice_time[:8], "%Y%m%d")
            formatted_date = dt.strftime("%Y-%m-%d")
        except:
            pass
    
    return {
        '文件夹': foldername,
        '提交人': folder_person,
        '提交日期': folder_date,
        '描述': description,
        '发票号码': invoice_number,
        '公司名称': company_name,
        '发票时间': invoice_time,
        '格式化日期': formatted_date,
        '文件路径': filepath
    }

def main():
    base_path = r'c:\Users\Administrator\Desktop\fp'
    invoices = []
    
    # 遍历所有文件夹和子文件夹
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.lower().endswith('.pdf'):
                filepath = os.path.join(root, file)
                info = parse_invoice_info(filepath)
                invoices.append(info)
    
    # 按文件夹和文件名排序
    invoices.sort(key=lambda x: (x['文件夹'], x['描述']))
    
    # 写入CSV文件
    csv_path = os.path.join(base_path, '发票汇总表.csv')
    fieldnames = ['文件夹', '提交人', '提交日期', '描述', '发票号码', '公司名称', '发票时间', '格式化日期', '文件路径']
    
    with open(csv_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        for invoice in invoices:
            writer.writerow(invoice)
    
    print(f'已汇总 {len(invoices)} 张发票，保存在: {csv_path}')
    return len(invoices)

if __name__ == '__main__':
    main()
