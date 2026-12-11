package it.magazzino.filamenti.ui

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExposedDropdownMenuAnchorType
import androidx.compose.material3.ExposedDropdownMenuBox
import androidx.compose.material3.ExposedDropdownMenuDefaults
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.material3.AlertDialog
import kotlinx.coroutines.launch
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import android.graphics.Bitmap
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.core.content.FileProvider
import androidx.lifecycle.viewmodel.compose.viewModel
import it.magazzino.filamenti.AppViewModel
import it.magazzino.filamenti.data.Bobina
import it.magazzino.filamenti.data.MATERIALI
import it.magazzino.filamenti.data.ModuloBobina
import it.magazzino.filamenti.ui.theme.Arancione
import it.magazzino.filamenti.ui.theme.Card2
import it.magazzino.filamenti.ui.theme.Rosso
import it.magazzino.filamenti.ui.theme.TestoSecondario
import it.magazzino.filamenti.ui.theme.Verde
import java.io.File

private fun colore(hex: String): Color =
    runCatching { Color(android.graphics.Color.parseColor(hex)) }.getOrDefault(Arancione)

@Composable
fun AppMagazzino(vm: AppViewModel = viewModel()) {
    val stato by vm.stato.collectAsState()
    var scheda by rememberSaveable { mutableIntStateOf(if (vm.archivio.configurato) 0 else 2) }
    val snackbar = remember { SnackbarHostState() }
    LaunchedEffect(stato.messaggio) {
        stato.messaggio?.let { snackbar.showSnackbar(it); vm.messaggioMostrato() }
    }
    Scaffold(
        snackbarHost = { SnackbarHost(snackbar) },
        bottomBar = {
            NavigationBar {
                listOf("📦" to "Magazzino", "📷" to "Nuova bobina", "⚙" to "Impostazioni").forEachIndexed { i, (ic, nome) ->
                    NavigationBarItem(selected = scheda == i, onClick = { scheda = i },
                        icon = { Text(ic, fontSize = 20.sp) }, label = { Text(nome) })
                }
            }
        },
    ) { pad ->
        Box(Modifier.padding(pad).fillMaxSize()) {
            when (scheda) {
                0 -> SchermataMagazzino(vm)
                1 -> SchermataNuovaBobina(vm)
                else -> SchermataImpostazioni(vm)
            }
        }
    }
}

// ============================================================================ Magazzino
@Composable
fun SchermataMagazzino(vm: AppViewModel) {
    val stato by vm.stato.collectAsState()
    var cerca by rememberSaveable { mutableStateOf("") }
    var filtro by rememberSaveable { mutableStateOf("Tutti") }
    var dettagliId by rememberSaveable { mutableStateOf<Long?>(null) }
    val inv = stato.inventario
    inv?.bobine?.firstOrNull { it.id == dettagliId }?.let { b ->
        DialogDettagli(vm, b, onChiudi = { dettagliId = null })
    }
    val bobine = (inv?.bobine ?: emptyList()).filter { b ->
        (filtro == "Tutti" || b.materiale == filtro) &&
            (cerca.isBlank() || b.descrizione.contains(cerca, true) || b.numero.toString() == cerca.trim().trimStart('#', '0'))
    }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Magazzino Filamenti", fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Arancione)
                    val tot = (inv?.bobine ?: emptyList()).sumOf { it.residuo } / 1000.0
                    Text(
                        if (inv == null) "Nessun elenco ricevuto dal PC"
                        else "${inv.bobine.size} bobine — %.2f kg — aggiornato %s".format(tot, inv.aggiornato.replace("T", " ").take(16)),
                        color = TestoSecondario, fontSize = 13.sp,
                    )
                }
                if (stato.inAggiornamento) CircularProgressIndicator(Modifier.size(28.dp))
                else TextButton(onClick = { vm.aggiorna() }) { Text("⟳ Aggiorna") }
            }
            stato.ultimoErrore?.let { Text(it, color = Color(0xFFE57373), fontSize = 13.sp) }
        }
        val inAttesa = stato.inviate.filter { it.numeroAssegnato == null }
        val recenti = stato.inviate.filter { it.numeroAssegnato != null }.takeLast(3)
        if (inAttesa.isNotEmpty() || recenti.isNotEmpty()) item {
            Card(colors = CardDefaults.cardColors(containerColor = Card2)) {
                Column(Modifier.padding(12.dp)) {
                    Text("Inviate dal telefono", fontWeight = FontWeight.Bold)
                    inAttesa.forEach { Text("⏳ #%02d %s — in attesa del PC".format(it.numeroProposto, it.descrizione), fontSize = 13.sp) }
                    recenti.forEach {
                        val cambiato = it.numeroAssegnato != it.numeroProposto
                        Text("✅ %s → #%02d%s".format(it.descrizione, it.numeroAssegnato,
                            if (cambiato) " (numero cambiato: scrivi #%02d sulla flangia)".format(it.numeroAssegnato) else ""),
                            fontSize = 13.sp, color = if (cambiato) Color(0xFFFFB74D) else Color.Unspecified)
                    }
                }
            }
        }
        item {
            OutlinedTextField(cerca, { cerca = it }, Modifier.fillMaxWidth(), singleLine = true,
                label = { Text("Cerca marca, colore, numero") })
            Row(Modifier.fillMaxWidth().padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                (listOf("Tutti") + MATERIALI.take(4)).forEach { m ->
                    val sel = filtro == m
                    Text(m, Modifier.clip(RoundedCornerShape(16.dp)).background(if (sel) Arancione else Card2)
                        .clickable { filtro = m }.padding(horizontal = 10.dp, vertical = 6.dp), fontSize = 13.sp)
                }
                Text("…", Modifier.clip(RoundedCornerShape(16.dp)).background(if (filtro in MATERIALI.drop(4)) Arancione else Card2)
                    .clickable { filtro = MATERIALI.drop(4).let { l -> l[(l.indexOf(filtro) + 1) % l.size] } }
                    .padding(horizontal = 10.dp, vertical = 6.dp), fontSize = 13.sp)
            }
            if (filtro in MATERIALI.drop(4)) Text("Filtro: $filtro (tocca … per cambiare)", color = TestoSecondario, fontSize = 12.sp)
        }
        items(bobine, key = { it.id }) { b -> CardBobina(b, onDettagli = { dettagliId = b.id }) }
        if (inv != null && bobine.isEmpty()) item { Text("Nessuna bobina trovata.", color = TestoSecondario) }
    }
}

@Composable
private fun CardBobina(b: Bobina, onDettagli: () -> Unit) {
    Card(Modifier.clickable { onDettagli() }, colors = CardDefaults.cardColors(containerColor = MaterialTheme_card())) {
        Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.size(48.dp).clip(CircleShape).background(colore(b.coloreHex))
                .border(2.dp, Color(0x55FFFFFF), CircleShape), contentAlignment = Alignment.Center) {
                Text("%02d".format(b.numero), fontWeight = FontWeight.Bold, fontSize = 16.sp,
                    color = if (colore(b.coloreHex).let { it.red * 0.3f + it.green * 0.59f + it.blue * 0.11f } > 0.6f) Color.Black else Color.White)
            }
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text("#%02d  %s".format(b.numero, b.descrizione), fontWeight = FontWeight.Bold)
                val frazione = if (b.nettoIniziale > 0) (b.residuo / b.nettoIniziale).coerceIn(0.0, 1.0) else 0.0
                LinearProgressIndicator(progress = { frazione.toFloat() }, Modifier.fillMaxWidth().padding(vertical = 4.dp),
                    color = if (frazione < 0.15) Rosso else Arancione)
                val extra = buildList {
                    if (b.montataSu.isNotBlank()) add("montata su ${b.montataSu}")
                    if (b.essiccazione.isNotBlank()) add("essiccata ${b.essiccazione}")
                }.joinToString(" · ")
                if (extra.isNotBlank()) Text(extra, color = TestoSecondario, fontSize = 12.sp)
                if (b.note.isNotBlank()) Text("📝 " + b.note.replace("\n", " "), color = Color(0xFFBBBBBB),
                    fontSize = 12.sp, maxLines = 1, overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis)
            }
            Spacer(Modifier.width(8.dp))
            Column(horizontalAlignment = Alignment.End) {
                Text("%.0f g".format(b.residuo), fontWeight = FontWeight.Bold, fontSize = 18.sp, color = Arancione)
                Text("lordo %.0f g".format(b.residuo + b.tara), color = TestoSecondario, fontSize = 11.sp)
                TextButton(onClick = onDettagli, contentPadding = PaddingValues(horizontal = 6.dp, vertical = 0.dp)) {
                    Text((if (b.foto.isNotBlank()) "📷 " else "") + "Dettagli", fontSize = 12.sp)
                }
            }
        }
    }
}

@Composable
private fun MaterialTheme_card() = androidx.compose.material3.MaterialTheme.colorScheme.surfaceVariant

private sealed interface StatoFoto {
    data object Caricamento : StatoFoto
    data object Assente : StatoFoto
    data class Pronta(val bitmap: Bitmap) : StatoFoto
    data class Errore(val messaggio: String) : StatoFoto
}

private fun messaggioCloud(e: Exception): String {
    val m = e.message ?: e.toString()
    return if ("Azione sconosciuta" in m)
        "Lo script su Google Drive è ancora la versione vecchia: aggiornalo (Gestisci deployment → matita → Nuova versione)."
    else m
}

/** Dettagli di una bobina: foto scattata col telefono e note (sincronizzate col PC). */
@Composable
private fun DialogDettagli(vm: AppViewModel, b: Bobina, onChiudi: () -> Unit) {
    var note by rememberSaveable(b.id) { mutableStateOf(b.note) }
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var inInvioFoto by remember { mutableStateOf(false) }
    var erroreFoto by remember { mutableStateOf<String?>(null) }
    var confermaTogli by remember { mutableStateOf(false) }
    fun cambiaFoto(uri: Uri?) {
        inInvioFoto = true; erroreFoto = null
        scope.launch {
            try { vm.impostaFoto(b.id, uri) } catch (e: Exception) { erroreFoto = messaggioCloud(e) }
            inInvioFoto = false
        }
    }
    var uriScatto by remember { mutableStateOf<Uri?>(null) }
    val scatta = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        if (ok) uriScatto?.let { cambiaFoto(it) }
    }
    val galleria = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        uri?.let { cambiaFoto(it) }
    }
    if (confermaTogli) AlertDialog(
        onDismissRequest = { confermaTogli = false },
        title = { Text("Togliere la foto?") },
        text = { Text("La foto viene cancellata anche dal PC e da Google Drive.") },
        confirmButton = { TextButton(onClick = { confermaTogli = false; cambiaFoto(null) }) { Text("Togli") } },
        dismissButton = { TextButton(onClick = { confermaTogli = false }) { Text("Annulla") } },
    )
    val foto by produceState<StatoFoto>(StatoFoto.Caricamento, b.foto) {
        value = if (b.foto.isBlank()) StatoFoto.Assente else try {
            vm.leggiFoto(b.foto)?.let { StatoFoto.Pronta(it) } ?: StatoFoto.Assente
        } catch (e: Exception) {
            StatoFoto.Errore(messaggioCloud(e))
        }
    }
    Dialog(onDismissRequest = onChiudi, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Card(Modifier.fillMaxWidth(0.94f).padding(vertical = 24.dp),
            colors = CardDefaults.cardColors(containerColor = androidx.compose.material3.MaterialTheme.colorScheme.surface)) {
            Column(Modifier.verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(22.dp).clip(CircleShape).background(colore(b.coloreHex)).border(1.dp, Color.Gray, CircleShape))
                    Spacer(Modifier.width(10.dp))
                    Text("#%02d  %s".format(b.numero, b.descrizione), fontSize = 19.sp, fontWeight = FontWeight.Bold, color = Arancione)
                }
                Text("Residuo %.0f g · tara %.0f g · essiccata: %s".format(b.residuo, b.tara, b.essiccazione.ifBlank { "mai" }),
                    color = TestoSecondario, fontSize = 13.sp)
                Text("Foto", fontWeight = FontWeight.Bold)
                Box(Modifier.fillMaxWidth().heightIn(min = 120.dp).clip(RoundedCornerShape(10.dp)).background(Card2),
                    contentAlignment = Alignment.Center) {
                    when (val f = foto) {
                        StatoFoto.Caricamento -> Row(Modifier.padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                            CircularProgressIndicator(Modifier.size(22.dp)); Spacer(Modifier.width(10.dp)); Text("Caricamento foto...")
                        }
                        StatoFoto.Assente -> Text("Nessuna foto per questa bobina", Modifier.padding(16.dp), color = TestoSecondario)
                        is StatoFoto.Errore -> Text("Foto non disponibile: ${f.messaggio}", Modifier.padding(16.dp), color = Color(0xFFE57373))
                        is StatoFoto.Pronta -> Image(f.bitmap.asImageBitmap(), "Foto della bobina",
                            Modifier.fillMaxWidth().heightIn(max = 360.dp), contentScale = ContentScale.Fit)
                    }
                    if (inInvioFoto) Box(Modifier.matchParentSize().background(Color(0xAA000000)), contentAlignment = Alignment.Center) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            CircularProgressIndicator(Modifier.size(22.dp)); Spacer(Modifier.width(10.dp)); Text("Invio foto...")
                        }
                    }
                }
                erroreFoto?.let { Text(it, color = Color(0xFFE57373), fontSize = 13.sp) }
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    OutlinedButton(onClick = {
                        val f = File(ctx.cacheDir, "foto").apply { mkdirs() }.let { File(it, "dettaglio.jpg") }
                        val u = FileProvider.getUriForFile(ctx, "${ctx.packageName}.fileprovider", f)
                        uriScatto = u
                        scatta.launch(u)
                    }, enabled = !inInvioFoto, contentPadding = PaddingValues(horizontal = 10.dp)) { Text("📷 Scatta") }
                    OutlinedButton(onClick = {
                        galleria.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
                    }, enabled = !inInvioFoto, contentPadding = PaddingValues(horizontal = 10.dp)) { Text("Galleria") }
                    OutlinedButton(onClick = { confermaTogli = true }, enabled = !inInvioFoto && b.foto.isNotBlank(),
                        contentPadding = PaddingValues(horizontal = 10.dp)) { Text("Togli") }
                }
                Text("Note", fontWeight = FontWeight.Bold)
                OutlinedTextField(note, { note = it.take(2000) }, Modifier.fillMaxWidth().heightIn(min = 120.dp),
                    placeholder = { Text("Es. stampa bene a 215 °C, essiccare prima dell'uso...") })
                Text("Note e foto vengono cancellate quando la bobina è segnata come esaurita sul PC.",
                    color = TestoSecondario, fontSize = 11.sp)
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                    TextButton(onClick = onChiudi) { Text("Chiudi") }
                    Spacer(Modifier.width(8.dp))
                    Button(onClick = { vm.salvaNota(b.id, note); onChiudi() }, enabled = note.trim() != b.note.trim(),
                        colors = ButtonDefaults.buttonColors(containerColor = Arancione)) { Text("Salva note") }
                }
            }
        }
    }
}

// ========================================================================= Nuova bobina
@Composable
fun SchermataNuovaBobina(vm: AppViewModel) {
    val stato by vm.stato.collectAsState()
    val ctx = LocalContext.current
    var uriScatto by remember { mutableStateOf<Uri?>(null) }
    val scatta = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        if (ok) uriScatto?.let { vm.analizzaFoto(it) }
    }
    val galleria = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        uri?.let { vm.analizzaFoto(it) }
    }
    val m = stato.modulo
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("Nuova bobina", fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Arancione)
        Text("Fotografa l'etichetta: Gemini legge marca, materiale, colore e peso. Controlla i dati e invia al PC.",
            color = TestoSecondario, fontSize = 13.sp)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = {
                val f = File(ctx.cacheDir, "foto").apply { mkdirs() }.let { File(it, "etichetta.jpg") }
                val u = FileProvider.getUriForFile(ctx, "${ctx.packageName}.fileprovider", f)
                uriScatto = u
                scatta.launch(u)
            }, Modifier.weight(1f).height(52.dp), enabled = !stato.inAnalisi) { Text("📷 Fotografa etichetta") }
            OutlinedButton(onClick = {
                galleria.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
            }, Modifier.height(52.dp), enabled = !stato.inAnalisi) { Text("Galleria") }
        }
        stato.fotoAnteprima?.let {
            Image(it.asImageBitmap(), null, Modifier.fillMaxWidth().heightIn(max = 220.dp).clip(RoundedCornerShape(10.dp)),
                contentScale = ContentScale.Fit)
        }
        if (stato.inAnalisi) Row(verticalAlignment = Alignment.CenterVertically) {
            CircularProgressIndicator(Modifier.size(24.dp)); Spacer(Modifier.width(10.dp)); Text("Gemini sta leggendo l'etichetta...")
        }
        stato.notaGemini?.let { Text(it, color = Color(0xFFFFB74D), fontSize = 13.sp) }

        val libero = vm.numeroProposto()
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            Campo("Numero (#)", m.numero, { vm.modifica(m.copy(numero = it.filter(Char::isDigit))) }, Modifier.width(120.dp), numerico = true)
            Text("Primo libero: #%02d\nscrivilo sulla flangia".format(libero), color = TestoSecondario, fontSize = 12.sp)
        }
        Campo("Marca", m.marca, { vm.modifica(m.copy(marca = it)) })
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            MenuMateriale(m.materiale, { vm.modifica(m.copy(materiale = it)) }, Modifier.weight(1f))
            Campo("Variante (Silk, CF...)", m.variante, { vm.modifica(m.copy(variante = it)) }, Modifier.weight(1f))
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            Campo("Colore", m.coloreNome, { vm.modifica(m.copy(coloreNome = it)) }, Modifier.weight(1f))
            Campo("HEX", m.coloreHex, { vm.modifica(m.copy(coloreHex = it.take(7))) }, Modifier.width(110.dp))
            Box(Modifier.size(40.dp).clip(CircleShape).background(colore(m.coloreHex)).border(1.dp, Color.Gray, CircleShape))
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Campo("Peso netto (g)", m.pesoNetto, { vm.modifica(m.copy(pesoNetto = it)) }, Modifier.weight(1f), numerico = true)
            Campo("Tara bobina (g)", m.tara, { vm.modifica(m.copy(tara = it)) }, Modifier.weight(1f), numerico = true)
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Campo("Peso lordo attuale (g)", m.pesoLordo, { vm.modifica(m.copy(pesoLordo = it)) }, Modifier.weight(1f), numerico = true)
            Campo("Costo (€)", m.costo, { vm.modifica(m.copy(costo = it)) }, Modifier.weight(1f), numerico = true)
        }
        Text("Peso lordo: lascialo vuoto se la bobina è nuova (residuo = peso netto). Se è già usata, pesala sulla bilancia.",
            color = TestoSecondario, fontSize = 12.sp)
        OutlinedTextField(m.note, { vm.modifica(m.copy(note = it.take(2000))) }, Modifier.fillMaxWidth().heightIn(min = 80.dp),
            label = { Text("Note (facoltative)") })
        if (m.diametro.isNotBlank() || m.temperature.isNotBlank())
            Text("Letto anche: " + listOf(m.diametro.takeIf { it.isNotBlank() }?.let { "Ø $it mm" }, m.temperature.takeIf { it.isNotBlank() })
                .filterNotNull().joinToString(" · "), color = TestoSecondario, fontSize = 12.sp)
        Button(onClick = { vm.invia() }, Modifier.fillMaxWidth().height(54.dp), enabled = !stato.inInvio && !stato.inAnalisi,
            colors = ButtonDefaults.buttonColors(containerColor = Arancione)) {
            if (stato.inInvio) CircularProgressIndicator(Modifier.size(22.dp), color = Color.White)
            else Text("Invia al PC", fontSize = 17.sp, fontWeight = FontWeight.Bold)
        }
        TextButton(onClick = { vm.nuovoModulo() }, Modifier.align(Alignment.CenterHorizontally)) { Text("Svuota modulo") }
    }
}

@Composable
private fun Campo(etichetta: String, valore: String, onCambia: (String) -> Unit, modifier: Modifier = Modifier.fillMaxWidth(),
                  numerico: Boolean = false, password: Boolean = false) {
    var visibile by remember { mutableStateOf(false) }
    OutlinedTextField(valore, onCambia, modifier, label = { Text(etichetta) }, singleLine = true,
        keyboardOptions = KeyboardOptions(keyboardType = when {
            password -> KeyboardType.Password
            numerico -> KeyboardType.Decimal
            else -> KeyboardType.Text
        }),
        visualTransformation = if (password && !visibile) PasswordVisualTransformation() else VisualTransformation.None,
        trailingIcon = if (password) ({ Text(if (visibile) "🙈" else "👁", Modifier.clickable { visibile = !visibile }.padding(8.dp)) }) else null,
    )
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun MenuMateriale(valore: String, onCambia: (String) -> Unit, modifier: Modifier) {
    var aperto by remember { mutableStateOf(false) }
    ExposedDropdownMenuBox(aperto, { aperto = it }, modifier) {
        OutlinedTextField(valore, {}, Modifier.menuAnchor(ExposedDropdownMenuAnchorType.PrimaryNotEditable).fillMaxWidth(),
            readOnly = true, label = { Text("Materiale") },
            trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(aperto) })
        ExposedDropdownMenu(aperto, { aperto = false }) {
            MATERIALI.forEach { mat -> DropdownMenuItem(text = { Text(mat) }, onClick = { onCambia(mat); aperto = false }) }
        }
    }
}

// ========================================================================= Impostazioni
@Composable
fun SchermataImpostazioni(vm: AppViewModel) {
    val a = vm.archivio
    var url by rememberSaveable { mutableStateOf(a.urlScript) }
    var codice by rememberSaveable { mutableStateOf(a.codiceSegreto) }
    var chiave by rememberSaveable { mutableStateOf(a.chiaveGemini) }
    var modello by rememberSaveable { mutableStateOf(a.modelloGemini) }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("Impostazioni", fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Arancione)
        Text("Google Drive (stessi dati inseriti nel programma PC)", fontWeight = FontWeight.Bold)
        Campo("URL App web (…/exec)", url, { url = it })
        Campo("Codice segreto", codice, { codice = it }, password = true)
        Spacer(Modifier.height(8.dp))
        Text("Gemini (gratuito)", fontWeight = FontWeight.Bold)
        Text("Crea la chiave su aistudio.google.com → Get API key (account Google, nessun costo).",
            color = TestoSecondario, fontSize = 12.sp)
        Campo("Chiave API Gemini", chiave, { chiave = it }, password = true)
        Campo("Modello", modello, { modello = it })
        Button(onClick = { vm.salvaImpostazioni(url, codice, chiave, modello) }, Modifier.fillMaxWidth().height(50.dp)) {
            Text("Salva", fontWeight = FontWeight.Bold)
        }
        OutlinedButton(onClick = { vm.salvaImpostazioni(url, codice, chiave, modello); vm.provaConnessione() },
            Modifier.fillMaxWidth()) { Text("Prova connessione a Google Drive") }
        Text("Il telefono non usa il Wi-Fi di casa: comunica con il PC tramite una cartella del tuo Google Drive, " +
            "anche con i dati mobili.", color = TestoSecondario, fontSize = 12.sp, textAlign = TextAlign.Start)
    }
}

@Suppress("unused")
private val coloriEsito = listOf(Verde, Rosso)
