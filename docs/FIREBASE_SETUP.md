# Firebase Configuration Guide

1. Create a Firebase project at [console.firebase.google.com](https://console.firebase.google.com).
2. Enable **Authentication** providers:
   - Email/Password
   - Google Sign-In
3. Create **Cloud Firestore** and **Firebase Storage** instances.
4. Deploy security rules from `firebase/firestore.rules` and `firebase/storage.rules`.
5. **Mobile App (`mobile/`)**:
   - Register an Android app with package name matching `mobile/android/app/build.gradle`.
   - Download `google-services.json` and place it at `mobile/android/app/google-services.json`.
   - Or run `flutterfire configure` inside `mobile/`.
6. **Backend (`backend/`)**:
   - Generate a Service Account key JSON in Firebase Project Settings -> Service Accounts.
   - Set `FIREBASE_CREDENTIALS_PATH` and `FIREBASE_STORAGE_BUCKET` in `backend/.env`.
