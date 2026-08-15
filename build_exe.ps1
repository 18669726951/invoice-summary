$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "Building invoice tool, please wait..."
python -m PyInstaller --noconfirm --onefile --name "InvoiceFolderTool" "invoice_folder_tool.py"

Write-Host ""
Write-Host "Done: dist\InvoiceFolderTool.exe"
Write-Host "Copy this exe to another Windows computer and run it directly."
