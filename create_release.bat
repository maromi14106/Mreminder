@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

cd /d "%~dp0"

echo [INFO] Starting release package creation...

REM Get APP_VERSION
for /f "usebackq delims=" %%V in (`.venv\Scripts\python.exe -c "from core.version import APP_VERSION; print(APP_VERSION)"`) do set "APP_VERSION=%%V"
if "%APP_VERSION%"=="" (
    echo [ERROR] Failed to get APP_VERSION.
    exit /b 1
)

REM Get ZIP file name
for /f "usebackq delims=" %%Z in (`.venv\Scripts\python.exe -c "from core.version import get_release_zip_name; print(get_release_zip_name())"`) do set "ZIP_NAME=%%Z"
if "%ZIP_NAME%"=="" (
    echo [ERROR] Failed to get ZIP_NAME.
    exit /b 1
)

REM Get SHA-256 file name
for /f "usebackq delims=" %%H in (`.venv\Scripts\python.exe -c "from core.version import get_release_hash_name; print(get_release_hash_name())"`) do set "HASH_NAME=%%H"
if "%HASH_NAME%"=="" (
    echo [ERROR] Failed to get HASH_NAME.
    exit /b 1
)

echo [INFO] Version: %APP_VERSION%
echo [INFO] ZIP Name: %ZIP_NAME%
echo [INFO] Hash Name: %HASH_NAME%

REM Delete old release files if present
if exist "release\%ZIP_NAME%" (
    del /f /q "release\%ZIP_NAME%"
    if exist "release\%ZIP_NAME%" (
        echo [ERROR] Failed to delete existing ZIP file: release\%ZIP_NAME%
        exit /b 1
    )
)
if exist "release\%HASH_NAME%" (
    del /f /q "release\%HASH_NAME%"
    if exist "release\%HASH_NAME%" (
        echo [ERROR] Failed to delete existing SHA-256 file: release\%HASH_NAME%
        exit /b 1
    )
)

REM Step 1: Build & Final Check
echo [INFO] Step 1: Running final check and build validation...
call run_final_check.bat
if errorlevel 1 (
    echo [ERROR] Final check failed.
    exit /b 1
)

echo [INFO] Running single instance EXE diagnostics check...
".venv\Scripts\python.exe" "tools\diagnostics\check_single_instance_exe.py"
if errorlevel 1 (
    echo [ERROR] Single instance EXE diagnostics check failed.
    goto cleanup_and_fail
)

REM Step 2: Generate Inventory (generate_inventory.py)
echo [INFO] Step 2: Generating dist_inventory.json...
.venv\Scripts\python.exe tools\generate_inventory.py
if errorlevel 1 (
    echo [ERROR] generate_inventory.py failed.
    goto cleanup_and_fail
)

REM Step 3: Generate Provenance (generate_provenance.py)
echo [INFO] Step 3: Generating runtime_provenance.json...
.venv\Scripts\python.exe tools\generate_provenance.py
if errorlevel 1 (
    echo [ERROR] generate_provenance.py failed.
    goto cleanup_and_fail
)

REM Step 4: Generate Qt Attributions (generate_qt_attributions.py)
echo [INFO] Step 4: Generating Qt attributions from official qt_attribution.json files...
.venv\Scripts\python.exe tools\generate_qt_attributions.py
if errorlevel 1 (
    echo [ERROR] generate_qt_attributions.py failed.
    goto cleanup_and_fail
)

REM Step 5: Generate Licenses Manifest (generate_licenses_manifest.py)
echo [INFO] Step 5: Generating licenses_manifest.json...
.venv\Scripts\python.exe tools\generate_licenses_manifest.py
if errorlevel 1 (
    echo [ERROR] generate_licenses_manifest.py failed.
    goto cleanup_and_fail
)

REM Step 6: Verify Disk Licenses & Provenance (verify_licenses.py)
echo [INFO] Step 6: Performing disk license and provenance verification...
.venv\Scripts\python.exe tools\verify_licenses.py
if errorlevel 1 (
    echo [ERROR] Disk license & provenance verification failed.
    goto cleanup_and_fail
)

REM Step 7: Staging Setup
echo [INFO] Step 7: Preparing release staging directory...
if exist "release\staging" (
    rmdir /s /q "release\staging"
    if exist "release\staging" (
        echo [ERROR] Failed to remove old staging directory: release\staging
        goto cleanup_and_fail
    )
)
mkdir "release\staging\Mreminder"
if not exist "release\staging\Mreminder" (
    echo [ERROR] Failed to create staging directory: release\staging\Mreminder
    goto cleanup_and_fail
)

REM Copy files to staging
echo [INFO] Copying dist files to staging...
xcopy "dist\Mreminder" "release\staging\Mreminder\" /E /I /H /Y
if errorlevel 1 (
    echo [ERROR] Failed to copy dist\Mreminder.
    goto cleanup_and_fail
)

for %%F in (README.md CHANGELOG.md THIRD_PARTY_NOTICES.md SOURCE_AVAILABILITY.md LICENSE runtime_provenance.json licenses_manifest.json dist_inventory.json SECURITY.md) do (
    if not exist "%%F" (
        echo [ERROR] Required metadata file not found: %%F
        goto cleanup_and_fail
    )
    copy /Y "%%F" "release\staging\Mreminder\"
    if errorlevel 1 (
        echo [ERROR] Failed to copy %%F.
        goto cleanup_and_fail
    )
)

mkdir "release\staging\Mreminder\docs\images"
copy /Y "docs\images\main.png" "release\staging\Mreminder\docs\images\main.png"
if errorlevel 1 (
    echo [ERROR] Failed to copy the README screenshot.
    goto cleanup_and_fail
)

xcopy "licenses" "release\staging\Mreminder\licenses\" /E /I /H /Y
if errorlevel 1 (
    echo [ERROR] Failed to copy licenses directory.
    goto cleanup_and_fail
)

REM Check for unwanted files in staging
echo [INFO] Checking for unwanted files in staging...
set UNWANTED_FOUND=0

for /r "release\staging\Mreminder" %%F in (*.db *.log *.wav .env Mreminder-debug.exe probe_*.exe probe_*.py) do (
    if exist "%%F" (
        echo [ERROR] Unwanted file found: %%F
        set UNWANTED_FOUND=1
    )
)

for /d /r "release\staging\Mreminder" %%D in (.git tests build tools\diagnostics) do (
    if exist "%%D" (
        echo [ERROR] Unwanted directory found: %%D
        set UNWANTED_FOUND=1
    )
)

if "%UNWANTED_FOUND%"=="1" (
    echo [ERROR] Unwanted files or directories found in staging.
    goto cleanup_and_fail
)

REM Step 8: Create ZIP Archive
echo [INFO] Step 8: Creating ZIP archive...
set ZIP_SUCCESS=0
for /l %%I in (1,1,5) do (
    echo [INFO] Attempt %%I to create ZIP file...
    if exist "release\staging\%ZIP_NAME%" del /f /q "release\staging\%ZIP_NAME%"
    powershell -NoProfile -Command "$ProgressPreference = 'SilentlyContinue'; try { Compress-Archive -Path 'release\staging\Mreminder' -DestinationPath 'release\staging\%ZIP_NAME%' -Force -ErrorAction Stop; exit 0 } catch { Write-Host $_.Exception.Message; exit 1 }"
    if not errorlevel 1 (
        if exist "release\staging\%ZIP_NAME%" (
            set ZIP_SUCCESS=1
            goto zip_done
        )
    )
    echo [WARNING] ZIP creation failed. Waiting 2 seconds before retry...
    powershell -NoProfile -Command "Start-Sleep -Seconds 2"
)
:zip_done
if "%ZIP_SUCCESS%"=="0" (
    echo [ERROR] Failed to create ZIP file after 5 attempts.
    goto cleanup_and_fail
)

REM Step 9: Verify ZIP Licenses & Provenance (verify_licenses.py --zip)
echo [INFO] Step 9: Running verify_licenses.py --zip validation...
.venv\Scripts\python.exe tools\verify_licenses.py --zip "release\staging\%ZIP_NAME%"
if errorlevel 1 (
    echo [ERROR] ZIP License Verification Mode failed!
    goto cleanup_and_fail
)

REM Generate SHA-256 Checksum for ZIP
echo [INFO] Generating SHA-256 checksum for release ZIP...
powershell -NoProfile -Command "$hash = (Get-FileHash -Path 'release\staging\%ZIP_NAME%' -Algorithm SHA256).Hash.ToLower(); $line = $hash + '  %ZIP_NAME%'; Set-Content -Path 'release\staging\%HASH_NAME%' -Value $line -Encoding Ascii"
if errorlevel 1 (
    echo [ERROR] Failed to generate SHA-256.
    goto cleanup_and_fail
)

REM Validate release package
echo [INFO] Running final release validation...
if not exist "release\staging\%ZIP_NAME%" (
    echo [ERROR] ZIP file not found in staging.
    goto cleanup_and_fail
)
if not exist "release\staging\%HASH_NAME%" (
    echo [ERROR] SHA-256 file not found in staging.
    goto cleanup_and_fail
)

REM Move to release root
echo [INFO] Moving release files to final destination...
move /Y "release\staging\%ZIP_NAME%" "release\%ZIP_NAME%" >nul
if errorlevel 1 (
    echo [ERROR] Failed to move ZIP file to release root.
    goto cleanup_and_fail
)
move /Y "release\staging\%HASH_NAME%" "release\%HASH_NAME%" >nul
if errorlevel 1 (
    echo [ERROR] Failed to move SHA-256 file to release root.
    goto cleanup_and_fail
)

REM Clean up staging
echo [INFO] Cleaning up staging directory...
rmdir /s /q "release\staging"
if exist "release\staging" (
    echo [ERROR] Failed to remove staging directory: release\staging
    goto cleanup_and_fail
)

echo [SUCCESS] Release package created successfully.
for %%F in ("release\%ZIP_NAME%") do echo ZIP File: %%~fF
for %%F in ("release\%HASH_NAME%") do echo SHA-256 File: %%~fF
echo APP_VERSION: %APP_VERSION%

exit /b 0

:cleanup_and_fail
echo [ERROR] Build process failed. Cleaning up...
if exist "release\staging" (
    rmdir /s /q "release\staging"
)
if exist "release\%ZIP_NAME%" (
    del /f /q "release\%ZIP_NAME%"
)
if exist "release\%HASH_NAME%" (
    del /f /q "release\%HASH_NAME%"
)
exit /b 1
