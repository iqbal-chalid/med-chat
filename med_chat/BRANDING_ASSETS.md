# MedChat branding assets

This package uses the logo reference selected by the user. All production images below are derived from that exact navy speech-bubble / white sparkle / teal orbit artwork. No unrelated or alternate logo is included.

## Brand colors sampled from the selected artwork

- Navy: `#02447E`
- Teal: `#02B2A6`
- White: `#FFFFFF`

Flat colors only. No gradients or shadows.

## Flutter UI

The login page and startup/loading splash use the shared `MedChatBrand` widget:
`lib/core/widgets/medchat_brand.dart`

The widget displays:
- `assets/branding/medchat_mark.png`
- The MedChat wordmark in the sampled navy and teal colors.

The startup screen includes the selected mark and wordmark. The login header uses the same shared brand widget.

## Asset inventory

| File | Dimensions | Use |
|---|---:|---|
| `assets/branding/medchat_mark.png` | 512 × 512 | Transparent logo mark in Flutter UI |
| `assets/branding/medchat_mark_1024.png` | 1024 × 1024 | High-resolution transparent logo mark |
| `assets/branding/medchat_launcher.png` | 512 × 512 | White-background launcher / iOS source |
| `assets/branding/medchat_launcher_foreground.png` | 1024 × 1024 | Transparent Android adaptive foreground with safe-zone padding |
| `assets/branding/medchat_splash.png` | 1024 × 1024 | Transparent native splash image |
| `assets/branding/medchat_wordmark.png` | 1024 × 250 | Wordmark artwork |
| `assets/branding/medchat_logo_lockup.png` | 1200 × 420 | White-background symbol and wordmark lockup |

## Android launcher resources

`branding/android-res/` includes density-specific launcher PNGs, adaptive icon XML, a white adaptive background color resource, and a transparent foreground resource.

The Flutter `flutter_launcher_icons` configuration in `pubspec.yaml` uses the same checked-in artwork:
- launcher source: `assets/branding/medchat_launcher.png`
- adaptive foreground: `assets/branding/medchat_launcher_foreground.png`
- adaptive background: white (`#FFFFFF`)

## Native splash screen

The `flutter_native_splash` configuration in `pubspec.yaml` uses:
- white background (`#FFFFFF`)
- `assets/branding/medchat_splash.png`
- Android 12 splash configuration

## Generate platform-specific resources

The supplied source project does not contain generated `android/` or `ios/` platform folders. If these folders are absent, create them for the platforms you need, then run:

```bash
flutter pub get
dart run flutter_launcher_icons
dart run flutter_native_splash:create
```

These commands generate the platform-specific launcher and native splash resources. The supplied `branding/android-res/` folder is also available for manual Android resource integration when required.

## Source-of-truth rule

Use only the logo artwork in `assets/branding/` for MedChat branding. Do not replace it with another chat icon, medical symbol, M-shaped logo, or unrelated generated image.
