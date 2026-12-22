# Agenda o monitor a cada 30 minutos neste PC (so roda com o PC ligado e voce logado).
# Para remover: Unregister-ScheduledTask -TaskName "Monitor de passagens"
$ErrorActionPreference = "Stop"
$python = (Get-Command pythonw.exe).Source
$acao = New-ScheduledTaskAction -Execute $python -Argument "`"$PSScriptRoot\monitor.py`"" -WorkingDirectory $PSScriptRoot
$gatilho = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 30)
$opcoes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
Register-ScheduledTask -TaskName "Monitor de passagens" -Action $acao -Trigger $gatilho -Settings $opcoes -Force | Out-Null
Write-Host "Pronto: o monitor vai rodar a cada 30 minutos."
