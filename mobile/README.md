# Android test app

This repository builds a private debug APK with Capacitor. It is a mobile client for a Viral Factory backend running on a separate computer with the compatible GPU; it does not run LongCat on the Android phone.

## Build

The GitHub Actions workflow "Android debug APK" creates a debug APK on pushes that change the studio or Capacitor configuration. Download the artifact named viral-factory-android-debug from the workflow run. The APK is for private testing, not Play Store release.

## Connect the phone to the local GPU computer

1. Start the Viral Factory API on the computer with the GPU worker.
2. Keep the computer and Android phone on the same trusted Wi-Fi network.
3. Set VIRAL_FACTORY_API_KEY to a long random secret on the computer.
4. Start Uvicorn bound to 0.0.0.0:8000, not 127.0.0.1, so the phone can reach it over the LAN.
5. Find the computer's private LAN IPv4 address, for example 192.168.1.20.
6. In the app, enter http://192.168.1.20:8000 and the API key, then save the connection.

The backend rejects requests from other devices when VIRAL_FACTORY_API_KEY is unset. Do not use an open or untrusted Wi-Fi network: this test setup uses local HTTP, not TLS. Do not forward port 8000 to the public internet.

This private debug APK explicitly allows HTTP mixed content only to reach the user-selected LAN backend during testing. Do not reuse this network setting for a public or production release; production must use HTTPS and remove the cleartext/mixed-content allowances.\n\nThe APK does not contain model weights, a GPU runtime, or a backend server. Those stay on the GPU computer. The phone is only the user interface.
