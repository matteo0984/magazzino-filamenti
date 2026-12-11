package it.magazzino.filamenti.data

import org.json.JSONArray
import org.json.JSONObject

val MATERIALI = listOf("PLA", "PETG", "ASA", "ABS", "PA12", "PC", "TPU", "ALTRO")

/** Bobina dell'inventario pubblicato dal PC. */
data class Bobina(
    val id: Long,
    val numero: Int,
    val marca: String,
    val materiale: String,
    val coloreNome: String,
    val coloreHex: String,
    val nettoIniziale: Double,
    val tara: Double,
    val residuo: Double,
    val essiccazione: String,
    val montataSu: String,
    val note: String = "",
    val foto: String = "",   // nome della foto su Google Drive (vuoto = nessuna foto)
) {
    val descrizione get() = listOf(marca, materiale, coloreNome).filter { it.isNotBlank() }.joinToString(" ")

    companion object {
        fun daJson(o: JSONObject) = Bobina(
            id = o.optLong("id"),
            numero = o.optInt("numero_bobina"),
            marca = o.optString("marca"),
            materiale = o.optString("materiale"),
            coloreNome = o.optString("colore_nome"),
            coloreHex = o.optString("colore_hex", "#FF6B00"),
            nettoIniziale = o.optDouble("peso_netto_iniziale_g", 1000.0),
            tara = o.optDouble("peso_tara_g", 200.0),
            residuo = o.optDouble("peso_residuo_g", 0.0),
            essiccazione = o.optString("ultima_essiccazione"),
            montataSu = o.optString("montata_su"),
            note = o.optString("note"),
            foto = o.optString("foto"),
        )
    }
}

data class Inventario(val bobine: List<Bobina>, val numeriLiberi: List<Int>, val aggiornato: String) {
    companion object {
        fun daJson(o: JSONObject?): Inventario? {
            if (o == null) return null
            val arr = o.optJSONArray("bobine") ?: JSONArray()
            val bobine = (0 until arr.length()).map { Bobina.daJson(arr.getJSONObject(it)) }.sortedBy { it.numero }
            val lib = o.optJSONArray("numeri_liberi") ?: JSONArray()
            return Inventario(bobine, (0 until lib.length()).map { lib.getInt(it) }, o.optString("aggiornato"))
        }
    }
}

/** Bobina registrata dal telefono, inviata al PC e in attesa di importazione. */
data class BobinaInviata(
    val idTelefono: String,
    val numeroProposto: Int,
    val descrizione: String,
    val inviata: String,
    val numeroAssegnato: Int? = null,
) {
    fun json(): JSONObject = JSONObject()
        .put("id_telefono", idTelefono).put("numero_proposto", numeroProposto)
        .put("descrizione", descrizione).put("inviata", inviata)
        .put("numero_assegnato", numeroAssegnato ?: JSONObject.NULL)

    companion object {
        fun daJson(o: JSONObject) = BobinaInviata(
            o.optString("id_telefono"), o.optInt("numero_proposto"), o.optString("descrizione"),
            o.optString("inviata"), if (o.isNull("numero_assegnato")) null else o.optInt("numero_assegnato"),
        )
    }
}

/** Dati del modulo "Nuova bobina" (compilati da Gemini e corretti a mano). */
data class ModuloBobina(
    val numero: String = "",
    val marca: String = "",
    val materiale: String = "PLA",
    val variante: String = "",
    val coloreNome: String = "",
    val coloreHex: String = "#FF6B00",
    val pesoNetto: String = "1000",
    val tara: String = "200",
    val pesoLordo: String = "",
    val costo: String = "",
    val diametro: String = "",
    val temperature: String = "",
    val note: String = "",
)

/** Converte il materiale letto da Gemini in una delle categorie del magazzino. */
fun normalizzaMateriale(testo: String): String {
    val t = testo.uppercase()
    return when {
        "PETG" in t || "PET-G" in t -> "PETG"
        "PLA" in t -> "PLA"
        "ASA" in t -> "ASA"
        "ABS" in t -> "ABS"
        "PA12" in t || "PA-12" in t || "NYLON" in t || Regex("\\bPA\\d*\\b").containsMatchIn(t) -> "PA12"
        "TPU" in t || "TPE" in t || "FLEX" in t -> "TPU"
        Regex("\\bPC\\b").containsMatchIn(t) || "POLYCARBONATE" in t || "POLICARBONATO" in t -> "PC"
        else -> "ALTRO"
    }
}
