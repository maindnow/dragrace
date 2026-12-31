package ch.maind.neon402

import android.annotation.SuppressLint
import android.content.Intent
import android.graphics.Color
import android.hardware.display.DisplayManager
import android.os.Build
import android.os.Bundle
import android.os.PowerManager
import android.os.SystemClock
import android.util.Log
import android.view.Display
import android.view.Gravity
import android.view.View
import android.view.ViewGroup.LayoutParams
import android.view.WindowManager
import android.webkit.ConsoleMessage
import android.webkit.RenderProcessGoneDetail
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.core.net.toUri
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import androidx.webkit.WebViewAssetLoader
import androidx.webkit.WebViewCompat
import org.json.JSONObject

class MainActivity : ComponentActivity() {

    private lateinit var root: FrameLayout
    private lateinit var bridge: NativeBridge
    private var web: WebView? = null
    private var pageReady = false
    private var holdSplash = true
    private var outdatedWebView = false
    private var minWebView = MIN_WEBVIEW
    private val crashes = ArrayDeque<Long>()
    private var safeArea = intArrayOf(0, 0, 0, 0) // left, top, right, bottom in CSS px

    var refreshRate = 60f
        private set

    private val thermalListener = PowerManager.OnThermalStatusChangedListener { status ->
        emit("nativethermal", JSONObject().put("status", status))
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        val splash = installSplashScreen()
        super.onCreate(savedInstanceState)
        splash.setKeepOnScreenCondition { holdSplash }

        WindowCompat.setDecorFitsSystemWindows(window, false)
        window.attributes = window.attributes.apply {
            layoutInDisplayCutoutMode =
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS
                else WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES
        }
        requestHighestRefreshRate()

        root = FrameLayout(this).apply { setBackgroundColor(Color.parseColor("#07090C")) }
        setContentView(root)
        hideSystemBars()
        ViewCompat.setOnApplyWindowInsetsListener(root) { _, insets ->
            val cut = insets.getInsets(WindowInsetsCompat.Type.displayCutout())
            val d = resources.displayMetrics.density
            safeArea = intArrayOf((cut.left / d).toInt(), (cut.top / d).toInt(), (cut.right / d).toInt(), (cut.bottom / d).toInt())
            pushSafeArea()
            insets
        }

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                // The page decides (and calls NeonNative.exit() in the main menu).
                if (web != null && pageReady) emit("nativeback") else finish()
            }
        })
        // Some devices/test environments have no thermal service; the game then stays at status 0.
        runCatching { getSystemService(PowerManager::class.java).addThermalStatusListener(mainExecutor, thermalListener) }

        bridge = NativeBridge(this)
        // Debug builds only: `--ei minWebView 999` shows the outdated-WebView screen.
        if (BuildConfig.DEBUG) minWebView = intent.getIntExtra("minWebView", MIN_WEBVIEW)
        start()
    }

    private fun start() {
        val version = WebViewCompat.getCurrentWebViewPackage(this)?.versionName
        val major = version?.substringBefore('.')?.toIntOrNull()
        Log.i(TAG, "start webview=$version refresh=$refreshRate sdk=${Build.VERSION.SDK_INT}")
        outdatedWebView = major != null && major < minWebView
        if (outdatedWebView) {
            showMessage(R.string.webview_title, getString(R.string.webview_message, minWebView, version), R.string.webview_update) {
                openStore(WebViewCompat.getCurrentWebViewPackage(this)?.packageName ?: "com.google.android.webview")
            }
            return
        }
        createWebView(WebAssets.START_URL)
        root.postDelayed({ holdSplash = false }, SPLASH_TIMEOUT_MS)
    }

    @SuppressLint("SetJavaScriptEnabled", "ClickableViewAccessibility")
    private fun createWebView(url: String) {
        WebView.setWebContentsDebuggingEnabled(BuildConfig.DEBUG)
        val loader = WebViewAssetLoader.Builder().addPathHandler("/", WebAssets(assets)).build()
        val view = WebView(this)
        with(view.settings) {
            javaScriptEnabled = true
            domStorageEnabled = true
            mediaPlaybackRequiresUserGesture = false
            setSupportZoom(false)
            builtInZoomControls = false
            displayZoomControls = false
            textZoom = 100
            useWideViewPort = true
            loadWithOverviewMode = true
            allowFileAccess = false
            allowContentAccess = false
            setGeolocationEnabled(false)
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            javaScriptCanOpenWindowsAutomatically = false
        }
        view.setBackgroundColor(Color.parseColor("#07090C"))
        view.overScrollMode = View.OVER_SCROLL_NEVER
        view.isVerticalScrollBarEnabled = false
        view.isHorizontalScrollBarEnabled = false
        view.isHapticFeedbackEnabled = false
        view.setOnLongClickListener { true } // no text selection / context menu
        view.addJavascriptInterface(bridge, "NeonNative")

        view.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(v: WebView, request: WebResourceRequest): WebResourceResponse? {
                loader.shouldInterceptRequest(request.url)?.let { return it }
                val scheme = request.url.scheme
                return if (scheme == "http" || scheme == "https") WebAssets.notFound() else null
            }

            // Stay on the bundled app; never navigate anywhere else.
            override fun shouldOverrideUrlLoading(v: WebView, request: WebResourceRequest): Boolean =
                !(request.url.scheme == "https" && request.url.host == WebAssets.HOST)

            override fun onPageFinished(v: WebView, finishedUrl: String) {
                if (v !== web) return
                pageReady = true
                holdSplash = false
                pushSafeArea()
                Log.i(TAG, "page ready $finishedUrl")
            }

            override fun onRenderProcessGone(v: WebView, detail: RenderProcessGoneDetail): Boolean {
                Log.e(TAG, "renderer gone, crashed=${detail.didCrash()}")
                if (v === web) recover()
                return true
            }
        }
        view.webChromeClient = object : WebChromeClient() {
            override fun onConsoleMessage(message: ConsoleMessage): Boolean {
                val line = "${message.message()} (${message.sourceId()}:${message.lineNumber()})"
                when {
                    message.messageLevel() == ConsoleMessage.MessageLevel.ERROR -> Log.e(TAG_WEB, line)
                    BuildConfig.DEBUG -> Log.d(TAG_WEB, line)
                }
                return true
            }
        }
        web = view
        pageReady = false
        root.addView(view, FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT))
        view.requestFocus()
        view.loadUrl(url)
    }

    private fun destroyWebView() {
        val view = web ?: return
        web = null
        pageReady = false
        root.removeView(view)
        view.destroy()
    }

    /** The renderer crashed or was killed: build a fresh WebView, but do not loop forever. */
    private fun recover() {
        destroyWebView()
        bridge.stopVibration()
        window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        val now = SystemClock.elapsedRealtime()
        crashes.addLast(now)
        while (crashes.isNotEmpty() && now - crashes.first() > CRASH_WINDOW_MS) crashes.removeFirst()
        if (crashes.size >= 3) {
            showMessage(R.string.crash_title, getString(R.string.crash_message), R.string.retry) {
                crashes.clear()
                root.removeAllViews()
                createWebView("${WebAssets.START_URL}?recovered=1")
            }
        } else {
            createWebView("${WebAssets.START_URL}?recovered=1")
        }
    }

    private fun showMessage(title: Int, body: String, action: Int, onClick: () -> Unit) {
        holdSplash = false
        val pad = (32 * resources.displayMetrics.density).toInt()
        fun text(value: String, size: Float, color: String) = TextView(this).apply {
            text = value
            textSize = size
            gravity = Gravity.CENTER
            setTextColor(Color.parseColor(color))
            setPadding(0, 0, 0, pad / 2)
        }
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(pad * 2, pad, pad * 2, pad)
            addView(text(getString(title), 24f, "#FFB02E"))
            addView(text(body, 16f, "#DCEBFF"))
            addView(Button(this@MainActivity).apply {
                setText(action)
                setOnClickListener { onClick() }
            }, LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT))
        }
        root.removeAllViews()
        root.addView(box, FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT))
    }

    private fun openStore(pkg: String) {
        for (uri in listOf("market://details?id=$pkg", "https://play.google.com/store/apps/details?id=$pkg")) {
            if (runCatching { startActivity(Intent(Intent.ACTION_VIEW, uri.toUri())) }.isSuccess) return
        }
    }

    /** Dispatches a CustomEvent on window. */
    private fun emit(name: String, detail: JSONObject? = null) {
        web?.evaluateJavascript(
            "window.dispatchEvent(new CustomEvent(${JSONObject.quote(name)},{detail:${detail ?: "null"}}))", null,
        )
    }

    fun safeAreaJson(): JSONObject = safeArea.let {
        JSONObject().put("left", it[0]).put("top", it[1]).put("right", it[2]).put("bottom", it[3])
    }

    /** Exposes the display cutout as CSS variables --safe-left/top/right/bottom. */
    private fun pushSafeArea() {
        val (l, t, r, b) = safeArea
        web?.evaluateJavascript(
            "(function(s){s.setProperty('--safe-left','${l}px');s.setProperty('--safe-top','${t}px');" +
                "s.setProperty('--safe-right','${r}px');s.setProperty('--safe-bottom','${b}px')})" +
                "(document.documentElement.style)", null,
        )
    }

    private fun requestHighestRefreshRate() {
        val screen = getSystemService(DisplayManager::class.java).getDisplay(Display.DEFAULT_DISPLAY) ?: return
        val current = screen.mode
        val best = screen.supportedModes
            .filter { it.physicalWidth == current.physicalWidth && it.physicalHeight == current.physicalHeight }
            .maxByOrNull { it.refreshRate } ?: current
        refreshRate = best.refreshRate
        window.attributes = window.attributes.apply { preferredDisplayModeId = best.modeId }
    }

    private fun hideSystemBars() {
        WindowCompat.getInsetsController(window, window.decorView).apply {
            systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
            hide(WindowInsetsCompat.Type.systemBars())
        }
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) hideSystemBars()
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        // Debug builds only: `--ez crashRenderer true` tests crash recovery.
        if (BuildConfig.DEBUG && intent.getBooleanExtra("crashRenderer", false)) web?.loadUrl("chrome://crash")
    }

    override fun onResume() {
        super.onResume()
        // The user may come back from the Play Store with a new WebView.
        if (outdatedWebView) {
            val major = WebViewCompat.getCurrentWebViewPackage(this)?.versionName?.substringBefore('.')?.toIntOrNull()
            if (major != null && major >= minWebView) recreate()
        }
        web?.onResume()
        emit("nativeresume")
        hideSystemBars()
    }

    override fun onPause() {
        emit("nativepause")
        web?.onPause()
        bridge.stopVibration()
        super.onPause()
    }

    override fun onDestroy() {
        runCatching { getSystemService(PowerManager::class.java).removeThermalStatusListener(thermalListener) }
        destroyWebView()
        super.onDestroy()
    }

    private companion object {
        const val TAG = "NEON402"
        const val TAG_WEB = "NEON402Web"
        const val MIN_WEBVIEW = 111
        const val SPLASH_TIMEOUT_MS = 6_000L
        const val CRASH_WINDOW_MS = 300_000L
    }
}
