# Android launcher icon

The MedChat launcher artwork is installed under `android/app/src/main/res/` using the approved MedChat mark. The Flutter launcher-icon generator is also configured in `pubspec.yaml` for reproducible regeneration.

This source archive did not include the Android Gradle/platform scaffold (`android/settings.gradle`, app Gradle files, manifest, and MainActivity). The native launcher resources are therefore ready to be used by the Android project, but this archive cannot be independently built as an Android app until that existing platform scaffold is restored. If your local working copy already has its Android folder, merge the `android/app/src/main/res/` resources into it.
