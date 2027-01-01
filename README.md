# DOOMSDAY-AUTOMATION

Standalone fork of `FestivalDoomsdayClient-Custom` with updated **District Showdown (RichMan)** silver-only automation, automatic event detection, and `showdown_v3` fixes.

> **Branch:** `main` (single up-to-date branch)

## What's Inside
- **Desktop Client (Windows / Cross-Platform):** `src/FesticalDoomsday.Client` & `src/FesticalDoomsday.Client.Wpf`
- **Core Library:** `src/FesticalDoomsday.Client.Core`
- **Headless CLI (Linux / Server):** `tools/FesticalDoomsday.Cli`
- **Server:** `src/FesticalDoomsday.Server`
- **Tests:** `tests/`

## Highlights
- **District Showdown (RichMan) Automation:** Silver-dice only (`showdown_v3`) with automatic event detection.
- **24/7 Server Support:** Headless CLI binary built for Linux hosting.
- **One-Click Builds:** Automated builds via GitHub Actions (`.github/workflows/release.yml`).

## Download (No Coding Required)
1. Open the **Releases** tab on this repo and download the latest build for your platform (Windows or Linux).
2. Extract and run using your own account `.json` files.

*(If you have repo access and want a fresh build, go to **Actions → release.yml → Run workflow → main**, wait for the green checkmark, and download from Artifacts/Releases.)*

## Build Locally
Requires the **.NET 10 SDK**.

```bash
git clone https://github.com/mafia1997xxx/DOOMSDAY-AUTOMATION.git
cd DOOMSDAY-AUTOMATION

# Run / build CLI
dotnet publish tools/FesticalDoomsday.Cli/FesticalDoomsday.Cli.csproj -c Release

# Build Windows Desktop Client (WPF)
dotnet publish src/FesticalDoomsday.Client.Wpf/FesticalDoomsday.Client.Wpf.csproj -c Release
```

## Important Safety Note
Never upload or share your personal account `.json` files, backups, or tokens. Each user must supply their own account files locally.

## Credits
Originally based on [nadia580918-source/FestivalDoomsdayClient-Custom](https://github.com/nadia580918-source/FestivalDoomsdayClient-Custom).
