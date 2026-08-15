# 电子发票汇总工具（Invoice Summary Tool）

## 项目简介

电子发票汇总工具是一个本地运行的 Python 小工具，用于扫描指定文件夹及其子文件夹中的电子发票 PDF，并将发票相关信息整理成 Excel 汇总表。

项目当前包含新版的文件夹扫描工具、早期 CSV 汇总辅助脚本、离线授权校验代码，以及 PyInstaller 打包脚本。核心入口是 `invoice_folder_tool.py`。

本工具主要面向可复制文字的电子发票 PDF。对于扫描件、图片型 PDF 或版式复杂的发票，当前源码未内置 OCR，提取结果可能不完整，需要人工核对。

## 主要功能

- 递归扫描指定文件夹及子文件夹中的 `.pdf` 发票文件。
- 从文件夹名称中尝试解析提交日期、提交人。
- 从发票文件名中尝试解析描述、发票号码、销售方名称、开票日期。
- 使用 PyMuPDF 读取 PDF 文本内容。
- 从 PDF 文本中尝试提取购买方名称、销售方名称、项目名称、不含税金额、税率、税额、价税合计、开票人等字段。
- 将汇总结果生成 `.xlsx` Excel 文件。
- Excel 表头加粗、设置筛选、冻结首行，并设置常用列宽。
- 支持图形化选择文件夹；也支持命令行传入文件夹路径和输出路径。
- 运行前会通过 `license_guard.py` 校验本机 `license.json` 授权文件。
- 提供 `license_admin.py` 用于根据机器码生成离线授权文件。
- 提供 PyInstaller 打包脚本，可生成 Windows 单文件 EXE。

## 项目文件说明

| 文件/目录 | 说明 |
| --- | --- |
| `invoice_folder_tool.py` | 当前主要程序入口。扫描发票 PDF，提取信息并生成 Excel 汇总表。 |
| `license_guard.py` | 授权校验模块。根据本机信息生成机器码，并校验同目录下的 `license.json`。 |
| `license_admin.py` | 授权文件生成脚本。输入客户机器码后生成 `license.json`。 |
| `build_exe.ps1` | PowerShell 打包脚本，调用 PyInstaller 生成 `dist\\InvoiceFolderTool.exe`。 |
| `build_exe.bat` | Windows 批处理入口，双击后执行 `build_exe.ps1`。 |
| `InvoiceFolderTool.spec` | PyInstaller 打包配置文件。 |
| `invoice_summary.py` | 早期 CSV 汇总脚本，根据 PDF 文件路径和文件名生成 CSV 汇总表。 |
| `extract_invoice_data.py` | 早期辅助脚本，从已有 CSV 中的 PDF 路径读取发票并回填金额、税额、税率等信息。 |
| `extract_all.py` | 早期辅助脚本，基于 `pdfplumber` 从 PDF 中提取金额、税额、总价、税率并更新 CSV。 |
| `使用说明.txt`、`使用说明_发票整理工具.txt` | 旧版/当前工具的本地使用说明。 |
| `build/` | PyInstaller 构建过程产生的临时文件目录，不属于源码。 |
| `dist/` | PyInstaller 生成的 EXE 输出目录，不属于源码。 |
| 发票 PDF、Excel、CSV 示例或真实数据目录 | 本地业务数据，不属于源码，不应上传到 GitHub。 |

## 运行环境

推荐环境：

- Windows 系统
- Python 3.10 或更高版本
- 可复制文字的电子发票 PDF

核心程序依赖：

```bash
pip install pymupdf openpyxl
```

如果需要运行早期辅助脚本，可能还需要：

```bash
pip install PyPDF2 pdfplumber
```

如果需要重新打包 EXE，需要安装：

```bash
pip install pyinstaller
```

## 使用方法

### 方式一：运行 Python 源码

在项目目录中执行：

```bash
python invoice_folder_tool.py
```

程序会弹出文件夹选择窗口，选择存放电子发票 PDF 的文件夹后，工具会自动扫描该文件夹及其子文件夹，并在所选文件夹内生成类似下面名称的 Excel 汇总表：

```text
发票汇总表_20260624_153000.xlsx
```

### 方式二：命令行指定文件夹

```bash
python invoice_folder_tool.py "D:\发票文件夹"
```

### 方式三：命令行指定输出文件

```bash
python invoice_folder_tool.py "D:\发票文件夹" -o "D:\发票汇总表.xlsx"
```

### 方式四：运行 EXE

如果已经打包生成 EXE，可以直接运行：

```bash
dist\InvoiceFolderTool.exe
```

或指定发票文件夹：

```bash
dist\InvoiceFolderTool.exe "D:\发票文件夹"
```

注意：程序启动时会检查同目录下的 `license.json`。如果没有授权文件或授权无效，程序会显示本机机器码，需要使用 `license_admin.py` 生成对应授权文件。

## EXE 打包方法

确认已安装 PyInstaller：

```bash
pip install pyinstaller
```

然后在项目目录中双击：

```text
build_exe.bat
```

或在 PowerShell 中执行：

```powershell
.\build_exe.ps1
```

脚本会执行 PyInstaller，并生成：

```text
dist\InvoiceFolderTool.exe
```

也可以手动执行等价命令：

```bash
python -m PyInstaller --noconfirm --onefile --name "InvoiceFolderTool" "invoice_folder_tool.py"
```

打包产生的 `build/`、`dist/`、`.spec` 相关构建产物和 EXE 文件属于本地生成文件，通常不需要提交到 GitHub。

## 数据隐私说明

本项目源码中的发票处理逻辑在本地电脑运行，读取本地文件夹中的 PDF，并在本地生成 Excel/CSV 汇总文件。当前源码没有看到上传发票、PDF、Excel、CSV 或其他业务数据到网络服务的逻辑。

请注意：

- 真实发票 PDF 不上传 GitHub。
- 真实客户、供应商、金额、税号、发票号码等敏感业务数据不上传 GitHub。
- 生成的 Excel、CSV 汇总表不上传 GitHub。
- `build/`、`dist/`、`__pycache__/` 等构建缓存目录不上传 GitHub。
- `.exe` 可执行文件、打包产物和本地测试输出不上传 GitHub。
- `license.json` 可能包含机器码、客户标识或授权信息，不建议上传 GitHub。

建议只将源码、说明文档和必要的打包脚本纳入版本管理；真实发票、PDF、Excel/CSV、build、dist、exe 等本地数据和生成产物应保留在本地。
