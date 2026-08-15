import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

from license_guard import require_license

try:
    import fitz
except Exception:
    fitz = None

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
except Exception:
    Workbook = None


COLUMNS = [
    "序号",
    "所在文件夹",
    "提交日期",
    "提交人",
    "文件名",
    "描述",
    "发票号码",
    "开票日期",
    "购买方名称",
    "销售方名称",
    "项目名称",
    "不含税金额",
    "税率",
    "税额",
    "价税合计",
    "开票人",
    "文件路径",
    "备注",
]


def normalize_text(text):
    text = text.replace("\u00a0", " ").replace("￥", "¥")
    return re.sub(r"[ \t]+", " ", text)


def read_pdf_text(pdf_path):
    if fitz is None:
        raise RuntimeError("缺少 PDF 读取库 PyMuPDF，请先安装或使用打包好的 exe。")

    parts = []
    with fitz.open(pdf_path) as doc:
        for page in doc:
            page_text = page.get_text("text") or ""
            parts.append(page_text)
    return normalize_text("\n".join(parts))


def parse_folder(folder_name):
    match = re.match(r"(\d{4}[.\-]\d{1,2}[.\-]\d{1,2})(.*)", folder_name)
    if not match:
        return "", ""

    date_text = match.group(1).replace(".", "-")
    person = match.group(2).strip(" -_")
    return date_text, person


def parse_filename(pdf_path):
    stem = pdf_path.stem
    result = {
        "描述": stem,
        "发票号码": "",
        "销售方名称": "",
        "开票日期": "",
    }

    match = re.match(r"(.*?)dzfp_(\d+)_(.*?)_(\d{8,14})$", stem, re.IGNORECASE)
    if not match:
        match = re.match(r"dzfp_(\d+)_(.*?)_(\d{8,14})$", stem, re.IGNORECASE)
        if match:
            result["描述"] = ""
            result["发票号码"] = match.group(1)
            result["销售方名称"] = match.group(2)
            result["开票日期"] = format_yyyymmdd(match.group(3)[:8])
        return result

    result["描述"] = match.group(1).strip()
    result["发票号码"] = match.group(2)
    result["销售方名称"] = match.group(3)
    result["开票日期"] = format_yyyymmdd(match.group(4)[:8])
    return result


def format_yyyymmdd(value):
    try:
        return datetime.strptime(value, "%Y%m%d").strftime("%Y-%m-%d")
    except Exception:
        return value


def format_chinese_date(value):
    match = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", value)
    if not match:
        return ""
    return f"{int(match.group(1)):04d}-{int(match.group(2)):02d}-{int(match.group(3)):02d}"


def money_values(text):
    values = []
    for value in re.findall(r"[¥￥]\s*([0-9][0-9,]*\.\d{2})", text):
        cleaned = value.replace(",", "")
        if cleaned not in values:
            values.append(cleaned)
    return values


def find_after(label, text, pattern, max_chars=160):
    pos = text.find(label)
    if pos < 0:
        return ""
    snippet = text[pos : pos + max_chars]
    match = re.search(pattern, snippet)
    return match.group(1).strip() if match else ""


def parse_pdf_text(text):
    result = {
        "发票号码": find_after("发票号码", text, r"发票号码[:：]?\s*(\d{8,30})", 80),
        "开票日期": format_chinese_date(text),
        "购买方名称": "",
        "销售方名称": "",
        "项目名称": "",
        "不含税金额": "",
        "税率": "",
        "税额": "",
        "价税合计": "",
        "开票人": "",
    }

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    if "货物运输服务" in lines:
        idx = lines.index("货物运输服务")
        block = lines[idx + 1 : idx + 16]
        if len(block) >= 9:
            result["发票号码"] = result["发票号码"] or block[0]
            result["开票日期"] = result["开票日期"] or format_chinese_date(block[1])
            result["购买方名称"] = block[2]
            result["销售方名称"] = block[4]
            result["不含税金额"] = strip_money(block[6])
            result["税额"] = strip_money(block[7])
            result["价税合计"] = strip_money(block[9]) if len(block) > 9 else ""

    name_lines = [line for line in lines if line.endswith("有限公司") or line.endswith("股份有限公司")]
    if not result["购买方名称"] and len(name_lines) >= 1:
        result["购买方名称"] = name_lines[0]
    if not result["销售方名称"] and len(name_lines) >= 2:
        result["销售方名称"] = name_lines[1]

    amount_list = money_values(text)
    if not result["不含税金额"] and len(amount_list) >= 1:
        result["不含税金额"] = amount_list[0]
    if not result["税额"] and len(amount_list) >= 2:
        result["税额"] = amount_list[1]
    if not result["价税合计"] and len(amount_list) >= 3:
        result["价税合计"] = amount_list[2]

    rate_match = re.search(r"(\d+(?:\.\d+)?%)", text)
    if rate_match:
        result["税率"] = rate_match.group(1)

    item_match = re.search(r"(\*[^*\n]+\*[^ \n]+)", text)
    if item_match:
        result["项目名称"] = item_match.group(1)
    else:
        for keyword in ("运输费", "运输服务", "货物运输服务"):
            if keyword in text:
                result["项目名称"] = keyword
                break

    drawer = find_after("开票人", text, r"开票人[:：]?\s*([^\s\n]+)", 60)
    if drawer and drawer not in ("货物运输服务",):
        result["开票人"] = drawer

    return result


def strip_money(value):
    return value.replace("¥", "").replace("￥", "").replace(",", "").strip()


def collect_invoices(folder):
    rows = []
    pdf_files = sorted(Path(folder).rglob("*.pdf"), key=lambda p: str(p).lower())

    for index, pdf_path in enumerate(pdf_files, start=1):
        folder_date, person = parse_folder(pdf_path.parent.name)
        row = {key: "" for key in COLUMNS}
        row.update(
            {
                "序号": index,
                "所在文件夹": pdf_path.parent.name,
                "提交日期": folder_date,
                "提交人": person,
                "文件名": pdf_path.name,
                "文件路径": str(pdf_path.resolve()),
            }
        )
        row.update(parse_filename(pdf_path))

        try:
            text = read_pdf_text(pdf_path)
            parsed = parse_pdf_text(text)
            for key, value in parsed.items():
                if value:
                    row[key] = value
        except Exception as exc:
            row["备注"] = f"读取失败：{exc}"

        rows.append(row)

    return rows


def save_excel(rows, output_path):
    if Workbook is None:
        raise RuntimeError("缺少 Excel 写入库 openpyxl，请先安装或使用打包好的 exe。")

    wb = Workbook()
    ws = wb.active
    ws.title = "发票汇总"
    ws.append(COLUMNS)

    for row in rows:
        ws.append([row.get(column, "") for column in COLUMNS])

    header_fill = PatternFill("solid", fgColor="D9EAF7")
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    widths = {
        "A": 8,
        "B": 24,
        "C": 14,
        "D": 14,
        "E": 54,
        "F": 24,
        "G": 24,
        "H": 14,
        "I": 38,
        "J": 38,
        "K": 24,
        "L": 14,
        "M": 10,
        "N": 14,
        "O": 14,
        "P": 12,
        "Q": 70,
        "R": 32,
    }
    for column_index in range(1, len(COLUMNS) + 1):
        letter = get_column_letter(column_index)
        ws.column_dimensions[letter].width = widths.get(letter, 16)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    wb.save(output_path)


def choose_folder():
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox
    except Exception:
        return input("请输入发票 PDF 所在文件夹路径，然后按回车：").strip().strip('"')

    root = tk.Tk()
    root.withdraw()
    folder = filedialog.askdirectory(title="请选择发票 PDF 所在文件夹")
    root.destroy()
    return folder or None


def show_done_message(message):
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo("发票整理完成", message)
        root.destroy()
    except Exception:
        pass


def main():
    if not require_license():
        return 2

    parser = argparse.ArgumentParser(description="把文件夹中的电子发票 PDF 整理成 Excel 表")
    parser.add_argument("folder", nargs="?", help="发票 PDF 所在文件夹；不填则弹出选择窗口")
    parser.add_argument("-o", "--output", help="输出 Excel 路径")
    args = parser.parse_args()

    folder = args.folder or choose_folder()
    if not folder:
        print("未选择文件夹，已取消。")
        return 1

    folder_path = Path(folder).resolve()
    if not folder_path.exists():
        print(f"文件夹不存在：{folder_path}")
        return 1

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = Path(args.output).resolve() if args.output else folder_path / f"发票汇总表_{timestamp}.xlsx"

    print(f"正在扫描：{folder_path}")
    rows = collect_invoices(folder_path)
    if not rows:
        print("没有找到 PDF 发票。")
        show_done_message("没有找到 PDF 发票。")
        return 1

    save_excel(rows, output_path)
    message = f"已整理 {len(rows)} 个 PDF。\n输出文件：{output_path}"
    print(message)
    show_done_message(message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
