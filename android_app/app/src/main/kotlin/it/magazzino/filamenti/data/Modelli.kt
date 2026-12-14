package it.magazzino.filamenti.data

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import org.json.JSONArray
import org.json.JSONObject

/** Tipi di filamento predefiniti (uguali a quelli del PC), senza "ALTRO". */
val MATERIALI_PREDEFINITI = listOf("PLA", "PETG", "PCTG", "PET", "ABS", "ASA", "HIPS", "TPU", "PA6", "PA12", "PC", "PP",
    "PVA", "PVB")

/** Marche predefinite, le piu' diffuse (uguali a quelle del PC). */
val MARCHE_PREDEFINITE = listOf(
    "Prusament", "Bambu Lab", "eSUN", "Polymaker", "Elegoo", "Sunlu", "Creality", "Anycubic",
    "Eryone", "Overture", "Jayo", "Kingroon", "Geeetech", "Fiberlogy", "Extrudr", "ColorFabb",
    "Fillamentum", "Spectrum", "Formfutura", "3DJake", "Das Filament", "Sovol", "R3D",
)

/**
 * Elenchi di marche e tipi in uso: arrivano dal PC con l'inventario (si modificano dalle Impostazioni,
 * sul PC o sul telefono). Finche' il PC non li ha pubblicati valgono quelli predefiniti.
 */
object Elenchi {
    var marche by mutableStateOf(MARCHE_PREDEFINITE)
    var materiali by mutableStateOf(MATERIALI_PREDEFINITI)

    fun imposta(inv: Inventario?) {
        marche = inv?.marche?.takeIf { it.isNotEmpty() } ?: MARCHE_PREDEFINITE
        // tipi sempre in maiuscolo, come sul PC
        materiali = inv?.materiali?.map { it.uppercase() }?.distinct()?.takeIf { it.isNotEmpty() } ?: MATERIALI_PREDEFINITI
    }

    /** Lunghezza massima di una voce, come sul PC. */
    fun lunghezzaMax(elenco: String) = if (elenco == "marche") 40 else 20

    /** Voce pronta da salvare: spazi in piu' tolti, lunghezza massima, tipi in maiuscolo ("peek" -> "PEEK"). */
    fun pulisci(elenco: String, voce: String) = voce.trim().split(Regex("\\s+")).joinToString(" ").take(lunghezzaMax(elenco))
        .let { if (elenco == "materiali") it.uppercase() else it }

    /** Motivo per cui [voce] non si puo' aggiungere (come aggiungi_voce_elenco() del PC), oppure null. */
    fun erroreNuovaVoce(elenco: String, voce: String): String? {
        val v = pulisci(elenco, voce)
        val voci = if (elenco == "marche") marche else materiali
        return when {
            norm(v).isEmpty() -> "Scrivi il nome da aggiungere"
            v.lowercase() in VOCI_RISERVATE -> "\"$v\" non si può usare come nome"
            voci.any { norm(it) == norm(v) } -> "\"$v\" è già nell'elenco"
            else -> null
        }
    }

    private val VOCI_RISERVATE = setOf("altra", "altre", "altro", "altri", "tutte le marche", "tutti i tipi", "tutti")
}

private fun norm(x: String) = x.lowercase().filter { it.isLetterOrDigit() }

/** Voci del menu Materiale: i tipi dell'elenco e, in fondo, "ALTRO" (apre il campo per scriverlo a mano). */
val MATERIALI: List<String> get() = Elenchi.materiali + "ALTRO"

/** Marche dell'elenco in ordine alfabetico (menu Marca e filtro). */
val MARCHE_PRINCIPALI: List<String> get() = Elenchi.marche.sortedBy { it.lowercase() }

/** Il tipo dell'elenco che corrisponde a [testo] ("pa-12" -> "PA12"), oppure null. Uguale a materiale_in_elenco() del PC. */
fun materialeInElenco(testo: String): String? {
    val t = norm(testo)
    if (t.isEmpty() || t == "altro") return null
    return Elenchi.materiali.firstOrNull { norm(it) == t }
}

/** Voce del menu Marca che apre il campo per scrivere a mano una marca non in elenco. */
const val ALTRA_MARCA = "Altra"

/**
 * La marca dell'elenco che corrisponde a [testo] (senza badare a maiuscole, spazi e trattini:
 * "ESun" -> "eSUN", "BambuLab" -> "Bambu Lab"), oppure null se non e' tra quelle selezionabili.
 * Uguale a marca_in_elenco() del PC.
 */
fun marcaInElenco(testo: String): String? {
    val t = norm(testo)
    if (t.isEmpty()) return null
    val marche = MARCHE_PRINCIPALI
    marche.firstOrNull { t == norm(it) }?.let { return it }
    // "Sunlu PLA+" -> "Sunlu": vince la marca piu' lunga che fa da inizio
    return marche.filter { norm(it).isNotEmpty() && t.startsWith(norm(it)) }.maxByOrNull { norm(it).length }
}

/** Filtri come sul PC: "Tutti i tipi"/"Altri" per il materiale, "Tutte le marche"/"Altre" per la marca. */
fun passaFiltroMateriale(materiale: String, filtro: String): Boolean = when (filtro) {
    "Tutti i tipi" -> true
    "Altri" -> materiale.trim().uppercase() !in Elenchi.materiali.map { it.uppercase() }
    else -> materiale.trim().equals(filtro, ignoreCase = true)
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

data class Inventario(
    val bobine: List<Bobina>, val numeriLiberi: List<Int>, val aggiornato: String,
    /** Elenchi dei menu pubblicati dal PC (null con un programma PC che non li manda ancora). */
    val marche: List<String>? = null, val materiali: List<String>? = null,
) {
    companion object {
        fun daJson(o: JSONObject?): Inventario? {
            if (o == null) return null
            val arr = o.optJSONArray("bobine") ?: JSONArray()
            val bobine = (0 until arr.length()).map { Bobina.daJson(arr.getJSONObject(it)) }.sortedBy { it.numero }
            val lib = o.optJSONArray("numeri_liberi") ?: JSONArray()
            fun elenco(k: String) = o.optJSONArray(k)?.let { a ->
                (0 until a.length()).map { a.optString(it).trim() }.filter { it.isNotEmpty() && !it.equals("ALTRO", true) }
            }
            return Inventario(bobine, (0 until lib.length()).map { lib.getInt(it) }, o.optString("aggiornato"),
                elenco("marche"), elenco("materiali"))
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
 * Vale anche per i tipi aggiunti dall'utente. null se non e' nessuno di quelli: allora si sceglie
 * "ALTRO" e il tipo si scrive a mano.
 */
fun normalizzaMateriale(testo: String): String? {
    val t = testo.uppercase()
    fun c(r: String) = Regex(r).containsMatchIn(t)
    val noto = when {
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
    // solo se il tipo e' ancora nell'elenco (l'utente puo' averlo tolto)
    noto?.let { materialeInElenco(it) }?.let { return it }
    // tipi aggiunti dall'utente (es. "PEEK" in "PEEK-CF"): il nome piu' lungo che compare come parola
    return Elenchi.materiali.sortedByDescending { it.length }.firstOrNull { m ->
        Regex("(^|[^A-Z0-9])" + Regex.escape(m.uppercase()) + "($|[^A-Z0-9])").containsMatchIn(t)
    }
}
