<# Registers two Windows scheduled tasks for the current user:
     Bluestock NAV fetch      weekdays at 8:00 PM
     Bluestock weekly summary Mondays at 9:00 AM (saves the file; add --send below to email it)
   Preview:  .\scripts\schedule_tasks.ps1 -WhatIf
   Remove:   .\scripts\schedule_tasks.ps1 -Remove #>
[CmdletBinding(SupportsShouldProcess)]
param([switch]$Remove)

$root = Split-Path $PSScriptRoot -Parent
$python = (Get-Command python -ErrorAction Stop).Source
$jobs = @(
    @{ Name = 'Bluestock NAV fetch'; Script = 'scripts\live_nav_fetch.py'; Trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday, Tuesday, Wednesday, Thursday, Friday -At '20:00' },
    @{ Name = 'Bluestock weekly summary'; Script = 'scripts\weekly_report.py'; Trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At '09:00' }
)
foreach ($job in $jobs) {
    if ($Remove) {
        if ($PSCmdlet.ShouldProcess($job.Name, 'Remove scheduled task')) { Unregister-ScheduledTask -TaskName $job.Name -Confirm:$false }
        continue
    }
    $action = New-ScheduledTaskAction -Execute $python -Argument $job.Script -WorkingDirectory $root
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 15)
    if ($PSCmdlet.ShouldProcess($job.Name, 'Register scheduled task')) {
        Register-ScheduledTask -TaskName $job.Name -Action $action -Trigger $job.Trigger -Settings $settings -Force | Out-Null
        Write-Output "Registered: $($job.Name)"
    }
}
