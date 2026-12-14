package it.magazzino.filamenti

import android.app.Application
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Matrix
import android.net.Uri
import android.util.Base64
import androidx.exifinterface.media.ExifInterface
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import it.magazzino.filamenti.data.Archivio
import it.magazzino.filamenti.data.BobinaInviata
import it.magazzino.filamenti.data.ClientCloud
import it.magazzino.filamenti.data.ClientGemini
import it.magazzino.filamenti.data.Elenchi
import it.magazzino.filamenti.data.MARCHE_PREDEFINITE
import it.magazzino.filamenti.data.MATERIALI_PREDEFINITI
import it.magazzino.filamenti.data.Inventario
import it.magazzino.filamenti.data.MATERIALI
import it.magazzino.filamenti.data.ModuloBobina
import it.magazzino.filamenti.data.marcaInElenco
import it.magazzino.filamenti.data.materialeInElenco
import it.magazzino.filamenti.data.normalizzaMateriale
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.UUID
import kotlin.math.max

data class StatoApp(
    val inventario: Inventario? = null,
    val inviate: List<BobinaInviata> = emptyList(),
    val inAggiornamento: Boolean = false,
    val ultimoErrore: String? = null,
    val modulo: ModuloBobina = ModuloBobina(),
    val fotoAnteprima: Bitmap? = null,
    val inAnalisi: Boolean = false,
    val inInvio: Boolean = false,
    val notaGemini: String? = null,
    val messaggio: String? = null,
)

class AppViewModel(app: Application) : AndroidViewModel(app) {
    val archivio = Archivio(app)
    private val _stato = MutableStateFlow(StatoApp(inventario = inventarioSalvato(), inviate = archivio.inviate))
    val stato: StateFlow<StatoApp> = _stato.asStateFlow()
    private var fotoPerInvio: String? = null  // JPEG ridotto in base64, salvato su Drive insieme alla bobina
    private var numeroAuto = ""                // ultimo numero proposto in automatico

    init {
        it.magazzino.filamenti.data.Lingua.imposta(archivio.lingua)
        nuovoModulo()
        if (archivio.configurato) aggiorna()
    }

    fun messaggioMostrato() = _stato.update { it.copy(messaggio = null) }

    // ------------------------------------------------------------- inventario
    fun aggiorna() {
        if (_stato.value.inAggiornamento) return
        _stato.update { it.copy(inAggiornamento = true, ultimoErrore = null) }
        viewModelScope.launch {
            try {
                val r = withContext(Dispatchers.IO) {
                    ClientCloud(archivio.urlScript, archivio.codiceSegreto).chiama("leggi_inventario")
                }
                val inv = r.optJSONObject("inventario")
                if (inv != null) {
                    // modifiche fatte dal telefono che il PC non ha ancora registrato: restano visibili
                    r.optJSONObject("in_sospeso")?.let { applicaInSospeso(inv, it) }
                    archivio.inventarioJson = inv.toString()
                }
                withContext(Dispatchers.IO) { pulisciFotoLocali() }
                aggiornaInviate(r)
                _stato.update {
                    it.copy(inventario = inventarioSalvato(), inviate = archivio.inviate, inAggiornamento = false)
                }
                // numero ancora quello proposto in automatico: lo ricalcolo con l'inventario aggiornato
                val m = _stato.value.modulo
                if (m.numero.isBlank() || m.numero == numeroAuto) {
                    numeroAuto = numeroProposto().toString()
                    _stato.update { it.copy(modulo = m.copy(numero = numeroAuto)) }
                }
            } catch (e: Exception) {
                _stato.update { it.copy(inAggiornamento = false, ultimoErrore = e.message ?: e.toString()) }
            }
        }
    }

    /** Segna sulle bobine inviate il numero assegnato dal PC (esiti) e toglie quelle vecchie gia' importate. */
    private fun aggiornaInviate(r: JSONObject) {
        val esiti = r.optJSONArray("esiti")
        val assegnati = mutableMapOf<String, Int>()
        if (esiti != null) for (i in 0 until esiti.length()) {
            val e = esiti.getJSONObject(i)
            if (e.has("numero_assegnato") && !e.isNull("numero_assegnato"))
                assegnati[e.optString("id_telefono")] = e.optInt("numero_assegnato")
        }
        archivio.inviate = archivio.inviate.map { b ->
            assegnati[b.idTelefono]?.let { b.copy(numeroAssegnato = it) } ?: b
        }
    }

    /** Svuota il registro "Inviate dal telefono": restano solo quelle non ancora registrate dal PC. */
    fun cancellaLogInviate() {
        archivio.inviate = archivio.inviate.filter { it.numeroAssegnato == null }
        _stato.update { it.copy(inviate = archivio.inviate) }
    }

    /** Primo numero libero considerando anche le bobine inviate e non ancora importate dal PC. */
    fun numeroProposto(): Int {
        val s = _stato.value
        val occupati = (s.inventario?.bobine?.map { it.numero } ?: emptyList()).toMutableSet()
        s.inviate.filter { it.numeroAssegnato == null }.forEach { occupati.add(it.numeroProposto) }
        var n = 1
        while (n in occupati) n++
        return n
    }

    // ---------------------------------------------------------- nuova bobina
    fun nuovoModulo() {
        fotoPerInvio = null
        numeroAuto = numeroProposto().toString()
        _stato.update {
            it.copy(modulo = ModuloBobina(numero = numeroAuto), fotoAnteprima = null, notaGemini = null)
        }
    }

    fun modifica(nuovo: ModuloBobina) = _stato.update { it.copy(modulo = nuovo) }

    fun analizzaFoto(uri: Uri) {
        _stato.update { it.copy(inAnalisi = true, notaGemini = null) }
        viewModelScope.launch {
            try {
                val (anteprima, perGemini, perDrive) = withContext(Dispatchers.IO) { preparaFoto(uri) }
                fotoPerInvio = perDrive
                _stato.update { it.copy(fotoAnteprima = anteprima) }
                val dati = withContext(Dispatchers.IO) {
                    ClientGemini(archivio.chiaveGemini, archivio.modelloGemini).analizzaEtichetta(perGemini)
                }
                applicaGemini(dati)
            } catch (e: Exception) {
                _stato.update { it.copy(inAnalisi = false, notaGemini = "Analisi non riuscita: ${e.message}") }
            }
        }
    }

    private fun testo(o: JSONObject, k: String): String =
        if (o.isNull(k)) "" else o.optString(k, "").trim().let { if (it == "null") "" else it }

    private fun numero(o: JSONObject, k: String): String {
        if (o.isNull(k)) return ""
        val d = o.optDouble(k, Double.NaN)
        if (d.isNaN()) return Regex("[0-9]+([.,][0-9]+)?").find(o.optString(k))?.value?.replace(",", ".") ?: ""
        return if (d == Math.floor(d)) d.toLong().toString() else d.toString()
    }

    private fun applicaGemini(d: JSONObject) {
        val m = _stato.value.modulo
        // il tipo letto va prima cercato nel menu; se non c'e' si sceglie "ALTRO" e si scrive sotto (es. "PEEK")
        val matEsatto = testo(d, "materiale_esatto")
        val matLetto = testo(d, "materiale").let { if (it.equals("ALTRO", true)) "" else it }
        val matNoto = materialeInElenco(matLetto) ?: normalizzaMateriale("$matLetto $matEsatto")
        val matScritto = matLetto.ifBlank { matEsatto }
        val (materiale, materialeAltro) = when {
            matNoto != null -> matNoto to false
            matScritto.isNotBlank() -> matScritto.take(20).uppercase() to true
            else -> m.materiale to m.materialeAltro
        }
        val variante = if (matNoto != null && matEsatto.isNotBlank() && !matEsatto.equals(matNoto, true)) matEsatto else ""
        val hex = testo(d, "colore_hex").let { if (Regex("^#[0-9A-Fa-f]{6}$").matches(it)) it.uppercase() else m.coloreHex }
        val affidabile = d.optBoolean("affidabile", true)
        // la marca letta va prima cercata tra quelle del menu; se non c'e' si sceglie "Altra" e si scrive sotto
        val marcaLetta = testo(d, "marca")
        val marcaNota = marcaInElenco(marcaLetta)
        _stato.update {
            it.copy(
                inAnalisi = false,
                modulo = m.copy(
                    marca = when {
                        marcaLetta.isBlank() -> m.marca
                        marcaNota != null -> marcaNota
                        else -> marcaLetta.take(40)
                    },
                    marcaAltra = if (marcaLetta.isBlank()) m.marcaAltra else marcaNota == null,
                    materiale = materiale,
                    materialeAltro = materialeAltro,
                    variante = variante,
                    coloreNome = testo(d, "colore_nome").ifBlank { m.coloreNome },
                    coloreHex = hex,
                    pesoNetto = numero(d, "peso_netto_g").ifBlank { m.pesoNetto },
                    diametro = numero(d, "diametro_mm"),
                    temperature = testo(d, "temperature"),
                ),
                notaGemini = if (affidabile) "Dati letti da Gemini: controllali prima di inviare"
                else "Etichetta poco leggibile: Gemini ha dovuto indovinare, controlla bene i dati",
            )
        }
    }

    /** Anteprima, JPEG per Gemini (max 1600 px) e JPEG piccolo per Drive (max 800 px), ruotati secondo EXIF. */
    private fun preparaFoto(uri: Uri): Triple<Bitmap, String, String> {
        val cr = getApplication<Application>().contentResolver
        val opz = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        cr.openInputStream(uri).use { BitmapFactory.decodeStream(it, null, opz) }
        var campione = 1
        while (max(opz.outWidth, opz.outHeight) / (campione * 2) >= 1600) campione *= 2
        var bmp = cr.openInputStream(uri).use {
            BitmapFactory.decodeStream(it, null, BitmapFactory.Options().apply { inSampleSize = campione })
        } ?: throw ErroreFoto("Impossibile leggere la foto")
        val gradi = runCatching {
            cr.openInputStream(uri)!!.use {
                when (ExifInterface(it).getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL)) {
                    ExifInterface.ORIENTATION_ROTATE_90 -> 90f
                    ExifInterface.ORIENTATION_ROTATE_180 -> 180f
                    ExifInterface.ORIENTATION_ROTATE_270 -> 270f
                    else -> 0f
                }
            }
        }.getOrDefault(0f)
        if (gradi != 0f) bmp = Bitmap.createBitmap(bmp, 0, 0, bmp.width, bmp.height, Matrix().apply { postRotate(gradi) }, true)
        bmp = scala(bmp, 1600)
        val piccola = scala(bmp, 800)
        return Triple(bmp, base64(bmp, 85), base64(piccola, 70))
    }

    private fun scala(b: Bitmap, lato: Int): Bitmap {
        val m = max(b.width, b.height)
        if (m <= lato) return b
        val f = lato.toFloat() / m
        return Bitmap.createScaledBitmap(b, (b.width * f).toInt(), (b.height * f).toInt(), true)
    }

    private fun base64(b: Bitmap, qualita: Int): String {
        val out = ByteArrayOutputStream()
        b.compress(Bitmap.CompressFormat.JPEG, qualita, out)
        return Base64.encodeToString(out.toByteArray(), Base64.NO_WRAP)
    }

    fun invia() {
        val m0 = _stato.value.modulo
        // con "Altra" vale cio' che e' scritto a mano ("esun" scritto a mano diventa comunque "eSUN")
        val m = m0.copy(
            marca = m0.marca.trim().let { marcaInElenco(it) ?: it }.take(40),
            // "pa-12" scritto a mano diventa "PA12"; un tipo non in elenco resta com'e'
            materiale = if (!m0.materialeAltro) m0.materiale
            else m0.materiale.trim().take(20).uppercase().let { t ->
                if (t.isBlank() || t.equals("ALTRO", true)) "ALTRO" else materialeInElenco(t) ?: t
            },
        )
        val num = m.numero.toIntOrNull()
        if (num == null || num < 1) { _stato.update { it.copy(messaggio = "Numero bobina non valido") }; return }
        if (m.marca.isBlank() && m.coloreNome.isBlank()) {
            _stato.update { it.copy(messaggio = "Inserisci almeno marca o colore") }; return
        }
        _stato.update { it.copy(inInvio = true) }
        val id = UUID.randomUUID().toString().replace("-", "").take(20)
        val colore = listOf(m.coloreNome, m.variante).filter { it.isNotBlank() }.joinToString(" ")
        val bobina = JSONObject()
            .put("id_telefono", id).put("numero_proposto", num)
            .put("marca", m.marca).put("materiale", m.materiale).put("colore_nome", colore)
            .put("colore_hex", m.coloreHex)
            .put("peso_netto_iniziale_g", m.pesoNetto.replace(",", ".").toDoubleOrNull() ?: 1000.0)
            .put("peso_tara_g", m.tara.replace(",", ".").toDoubleOrNull() ?: 200.0)
            .put("peso_lordo_g", m.pesoLordo.replace(",", ".").toDoubleOrNull() ?: JSONObject.NULL)
            .put("costo_eur", m.costo.replace(",", ".").toDoubleOrNull() ?: 0.0)
            .put("diametro_mm", m.diametro).put("temperature", m.temperature)
            .put("note", m.note.trim())
        val dati = JSONObject().put("bobina", bobina)
        fotoPerInvio?.let { dati.put("foto_jpeg_base64", it) }
        viewModelScope.launch {
            try {
                withContext(Dispatchers.IO) {
                    ClientCloud(archivio.urlScript, archivio.codiceSegreto).chiama("nuova_bobina", dati)
                }
                val descr = listOf(m.marca, m.materiale, colore).filter { it.isNotBlank() }.joinToString(" ")
                val ora = SimpleDateFormat("dd/MM HH:mm", Locale.ITALY).format(Date())
                archivio.inviate = archivio.inviate + BobinaInviata(id, num, descr, ora)
                _stato.update {
                    it.copy(inInvio = false, inviate = archivio.inviate,
                        messaggio = "Bobina #%02d inviata: il PC la importera' al prossimo controllo (entro 1 minuto)".format(num))
                }
                nuovoModulo()
            } catch (e: Exception) {
                _stato.update { it.copy(inInvio = false, messaggio = "Invio non riuscito: ${e.message}") }
            }
        }
    }

    // ------------------------------------------------------------ note e foto
    private val cartellaFoto get() = File(getApplication<Application>().filesDir, "foto_bobine")

    /** Foto della bobina: copia locale se gia' scaricata, altrimenti da Google Drive. null = nessuna foto. */
    suspend fun leggiFoto(nome: String): Bitmap? = withContext(Dispatchers.IO) {
        if (!Regex("^[A-Za-z0-9_-]{1,80}\\.jpg$").matches(nome)) return@withContext null
        val file = File(cartellaFoto, nome)
        if (!file.exists()) {
            val r = ClientCloud(archivio.urlScript, archivio.codiceSegreto)
                .chiama("leggi_foto", JSONObject().put("nome", nome))
            if (!r.optBoolean("trovata")) return@withContext null
            cartellaFoto.mkdirs()
            val tmp = File(cartellaFoto, "$nome.tmp")
            tmp.writeBytes(Base64.decode(r.optString("foto_jpeg_base64"), Base64.DEFAULT))
            tmp.renameTo(file)
        }
        BitmapFactory.decodeFile(file.path)
    }

    /** Cancella dal telefono le foto delle bobine che non sono piu' in magazzino (esaurite).
     *  Le foto appena caricate (ultime 24 ore) restano: il PC potrebbe non averle ancora registrate. */
    private fun pulisciFotoLocali() {
        val usate = archivio.inventario()?.bobine?.map { it.foto }?.toSet() ?: return
        val limite = System.currentTimeMillis() - 24L * 3600 * 1000
        cartellaFoto.listFiles()?.forEach { if (it.name !in usate && it.lastModified() < limite) it.delete() }
    }

    /** Aggiorna un campo di una bobina nell'inventario salvato sul telefono, in attesa che il PC lo ripubblichi. */
    private fun aggiornaCampoInventario(bobinaId: Long, campo: String, valore: String) = modificaInventario { inv ->
        trovaBobina(inv, bobinaId)?.put(campo, valore)
    }

    private fun modificaInventario(modifica: (JSONObject) -> Unit) {
        runCatching {
            val inv = JSONObject(archivio.inventarioJson ?: return@runCatching)
            modifica(inv)
            archivio.inventarioJson = inv.toString()
        }
        _stato.update { it.copy(inventario = inventarioSalvato()) }
    }

    /** Bobine in magazzino che nel filtro finiscono in "Altre"/"Altri" se si toglie [voce] dall'elenco. */
    fun bobineConVoce(elenco: String, voce: String): Int {
        val bobine = _stato.value.inventario?.bobine ?: return 0
        return if (elenco == "marche") bobine.count { it.marca.trim().lowercase().startsWith(voce.trim().lowercase()) }
        else bobine.count { it.materiale.trim().equals(voce.trim(), ignoreCase = true) }
    }

    /** Inventario salvato sul telefono; aggiorna anche gli elenchi di marche e tipi dei menu. */
    private fun inventarioSalvato(): Inventario? = archivio.inventario().also { Elenchi.imposta(it) }

    private fun trovaBobina(inv: JSONObject, id: Long): JSONObject? {
        val arr = inv.optJSONArray("bobine") ?: return null
        for (i in 0 until arr.length()) if (arr.getJSONObject(i).optLong("id") == id) return arr.getJSONObject(i)
        return null
    }

    /** Applica all'inventario note, cambi foto e operazioni del telefono non ancora registrati dal PC. */
    private fun applicaInSospeso(inv: JSONObject, sosp: JSONObject) {
        sosp.optJSONArray("note")?.let { a ->
            for (i in 0 until a.length()) a.getJSONObject(i).let { trovaBobina(inv, it.optLong("bobina_id"))?.put("note", it.optString("note")) }
        }
        sosp.optJSONArray("cambi_foto")?.let { a ->
            for (i in 0 until a.length()) a.getJSONObject(i).let { trovaBobina(inv, it.optLong("bobina_id"))?.put("foto", it.optString("foto")) }
        }
        sosp.optJSONArray("operazioni")?.let { a ->
            (0 until a.length()).map { a.getJSONObject(it) }.sortedBy { it.optString("data") }.forEach { applicaOperazione(inv, it) }
        }
    }

    private fun applicaOperazione(inv: JSONObject, op: JSONObject) {
        val id = op.optLong("bobina_id")
        when (op.optString("tipo")) {
            "elimina" -> {
                val arr = inv.optJSONArray("bobine") ?: return
                for (i in arr.length() - 1 downTo 0) if (arr.getJSONObject(i).optLong("id") == id) arr.remove(i)
            }
            "ricalibra" -> trovaBobina(inv, id)?.let { b ->
                val lordo = op.optDouble("peso_lordo_g", Double.NaN)
                if (!lordo.isNaN()) b.put("peso_residuo_g", max(0.0, lordo - b.optDouble("peso_tara_g", 0.0)))
            }
            "essiccata" -> trovaBobina(inv, id)?.put("ultima_essiccazione", op.optString("giorno"))
            "elenco_aggiungi", "elenco_elimina" -> {
                val nome = op.optString("elenco")
                if (nome != "marche" && nome != "materiali") return
                val voce = op.optString("voce")
                fun norm(x: String) = x.lowercase().filter { it.isLetterOrDigit() }
                // inventario di un programma PC che non manda ancora gli elenchi: si parte dai predefiniti
                val prima = inv.optJSONArray(nome)?.let { a -> (0 until a.length()).map { a.optString(it) } }
                    ?: if (nome == "marche") MARCHE_PREDEFINITE else MATERIALI_PREDEFINITI
                val dopo = if (op.optString("tipo") == "elenco_aggiungi") {
                    if (prima.any { norm(it) == norm(voce) }) prima else prima + voce
                } else prima.filter { norm(it) != norm(voce) }.ifEmpty { prima }
                inv.put(nome, org.json.JSONArray(dopo))
            }
        }
    }

    /**
     * Aggiunge o toglie una marca (elenco = "marche") o un tipo ("materiali") dai menu. La modifica si vede
     * subito sul telefono; il PC la registra al prossimo controllo e la ripubblica per tutti.
     * La modifica vale SUBITO sul telefono (senza aspettare Google Drive, che puo' metterci qualche
     * secondo); l'invio al PC avviene in sottofondo e, se non riesce, la modifica viene annullata e
     * [onErrore] riceve il motivo.
     * Restituisce (testo da mostrare, true se fatta) da mostrare nella finestra dell'elenco: un messaggio
     * in fondo allo schermo resterebbe nascosto dietro la finestra.
     */
    fun modificaElenco(elenco: String, voce: String, aggiungi: Boolean, onErrore: (String) -> Unit): Pair<String, Boolean> {
        val v = if (aggiungi) Elenchi.pulisci(elenco, voce) else voce
        if (aggiungi) Elenchi.erroreNuovaVoce(elenco, v)?.let { return it to false }
        else if ((if (elenco == "marche") Elenchi.marche else Elenchi.materiali).size <= 1)
            return "L'elenco deve contenere almeno una voce" to false
        val adesso = Date()
        // lo script su Drive accetta solo operazioni con un bobina_id: per gli elenchi il valore non conta
        val op = JSONObject()
            .put("id", SimpleDateFormat("yyyyMMddHHmmss", Locale.US).format(adesso) + "_" + UUID.randomUUID().toString().replace("-", "").take(10))
            .put("tipo", if (aggiungi) "elenco_aggiungi" else "elenco_elimina").put("bobina_id", 1)
            .put("elenco", elenco).put("voce", v)
            .put("data", SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss.SSS", Locale.US).format(adesso))
        if (archivio.inventarioJson == null) archivio.inventarioJson = JSONObject().put("bobine", org.json.JSONArray()).toString()
        modificaInventario { applicaOperazione(it, op) }
        viewModelScope.launch {
            try {
                withContext(Dispatchers.IO) {
                    ClientCloud(archivio.urlScript, archivio.codiceSegreto).chiama("operazione", JSONObject().put("operazione", op))
                }
            } catch (e: Exception) {
                // non arrivata al PC: si torna come prima
                val inversa = JSONObject(op.toString()).put("tipo", if (aggiungi) "elenco_elimina" else "elenco_aggiungi")
                modificaInventario { applicaOperazione(it, inversa) }
                onErrore("Modifica non inviata: ${e.message ?: e}")
            }
        }
        return (if (elenco == "marche") "Marca \"$v\" " + (if (aggiungi) "aggiunta all'elenco" else "tolta dall'elenco")
        else "Tipo \"$v\" " + (if (aggiungi) "aggiunto all'elenco" else "tolto dall'elenco")) to true
    }

    /** Elimina, ricalibra o segna come essiccata una bobina: la modifica si vede subito sul telefono
     *  e il PC la registra al prossimo controllo (entro un minuto). */
    fun operazione(b: it.magazzino.filamenti.data.Bobina, tipo: String, pesoLordo: Double? = null) {
        val adesso = Date()
        val op = JSONObject()
            .put("id", SimpleDateFormat("yyyyMMddHHmmss", Locale.US).format(adesso) + "_" + UUID.randomUUID().toString().replace("-", "").take(10))
            .put("tipo", tipo).put("bobina_id", b.id)
            .put("data", SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss.SSS", Locale.US).format(adesso))
        when (tipo) {
            "ricalibra" -> op.put("peso_lordo_g", pesoLordo ?: return)
            "essiccata" -> op.put("giorno", SimpleDateFormat("yyyy-MM-dd", Locale.US).format(adesso))
        }
        viewModelScope.launch {
            try {
                withContext(Dispatchers.IO) {
                    ClientCloud(archivio.urlScript, archivio.codiceSegreto).chiama("operazione", JSONObject().put("operazione", op))
                }
                modificaInventario { applicaOperazione(it, op) }
                if (tipo == "elimina" && b.foto.isNotBlank()) withContext(Dispatchers.IO) { File(cartellaFoto, b.foto).delete() }
                val num = "#%02d".format(b.numero)
                val msg = when (tipo) {
                    "elimina" -> "Bobina $num eliminata: il PC la cancella entro un minuto"
                    "ricalibra" -> "Bobina $num ricalibrata: il PC la registra entro un minuto"
                    else -> "Bobina $num segnata come essiccata oggi"
                }
                _stato.update { it.copy(messaggio = msg) }
            } catch (e: Exception) {
                val m = e.message ?: e.toString()
                _stato.update { it.copy(messaggio = if ("Azione sconosciuta" in m)
                    "Aggiorna lo script su Google Drive (Gestisci deployment → Nuova versione)" else "Modifica non inviata: $m") }
            }
        }
    }

    /** Sostituisce (uri) o toglie (null) la foto di una bobina gia' registrata. Il PC cancella la vecchia. */
    suspend fun impostaFoto(bobinaId: Long, uri: Uri?) {
        val nome = withContext(Dispatchers.IO) {
            val perDrive = uri?.let { preparaFoto(it).third }
            val dati = JSONObject().put("bobina_id", bobinaId)
            perDrive?.let { dati.put("foto_jpeg_base64", it) }
            val r = ClientCloud(archivio.urlScript, archivio.codiceSegreto).chiama("imposta_foto", dati)
            val nome = r.optString("foto")
            if (nome.isNotBlank() && perDrive != null) {
                cartellaFoto.mkdirs()
                File(cartellaFoto, nome).writeBytes(Base64.decode(perDrive, Base64.DEFAULT))
            }
            nome
        }
        aggiornaCampoInventario(bobinaId, "foto", nome)
        _stato.update { it.copy(messaggio = if (uri != null) "Foto aggiornata: il PC la registra entro un minuto"
            else "Foto tolta: il PC la cancella entro un minuto") }
    }

    /** Invia la nota al PC (che la registra entro un minuto) e la mostra subito sul telefono. */
    fun salvaNota(bobinaId: Long, testo: String) {
        val nota = testo.trim().take(2000)
        viewModelScope.launch {
            try {
                withContext(Dispatchers.IO) {
                    ClientCloud(archivio.urlScript, archivio.codiceSegreto)
                        .chiama("salva_nota", JSONObject().put("bobina_id", bobinaId).put("note", nota))
                }
                aggiornaCampoInventario(bobinaId, "note", nota)
                _stato.update { it.copy(messaggio = "Nota inviata: il PC la registra entro un minuto") }
            } catch (e: Exception) {
                val msg = e.message ?: e.toString()
                _stato.update { it.copy(messaggio = if ("Azione sconosciuta" in msg)
                    "Aggiorna lo script su Google Drive per usare le note" else "Nota non inviata: $msg") }
            }
        }
    }

    // ------------------------------------------------------------ impostazioni
    fun salvaImpostazioni(url: String, codice: String, chiave: String, modello: String) {
        archivio.urlScript = url
        archivio.codiceSegreto = codice
        archivio.chiaveGemini = chiave
        archivio.modelloGemini = modello
        _stato.update { it.copy(messaggio = "Impostazioni salvate") }
        aggiorna()
    }

    fun provaConnessione() {
        viewModelScope.launch {
            val msg = try {
                withContext(Dispatchers.IO) { ClientCloud(archivio.urlScript, archivio.codiceSegreto).chiama("ping") }
                "Connessione a Google Drive OK"
            } catch (e: Exception) {
                "Connessione non riuscita: ${e.message}"
            }
            _stato.update { it.copy(messaggio = msg) }
        }
    }
}

class ErroreFoto(msg: String) : Exception(msg)
