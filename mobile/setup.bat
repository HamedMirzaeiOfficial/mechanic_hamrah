@echo off
REM Run once after installing Flutter SDK
cd /d "%~dp0"
flutter create . --org ir.mechanichamrah --project-name mechanic_hamrah_mobile
flutter pub get
echo.
echo Done. Run: flutter run --dart-define=API_BASE_URL=http://127.0.0.1:8000/api/v1
