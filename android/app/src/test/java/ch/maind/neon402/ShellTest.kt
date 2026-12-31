package ch.maind.neon402

import android.content.Intent
import android.content.pm.ActivityInfo
import android.content.pm.PackageManager
import android.view.ViewGroup
import android.webkit.RenderProcessGoneDetail
import android.webkit.WebView
import android.widget.FrameLayout
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotSame
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config

/** JVM tests of the shell (no emulator): ./gradlew testDebugUnitTest -PwebDist=... */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [36])
class ShellTest {

    private fun launch() = Robolectric.buildActivity(MainActivity::class.java).setup()
    private fun webViewOf(activity: MainActivity): WebView {
        val root = activity.findViewById<ViewGroup>(android.R.id.content).getChildAt(0) as FrameLayout
        return root.getChildAt(0) as WebView
    }

    @Test
    fun manifestHasNoNetworkPermission() {
        val activity = launch().get()
        val info = activity.packageManager.getPackageInfo(
            activity.packageName, PackageManager.GET_PERMISSIONS or PackageManager.GET_ACTIVITIES,
        )
        val permissions = info.requestedPermissions.orEmpty().toList()
        assertTrue("android.permission.VIBRATE" in permissions)
        assertFalse(permissions.any { "INTERNET" in it || "NETWORK" in it })
        val main = info.activities!!.first { it.name == MainActivity::class.java.name }
        assertEquals(ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE, main.screenOrientation)
    }

    @Test
    fun webViewIsLockedDownAndLoadsBundledApp() {
        val web = webViewOf(launch().get())
        with(web.settings) {
            assertTrue(javaScriptEnabled)
            assertTrue(domStorageEnabled)
            assertFalse(mediaPlaybackRequiresUserGesture)
            assertFalse(allowFileAccess)
            assertFalse(allowContentAccess)
            assertEquals(100, textZoom)
        }
        assertEquals("https://appassets.androidplatform.net/index.html", shadowOf(web).lastLoadedUrl)
        assertTrue(shadowOf(web).getJavascriptInterface("NeonNative") is NativeBridge)
    }

    @Test
    fun assetsHaveCorrectMimeTypes() {
        val expected = mapOf(
            "a.js" to "text/javascript", "a.mjs" to "text/javascript", "a.html" to "text/html",
            "a.glb" to "model/gltf-binary", "a.hdr" to "image/vnd.radiance", "a.wasm" to "application/wasm",
            "a.webp" to "image/webp", "a.ogg" to "audio/ogg", "A.JSON" to "application/json",
            "a.unknown" to "application/octet-stream",
        )
        expected.forEach { (path, mime) -> assertEquals(path, mime, WebAssets.typeOf(path).first) }
        val assets = WebAssets(launch().get().assets)
        assertEquals("text/html", assets.handle("index.html").mimeType)
        assertEquals(404, assets.handle("nope.bin").statusCode)
        assertEquals(404, assets.handle("../AndroidManifest.xml").statusCode)
    }

    @Test
    fun backupRoundTripAndDeviceInfo() {
        val bridge = NativeBridge(launch().get())
        assertEquals("", bridge.loadBackup())
        assertTrue(bridge.saveBackup("""{"cash":402,"name":"Zürich"}"""))
        assertEquals("""{"cash":402,"name":"Zürich"}""", bridge.loadBackup())
        assertFalse(bridge.saveBackup("x".repeat(2_000_001)))
        val info = JSONObject(bridge.deviceInfo())
        assertEquals("android", info.getString("platform"))
        assertEquals("1.0.0", info.getString("appVersion"))
        assertTrue(info.has("safeArea"))
        assertEquals(0, bridge.thermalStatus())
        listOf("light", "medium", "heavy", "rumble", "stop", "bogus").forEach { bridge.vibrate(it, 0.7, 100) }
    }

    @Test
    fun shareSendsPngThroughFileProvider() {
        val activity = launch().get()
        val bridge = NativeBridge(activity)
        val png = byteArrayOf(0x89.toByte(), 'P'.code.toByte(), 'N'.code.toByte(), 'G'.code.toByte(), 13, 10, 26, 10, 0)
        val data = "data:image/png;base64," + java.util.Base64.getEncoder().encodeToString(png)
        assertTrue(bridge.share(data, "NEON 402"))
        shadowOf(activity.mainLooper).idle()
        val chooser = shadowOf(activity).nextStartedActivity
        assertEquals(Intent.ACTION_CHOOSER, chooser.action)
        @Suppress("DEPRECATION")
        val send = chooser.getParcelableExtra<Intent>(Intent.EXTRA_INTENT)!!
        assertEquals("image/png", send.type)
        @Suppress("DEPRECATION")
        val uri = send.getParcelableExtra<android.net.Uri>(Intent.EXTRA_STREAM)!!
        assertEquals("ch.maind.neon402.share", uri.authority)
        assertFalse(bridge.share("bm90IGEgcG5nIGF0IGFsbA==", "x"))
    }

    @Test
    fun lifecycleAndBackReachThePage() {
        val controller = launch()
        val activity = controller.get()
        val web = webViewOf(activity)
        web.webViewClient.onPageFinished(web, WebAssets.START_URL)
        activity.onBackPressedDispatcher.onBackPressed()
        assertTrue(shadowOf(web).lastEvaluatedJavascript.contains("nativeback"))
        assertFalse(activity.isFinishing)
        controller.pause()
        assertTrue(shadowOf(web).lastEvaluatedJavascript.contains("nativepause"))
        controller.resume()
        assertTrue(shadowOf(web).lastEvaluatedJavascript.contains("nativeresume"))
    }

    @Test
    fun backExitsWhileThePageIsNotLoaded() {
        val activity = launch().get()
        activity.onBackPressedDispatcher.onBackPressed()
        assertTrue(activity.isFinishing)
    }

    @Test
    fun rendererCrashBuildsANewWebViewThenGivesUp() {
        val activity = launch().get()
        val detail = object : RenderProcessGoneDetail() {
            override fun didCrash() = true
            override fun rendererPriorityAtExit() = 0
        }
        val first = webViewOf(activity)
        assertTrue(first.webViewClient.onRenderProcessGone(first, detail))
        val second = webViewOf(activity)
        assertNotSame(first, second)
        assertTrue(shadowOf(second).lastLoadedUrl.endsWith("?recovered=1"))
        second.webViewClient.onRenderProcessGone(second, detail)
        val third = webViewOf(activity)
        third.webViewClient.onRenderProcessGone(third, detail)
        val root = activity.findViewById<ViewGroup>(android.R.id.content).getChildAt(0) as FrameLayout
        assertFalse(root.getChildAt(0) is WebView) // message screen with retry button
    }
}
