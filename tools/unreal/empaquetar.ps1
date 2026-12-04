# Empaqueta Tarsis en una build de desarrollo para Windows (con el menú de pruebas F1 y la medida «-TarsisMedir»).
#
# Uso (con el editor CERRADO: cocer a la vez que el editor no cabe en 32 GB de memoria):
#   powershell -ExecutionPolicy Bypass -File tools\unreal\empaquetar.ps1 [-Destino C:\LostHorizon\builds] [-Registro <log>]
# Deja la build en <Destino>\Windows\ (PruebaLumen.exe) y el registro donde se le diga. Qué se cuece lo dice
# Config\DefaultGame.ini del proyecto ([/Script/UnrealEd.ProjectPackagingSettings]): el nivel Tarsis y las carpetas que
# el C++ carga por su ruta en tiempo de juego.
# Primero sincroniza unreal\Source\Tarsis del repositorio con el proyecto, como hace tools\unreal\remoto\ciclo.py.
#
# Ojo: la herramienta de Epic (RunUAT) pinta sus avisos en color y se cae («No hay ningún proceso en el otro extremo de
# la canalización») si su salida va por una tubería de PowerShell sin consola. Por eso se lanza con cmd y la salida
# redirigida a un archivo, que es lo que aguanta tanto a mano como desde un proceso sin ventana.
param(
    [string]$Destino = 'C:\LostHorizon\builds',
    [string]$Registro = 'C:\LostHorizon\registros\empaquetar.log',
    [string]$Proyecto = $(if ($env:LH_PROYECTO) { $env:LH_PROYECTO } else { 'C:\PruebaLumen\PruebaLumen' }),
    [string]$Motor = $(if ($env:LH_UE) { $env:LH_UE } else { 'C:\Users\ancup\Epic Games\UE_5.8' }),
    [switch]$SinCopiarFuentes
)

if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) {
    Write-Output 'Hay un editor abierto: cierralo antes de empaquetar.'
    exit 1
}
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
New-Item -ItemType Directory -Force (Split-Path $Registro -Parent) | Out-Null
New-Item -ItemType Directory -Force $Destino | Out-Null
$marca = "$Registro.estado"
"inicio $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File -Encoding ascii $marca
if (-not $SinCopiarFuentes) {
    $n = 0
    Get-ChildItem (Join-Path $repo 'unreal\Source\Tarsis') -File | Where-Object { $_.Extension -in '.cpp', '.h', '.inl' } | ForEach-Object {
        Copy-Item $_.FullName (Join-Path $Proyecto 'Source\PruebaLumen\Tarsis') -Force; $n++
    }
    "fuentes copiadas: $n" | Out-File -Encoding ascii -Append $marca
}
$uat = Join-Path $Motor 'Engine\Build\BatchFiles\RunUAT.bat'
$uproject = Join-Path $Proyecto 'PruebaLumen.uproject'
$orden = "`"`"$uat`" BuildCookRun -project=`"$uproject`" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive -archivedirectory=`"$Destino`" -nocompileeditor -unattended -utf8output -nodebuginfo > `"$Registro`" 2>&1`""
$p = Start-Process -FilePath $env:ComSpec -ArgumentList '/c', $orden -WindowStyle Hidden -Wait -PassThru
"fin $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') codigo $($p.ExitCode)" | Out-File -Encoding ascii -Append $marca
exit $p.ExitCode
