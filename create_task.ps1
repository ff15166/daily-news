$action = New-ScheduledTaskAction -Execute "D:\OpenClaw\Mimo\news\run_daily_news.bat"
$trigger = New-ScheduledTaskTrigger -Daily -At 22:00
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5)
Register-ScheduledTask -TaskName "DailyNews" -Action $action -Trigger $trigger -Settings $settings -Description "每日新闻速览自动生成" -Force
Write-Host "任务已创建！"
Get-ScheduledTask -TaskName DailyNews | Format-List TaskName,State,Triggers
