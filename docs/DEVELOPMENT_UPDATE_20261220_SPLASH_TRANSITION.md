# MedChat UI Update — 20 December 2026

## Chat-first navigation and splash/authentication flow

- The initial branded splash screen is displayed while the app restores the saved authentication session.
- A user who already has a valid session proceeds directly from the initial splash to Chat.
- After a successful interactive login, the app displays a short branded transition screen before opening Chat.
- The post-login transition is not a home dashboard and does not introduce another navigation destination.
- MedChat intentionally has no home/overview dashboard. Successful login lands in Chat.
- Primary navigation order is Chat, Services, Status, Notifications. The Chat title shares its second header row with New Chat, History, and Copy Conversation.
- The global header has account avatar/name and Settings on the first row; Profile and Logout are in the avatar menu. Status has Active/History tabs and an active-appointment badge. Notifications unread counts remain unconnected pending a notification API.

## Developer Settings

- Expanded vertical spacing and clearer visual grouping for environment information, backend URL configuration, URL presets, connection actions, and build information.
- Existing debug-only availability and runtime backend URL override behavior are retained.
- Backend URL presets include Localhost, Android Emulator, and a LAN example. Release builds cannot enable developer mode.
- Connection test feedback is displayed in a separate status panel.

## Validation

The project archive is checked for ZIP integrity. Flutter analysis and tests must be run in a Flutter-enabled development environment.
