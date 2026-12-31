package ch.maind.neon402

import android.content.res.AssetManager
import android.webkit.WebResourceResponse
import androidx.webkit.WebViewAssetLoader
import java.io.ByteArrayInputStream
import java.io.IOException

/** Serves assets/www at https://appassets.androidplatform.net/ with explicit MIME types. */
class WebAssets(private val assets: AssetManager) : WebViewAssetLoader.PathHandler {

    override fun handle(path: String): WebResourceResponse {
        val clean = path.ifEmpty { "index.html" }
        if (clean.split('/').any { it == ".." }) return notFound()
        return try {
            val stream = assets.open("www/$clean")
            val (mime, encoding) = typeOf(clean)
            val headers = mapOf("Content-Length" to stream.available().toString(), "Cache-Control" to "no-cache")
            WebResourceResponse(mime, encoding, 200, "OK", headers, stream)
        } catch (_: IOException) {
            notFound()
        }
    }

    companion object {
        const val HOST = WebViewAssetLoader.DEFAULT_DOMAIN
        const val START_URL = "https://$HOST/index.html"

        /** MIME type and charset (text only) for an asset path. */
        fun typeOf(path: String): Pair<String, String?> {
            val ext = path.substringAfterLast('.', "").lowercase()
            return (MIME[ext] ?: "application/octet-stream") to if (ext in TEXT) "utf-8" else null
        }

        fun notFound() =
            WebResourceResponse("text/plain", "utf-8", 404, "Not Found", emptyMap(), ByteArrayInputStream(ByteArray(0)))

        private val TEXT = setOf("html", "js", "mjs", "css", "json", "svg", "txt", "gltf", "webmanifest")

        private val MIME = mapOf(
            "html" to "text/html", "js" to "text/javascript", "mjs" to "text/javascript", "css" to "text/css",
            "json" to "application/json", "webmanifest" to "application/manifest+json", "txt" to "text/plain",
            "wasm" to "application/wasm", "glb" to "model/gltf-binary", "gltf" to "model/gltf+json",
            "bin" to "application/octet-stream", "hdr" to "image/vnd.radiance", "exr" to "image/x-exr",
            "ktx2" to "image/ktx2", "webp" to "image/webp", "png" to "image/png", "jpg" to "image/jpeg",
            "jpeg" to "image/jpeg", "svg" to "image/svg+xml", "ico" to "image/x-icon", "ogg" to "audio/ogg",
            "opus" to "audio/ogg", "mp3" to "audio/mpeg", "m4a" to "audio/mp4", "wav" to "audio/wav",
            "woff2" to "font/woff2", "woff" to "font/woff", "ttf" to "font/ttf", "otf" to "font/otf",
        )
    }
}
