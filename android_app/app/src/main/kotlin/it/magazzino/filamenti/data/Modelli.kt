package it.magazzino.filamenti.data

import org.json.JSONArray
import org.json.JSONObject

/** Tipi di filamento del menu (uguali a MATERIALI del PC). "ALTRO" apre il campo per scriverlo a mano. */
val MATERIALI = listOf("PLA", "PETG", "PCTG", "PET", "ABS", "ASA", "HIPS", "TPU", "PA6", "PA12", "PC", "PP",
    "PVA", "PVB", "ALTRO")

/** Il tipo dell'elenco che corrisponde a [testo] ("pa-12" -> "PA12"), oppure null. Uguale a materiale_in_elenco() del PC. */
fun materialeInElenco(testo: String): String? {
    val t = testo.uppercase().filter { it.isLetterOrDigit() }
    if (t.isEmpty() || t == "ALTRO") return null
    return MATERIALI.firstOrNull { it != "ALTRO" && it == t }
}

/** Marche di filamento piu' diffuse, per il filtro (uguali a MARCHE_PRINCIPALI del PC). */
val MARCHE_PRINCIPALI = listOf(
    "Prusament", "Bambu Lab", "eSUN", "Polymaker", "Elegoo", "Sunlu", "Creality", "Anycubic",
    "Eryone", "Overture", "Jayo", "Kingroon", "Geeetech", "Fiberlogy", "Extrudr", "ColorFabb",
    "Fillamentum", "Spectrum", "Formfutura", "3DJake", "Das Filament", "Sovol", "R3D",
).sortedBy { it.lowercase() }

/** Voce del menu Marca che apre il campo per scrivere a mano una marca non in elenco. */
const val ALTRA_MARCA = "Altra"

/**
 * La marca dell'elenco che corrisponde a [testo] (senza badare a maiuscole, spazi e trattini:
 * "ESun" -> "eSUN", "BambuLab" -> "Bambu Lab"), oppure null se non e' tra quelle selezionabili.
 * Uguale a marca_in_elenco() del PC.
 */
fun marcaInElenco(testo: String): String? {
    fun norm(x: String) = x.lowercase().filter { it.isLetterOrDigit() }
    val t = norm(testo)
    if (t.isEmpty()) return null
    return MARCHE_PRINCIPALI.firstOrNull { t == norm(it) || t.startsWith(norm(it)) }
}

/** Filtri come sul PC: "Tutti i tipi"/"Altri" per il materiale, "Tutte le marche"/"Altre" per la marca. */
fun passaFiltroMateriale(materiale: String, filtro: String): Boolean = when (filtro) {
    "Tutti i tipi" -> true
    "Altri" -> materiale.trim().uppercase() !in MATERIALI.filter { it != "ALTRO" }
    else -> materiale == filtro
}

fun passaFiltroMarca(marca: String, filtro: String): Boolean {
    val m = marca.trim().lowercase()
    return when (filtro) {
        "Tutte le marche" -> true
        "Altre" -> MARCHE_PRINCIPALI.none { m.startsWith(it.lowercase()) }
        else -> m.startsWith(filtro.lowercase())
    }
}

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

    /** Data di essiccazione come gg/mm/aaaa (il PC la salva come aaaa-mm-gg); vuota se mai essiccata. */
    val essiccazioneIt: String get() {
        val p = essiccazione.trim().take(10).split("-")
        return if (p.size == 3 && p.all { s -> s.isNotEmpty() && s.all { it.isDigit() } })
            "%02d/%02d/%04d".format(p[2].toInt(), p[1].toInt(), p[0].toInt()) else essiccazione.trim()
    }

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
    /** true se nel menu Marca e' scelta "Altra": la marca si scrive a mano nel campo sotto. */
    val marcaAltra: Boolean = false,
    /** Con [materialeAltro] e' il tipo scritto a mano (es. "PEEK"), altrimenti una voce di MATERIALI. */
    val materiale: String = "PLA",
    /** true se nel menu Materiale e' scelto "ALTRO": il tipo si scrive a mano nel campo sotto. */
    val materialeAltro: Boolean = false,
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

/**
 * Riconosce nel materiale letto da Gemini uno dei tipi dell'elenco (es. "PLA Silk" -> PLA, "PA6-CF" -> PA6).
 * null se non e' nessuno di quelli: allora si sceglie "ALTRO" e il tipo si scrive a mano.
 */
fun normalizzaMateriale(testo: String): String? {
    val t = testo.uppercase()
    fun c(r: String) = Regex(r).containsMatchIn(t)
    return when {
        "PCTG" in t -> "PCTG"
        "PETG" in t || "PET-G" in t -> "PETG"
        c("\\bPET\\b") -> "PET"
        "PLA" in t -> "PLA"
        "ASA" in t -> "ASA"
        "ABS" in t -> "ABS"
        "HIPS" in t -> "HIPS"
        c("\\bPVA\\b") -> "PVA"
        c("\\bPVB\\b") -> "PVB"
        c("\\bPA[- ]?6\\b") || c("\\bNYLON[- ]?6\\b") -> "PA6"
        c("\\bPA[- ]?12\\b") || c("\\bNYLON[- ]?12\\b") -> "PA12"
        "TPU" in t || "TPE" in t || "FLEX" in t -> "TPU"
        c("\\bPC\\b") || "POLYCARBONATE" in t || "POLICARBONATO" in t -> "PC"
        c("\\bPP\\b") || "POLYPROPYLENE" in t || "POLIPROPILENE" in t -> "PP"
        else -> null
    }
}
