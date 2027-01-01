# Start Antive so phones on the same Wi-Fi can open it.
# Usage (from the repository root):  .\run-phone.ps1
# Windows may ask to allow Python through the firewall: choose "Private networks".

$ip = Get-NetIPAddress -AddressFamily IPv4 |
  Where-Object { $_.IPAddress -notmatch '^(127\.|169\.254\.)' -and $_.InterfaceAlias -notmatch 'vEthernet|Loopback|VirtualBox|VMware' } |
  Sort-Object -Property InterfaceMetric |
  Select-Object -First 1 -ExpandProperty IPAddress

Write-Host ""
Write-Host "  Di laptop ini : http://localhost:8000" -ForegroundColor Cyan
if ($ip) { Write-Host "  Di ponsel     : http://${ip}:8000  (Wi-Fi yang sama)" -ForegroundColor Cyan }
Write-Host "  Berhenti      : Ctrl+C"
Write-Host ""
Write-Host "  Pakai hanya di Wi-Fi yang kamu percaya: koneksi ini tidak dienkripsi." -ForegroundColor Yellow
Write-Host ""
# app:app stores nothing on this laptop. Budgets stay in each phone's browser.
python -m uvicorn app:app --host 0.0.0.0 --port 8000
