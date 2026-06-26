# Mechanic Hamrah — Flutter App

Mobile client for the Mechanic Hamrah platform (customers & workshop owners).
Connects to the Django REST API at `/api/v1/`.

## Prerequisites

- [Flutter SDK](https://docs.flutter.dev/get-started/install) 3.16+
- Django backend running (`python manage.py runserver 0.0.0.0:8000`)

## First-time setup

```powershell
cd mobile
flutter create . --org ir.mechanichamrah --project-name mechanic_hamrah_mobile
flutter pub get
```

## Run

```powershell
# Chrome (recommended on Windows without Visual Studio)
flutter run -d chrome --dart-define=API_BASE_URL=http://127.0.0.1:8000/api/v1

# Windows desktop (requires Visual Studio C++ workload)
flutter run -d windows --dart-define=API_BASE_URL=http://127.0.0.1:8000/api/v1

# Android emulator
flutter run -d android --dart-define=API_BASE_URL=http://10.0.2.2:8000/api/v1
```

## Features

### Auth (aligned with web `/auth/`)
- Welcome screen with customer / workshop role cards
- Branded auth layout (gradient panel, type badge, flow switch)
- OTP login, register, verify with countdown ring

### Customer (after login)
- Tools hub with search and categorized grid (6 live tools + find workshop)
- Calculator screens: price estimate, oil interval, tire pressure, fuel consumption
- Maintenance checklist, service reminders, workshop search
- Blog list + article detail
- Profile screen

### Workshop owner (after login)
- Dashboard with live stats from API
- Quick links (customers, invoices, etc. — coming soon on mobile)
- Profile screen

## Project structure

```
lib/
  core/           config, theme, router, layout, widgets, network
  features/
    auth/         OTP flow
    tools/        calculators & tool hub
    blog/         articles
    profile/      user profile
    workshop/     business dashboard
```

## API flow

1. `POST /auth/{customer|workshop}/register/` or `/login/` → `session_token`
2. `POST /auth/{customer|workshop}/verify/` → JWT `access` + `refresh`
3. Authenticated calls use `Authorization: Bearer <access>`
