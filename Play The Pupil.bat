@echo off
rem Opens The Pupil in its own window, on the good graphics card.
setlocal
set "URL=file:///%~dp0index.html"
set "URL=%URL:\=/%"
set "URL=%URL: =%%20%"
for %%B in ("%ProgramFiles%\BraveSoftware\Brave-Browser\Application\brave.exe" "%ProgramFiles%\Google\Chrome\Application\chrome.exe" "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe") do (
  if exist %%B (
    start "" %%B --app="%URL%" --user-data-dir="%LOCALAPPDATA%\the-pupil" --force_high_performance_gpu --no-first-run --no-default-browser-check --start-maximized %*
    exit /b
  )
)
start "" "%~dp0index.html"
