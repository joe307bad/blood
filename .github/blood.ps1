# Installs the Blood release this repository is pinned to, on a Windows machine without it, and puts it
# on the PATH of the steps that follow in GitHub's checks.
$ErrorActionPreference = 'Stop'
$v = '0.0.23'
$sum = '5db3eb5c56217271f373b0000e5e6f8943a2eb22bf043af9d9da8aa95a2869dc'
$to = Join-Path $env:LOCALAPPDATA "garden-tools\blood-$v"
$zip = Join-Path ([IO.Path]::GetTempPath()) "blood-$v.zip"
Invoke-WebRequest "https://github.com/anomalyco/blood/releases/download/v$v/blood-$v-windows-x86_64.zip" -OutFile $zip
if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $sum) { throw 'the download of Blood is damaged' }
Expand-Archive $zip -DestinationPath $to -Force
$bin = (Get-ChildItem $to -Recurse -Filter blood.exe | Select-Object -First 1).DirectoryName
if ($env:GITHUB_PATH) { $bin | Out-File $env:GITHUB_PATH -Append -Encoding utf8 }
Write-Output "Blood $v is in $bin"
