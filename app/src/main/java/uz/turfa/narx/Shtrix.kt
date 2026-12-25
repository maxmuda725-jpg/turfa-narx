package uz.turfa.narx

import android.app.Activity
import android.graphics.Canvas
import android.graphics.ColorFilter
import android.graphics.Paint
import android.graphics.PixelFormat
import android.graphics.drawable.Drawable
import com.google.mlkit.vision.barcode.BarcodeScannerOptions
import com.google.mlkit.vision.barcode.BarcodeScanning
import com.google.mlkit.vision.barcode.common.Barcode
import com.google.mlkit.vision.codescanner.GmsBarcodeScannerOptions
import com.google.mlkit.vision.codescanner.GmsBarcodeScanning
import com.google.mlkit.vision.common.InputImage

/**
 * Shtrix-kod skaneri. Asosiysi — Google skaneri (Play xizmatlari ichida, kamera ruxsati so'ralmaydi).
 * Diqqat: manifestga CAMERA ruxsatini QO'SHMANG — ruxsat berilmagan telefonda ilovadagi boshqa
 * "Kamera bilan" tugmalari (ACTION_IMAGE_CAPTURE) ishlamay qoladi.
 * Google skaneri ishlamasa — kod oddiy kamerada rasmga olinadi va shu telefonning o'zida o'qiladi.
 */
object Shtrix {
    private val FORMATS = intArrayOf(Barcode.FORMAT_EAN_8, Barcode.FORMAT_UPC_A, Barcode.FORMAT_UPC_E,
        Barcode.FORMAT_CODE_128, Barcode.FORMAT_CODE_39, Barcode.FORMAT_ITF)

    fun live(act: Activity, ok: (String) -> Unit, fail: () -> Unit) {
        try {
            GmsBarcodeScanning.getClient(act, GmsBarcodeScannerOptions.Builder()
                .setBarcodeFormats(Barcode.FORMAT_EAN_13, *FORMATS).enableAutoZoom().build())
                .startScan()
                .addOnSuccessListener { b -> b.rawValue?.trim()?.takeIf { it.isNotEmpty() }?.let(ok) ?: fail() }
                .addOnFailureListener { fail() }   // bekor qilinsa (orqaga) — hech narsa qilinmaydi
        } catch (_: Exception) { fail() }
    }

    /** Rasmdagi kodlar. Fon oqimida chaqiriladi. */
    fun fromPhoto(img: InputImage): List<String> {
        val c = BarcodeScanning.getClient(BarcodeScannerOptions.Builder()
            .setBarcodeFormats(Barcode.FORMAT_EAN_13, *FORMATS).build())
        return try {
            com.google.android.gms.tasks.Tasks.await(c.process(img), 15, java.util.concurrent.TimeUnit.SECONDS)
                .mapNotNull { it.rawValue?.trim()?.takeIf { v -> v.isNotEmpty() } }.distinct()
        } finally { c.close() }
    }

    /** Aynan shu shtrix-kodli tovarlar. UPC-A (12 xona) bazada oldiga 0 qo'yib yozilgan bo'lishi mumkin. */
    fun find(all: List<Product>, code: String): List<Product> {
        val exact = all.filter { it.barcode.equals(code, ignoreCase = true) }
        if (exact.isNotEmpty() || !code.all { it.isDigit() }) return exact
        val z = code.trimStart('0')
        return if (z.length < 6) emptyList() else all.filter { it.barcode.trimStart('0') == z }
    }

    /** Shtrix-kod belgisi (emoji yo'q, shuning uchun chiziladi). */
    class Icon(tint: Int) : Drawable() {
        private val p = Paint().apply { setColor(tint) }
        private val bars = intArrayOf(2, 1, 1, 1, 3, 2, 1, 1, 2, 1, 1, 2, 2)   // chiziq, oraliq, chiziq...
        override fun draw(c: Canvas) {
            val u = bounds.width() / bars.sum().toFloat()
            var x = bounds.left.toFloat()
            bars.forEachIndexed { i, w ->
                if (i % 2 == 0) c.drawRect(x, bounds.top.toFloat(), x + w * u, bounds.bottom.toFloat(), p)
                x += w * u
            }
        }
        override fun setAlpha(a: Int) { p.alpha = a }
        override fun setColorFilter(f: ColorFilter?) { p.colorFilter = f }
        @Deprecated("Deprecated in Java") override fun getOpacity() = PixelFormat.TRANSLUCENT
    }
}
