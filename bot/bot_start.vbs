' run_bot.vbs
Set shell = CreateObject("WScript.Shell")

' Все команды идут в одной PowerShell-сессии (через ";"),
' чтобы Set-ExecutionPolicy и активация venv подействовали на python.
cmd = "powershell.exe -NoExit -Command ""cd C:\Users\edu; py -3.14 -m venv venv; Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass; .\venv\Scripts\Activate.ps1; python 'D:\Moi_Raboti\site\bot\bot.py'"""

' 1 = показать окно консоли, False = не ждать завершения
shell.Run cmd, 1, False