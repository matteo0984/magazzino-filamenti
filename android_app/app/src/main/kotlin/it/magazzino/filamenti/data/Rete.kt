package it.magazzino.filamenti.data

import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

class ErroreRete(msg: String) : IOException(msg)

private fun leggiRisposta(c: HttpURLConnection): Pair<Int, String> {
    val codice = c.responseCode
    val stream = if (codice in 200..399) c.inputStream else c.errorStream
    val testo = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() } ?: ""
    return codice to testo
}

/**
 * Client dell'App web Google Apps Script (cloud/MagazzinoSync.gs) su Google Drive.
 * Apps Script risponde al POST con un redirect 302 verso googleusercontent.com: lo seguo con un GET.
 */
class ClientCloud(private val url: String, private val codice: String) {

    fun chiama(azione: String, dati: JSONObject = JSONObject()): JSONObject {
        if (url.isBlank() || codice.isBlank()) throw ErroreRete("Imposta URL e codice segreto nelle Impostazioni")
        dati.put("token", codice).put("azione", azione)
        var c = (URL(url).openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            instanceFollowRedirects = false
            connectTimeout = 20000
            readTimeout = 60000
            doOutput = true
            setRequestProperty("Content-Type", "application/json; charset=utf-8")
        }
        try {
            c.outputStream.use { it.write(dati.toString().toByteArray(Charsets.UTF_8)) }
            var (stato, testo) = leggiRisposta(c)
            var salti = 0
            while (stato in listOf(301, 302, 303, 307, 308) && salti < 5) {
                val dove = c.getHeaderField("Location") ?: break
                c.disconnect()
                c = (URL(URL(url), dove).openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"
                    instanceFollowRedirects = true
                    connectTimeout = 20000
                    readTimeout = 60000
                }
                val r = leggiRisposta(c)
                stato = r.first; testo = r.second
                salti++
            }
            if (stato != 200) throw ErroreRete("Risposta HTTP $stato dal server Google")
            val json = runCatching { JSONObject(testo) }.getOrNull()
                ?: throw ErroreRete("Risposta non valida: l'App web deve essere pubblicata con accesso 'Chiunque'")
            if (!json.optBoolean("ok")) throw ErroreRete(json.optString("errore", "Errore dallo script"))
            return json
        } finally {
            c.disconnect()
        }
    }
}

/** Analisi della foto dell'etichetta con Gemini (API gratuita di Google AI Studio). */
class ClientGemini(private val chiave: String, private val modello: String) {

    fun analizzaEtichetta(jpegBase64: String): JSONObject {
        if (chiave.isBlank()) throw ErroreRete("Inserisci la chiave API di Gemini nelle Impostazioni")
        val prompt = """
            Sei un esperto di filamenti per stampa 3D. Nella foto c'è l'etichetta (o la bobina) di un filamento.
            Estrai i dati e rispondi SOLO con un oggetto JSON con queste chiavi:
            "marca": se è una di queste scrivila ESATTAMENTE così: ${MARCHE_PRINCIPALI.joinToString(", ")};
              altrimenti scrivi il nome della marca come appare sull'etichetta,
            "materiale": se è uno di questi scrivilo ESATTAMENTE così: ${MATERIALI.filter { it != "ALTRO" }.joinToString(", ")};
              altrimenti scrivi il tipo come appare sull'etichetta (es. "PEEK", "PA66"),
            "materiale_esatto" (come scritto sull'etichetta, es. "PLA+", "PETG-CF", "PLA Silk"),
            "colore_nome" (nome del colore in italiano, es. "Arancione", "Grigio Galaxy"),
            "colore_hex" (colore stimato in formato #RRGGBB),
            "peso_netto_g" (numero, peso netto del filamento in grammi, es. 1000),
            "diametro_mm" (numero, es. 1.75),
            "temperature" (testo breve con temperature di ugello/piano se presenti),
            "affidabile" (true se l'etichetta è leggibile, false se hai dovuto indovinare).
            Usa null per i dati che non riesci a leggere.
        """.trimIndent()
        val corpo = JSONObject()
            .put("contents", JSONArray().put(JSONObject().put("parts", JSONArray()
                .put(JSONObject().put("text", prompt))
                .put(JSONObject().put("inline_data", JSONObject()
                    .put("mime_type", "image/jpeg").put("data", jpegBase64))))))
            .put("generationConfig", JSONObject()
                .put("response_mime_type", "application/json").put("temperature", 0.1))
        val c = (URL("https://generativelanguage.googleapis.com/v1beta/models/$modello:generateContent")
            .openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            connectTimeout = 20000
            readTimeout = 90000
            doOutput = true
            setRequestProperty("Content-Type", "application/json; charset=utf-8")
            setRequestProperty("x-goog-api-key", chiave)
        }
        try {
            c.outputStream.use { it.write(corpo.toString().toByteArray(Charsets.UTF_8)) }
            val (stato, testo) = leggiRisposta(c)
            if (stato != 200) {
                val msg = runCatching { JSONObject(testo).getJSONObject("error").optString("message") }.getOrNull()
                throw ErroreRete(when (stato) {
                    400, 403 -> "Chiave Gemini non valida o modello non disponibile: ${msg ?: stato}"
                    404 -> "Modello Gemini \"$modello\" non trovato: cambialo nelle Impostazioni"
                    429 -> "Limite gratuito di Gemini raggiunto: riprova tra qualche minuto"
                    else -> "Errore Gemini $stato: ${msg ?: ""}"
                })
            }
            val parti = JSONObject(testo).getJSONArray("candidates").getJSONObject(0)
                .getJSONObject("content").getJSONArray("parts")
            val risposta = (0 until parti.length()).map { parti.getJSONObject(it) }
                .lastOrNull { it.has("text") && !it.optBoolean("thought") }?.getString("text")
                ?: throw ErroreRete("Gemini non ha restituito testo")
            val pulito = risposta.trim().removePrefix("```json").removePrefix("```").removeSuffix("```").trim()
            return if (pulito.startsWith("[")) JSONArray(pulito).getJSONObject(0) else JSONObject(pulito)
        } finally {
            c.disconnect()
        }
    }
}
