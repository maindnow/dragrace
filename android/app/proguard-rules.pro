# JS bridge methods are called by name from the WebView.
-keepclassmembers class ch.maind.neon402.NativeBridge {
    @android.webkit.JavascriptInterface <methods>;
}
-keepattributes *Annotation*
