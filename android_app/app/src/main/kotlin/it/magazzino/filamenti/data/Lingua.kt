package it.magazzino.filamenti.data

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

/** Lingua dell'interfaccia: stessa logica di lingue.py del programma PC. Predefinita: inglese. */
object Lingua {
    val NOMI = linkedMapOf("en" to "English", "es" to "Español", "fr" to "Français", "de" to "Deutsch", "it" to "Italiano")
    private val ORDINE = listOf("en", "es", "fr", "de")

    var codice by mutableStateOf("en")

    private val cache = HashMap<String, String>()

    private val modelli: List<Pair<Regex, String>> by lazy {
        TRADUZIONI.keys.filter { k -> "{}" in k && (k.replace("{}", "").trim().length >= 3 ||
            (k.firstOrNull()?.isLetter() == true && k.endsWith(" {}"))) }
            .sortedByDescending { it.replace("{}", "").length }
            .map { k ->
                val schema = k.split("{}").joinToString("(.*?)") { Regex.escape(it) }
                Regex("^$schema$", RegexOption.DOT_MATCHES_ALL) to k
            }
    }

    fun imposta(c: String) {
        codice = if (c in NOMI) c else "en"
        cache.clear()
    }

    private fun dest(k: String): String? {
        val v = TRADUZIONI[k] ?: return null
        return v[ORDINE.indexOf(codice)]
    }

    fun t(testo: String, profondita: Int = 0): String {
        if (codice == "it" || testo.isBlank()) return testo
        cache["$codice|$testo"]?.let { return it }
        val r = traduci(testo, profondita)
        if (cache.size < 3000) cache["$codice|$testo"] = r
        return r
    }

    private fun traduci(testo: String, profondita: Int): String {
        dest(testo)?.let { return it }
        val nucleo = testo.trim()
        if (nucleo != testo) dest(nucleo)?.let { return testo.replaceFirst(nucleo, it) }
        if (profondita > 2) return testo
        for ((rx, k) in modelli) {
            val m = rx.matchEntire(testo) ?: continue
            val valori = m.groupValues.drop(1).map { t(it, profondita + 1) }
            val pezzi = dest(k)!!.split("{}")
            val sb = StringBuilder(pezzi[0])
            for (i in 1 until pezzi.size) sb.append(valori.getOrElse(i - 1) { "" }).append(pezzi[i])
            return sb.toString()
        }
        for (sep in listOf("   |   ", "  ·  ", " · ", " — ")) {
            if (sep in testo) return testo.split(sep).joinToString(sep) { t(it, profondita + 1) }
        }
        if (testo.length > 2 && testo.startsWith("(") && testo.endsWith(")"))
            return "(" + t(testo.substring(1, testo.length - 1), profondita + 1) + ")"
        return testo
    }
}

/** Abbreviazione: traduce un testo italiano nella lingua scelta. */
fun t(testo: String): String = Lingua.t(testo)
