package ch.maind.neon402

import android.app.ActivityManager
import android.content.ClipData
import android.content.Context
import android.content.Intent
import android.os.Build
import android.os.PowerManager
import android.os.VibrationAttributes
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.util.AtomicFile
import android.util.Base64
import android.util.Log
import android.webkit.JavascriptInterface
import android.view.WindowManager
import androidx.core.content.FileProvider
import androidx.webkit.WebViewCompat
import org.json.JSONObject
import java.io.File
import java.util.Locale
import kotlin.math.roundToInt

/** `window.NeonNative`. Methods run on the WebView's JavaBridge thread. Typed wrapper: src/core/native.ts */
class NativeBridge(private val activity: MainActivity) {

    private val vibrator: Vibrator = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
        activity.getSystemService(VibratorManager::class.java).defaultVibrator
    } else {
        @Suppress("DEPRECATION")
        activity.getSystemService(Context.VIBRATOR_SERVICE) as Vibrator
    }
    private val backup = AtomicFile(File(activity.filesDir, "save_backup.json"))

    /** kind: light | medium | heavy | rumble | stop; amplitude 0..1; durationMs only used by rumble. */
    @JavascriptInterface
    fun vibrate(kind: String, amplitude: Double, durationMs: Int) {
        try {
            if (kind == "stop") {
                vibrator.cancel()
                return
            }
            if (!vibrator.hasVibrator()) return
            val amp = if (amplitude.isFinite()) amplitude.toFloat().coerceIn(0f, 1f) else 1f
            if (amp <= 0f) return
            val effect = when (kind) {
                "light" -> tap(VibrationEffect.Composition.PRIMITIVE_TICK, VibrationEffect.EFFECT_TICK, amp)
                "medium" -> tap(VibrationEffect.Composition.PRIMITIVE_CLICK, VibrationEffect.EFFECT_CLICK, amp)
                "heavy" -> tap(
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) VibrationEffect.Composition.PRIMITIVE_THUD
                    else VibrationEffect.Composition.PRIMITIVE_CLICK,
                    VibrationEffect.EFFECT_HEAVY_CLICK, amp,
                )
                "rumble" -> rumble(amp, durationMs.coerceIn(20, 3000))
                else -> return
            }
            play(effect)
        } catch (e: Exception) {
            Log.w(TAG, "vibrate failed", e)
        }
    }

    private fun tap(primitive: Int, fallback: Int, amp: Float): VibrationEffect =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R && vibrator.areAllPrimitivesSupported(primitive)) {
            VibrationEffect.startComposition().addPrimitive(primitive, amp).compose()
        } else {
            VibrationEffect.createPredefined(fallback)
        }

    /** Engine rumble: 26 ms pulses with 14 ms dips, strength follows amp. */
    private fun rumble(amp: Float, ms: Int): VibrationEffect {
        val steps = (ms / 20).coerceAtLeast(1)
        val timings = LongArray(steps) { if (it % 2 == 0) 26L else 14L }
        if (!vibrator.hasAmplitudeControl()) return VibrationEffect.createOneShot(ms.toLong(), VibrationEffect.DEFAULT_AMPLITUDE)
        val high = (amp * 255).roundToInt().coerceIn(1, 255)
        val low = (high / 3).coerceAtLeast(1)
        return VibrationEffect.createWaveform(timings, IntArray(steps) { if (it % 2 == 0) high else low }, -1)
    }

    private fun play(effect: VibrationEffect) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            vibrator.vibrate(effect, VibrationAttributes.createForUsage(VibrationAttributes.USAGE_MEDIA))
        } else {
            vibrator.vibrate(effect)
        }
    }

    /** Opens the system share sheet with an optional PNG (base64 or data URL). */
    @JavascriptInterface
    fun share(pngBase64: String, text: String): Boolean = try {
        val send = Intent(Intent.ACTION_SEND).putExtra(Intent.EXTRA_TEXT, text)
        if (pngBase64.isEmpty()) {
            send.type = "text/plain"
        } else {
            require(pngBase64.length < 28_000_000) { "image too large" }
            val bytes = Base64.decode(pngBase64.substringAfter("base64,"), Base64.DEFAULT)
            require(bytes.size > 8 && bytes[1] == 'P'.code.toByte() && bytes[2] == 'N'.code.toByte()) { "not a PNG" }
            val dir = File(activity.cacheDir, "share").apply { mkdirs() }
            val file = File(dir, "neon402.png").apply { writeBytes(bytes) }
            val uri = FileProvider.getUriForFile(activity, "${activity.packageName}.share", file)
            send.type = "image/png"
            send.putExtra(Intent.EXTRA_STREAM, uri)
            send.clipData = ClipData.newRawUri("NEON 402", uri)
            send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        activity.runOnUiThread {
            activity.startActivity(Intent.createChooser(send, activity.getString(R.string.share_title)))
        }
        true
    } catch (e: Exception) {
        Log.w(TAG, "share failed", e)
        false
    }

    @JavascriptInterface
    fun deviceInfo(): String {
        val metrics = activity.resources.displayMetrics
        val memory = ActivityManager.MemoryInfo()
        val am = activity.getSystemService(ActivityManager::class.java)
        am.getMemoryInfo(memory)
        return JSONObject()
            .put("platform", "android")
            .put("manufacturer", Build.MANUFACTURER)
            .put("model", Build.MODEL)
            .put("soc", if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) Build.SOC_MODEL else Build.HARDWARE)
            .put("sdk", Build.VERSION.SDK_INT)
            .put("appVersion", BuildConfig.VERSION_NAME)
            .put("webView", WebViewCompat.getCurrentWebViewPackage(activity)?.versionName ?: "")
            .put("refreshRate", activity.refreshRate.toDouble())
            .put("density", metrics.density.toDouble())
            .put("ramMb", memory.totalMem / 1_048_576)
            .put("lowRam", am.isLowRamDevice)
            .put("lang", Locale.getDefault().language)
            .put("safeArea", activity.safeAreaJson())
            .toString()
    }

    /** PowerManager thermal status 0 (none) .. 6 (shutdown). */
    @JavascriptInterface
    fun thermalStatus(): Int = activity.getSystemService(PowerManager::class.java).currentThermalStatus

    @JavascriptInterface
    fun keepScreenOn(on: Boolean) {
        activity.runOnUiThread {
            if (on) activity.window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
            else activity.window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        }
    }

    /** Second copy of the save game in internal storage (written atomically). */
    @JavascriptInterface
    fun saveBackup(json: String): Boolean = synchronized(backup) {
        if (json.length > MAX_BACKUP) return false
        var out: java.io.FileOutputStream? = null
        try {
            out = backup.startWrite()
            out.write(json.toByteArray(Charsets.UTF_8))
            backup.finishWrite(out)
            true
        } catch (e: Exception) {
            out?.let { backup.failWrite(it) }
            Log.w(TAG, "saveBackup failed", e)
            false
        }
    }

    /** Returns "" if there is no backup. */
    @JavascriptInterface
    fun loadBackup(): String = synchronized(backup) {
        try {
            String(backup.readFully(), Charsets.UTF_8)
        } catch (_: Exception) {
            ""
        }
    }

    @JavascriptInterface
    fun exit() {
        activity.runOnUiThread { activity.finishAndRemoveTask() }
    }

    fun stopVibration() = vibrator.cancel()

    private companion object {
        const val TAG = "NEON402"
        const val MAX_BACKUP = 2_000_000
    }
}
