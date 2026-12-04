@echo off
setlocal
cd /d "%~dp0"

set "PY_CMD="
where py >nul 2>nul
if %errorlevel%==0 (
    set "PY_CMD=py -3"
) else (
    where python >nul 2>nul
    if %errorlevel%==0 (
        set "PY_CMD=python"
    )
)

if "%PY_CMD%"=="" (
    echo Python が見つかりませんでした。Python 3 をインストールしてください。
    pause
    exit /b 1
)

%PY_CMD% -c "import requests, bs4, pyvis" >nul 2>nul
if %errorlevel% neq 0 (
    echo 必要なライブラリ ^(requests, beautifulsoup4, pyvis^) をインストールしています...
    %PY_CMD% -m pip install -q requests beautifulsoup4 pyvis
    if %errorlevel% neq 0 (
        echo.
        echo ライブラリのインストールに失敗しました。ネットワークや Python 環境を確認してください。
        pause
        exit /b 1
    )
    echo ライブラリのインストールが完了しました。
)

%PY_CMD% "HUB.py"
if %errorlevel% neq 0 (
    echo.
    echo HUB.py の実行中にエラーが発生しました。
    pause
)
endlocal