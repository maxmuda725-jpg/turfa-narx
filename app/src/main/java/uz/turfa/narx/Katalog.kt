package uz.turfa.narx

import android.content.Context
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

/**
 * 📖 Telegram katalogi (turfa-katalog sayti) bilan bog'lanish.
 * Katalogdagi tovar shtrix-kod bo'yicha topiladi: shtrix -> kanaldagi post raqami.
 * Post raqami orqali katalogda aynan shu tovar ochiladi va rasmi olinadi.
 */
object Katalog {
    const val SITE = "https://maxmuda725-jpg.github.io/turfa-katalog/"
    const val HOST = "maxmuda725-jpg.github.io"
    private const val FILE = "katalog.csv"      // 1-qator: "#" + ETag, keyin "shtrix;post"
    @Volatile private var posts: Map<String, Int> = emptyMap()

    fun post(p: Product): Int? = if (p.barcode.isBlank()) null else posts[p.barcode]
    fun url(p: Product?): String = p?.let { post(it) }?.let { "$SITE?t=$it" } ?: SITE
    fun photo(p: Product): String? = post(p)?.let { "${SITE}i/$it.webp" }
    fun isPhoto(url: String) = url.startsWith("${SITE}i/")

    private fun parse(lines: Sequence<String>): Map<String, Int> {
        val m = HashMap<String, Int>()
        for (l in lines) {
            if (l.startsWith("#")) continue
            val i = l.indexOf(';'); if (i <= 0) continue
            m[l.substring(0, i)] = l.substring(i + 1).trim().toIntOrNull() ?: continue
        }
        return m
    }

    /** Yuklab olingani, bo'lmasa ilova ichidagisi. */
    fun load(ctx: Context) {
        val f = File(ctx.filesDir, FILE)
        posts = try { if (f.exists()) f.useLines { parse(it) } else emptyMap() } catch (_: Exception) { emptyMap() }
        if (posts.isEmpty()) posts = try { ctx.assets.open(FILE).bufferedReader().useLines { parse(it) } } catch (_: Exception) { emptyMap() }
    }

    /** Katalog o'zgargan bo'lsagina yuklaydi (ETag). */
    fun download(ctx: Context) {
        val f = File(ctx.filesDir, FILE)
        val tag = try { if (f.exists()) f.useLines { it.firstOrNull() }?.takeIf { it.startsWith("#") }?.drop(1).orEmpty() else "" } catch (_: Exception) { "" }
        val c = URL(SITE + "katalog.json").openConnection() as HttpURLConnection
        c.connectTimeout = 15000; c.readTimeout = 60000
        if (tag.isNotEmpty()) c.setRequestProperty("If-None-Match", tag)
        try {
            if (c.responseCode != 200) return
            val text = c.inputStream.use { it.readBytes() }.toString(Charsets.UTF_8)
            val a = org.json.JSONObject(text).optJSONArray("tovarlar") ?: return
            val m = HashMap<String, Int>()
            for (i in 0 until a.length()) {
                val o = a.optJSONObject(i) ?: continue
                val sh = o.optString("sh").trim(); val id = o.optInt("i")
                if (sh.isNotEmpty() && id > (m[sh] ?: 0)) m[sh] = id   // bir necha post bo'lsa — eng yangisi
            }
            if (m.isEmpty()) return
            f.writeText("#" + c.getHeaderField("ETag").orEmpty() + "\n" + m.entries.joinToString("\n") { "${it.key};${it.value}" })
            posts = m
        } finally { c.disconnect() }
    }
}
