# Finds Unreal 5.9 and the C++ compiler, builds the game and opens the editor.
# The full build output is kept in Saved\BuildLog.txt.
param(
	[string]$EngineVersion = "5.9",
	[string]$EnginePath = "",
	[switch]$BuildOnly
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Project = Join-Path $Root "PsychedExplorer.uproject"
$Saved = Join-Path $Root "Saved"
$Log = Join-Path $Saved "BuildLog.txt"

function Stop-WithHelp([string[]]$Lines) {
	Write-Host ""
	foreach ($Line in $Lines) { Write-Host $Line -ForegroundColor Yellow }
	exit 1
}

function Find-Engine([string]$Version) {
	$Keys = @("HKLM:\SOFTWARE\EpicGames\Unreal Engine\$Version")
	foreach ($Key in $Keys) {
		$Entry = Get-ItemProperty -Path $Key -ErrorAction SilentlyContinue
		if ($Entry -and $Entry.InstalledDirectory -and (Test-Path $Entry.InstalledDirectory)) { return $Entry.InstalledDirectory }
	}
	if ($env:ProgramData) {
		$List = Join-Path $env:ProgramData "Epic\UnrealEngineLauncher\LauncherInstalled.dat"
		if (Test-Path $List) {
			$Installed = Get-Content -Raw $List | ConvertFrom-Json
			foreach ($Item in $Installed.InstallationList) {
				if ($Item.AppName -eq "UE_$Version" -and (Test-Path $Item.InstallLocation)) { return $Item.InstallLocation }
			}
		}
	}
	return ""
}

if (-not $EnginePath) { $EnginePath = Find-Engine $EngineVersion }
if (-not $EnginePath) {
	Stop-WithHelp @(
		"Unreal Engine $EngineVersion was not found.",
		"Install it from the Epic Games Launcher, or tell this script where it is:",
		"  powershell -ExecutionPolicy Bypass -File Tools\build_and_open.ps1 -EnginePath ""D:\UE_5.9"""
	)
}
$BuildTool = Join-Path $EnginePath "Engine\Build\BatchFiles\Build.bat"
$Editor = Join-Path $EnginePath "Engine\Binaries\Win64\UnrealEditor.exe"
if (-not (Test-Path $BuildTool)) { Stop-WithHelp @("There is no Build.bat in $EnginePath, so that Unreal install looks incomplete.") }
Write-Host "Unreal Engine: $EnginePath"

$VsWhere = ""
if (${env:ProgramFiles(x86)}) { $VsWhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio\Installer\vswhere.exe" }
$Compiler = ""
if ($VsWhere -and (Test-Path $VsWhere)) {
	$Compiler = & $VsWhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationVersion
}
if (-not $Compiler) {
	Stop-WithHelp @(
		"The C++ compiler was not found.",
		"Install Visual Studio 2026, or 2022 version 17.14 or newer (the free Community edition is fine).",
		"In its installer tick ""Desktop development with C++"" and ""Game development with C++"", then run this file again."
	)
}
Write-Host "Visual Studio: $Compiler"

New-Item -ItemType Directory -Force -Path $Saved | Out-Null
Write-Host "Building. The first time takes a few minutes."
# Build output on the error stream is not a script error.
$ErrorActionPreference = "Continue"
& $BuildTool PsychedExplorerEditor Win64 Development "-Project=$Project" -WaitMutex -NoHotReloadFromIDE 2>&1 | Tee-Object -FilePath $Log
$Result = $LASTEXITCODE
$ErrorActionPreference = "Stop"
if ($Result -ne 0) {
	Stop-WithHelp @(
		"The build stopped with an error (code $Result).",
		"Everything it printed is in Saved\BuildLog.txt. Search it for ""error"" to see what went wrong."
	)
}
Write-Host "Built." -ForegroundColor Green
if (-not $BuildOnly) {
	Write-Host "Opening Unreal. The first time it also makes the materials, the Blueprints and the map by itself."
	Start-Process -FilePath $Editor -ArgumentList """$Project"""
}
exit 0
