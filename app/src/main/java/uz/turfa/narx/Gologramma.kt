package uz.turfa.narx

import android.animation.ValueAnimator
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.ColorFilter
import android.graphics.LinearGradient
import android.graphics.Outline
import android.graphics.Paint
import android.graphics.Path
import android.graphics.PixelFormat
import android.graphics.RadialGradient
import android.graphics.RectF
import android.graphics.Shader
import android.graphics.drawable.Drawable
import android.os.Build
import android.os.SystemClock
import android.view.View
import android.widget.ImageView
import androidx.core.graphics.PathParser
import kotlin.math.cos
import kotlin.math.min
import kotlin.math.sin

/** "Gologramma" dizayni: qora fon, to'q sariq amallar, havorang chizmalar, ikki burchagi kesilgan shakllar. */
object Holo {
    val FON = Color.parseColor("#08090B")
    val KARTA = Color.parseColor("#171A20")
    val TUGMA = Color.parseColor("#242932")
    val OQ = Color.parseColor("#F5F7FA")
    val KUL = Color.parseColor("#A9B0BB")
    val OLOV = Color.parseColor("#FF5A1F")
    val HAVO = Color.parseColor("#8CE8FF")

    /** Chap tepa va o'ng past burchagi kesilgan to'rtburchak. */
    fun cutPath(p: Path, w: Float, h: Float, cut0: Float) {
        val c = min(cut0, min(w, h) / 2.5f)
        p.reset()
        p.moveTo(c, 0f); p.lineTo(w, 0f); p.lineTo(w, h - c); p.lineTo(w - c, h); p.lineTo(0f, h); p.lineTo(0f, c); p.close()
    }

    /** Vaza silueti: (y, radius) — pastdan 0, tepasi -150. */
    private val VAZA = arrayOf(-150f to 16f, -135f to 15f, -121f to 19f, -107f to 27f, -93f to 33f, -79f to 37f, -65f to 38f,
        -51f to 36.5f, -37f to 32.5f, -23f to 27f, -10f to 22f, 0f to 20f)

    /** Simli to'rdan vaza. k — masshtab, (cx, by) — pastki markazi. */
    fun vaza(c: Canvas, paint: Paint, cx: Float, by: Float, k: Float, w: Float, spin: Float = 0f, simple: Boolean = false) {
        val body = Path()
        VAZA.forEachIndexed { i, (y, r) -> if (i == 0) body.moveTo(cx - r * k, by + y * k) else body.lineTo(cx - r * k, by + y * k) }
        VAZA.reversed().forEach { (y, r) -> body.lineTo(cx + r * k, by + y * k) }
        body.close()
        paint.style = Paint.Style.FILL
        paint.shader = LinearGradient(cx - 38 * k, by - 150 * k, cx + 38 * k, by, Color.argb(120, 140, 232, 255), Color.argb(16, 140, 232, 255), Shader.TileMode.CLAMP)
        c.drawPath(body, paint); paint.shader = null
        paint.style = Paint.Style.STROKE; paint.strokeJoin = Paint.Join.ROUND
        VAZA.forEachIndexed { i, (y, r) ->
            val main = i == 0 || i == VAZA.lastIndex || i == 6
            if (simple && !main && i % 2 == 1) return@forEachIndexed
            paint.color = if (i == 6) OLOV else HAVO; paint.alpha = if (main) 255 else 130
            paint.strokeWidth = if (main) w * 1.4f else w * .8f
            c.drawOval(cx - r * k, by + (y - r * .2f) * k, cx + r * k, by + (y + r * .2f) * k, paint)
        }
        paint.color = HAVO
        fun meridian(f: Float, alpha: Int, sw: Float) {
            val p = Path(); val d = kotlin.math.sqrt(1 - f * f) * .2f
            VAZA.forEachIndexed { i, (y, r) -> val x = cx + r * f * k; val yy = by + (y + r * d) * k; if (i == 0) p.moveTo(x, yy) else p.lineTo(x, yy) }
            paint.alpha = alpha; paint.strokeWidth = sw; c.drawPath(p, paint)
        }
        meridian(-1f, 255, w * 1.2f); meridian(1f, 255, w * 1.2f)
        if (simple) meridian(0f, 130, w * .7f)
        else for (n in 0 until 4) meridian(-cos((spin + n * .25f) % 1f * Math.PI).toFloat(), 120, w * .7f)
        paint.alpha = 255
    }

    // Kichik chizmalar (yo'l, rang)
    private fun p(d: String) = PathParser.createPathFromPathData(d)
    private val SHAM = p("M-20-68V0A20 5 0 0 0 20 0V-68")
    private val SHAM2 = p("M-20-68A20 5 0 0 0 20-68A20 5 0 0 0 -20-68M-20-45A20 5 0 0 0 20-45M-20-22A20 5 0 0 0 20-22")
    private val OLOVCHA = p("M0-108C10-94 9-80 0-76C-9-80-10-94 0-108Z")
    private val SHAR = p("M0-128C32-128 44-104 44-84C44-56 20-38 0-38C-20-38-44-56-44-84C-44-104-32-128 0-128Z")
    private val SHAR2 = p("M0-128C16-116 20-60 0-38C-20-60-16-116 0-128M-43-92A43 9 0 0 0 43-92M-38-66A38 8 0 0 0 38-66")
    private val IP = p("M0-38C-6-22 6-14 0 0")
    private val YURAK = p("M12 21S3 15.5 3 8.8A4.8 4.8 0 0 1 12 6.3 4.8 4.8 0 0 1 21 8.8C21 15.5 12 21 12 21z")
    private val YURAK2 = p("M12 6.3V21M3.5 10.5H20.5M6 15.5H18M12 6.3C8 9 8 16 12 21C16 16 16 9 12 6.3")

    /** Plitkalardagi kichik gologrammalar. */
    class Belgi(private val kind: String) : Drawable() {
        private val pt = Paint(Paint.ANTI_ALIAS_FLAG)
        private fun line(c: Canvas, path: Path, col: Int, a: Int, w: Float) { pt.style = Paint.Style.STROKE; pt.color = col; pt.alpha = a; pt.strokeWidth = w; c.drawPath(path, pt) }
        private fun fill(c: Canvas, path: Path, col: Int, a: Int) { pt.style = Paint.Style.FILL; pt.color = col; pt.alpha = a; c.drawPath(path, pt) }
        override fun draw(c: Canvas) {
            val s = min(bounds.width(), bounds.height()).toFloat()
            c.save(); c.translate(bounds.left.toFloat(), bounds.top.toFloat())
            when (kind) {
                "vaza" -> vaza(c, pt, s / 2, s * .92f, s * .0054f, s * .026f, simple = true)
                "yurak" -> { c.scale(s / 24, s / 24); fill(c, YURAK, OLOV, 64); line(c, YURAK, OLOV, 255, 1f); line(c, YURAK2, OLOV, 200, .6f) }
                "sham" -> { c.translate(s / 2, s * .9f); c.scale(s * .0072f, s * .0072f); fill(c, SHAM, HAVO, 38); line(c, SHAM, HAVO, 255, 3f); line(c, SHAM2, HAVO, 140, 3f); fill(c, OLOVCHA, OLOV, 115); line(c, OLOVCHA, OLOV, 255, 3f) }
                else -> { c.translate(s / 2, s * .93f); c.scale(s * .0066f, s * .0066f); fill(c, SHAR, HAVO, 38); line(c, SHAR, HAVO, 255, 3f); line(c, SHAR2, HAVO, 140, 3f); line(c, IP, OLOV, 255, 3f) }
            }
            c.restore()
        }
        override fun setAlpha(a: Int) {}
        override fun setColorFilter(f: ColorFilter?) {}
        @Deprecated("Deprecated in Java") override fun getOpacity() = PixelFormat.TRANSLUCENT
    }

    /** Chiziqli belgilar (24x24). */
    val QIDIR = "M17 11A6 6 0 1 1 5 11A6 6 0 1 1 17 11M20 20L15.5 15.5"
    val ORQA = "M15 5L8 12L15 19"
    val YOP = "M6 6L18 18M18 6L6 18"
    val SUMKA = "M5 8H19L18 20H6ZM9 8A3 3 0 0 1 15 8"
    val YORLIQ = "M4 12V5A1 1 0 0 1 5 4H12L20 12L12 20ZM8.5 8.5H8.6"
    val YUBOR = "M21 3L3 10.5L10 13.5L13 21ZM10 13.5L21 3"
    val KAMERA = "M4 8H7.5L9 5.5H15L16.5 8H20V19H4ZM15.5 13A3.5 3.5 0 1 1 8.5 13A3.5 3.5 0 1 1 15.5 13"
    val MENYU = "M4 7H20M4 12H20M4 17H20"
    val QOSH = "M12 5V19M5 12H19"
    val OCHIR = "M9 6H21V18H9L3 12ZM12 9.5L17 14.5M17 9.5L12 14.5"
    val YURAKCHA = "M12 20S4 15 4 9.2A4.2 4.2 0 0 1 12 7A4.2 4.2 0 0 1 20 9.2C20 15 12 20 12 20Z"
    val NUQTA = "M5 12H5.1M12 12H12.1M19 12H19.1"

    class Ikon(d: String, private val color: Int, private val size: Int, private val w: Float = 2f, private val fill: Boolean = false) : Drawable() {
        private val path = PathParser.createPathFromPathData(d)
        private val pt = Paint(Paint.ANTI_ALIAS_FLAG).apply { strokeCap = Paint.Cap.ROUND; strokeJoin = Paint.Join.ROUND }
        override fun draw(c: Canvas) {
            c.save(); c.translate(bounds.exactCenterX() - size / 2f, bounds.exactCenterY() - size / 2f); c.scale(size / 24f, size / 24f)
            pt.color = color; pt.strokeWidth = w; pt.style = if (fill) Paint.Style.FILL_AND_STROKE else Paint.Style.STROKE
            c.drawPath(path, pt); c.restore()
        }
        override fun getIntrinsicWidth() = size
        override fun getIntrinsicHeight() = size
        override fun setAlpha(a: Int) {}
        override fun setColorFilter(f: ColorFilter?) {}
        @Deprecated("Deprecated in Java") override fun getOpacity() = PixelFormat.TRANSLUCENT
    }

    /** Shtrix-kod naqshi (bezak). */
    class Shtrix(private val color: Int) : Drawable() {
        private val pt = Paint()
        override fun draw(c: Canvas) {
            val w = intArrayOf(2, 3, 1, 2, 1, 2, 3, 2, 1, 1, 2, 1, 3, 1, 2); val g = intArrayOf(1, 1, 2, 3, 1, 1, 2, 1, 3, 2, 1, 2, 1, 2, 0)
            val u = bounds.width() / (w.sum() + g.sum()).toFloat(); var x = bounds.left.toFloat(); pt.color = color
            for (i in w.indices) { c.drawRect(x, bounds.top.toFloat(), x + w[i] * u, bounds.bottom.toFloat(), pt); x += (w[i] + g[i]) * u }
        }
        override fun setAlpha(a: Int) {}
        override fun setColorFilter(f: ColorFilter?) {}
        @Deprecated("Deprecated in Java") override fun getOpacity() = PixelFormat.TRANSLUCENT
    }
}

/** Burchagi kesilgan fon; stroke berilsa — chegarasi ham chiziladi. */
class CutDrawable(private val color: Int, private val cut: Float, private val stroke: Int = 0, private val strokeW: Float = 0f) : Drawable() {
    private val pt = Paint(Paint.ANTI_ALIAS_FLAG)
    private val path = Path()
    override fun onBoundsChange(b: android.graphics.Rect) { Holo.cutPath(path, b.width().toFloat(), b.height().toFloat(), cut) }
    override fun draw(c: Canvas) {
        c.save(); c.translate(bounds.left.toFloat(), bounds.top.toFloat())
        pt.style = Paint.Style.FILL; pt.color = color; c.drawPath(path, pt)
        if (stroke != 0) { c.clipPath(path); pt.style = Paint.Style.STROKE; pt.color = stroke; pt.strokeWidth = strokeW * 2; c.drawPath(path, pt) }
        c.restore()
    }
    override fun getOutline(o: Outline) { o.setRect(bounds); o.alpha = 0f }   // soya kerak emas
    override fun setAlpha(a: Int) {}
    override fun setColorFilter(f: ColorFilter?) {}
    @Deprecated("Deprecated in Java") override fun getOpacity() = PixelFormat.TRANSLUCENT
}

/** Burchagi kesilgan rasm. */
class CutImage(ctx: Context, private val cut: Float) : ImageView(ctx) {
    private val path = Path()
    override fun onSizeChanged(w: Int, h: Int, ow: Int, oh: Int) { super.onSizeChanged(w, h, ow, oh); Holo.cutPath(path, w.toFloat(), h.toFloat(), cut) }
    override fun draw(c: Canvas) { val s = c.save(); c.clipPath(path); super.draw(c); c.restoreToCount(s) }
}

/** Sekin harakatlanadigan chizma: ko'rinmasa yoki telefonda animatsiya o'chirilgan bo'lsa — to'xtaydi. */
abstract class HoloView(ctx: Context) : View(ctx) {
    protected val pt = Paint(Paint.ANTI_ALIAS_FLAG)
    private val moving = Build.VERSION.SDK_INT < 26 || ValueAnimator.areAnimatorsEnabled()
    /** 0..1 — davr (soniya) ichidagi o'rin. */
    protected fun phase(sec: Float): Float = if (moving) (SystemClock.uptimeMillis() % (sec * 1000).toLong()) / (sec * 1000) else 0f
    override fun onDraw(c: Canvas) { paint(c); if (moving && isShown) postInvalidateDelayed(40) }
    override fun onVisibilityAggregated(v: Boolean) { super.onVisibilityAggregated(v); if (v) invalidate() }
    abstract fun paint(c: Canvas)
}

/** Bosh ekrandagi katta doira: ichida skanerlanayotgan vaza. */
class HoloRing(ctx: Context) : HoloView(ctx) {
    private val r = RectF()
    override fun paint(c: Canvas) {
        val k = min(width / 390f, height / 330f); val cx = width / 2f; val cy = height / 2f
        val glow = 189 * k
        pt.style = Paint.Style.FILL
        pt.shader = RadialGradient(cx, cy, glow, intArrayOf(0, Color.argb(107, 255, 90, 31), 0x00FF5A1F), floatArrayOf(0f, .6f, 1f), Shader.TileMode.CLAMP)
        c.drawCircle(cx, cy, glow, pt)
        pt.shader = RadialGradient(cx, cy, 118 * k, Color.parseColor("#123040"), Color.parseColor("#0A0D12"), Shader.TileMode.CLAMP)
        c.drawCircle(cx, cy, 118 * k, pt); pt.shader = null
        pt.style = Paint.Style.STROKE; pt.color = Holo.OLOV; pt.strokeWidth = 7 * k; c.drawCircle(cx, cy, 118 * k, pt)
        pt.color = Color.parseColor("#FFC2A6"); pt.strokeWidth = 1.5f * k; c.drawCircle(cx, cy, 109 * k, pt)
        // havorang yoylar
        pt.color = Holo.HAVO; pt.strokeWidth = 3 * k; r.set(cx - 135 * k, cy - 135 * k, cx + 135 * k, cy + 135 * k)
        val a = phase(40f) * 360
        c.drawArc(r, a - 80, 110f, false, pt); c.drawArc(r, a + 50, 60f, false, pt); c.drawArc(r, a + 140, 110f, false, pt)
        // chiziqchalar
        val b = -phase(60f) * 360; pt.color = Holo.OQ; pt.alpha = 150; pt.strokeWidth = 3 * k
        for (i in 0 until 60) {
            val t = Math.toRadians((b + i * 6).toDouble()); val l = if (i % 5 == 0) 6f else 3f
            val x = cos(t).toFloat(); val y = sin(t).toFloat()
            c.drawLine(cx + x * (148 - l) * k, cy + y * (148 - l) * k, cx + x * (148 + l) * k, cy + y * (148 + l) * k, pt)
        }
        pt.alpha = 150; pt.color = Color.argb(150, 140, 232, 255); pt.strokeWidth = 1.5f * k
        c.drawOval(cx - 56 * k, cy + 68 * k, cx + 56 * k, cy + 92 * k, pt)
        Holo.vaza(c, pt, cx, cy + 80 * k, 1.05f * k, 1.9f * k, spin = phase(9f))
        // skaner chizig'i
        val s = phase(5f); val up = if (s < .5f) s * 2 else 2 - s * 2
        val y = cy + (-62 + 130 * up) * k; val half = 98 * k
        pt.color = Holo.OLOV; pt.alpha = 255; pt.strokeWidth = 3 * k; c.drawLine(cx - half, y, cx + half, y, pt)
    }
}

/** Tovar ekranidagi sahna: tepadan nur va aylana taglik. Rasmi yo'q tovarda — vaza gologrammasi. */
class HoloStage(ctx: Context, private val withVase: Boolean) : HoloView(ctx) {
    override fun paint(c: Canvas) {
        val k = width / 390f; val cx = width / 2f; val by = height - 52 * k
        pt.style = Paint.Style.FILL
        pt.shader = RadialGradient(cx, by, 190 * k, Color.argb(120, 255, 90, 31), 0x00FF5A1F, Shader.TileMode.CLAMP)
        c.save(); c.scale(1f, .34f, cx, by); c.drawCircle(cx, by, 190 * k, pt); c.restore()
        val beam = Path().apply { moveTo(cx - 74 * k, by); lineTo(cx - 172 * k, 0f); lineTo(cx + 172 * k, 0f); lineTo(cx + 74 * k, by); close() }
        pt.shader = LinearGradient(0f, 0f, 0f, by, 0x008CE8FF, Color.argb(120, 140, 232, 255), Shader.TileMode.CLAMP)
        c.drawPath(beam, pt); pt.shader = null
        fun oval(rx: Float, style: Paint.Style, col: Int, w: Float) { pt.style = style; pt.color = col; pt.strokeWidth = w * k; c.drawOval(cx - rx * k, by - rx * .2f * k, cx + rx * k, by + rx * .2f * k, pt) }
        oval(130f, Paint.Style.FILL, Color.parseColor("#0A0D12"), 0f); oval(130f, Paint.Style.STROKE, Holo.OLOV, 5f)
        oval(92f, Paint.Style.FILL, Color.parseColor("#0D2A36"), 0f); oval(92f, Paint.Style.STROKE, Holo.HAVO, 2.5f)
        oval(56f, Paint.Style.FILL, Color.argb(150, 140, 232, 255), 0f)
        if (withVase) Holo.vaza(c, pt, cx, by, min(1.7f * k, by / 165f), 2.4f * k, spin = phase(9f))
    }
}
