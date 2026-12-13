package it.magazzino.filamenti.data

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

/** Impostazioni e cache locali (SharedPreferences): il telefono mostra l'ultimo inventario anche offline. */
class Archivio(context: Context) {
    private val p = context.getSharedPreferences("magazzino", Context.MODE_PRIVATE)

    var urlScript: String
        get() = (p.getString("url_script", "") ?: "").ifBlank { URL_PREDEFINITO }
        set(v) = p.edit().putString("url_script", v.trim()).apply()

    var codiceSegreto: String
        get() = (p.getString("codice_segreto", "") ?: "").ifBlank { CODICE_PREDEFINITO }
        set(v) = p.edit().putString("codice_segreto", v.trim()).apply()

    var chiaveGemini: String
        get() = p.getString("chiave_gemini", "") ?: ""
        set(v) = p.edit().putString("chiave_gemini", v.trim()).apply()

    var lingua: String
        get() = p.getString("lingua", "en") ?: "en"
        set(v) = p.edit().putString("lingua", v).apply()

    var modelloGemini: String
        get() = p.getString("modello_gemini", MODELLO_PREDEFINITO) ?: MODELLO_PREDEFINITO
        set(v) = p.edit().putString("modello_gemini", v.trim().ifBlank { MODELLO_PREDEFINITO }).apply()

    var inventarioJson: String?
        get() = p.getString("inventario", null)
        set(v) = p.edit().putString("inventario", v).apply()

    var inviate: List<BobinaInviata>
        get() {
            val s = p.getString("inviate", null) ?: return emptyList()
            return runCatching {
                val a = JSONArray(s)
                (0 until a.length()).map { BobinaInviata.daJson(a.getJSONObject(it)) }
            }.getOrDefault(emptyList())
        }
        set(v) {
            val a = JSONArray()
            v.takeLast(50).forEach { a.put(it.json()) }
            p.edit().putString("inviate", a.toString()).apply()
        }

    val configurato get() = urlScript.isNotBlank() && codiceSegreto.isNotBlank()

    fun inventario(): Inventario? = inventarioJson?.let { runCatching { Inventario.daJson(JSONObject(it)) }.getOrNull() }

    companion object {
        const val MODELLO_PREDEFINITO = "gemini-flash-latest"

        // Valori precompilati, facoltativi. Se ricompili l'app per uso personale puoi scrivere qui l'URL /exec del
        // tuo Apps Script e il tuo codice segreto: vengono usati quando i campi nelle Impostazioni sono vuoti.
        // Non pubblicare mai un APK o un sorgente con i tuoi valori inseriti.
        const val URL_PREDEFINITO = ""
        const val CODICE_PREDEFINITO = ""
    }
}
