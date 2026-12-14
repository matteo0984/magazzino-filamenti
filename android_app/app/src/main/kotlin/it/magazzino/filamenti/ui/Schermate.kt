package it.magazzino.filamenti.ui

import android.net.Uri
import kotlin.math.roundToInt
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.graphics.Brush
import androidx.compose.foundation.Canvas
import it.magazzino.filamenti.R
import androidx.compose.ui.graphics.BlendMode
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.res.painterResource
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.fillMaxHeight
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
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenuItem
import it.magazzino.filamenti.data.passaFiltroMarca
import it.magazzino.filamenti.data.passaFiltroMateriale
import it.magazzino.filamenti.data.MARCHE_PRINCIPALI
import it.magazzino.filamenti.data.ALTRA_MARCA
import it.magazzino.filamenti.data.Elenchi
import it.magazzino.filamenti.data.marcaInElenco
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExposedDropdownMenuAnchorType
import androidx.compose.material3.ExposedDropdownMenuBox
import androidx.compose.material3.ExposedDropdownMenuDefaults
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.LocalContentColor
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import it.magazzino.filamenti.data.Lingua
import it.magazzino.filamenti.data.t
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
import androidx.compose.ui.window.Popup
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
        stato.messaggio?.let { snackbar.showSnackbar(t(it)); vm.messaggioMostrato() }
    }
    Scaffold(
        snackbarHost = { SnackbarHost(snackbar) },
        bottomBar = {
            NavigationBar {
                listOf<Pair<Int?, String>>(R.drawable.ic_tab_magazzino to "Magazzino", R.drawable.ic_tab_nuova to "Nuova bobina",
                    null to "Impostazioni").forEachIndexed { i, (ic, nome) ->
                    NavigationBarItem(selected = scheda == i, onClick = { scheda = i },
                        colors = NavigationBarItemDefaults.colors(indicatorColor = Color(0xFF5C3A24)),
                        icon = {
                            if (ic != null) Image(painterResource(ic), null, Modifier.size(30.dp), contentScale = ContentScale.Fit)
                            else Text("⚙", fontSize = 20.sp)
                        }, label = { Text(nome) })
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
    var filtro by rememberSaveable { mutableStateOf("Tutti i tipi") }
    var filtroMarca by rememberSaveable { mutableStateOf("Tutte le marche") }
    var dettagliId by rememberSaveable { mutableStateOf<Long?>(null) }
    var eliminaId by rememberSaveable { mutableStateOf<Long?>(null) }
    var mostraInviate by rememberSaveable { mutableStateOf(false) }
    val inv = stato.inventario
    if (mostraInviate) DialogInviate(vm, stato.inviate, onChiudi = { mostraInviate = false })
    inv?.bobine?.firstOrNull { it.id == eliminaId }?.let { b ->
        DialogConfermaElimina(b, onConferma = { vm.operazione(b, "elimina"); eliminaId = null }, onAnnulla = { eliminaId = null })
    }
    inv?.bobine?.firstOrNull { it.id == dettagliId }?.let { b ->
        DialogDettagli(vm, b, onChiudi = { dettagliId = null })
    }
    val bobine = (inv?.bobine ?: emptyList()).filter { b ->
        passaFiltroMateriale(b.materiale, filtro) && passaFiltroMarca(b.marca, filtroMarca) &&
            (cerca.isBlank() || b.descrizione.contains(cerca, true) || b.numero.toString() == cerca.trim().trimStart('#', '0'))
    }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        item {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Magazzino Filamenti", fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Arancione)
                    val tot = (inv?.bobine ?: emptyList()).sumOf { it.residuo } / 1000.0
                    Text(
                        if (inv == null) "Nessun elenco ricevuto dal PC"
                        else "${inv.bobine.size} bobine — %.2f kg — agg. %s".format(tot, inv.aggiornato.let { s ->
                            if (s.length >= 16) "${s.substring(8, 10)}/${s.substring(5, 7)} ${s.substring(11, 16)}" else s }),
                        color = TestoSecondario, fontSize = 13.sp,
                    )
                }
                val nAttesa = stato.inviate.count { it.numeroAssegnato == null }
                Box(Modifier.clip(CircleShape).clickable { mostraInviate = true }.padding(6.dp), contentAlignment = Alignment.Center) {
                    Image(painterResource(R.drawable.ic_inviate), "Inviate dal telefono", Modifier.size(34.dp), contentScale = ContentScale.Fit)
                    if (nAttesa > 0) Box(Modifier.align(Alignment.TopEnd).size(16.dp).clip(CircleShape).background(Arancione),
                        contentAlignment = Alignment.Center) { Text("$nAttesa", fontSize = 10.sp, color = Color.White, fontWeight = FontWeight.Bold) }
                }
                if (stato.inAggiornamento) CircularProgressIndicator(Modifier.size(28.dp))
                else TextButton(onClick = { vm.aggiorna() }, contentPadding = PaddingValues(6.dp)) { Text("⟳", fontSize = 26.sp) }
            }
            stato.ultimoErrore?.let { Text(it, color = Color(0xFFE57373), fontSize = 13.sp) }
        }
        item {
            val focus = LocalFocusManager.current
            OutlinedTextField(cerca, { cerca = it }, Modifier.fillMaxWidth(), singleLine = true,
                label = { Text("Cerca marca, colore, numero") },
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                keyboardActions = KeyboardActions(onSearch = { focus.clearFocus() }),
                trailingIcon = {
                    Text("🔍", fontSize = 20.sp, modifier = Modifier.clip(CircleShape)
                        .clickable { focus.clearFocus() }.padding(10.dp))
                })
            Row(Modifier.fillMaxWidth().padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                MenuFiltro(filtro, listOf("Tutti i tipi") + MATERIALI.filter { it != "ALTRO" } + "Altri",
                    { filtro = it }, Modifier.weight(1f))
                MenuFiltro(filtroMarca, listOf("Tutte le marche") + MARCHE_PRINCIPALI + "Altre",
                    { filtroMarca = it }, Modifier.weight(1.3f))
            }
        }
        items(bobine, key = { it.id }) { b -> CardBobina(b, onDettagli = { dettagliId = b.id }, onElimina = { eliminaId = b.id }) }
        if (inv != null && bobine.isEmpty()) item { Text("Nessuna bobina trovata.", color = TestoSecondario) }
    }
}

@Composable
private fun CardBobina(b: Bobina, onDettagli: () -> Unit, onElimina: () -> Unit) {
    val ellissi = androidx.compose.ui.text.style.TextOverflow.Ellipsis
    Card(Modifier.clickable { onDettagli() }, colors = CardDefaults.cardColors(containerColor = MaterialTheme_card())) {
        Row(Modifier.padding(horizontal = 10.dp, vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            DisegnoBobina(b.coloreHex, Modifier.size(width = 36.dp, height = 44.dp))
            Spacer(Modifier.width(10.dp))
            Column(Modifier.weight(1f)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("#%02d  %s".format(b.numero, b.descrizione), Modifier.weight(1f), fontWeight = FontWeight.Bold,
                        fontSize = 15.sp, maxLines = 1, overflow = ellissi)
                    Text("%.0f g".format(b.residuo), fontWeight = FontWeight.Bold, fontSize = 15.sp, color = Arancione)
                }
                val frazione = if (b.nettoIniziale > 0) (b.residuo / b.nettoIniziale).coerceIn(0.0, 1.0) else 0.0
                BarraLivello(frazione)
                val info = buildList {
                    add("lordo %.0f g".format(b.residuo + b.tara))
                    if (b.essiccazione.isNotBlank()) add("essiccata ${b.essiccazioneIt}")
                    if (b.montataSu.isNotBlank()) add("su ${b.montataSu}")
                }.joinToString(" · ")
                Text(info, color = TestoSecondario, fontSize = 11.sp, maxLines = 1, overflow = ellissi)
                if (b.note.isNotBlank()) Text("📝 " + b.note.replace("\n", " "), color = Color(0xFFBBBBBB),
                    fontSize = 11.sp, maxLines = 1, overflow = ellissi)
            }
            Spacer(Modifier.width(6.dp))
            Column(horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Row(Modifier.width(84.dp).clip(RoundedCornerShape(8.dp)).background(Arancione).clickable { onDettagli() }
                    .padding(vertical = 5.dp), verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.Center) {
                    if (b.foto.isNotBlank()) { IconaFotocamera(Modifier.size(14.dp), Color.White); Spacer(Modifier.width(3.dp)) }
                    Text("Dettagli", fontSize = 12.sp, color = Color.White)
                }
                Text("Elimina", Modifier.width(84.dp).clip(RoundedCornerShape(8.dp)).background(Card2).clickable { onElimina() }
                    .padding(vertical = 5.dp), fontSize = 12.sp, color = Rosso,
                    textAlign = androidx.compose.ui.text.style.TextAlign.Center)
            }
        }
    }
}

/** Il disegno della bobina dell'icona con il filo del colore della bobina. */
@Composable
fun DisegnoBobina(hex: String, modifier: Modifier = Modifier) {
    var c = colore(hex)
    if (c.red * 0.3f + c.green * 0.59f + c.blue * 0.11f < 0.2f)  // filo scuro: schiarito per vedere le spire
        c = Color((c.red + 0.22f).coerceAtMost(1f), (c.green + 0.22f).coerceAtMost(1f), (c.blue + 0.22f).coerceAtMost(1f))
    Box(modifier) {
        Image(painterResource(R.drawable.bobina_corpo), null, Modifier.fillMaxSize(), contentScale = ContentScale.Fit)
        Image(painterResource(R.drawable.bobina_filo), null, Modifier.fillMaxSize(), contentScale = ContentScale.Fit,
            colorFilter = ColorFilter.tint(c, BlendMode.Modulate))
    }
}

/** Icona fotocamera moderna a linee (corpo arrotondato, mirino, obiettivo), del colore indicato. */
@Composable
fun IconaFotocamera(modifier: Modifier = Modifier, colore: Color = Color.White) {
    Canvas(modifier) {
        val w = size.width; val h = size.height; val s = w * 0.09f
        val stroke = androidx.compose.ui.graphics.drawscope.Stroke(width = s, cap = androidx.compose.ui.graphics.StrokeCap.Round,
            join = androidx.compose.ui.graphics.StrokeJoin.Round)
        val corpo = androidx.compose.ui.graphics.Path().apply {
            val top = h * 0.30f; val bottom = h * 0.86f; val l = w * 0.08f; val r = w * 0.92f; val rr = w * 0.12f
            moveTo(l + rr, top)
            lineTo(w * 0.33f, top); lineTo(w * 0.40f, h * 0.17f); lineTo(w * 0.60f, h * 0.17f); lineTo(w * 0.67f, top)
            lineTo(r - rr, top); quadraticTo(r, top, r, top + rr)
            lineTo(r, bottom - rr); quadraticTo(r, bottom, r - rr, bottom)
            lineTo(l + rr, bottom); quadraticTo(l, bottom, l, bottom - rr)
            lineTo(l, top + rr); quadraticTo(l, top, l + rr, top); close()
        }
        drawPath(corpo, colore, style = stroke)
        drawCircle(colore, radius = w * 0.17f, center = androidx.compose.ui.geometry.Offset(w * 0.5f, h * 0.57f), style = stroke)
        drawCircle(colore, radius = s * 0.6f, center = androidx.compose.ui.geometry.Offset(w * 0.78f, h * 0.43f))
    }
}

/** Barra del filo rimasto, spessa, con la percentuale scritta al centro. */
@Composable
private fun BarraLivello(frazione: Double) {
    val f = frazione.coerceIn(0.0, 1.0).toFloat()
    val colore = when { f < 0.15f -> Rosso; f < 0.35f -> Color(0xFFF9A825); else -> Arancione }
    Box(Modifier.fillMaxWidth().padding(vertical = 3.dp).height(18.dp).clip(RoundedCornerShape(9.dp))
        .background(Color(0xFF4A4A4A)), contentAlignment = Alignment.Center) {
        if (f > 0f) Box(Modifier.align(Alignment.CenterStart).fillMaxHeight().fillMaxWidth(f)
            .clip(RoundedCornerShape(9.dp)).background(colore))
        // Altezza riga = dimensione carattere e senza padding del font: il testo resta al centro della barra.
        Text("%d%%".format((f * 100).roundToInt()), fontSize = 11.sp, fontWeight = FontWeight.Bold, color = Color.White,
            style = androidx.compose.ui.text.TextStyle(
                lineHeight = 11.sp,
                platformStyle = androidx.compose.ui.text.PlatformTextStyle(includeFontPadding = false),
                lineHeightStyle = androidx.compose.ui.text.style.LineHeightStyle(
                    alignment = androidx.compose.ui.text.style.LineHeightStyle.Alignment.Center,
                    trim = androidx.compose.ui.text.style.LineHeightStyle.Trim.Both)))
    }
}

/** Registro delle bobine inviate dal telefono, aperto dal pulsante 📤 in alto. */
@Composable
private fun DialogInviate(vm: AppViewModel, inviate: List<it.magazzino.filamenti.data.BobinaInviata>, onChiudi: () -> Unit) {
    var conferma by remember { mutableStateOf(false) }
    val completate = inviate.count { it.numeroAssegnato != null }
    if (conferma) {
        AlertDialog(onDismissRequest = { conferma = false },
            title = { Text("Cancellare il registro?") },
            text = { Text("Verranno tolte dal registro le $completate bobine già registrate dal PC. " +
                "Le bobine restano in magazzino; quelle ancora in attesa del PC rimangono nell'elenco.") },
            confirmButton = { TextButton(onClick = { vm.cancellaLogInviate(); conferma = false }) { Text("Cancella", color = Rosso) } },
            dismissButton = { TextButton(onClick = { conferma = false }) { Text("Annulla") } })
    }
    AlertDialog(onDismissRequest = onChiudi,
        title = { Text("Inviate dal telefono") },
        text = {
            if (inviate.isEmpty()) Text("Nessuna bobina inviata dal telefono.", color = TestoSecondario)
            else LazyColumn(Modifier.heightIn(max = 420.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(inviate.reversed()) {
                    val quando = it.inviata.replace("T", " ").take(16)
                    if (it.numeroAssegnato == null) {
                        Text("⏳ #%02d %s\n     in attesa del PC — %s".format(it.numeroProposto, it.descrizione, quando), fontSize = 13.sp)
                    } else {
                        val cambiato = it.numeroAssegnato != it.numeroProposto
                        Text("✅ #%02d %s%s\n     %s".format(it.numeroAssegnato, it.descrizione,
                            if (cambiato) "\n     numero cambiato: scrivi #%02d sulla flangia".format(it.numeroAssegnato) else "", quando),
                            fontSize = 13.sp, color = if (cambiato) Color(0xFFFFB74D) else Color.Unspecified)
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = onChiudi) { Text("Chiudi") } },
        dismissButton = { if (completate > 0) TextButton(onClick = { conferma = true }) { Text("Cancella log", color = Rosso) } })
}

@Composable
private fun MaterialTheme_card() = androidx.compose.material3.MaterialTheme.colorScheme.surfaceVariant

private sealed interface StatoFoto {
    data object Caricamento : StatoFoto
    data object Assente : StatoFoto
    data class Pronta(val bitmap: Bitmap) : StatoFoto
    data class Errore(val messaggio: String) : StatoFoto
}

@Composable
private fun DialogConfermaElimina(b: Bobina, onConferma: () -> Unit, onAnnulla: () -> Unit) = AlertDialog(
    onDismissRequest = onAnnulla,
    title = { Text("Eliminare la bobina #%02d?".format(b.numero)) },
    text = {
        Text("${b.descrizione}\n\nVerranno cancellati i dati della bobina, le note e la foto, anche sul PC e su " +
            "Google Drive. Il numero #%02d tornerà libero. Lo storico dei consumi sul PC resta.\n\n".format(b.numero) +
            "L'operazione non si può annullare.")
    },
    confirmButton = { TextButton(onClick = onConferma) { Text("Elimina", color = Rosso) } },
    dismissButton = { TextButton(onClick = onAnnulla) { Text("Annulla") } },
)

@Composable
private fun DialogRicalibra(b: Bobina, onConferma: (Double) -> Unit, onAnnulla: () -> Unit) {
    var testo by remember { mutableStateOf("") }
    val lordo = testo.replace(",", ".").toDoubleOrNull()
    AlertDialog(
        onDismissRequest = onAnnulla,
        title = { Text("Ricalibra bilancia #%02d".format(b.numero)) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Pesa la bobina e inserisci il peso LORDO. Verrà sottratta la tara di %.0f g.".format(b.tara))
                OutlinedTextField(testo, { testo = it }, singleLine = true, label = { Text("Peso lordo (g)") },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal))
                if (lordo != null) Text("Residuo: %.0f g".format(maxOf(0.0, lordo - b.tara)), color = Arancione)
            }
        },
        confirmButton = { TextButton(onClick = { lordo?.let(onConferma) }, enabled = lordo != null && lordo >= 0) { Text("Salva") } },
        dismissButton = { TextButton(onClick = onAnnulla) { Text("Annulla") } },
    )
}

private fun messaggioCloud(e: Exception): String {
    val m = e.message ?: e.toString()
    return if ("Azione sconosciuta" in m)
        "Lo script su Google Drive è ancora la versione vecchia: aggiornalo (Gestisci deployment → matita → Nuova versione)."
    else m
}

/** Dettagli di una bobina: foto scattata col telefono e note (sincronizzate col PC). */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun DialogDettagli(vm: AppViewModel, b: Bobina, onChiudi: () -> Unit) {
    var note by rememberSaveable(b.id) { mutableStateOf(b.note) }
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var inInvioFoto by remember { mutableStateOf(false) }
    var erroreFoto by remember { mutableStateOf<String?>(null) }
    var confermaTogli by remember { mutableStateOf(false) }
    var chiediRicalibra by remember { mutableStateOf(false) }
    var confermaElimina by remember { mutableStateOf(false) }
    if (chiediRicalibra) DialogRicalibra(b, onConferma = { vm.operazione(b, "ricalibra", it); chiediRicalibra = false },
        onAnnulla = { chiediRicalibra = false })
    if (confermaElimina) DialogConfermaElimina(b, onConferma = { confermaElimina = false; vm.operazione(b, "elimina"); onChiudi() },
        onAnnulla = { confermaElimina = false })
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
    var fotoIngrandita by remember { mutableStateOf(false) }
    (foto as? StatoFoto.Pronta)?.let { f ->
        if (fotoIngrandita) FotoAPienoSchermo(f.bitmap, onChiudi = { fotoIngrandita = false })
    }
    Dialog(onDismissRequest = onChiudi, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Card(Modifier.fillMaxWidth(0.94f).padding(vertical = 24.dp),
            colors = CardDefaults.cardColors(containerColor = androidx.compose.material3.MaterialTheme.colorScheme.surface)) {
            Column(Modifier.verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    DisegnoBobina(b.coloreHex, Modifier.size(width = 36.dp, height = 44.dp))
                    Spacer(Modifier.width(10.dp))
                    Text("#%02d  %s".format(b.numero, b.descrizione), fontSize = 19.sp, fontWeight = FontWeight.Bold, color = Arancione)
                }
                Text("Residuo %.0f g · tara %.0f g · essiccata: %s".format(b.residuo, b.tara, b.essiccazioneIt.ifBlank { "mai" }),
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
                            Modifier.fillMaxWidth().heightIn(max = 360.dp).clickable { fotoIngrandita = true },
                            contentScale = ContentScale.Fit)
                    }
                    if (inInvioFoto) Box(Modifier.matchParentSize().background(Color(0xAA000000)), contentAlignment = Alignment.Center) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            CircularProgressIndicator(Modifier.size(22.dp)); Spacer(Modifier.width(10.dp)); Text("Invio foto...")
                        }
                    }
                }
                if (foto is StatoFoto.Pronta) Text("Tocca la foto per ingrandirla", color = TestoSecondario, fontSize = 11.sp)
                erroreFoto?.let { Text(it, color = Color(0xFFE57373), fontSize = 13.sp) }
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    OutlinedButton(onClick = {
                        val f = File(ctx.cacheDir, "foto").apply { mkdirs() }.let { File(it, "dettaglio.jpg") }
                        val u = FileProvider.getUriForFile(ctx, "${ctx.packageName}.fileprovider", f)
                        uriScatto = u
                        scatta.launch(u)
                    }, enabled = !inInvioFoto, contentPadding = PaddingValues(horizontal = 10.dp)) { IconaFotocamera(Modifier.size(18.dp), LocalContentColor.current); Spacer(Modifier.width(6.dp)); Text("Scatta") }
                    OutlinedButton(onClick = {
                        galleria.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
                    }, enabled = !inInvioFoto, contentPadding = PaddingValues(horizontal = 10.dp)) { Text("Galleria") }
                    OutlinedButton(onClick = { confermaTogli = true }, enabled = !inInvioFoto && b.foto.isNotBlank(),
                        contentPadding = PaddingValues(horizontal = 10.dp)) { Text("Togli") }
                }
                Text("Note", fontWeight = FontWeight.Bold)
                OutlinedTextField(note, { note = it.take(2000) }, Modifier.fillMaxWidth().heightIn(min = 120.dp),
                    placeholder = { Text("Es. stampa bene a 215 °C, essiccare prima dell'uso...") })
                Text("Note e foto vengono cancellate quando la bobina viene eliminata.",
                    color = TestoSecondario, fontSize = 11.sp)
                Text("Gestione bobina", fontWeight = FontWeight.Bold)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    OutlinedButton(onClick = { chiediRicalibra = true }, contentPadding = PaddingValues(horizontal = 10.dp)) {
                        Text("⚖ Ricalibra")
                    }
                    OutlinedButton(onClick = { vm.operazione(b, "essiccata") }, contentPadding = PaddingValues(horizontal = 10.dp)) {
                        Text("Essiccata oggi")
                    }
                    OutlinedButton(onClick = { confermaElimina = true }, contentPadding = PaddingValues(horizontal = 10.dp)) {
                        Text("Elimina", color = Rosso)
                    }
                }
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

/** Foto della bobina a tutto schermo: due dita per ingrandire, doppio tocco per zoom 3× / normale, trascina per spostarla. */
@Composable
private fun FotoAPienoSchermo(bitmap: android.graphics.Bitmap, onChiudi: () -> Unit) {
    var scala by remember { mutableStateOf(1f) }
    var spost by remember { mutableStateOf(androidx.compose.ui.geometry.Offset.Zero) }
    var area by remember { mutableStateOf(androidx.compose.ui.unit.IntSize.Zero) }
    // Lo spostamento è limitato perché la foto ingrandita non esca dallo schermo.
    fun limita(o: androidx.compose.ui.geometry.Offset, s: Float): androidx.compose.ui.geometry.Offset {
        val mx = area.width * (s - 1f) / 2f; val my = area.height * (s - 1f) / 2f
        return androidx.compose.ui.geometry.Offset(o.x.coerceIn(-mx, mx), o.y.coerceIn(-my, my))
    }
    Dialog(onDismissRequest = onChiudi, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Box(Modifier.fillMaxSize().background(Color.Black)
            .onSizeChanged { area = it }
            .pointerInput(Unit) {
                detectTapGestures(onDoubleTap = { p ->
                    if (scala > 1f) { scala = 1f; spost = androidx.compose.ui.geometry.Offset.Zero }
                    else {  // ingrandisce attorno al punto toccato
                        scala = 3f
                        val centro = androidx.compose.ui.geometry.Offset(area.width / 2f, area.height / 2f)
                        spost = limita((centro - p) * 2f, 3f)
                    }
                })
            }
            .pointerInput(Unit) {
                detectTransformGestures { _, pan, zoom, _ ->
                    val s = (scala * zoom).coerceIn(1f, 6f)
                    scala = s
                    spost = limita(spost + pan, s)
                }
            }) {
            Image(bitmap.asImageBitmap(), "Foto della bobina",
                Modifier.fillMaxSize().graphicsLayer {
                    scaleX = scala; scaleY = scala; translationX = spost.x; translationY = spost.y
                }, contentScale = ContentScale.Fit)
            Text("✕", Modifier.align(Alignment.TopEnd).padding(16.dp).clip(CircleShape)
                .background(Color(0x99000000)).clickable { onChiudi() }.padding(horizontal = 14.dp, vertical = 8.dp),
                color = Color.White, fontSize = 22.sp)
            Text("Due dita per ingrandire · doppio tocco per zoom", Modifier.align(Alignment.BottomCenter).padding(20.dp)
                .clip(RoundedCornerShape(8.dp)).background(Color(0x99000000)).padding(horizontal = 10.dp, vertical = 6.dp),
                color = Color.White, fontSize = 12.sp)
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
    var sceltaColore by remember { mutableStateOf(false) }
    if (sceltaColore) DialogColore(m.coloreHex, m.coloreNome,
        onConferma = { hex, nome -> vm.modifica(m.copy(coloreHex = hex, coloreNome = nome)); sceltaColore = false },
        onAnnulla = { sceltaColore = false })
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("Nuova bobina", fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Arancione)
        Text("Fotografa l'etichetta: Gemini legge marca, materiale, colore e peso. Controlla i dati e invia al PC.",
            color = TestoSecondario, fontSize = 13.sp)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = {
                val f = File(ctx.cacheDir, "foto").apply { mkdirs() }.let { File(it, "etichetta.jpg") }
                val u = FileProvider.getUriForFile(ctx, "${ctx.packageName}.fileprovider", f)
                uriScatto = u
                scatta.launch(u)
            }, Modifier.weight(1f).height(52.dp), enabled = !stato.inAnalisi) { IconaFotocamera(Modifier.size(22.dp), Color.White); Spacer(Modifier.width(8.dp)); Text("Fotografa etichetta") }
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
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            MenuMarca(m, { vm.modifica(it) }, Modifier.weight(1.3f))
            MenuMateriale(m, { vm.modifica(it) }, Modifier.weight(1f))
        }
        // il campo per scrivere il tipo a mano c'e' solo scegliendo "ALTRO" nel menu
        if (m.materialeAltro)
            Campo("Tipo non in elenco (scrivilo a mano)", m.materiale, { vm.modifica(m.copy(materiale = it.take(20).uppercase())) })
        // il campo per scrivere la marca a mano c'e' solo scegliendo "Altra" nel menu
        if (m.marcaAltra)
            Campo("Marca non in elenco (scrivila a mano)", m.marca, { vm.modifica(m.copy(marca = it.take(40))) })
        Campo("Variante (Silk, CF, Matte...)", m.variante, { vm.modifica(m.copy(variante = it)) })
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            Campo("Colore", m.coloreNome, { vm.modifica(m.copy(coloreNome = it)) }, Modifier.weight(1f))
            Column(Modifier.clip(RoundedCornerShape(10.dp)).clickable { sceltaColore = true }.padding(horizontal = 6.dp, vertical = 2.dp),
                horizontalAlignment = Alignment.CenterHorizontally) {
                DisegnoBobina(m.coloreHex, Modifier.size(width = 40.dp, height = 48.dp))
                Text("cambia", fontSize = 10.sp, color = TestoSecondario)
            }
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
        OutlinedTextField(m.note, { vm.modifica(m.copy(note = it.take(2000))) }, Modifier.fillMaxWidth().heightIn(min = 64.dp),
            label = { Text("Note (facoltative)") }, textStyle = LocalTextStyle.current.copy(fontSize = 15.sp))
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
    CampoCompatto(valore, onCambia, etichetta, modifier,
        keyboardOptions = KeyboardOptions(keyboardType = when {
            password -> KeyboardType.Password
            numerico -> KeyboardType.Decimal
            else -> KeyboardType.Text
        }),
        visualTransformation = if (password && !visibile) PasswordVisualTransformation() else VisualTransformation.None,
        trailingIcon = if (password) ({ Text(if (visibile) "🙈" else "👁", Modifier.clickable { visibile = !visibile }.padding(8.dp)) }) else null,
    )
}

/** Come OutlinedTextField ma meno alto (il componente standard impone 56 dp). */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun CampoCompatto(valore: String, onCambia: (String) -> Unit, etichetta: String, modifier: Modifier = Modifier,
                          readOnly: Boolean = false, keyboardOptions: KeyboardOptions = KeyboardOptions.Default,
                          visualTransformation: VisualTransformation = VisualTransformation.None,
                          trailingIcon: (@Composable () -> Unit)? = null) {
    val interazione = remember { MutableInteractionSource() }
    val colori = OutlinedTextFieldDefaults.colors()
    BasicTextField(valore, onCambia, modifier, readOnly = readOnly, singleLine = true,
        textStyle = LocalTextStyle.current.copy(fontSize = 15.sp, color = androidx.compose.material3.MaterialTheme.colorScheme.onSurface),
        cursorBrush = SolidColor(Arancione), keyboardOptions = keyboardOptions,
        visualTransformation = visualTransformation, interactionSource = interazione) { campo ->
        OutlinedTextFieldDefaults.DecorationBox(value = valore, innerTextField = campo, enabled = true, singleLine = true,
            visualTransformation = visualTransformation, interactionSource = interazione,
            label = { Text(etichetta, fontSize = 13.sp) }, trailingIcon = trailingIcon, colors = colori,
            contentPadding = OutlinedTextFieldDefaults.contentPadding(start = 12.dp, end = 12.dp, top = 10.dp, bottom = 10.dp),
            container = { OutlinedTextFieldDefaults.Container(enabled = true, isError = false, interactionSource = interazione, colors = colori) })
    }
}

/** Menu a tendina dei filtri del magazzino, nello stile del programma Windows (freccia arancione). */
@Composable
private fun MenuFiltro(valore: String, voci: List<String>, onCambia: (String) -> Unit, modifier: Modifier) {
    var aperto by remember { mutableStateOf(false) }
    Box(modifier) {
        Row(Modifier.fillMaxWidth().height(40.dp).clip(RoundedCornerShape(8.dp)).background(Card2)
            .clickable { aperto = true }, verticalAlignment = Alignment.CenterVertically) {
            Text(valore, Modifier.weight(1f).padding(start = 12.dp), fontSize = 14.sp, maxLines = 1,
                overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis)
            Box(Modifier.fillMaxHeight().width(36.dp).background(Arancione), contentAlignment = Alignment.Center) {
                Text("▾", fontSize = 18.sp, color = Color.White, fontWeight = FontWeight.Bold)
            }
        }
        DropdownMenu(aperto, { aperto = false }, Modifier.heightIn(max = 520.dp)) {
            voci.forEach { v ->
                DropdownMenuItem(text = { Text(v, color = if (v == valore) Arancione else Color.Unspecified) },
                    onClick = { onCambia(v); aperto = false })
            }
        }
    }
}

/** Menu Marca della nuova bobina: le stesse marche del filtro del magazzino + "Altra". */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun MenuMarca(m: ModuloBobina, onCambia: (ModuloBobina) -> Unit, modifier: Modifier) {
    var aperto by remember { mutableStateOf(false) }
    val mostrato = when {
        m.marcaAltra -> Lingua.t(ALTRA_MARCA)
        m.marca.isBlank() -> ""
        else -> marcaInElenco(m.marca) ?: m.marca
    }
    ExposedDropdownMenuBox(aperto, { aperto = it }, modifier) {
        CampoCompatto(mostrato, {}, "Marca", Modifier.menuAnchor(ExposedDropdownMenuAnchorType.PrimaryNotEditable).fillMaxWidth(),
            readOnly = true, trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(aperto) })
        ExposedDropdownMenu(aperto, { aperto = false }, Modifier.heightIn(max = 420.dp)) {
            MARCHE_PRINCIPALI.forEach { marca ->
                DropdownMenuItem(text = { Text(marca, color = if (!m.marcaAltra && marca == mostrato) Arancione else Color.Unspecified) },
                    onClick = { onCambia(m.copy(marca = marca, marcaAltra = false)); aperto = false })
            }
            DropdownMenuItem(text = { Text(ALTRA_MARCA, color = if (m.marcaAltra) Arancione else Color.Unspecified) },
                onClick = {
                    // passando ad "Altra" il campo a mano parte vuoto (non con la marca dell'elenco scelta prima)
                    if (!m.marcaAltra) onCambia(m.copy(marca = "", marcaAltra = true))
                    aperto = false
                })
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun MenuMateriale(m: ModuloBobina, onCambia: (ModuloBobina) -> Unit, modifier: Modifier) {
    var aperto by remember { mutableStateOf(false) }
    val mostrato = if (m.materialeAltro) Lingua.t("ALTRO") else m.materiale
    ExposedDropdownMenuBox(aperto, { aperto = it }, modifier) {
        CampoCompatto(mostrato, {}, "Materiale", Modifier.menuAnchor(ExposedDropdownMenuAnchorType.PrimaryNotEditable).fillMaxWidth(),
            readOnly = true, trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(aperto) })
        ExposedDropdownMenu(aperto, { aperto = false }, Modifier.heightIn(max = 420.dp)) {
            MATERIALI.forEach { mat ->
                val scelto = if (mat == "ALTRO") m.materialeAltro else !m.materialeAltro && mat == m.materiale
                DropdownMenuItem(text = { Text(mat, color = if (scelto) Arancione else Color.Unspecified) }, onClick = {
                    when {
                        mat != "ALTRO" -> onCambia(m.copy(materiale = mat, materialeAltro = false))
                        // passando ad "ALTRO" il campo a mano parte vuoto
                        !m.materialeAltro -> onCambia(m.copy(materiale = "", materialeAltro = true))
                    }
                    aperto = false
                })
            }
        }
    }
}

private val COLORI_RAPIDI = listOf(
    "Nero" to "#111111", "Bianco" to "#F5F5F5", "Grigio" to "#808080", "Argento" to "#C0C0C0",
    "Rosso" to "#E53935", "Arancione" to "#FF6B00", "Giallo" to "#FDD835", "Oro" to "#D4AF37",
    "Verde" to "#43A047", "Blu" to "#1E88E5", "Azzurro" to "#4FC3F7", "Viola" to "#8E24AA",
    "Rosa" to "#F06292", "Marrone" to "#795548", "Beige" to "#D7CCC8", "Trasparente" to "#E0F7FA",
)

private fun hexValido(s: String) = Regex("^#[0-9A-Fa-f]{6}$").matches(s)

private fun hsvDa(hex: String): FloatArray {
    val out = floatArrayOf(25f, 1f, 1f)
    runCatching { android.graphics.Color.colorToHSV(android.graphics.Color.parseColor(hex), out) }
    return out
}

private fun hexDa(hsv: FloatArray): String = "#%06X".format(0xFFFFFF and android.graphics.Color.HSVToColor(hsv))

/** Barra della luminosita' (dal nero al colore pieno) con il cursore sopra, trascinabile. */
@Composable
private fun BarraLuminosita(hsv: FloatArray, onCambia: (Float) -> Unit) {
    var larg by remember { mutableStateOf(0) }
    val pieno = Color(android.graphics.Color.HSVToColor(floatArrayOf(hsv[0], hsv[1], 1f)))
    fun scegli(x: Float) { if (larg > 0) onCambia((x / larg).coerceIn(0f, 1f)) }
    Box(Modifier.fillMaxWidth().height(30.dp).onSizeChanged { larg = it.width }
        .pointerInput(Unit) { detectTapGestures { scegli(it.x) } }
        .pointerInput(Unit) { detectDragGestures(onDragStart = { scegli(it.x) }) { c, _ -> scegli(c.position.x) } }) {
        Canvas(Modifier.fillMaxSize()) {
            val r = size.height / 2
            drawRoundRect(Brush.horizontalGradient(listOf(Color.Black, pieno)), cornerRadius = androidx.compose.ui.geometry.CornerRadius(r, r))
            val cx = (hsv[2] * size.width).coerceIn(r, size.width - r)
            val centro = androidx.compose.ui.geometry.Offset(cx, r)
            drawCircle(Color.Black, radius = r - 2.dp.toPx(), center = centro, style = androidx.compose.ui.graphics.drawscope.Stroke(4.dp.toPx()))
            drawCircle(Color.White, radius = r - 2.dp.toPx(), center = centro, style = androidx.compose.ui.graphics.drawscope.Stroke(2.dp.toPx()))
        }
    }
}

/** Riquadro con tutte le tinte (orizzontale) e la saturazione (verticale, in alto piena), come in Windows. */
@Composable
private fun ScalaCromatica(tinta: Float, saturazione: Float, onScelta: (Float, Float) -> Unit) {
    val tinte = remember { (0..12).map { Color(android.graphics.Color.HSVToColor(floatArrayOf(it * 30f, 1f, 1f))) } }
    var dim by remember { mutableStateOf(androidx.compose.ui.unit.IntSize.Zero) }
    fun scegli(o: androidx.compose.ui.geometry.Offset) {
        if (dim.width == 0 || dim.height == 0) return
        val x = (o.x / dim.width).coerceIn(0f, 1f); val y = (o.y / dim.height).coerceIn(0f, 1f)
        onScelta(x * 359.9f, 1f - y)
    }
    Box(Modifier.fillMaxWidth().height(150.dp).clip(RoundedCornerShape(8.dp))
        .onSizeChanged { dim = it }
        .pointerInput(Unit) { detectTapGestures { scegli(it) } }
        .pointerInput(Unit) { detectDragGestures(onDragStart = { scegli(it) }) { c, _ -> scegli(c.position) } }) {
        Canvas(Modifier.fillMaxSize()) {
            drawRect(Brush.horizontalGradient(tinte))
            drawRect(Brush.verticalGradient(listOf(Color.Transparent, Color.White)))
            val cx = tinta / 360f * size.width; val cy = (1f - saturazione) * size.height
            drawCircle(Color.Black, radius = 11.dp.toPx(), center = androidx.compose.ui.geometry.Offset(cx, cy), style = androidx.compose.ui.graphics.drawscope.Stroke(4.dp.toPx()))
            drawCircle(Color.White, radius = 11.dp.toPx(), center = androidx.compose.ui.geometry.Offset(cx, cy), style = androidx.compose.ui.graphics.drawscope.Stroke(2.dp.toPx()))
        }
    }
}

/** Scelta del colore: colori rapidi oppure codice HEX, con l'anteprima della bobina. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun DialogColore(hexIniziale: String, nomeIniziale: String, onConferma: (String, String) -> Unit, onAnnulla: () -> Unit) {
    var hex by remember { mutableStateOf(hexIniziale.uppercase()) }
    var nome by remember { mutableStateOf(nomeIniziale) }
    val nomiRapidi = COLORI_RAPIDI.map { it.first }
    // tinta/saturazione/luminosita' della scala cromatica, tenute allineate con il codice HEX
    var hsv by remember { mutableStateOf(hsvDa(hexIniziale)) }
    fun daHsv(n: FloatArray) { hsv = n; hex = hexDa(n) }
    fun daHex(h: String) { hex = h; if (hexValido(h)) hsv = hsvDa(h) }
    AlertDialog(onDismissRequest = onAnnulla,
        title = { Text("Colore del filo") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    DisegnoBobina(if (hexValido(hex)) hex else "#808080", Modifier.size(width = 56.dp, height = 68.dp))
                    Spacer(Modifier.width(12.dp))
                    OutlinedTextField(hex, { v ->
                        daHex("#" + v.uppercase().filter { it in "0123456789ABCDEF" }.take(6))
                    }, Modifier.weight(1f), singleLine = true, label = { Text("Codice HEX") },
                        isError = !hexValido(hex),
                        supportingText = { Text(if (hexValido(hex)) "es. #FF6B00" else "6 cifre dopo il #", fontSize = 11.sp) })
                }
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    COLORI_RAPIDI.forEach { (n, h) ->
                        val sel = hex.equals(h, true)
                        Box(Modifier.size(34.dp).clip(CircleShape).background(colore(h))
                            .border(if (sel) 3.dp else 1.dp, if (sel) Arancione else Color.Gray, CircleShape)
                            .clickable { daHex(h); if (nome.isBlank() || nome in nomiRapidi) nome = n })
                    }
                }
                Text("Scala cromatica", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                ScalaCromatica(hsv[0], hsv[1]) { h, s -> daHsv(floatArrayOf(h, s, if (hsv[2] < 0.15f) 1f else hsv[2])) }
                Text("Luminosità", color = TestoSecondario, fontSize = 12.sp)
                BarraLuminosita(hsv) { daHsv(floatArrayOf(hsv[0], hsv[1], it)) }
                Text("Tocca un colore, scegli dalla scala cromatica o scrivi il codice HEX (lo trovi sul sito del produttore).",
                    color = TestoSecondario, fontSize = 12.sp)
            }
        },
        confirmButton = { TextButton(onClick = { onConferma(hex, nome) }, enabled = hexValido(hex)) { Text("OK") } },
        dismissButton = { TextButton(onClick = onAnnulla) { Text("Annulla") } })
}

// ========================================================================= Impostazioni
@Composable
fun SchermataImpostazioni(vm: AppViewModel) {
    val a = vm.archivio
    var url by rememberSaveable { mutableStateOf(a.urlScript) }
    var codice by rememberSaveable { mutableStateOf(a.codiceSegreto) }
    var chiave by rememberSaveable { mutableStateOf(a.chiaveGemini) }
    var modello by rememberSaveable { mutableStateOf(a.modelloGemini) }
    var elencoAperto by rememberSaveable { mutableStateOf<String?>(null) }
    elencoAperto?.let { DialogElenco(vm, it) { elencoAperto = null } }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("Impostazioni", fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Arancione)
        Text("Lingua", fontWeight = FontWeight.Bold)
        MenuFiltro(Lingua.NOMI[Lingua.codice] ?: "English", Lingua.NOMI.values.toList(), { nome ->
            val c = Lingua.NOMI.entries.firstOrNull { it.value == nome }?.key ?: "en"
            Lingua.imposta(c); a.lingua = c
        }, Modifier.fillMaxWidth())
        Spacer(Modifier.height(4.dp))
        Text("Elenchi", fontWeight = FontWeight.Bold)
        OutlinedButton(onClick = { elencoAperto = "materiali" }, Modifier.fillMaxWidth()) { Text("Aggiungi tipo filamento ad elenco") }
        OutlinedButton(onClick = { elencoAperto = "marche" }, Modifier.fillMaxWidth()) { Text("Aggiungi marca filamento ad elenco") }
        Spacer(Modifier.height(4.dp))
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

/** Aggiunge o elimina le marche ("marche") o i tipi di filamento ("materiali") dei menu; le modifiche vanno anche al PC. */
@Composable
private fun DialogElenco(vm: AppViewModel, elenco: String, onChiudi: () -> Unit) {
    var nuova by remember { mutableStateOf("") }
    // esito dell'ultima modifica, mostrato qui dentro (true = riuscita): un messaggio in fondo allo
    // schermo resterebbe nascosto dietro questa finestra
    var esito by remember { mutableStateOf<Pair<String, Boolean>?>(null) }
    var daEliminare by remember { mutableStateOf<String?>(null) }
    // "Tipo/Marca ... aggiunto all'elenco": compare per un attimo sopra la finestra
    var avviso by remember { mutableStateOf<String?>(null) }
    val marche = elenco == "marche"
    val voci = if (marche) Elenchi.marche.sortedBy { it.lowercase() } else Elenchi.materiali
    fun modifica(voce: String, aggiungi: Boolean) {
        esito = null
        vm.modificaElenco(elenco, voce, aggiungi) { testo, ok ->
            if (ok && aggiungi) avviso = testo else esito = testo to ok
        }?.let { esito = it to false }
    }
    fun aggiungi() {
        modifica(nuova, aggiungi = true)
        if (esito == null) nuova = ""
    }
    daEliminare?.let { v ->
        val n = vm.bobineConVoce(elenco, v)
        AlertDialog(
            onDismissRequest = { daEliminare = null },
            title = { Text(if (marche) "Eliminare la marca \"$v\" dall'elenco?" else "Eliminare il tipo \"$v\" dall'elenco?") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(if (marche) "Le eventuali bobine di marca \"$v\" verranno spostate in \"Altre\" nel filtro del magazzino."
                    else "Le eventuali bobine di tipo \"$v\" verranno spostate in \"Altri\" nel filtro del magazzino.")
                    if (n > 0) Text("Bobine interessate in magazzino: $n", color = Arancione)
                    Text(if (marche) "La marca scritta sulle bobine non cambia." else "Il tipo scritto sulle bobine non cambia.",
                        color = TestoSecondario, fontSize = 13.sp)
                }
            },
            confirmButton = { TextButton(onClick = { modifica(v, aggiungi = false); daEliminare = null }) { Text("Elimina", color = Rosso) } },
            dismissButton = { TextButton(onClick = { daEliminare = null }) { Text("Annulla") } },
        )
    }
    AlertDialog(
        onDismissRequest = onChiudi,
        title = { Text(if (elenco == "marche") "Marche filamento" else "Tipi di filamento") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Voci dei menu di Nuova bobina e dei filtri del magazzino. Le modifiche arrivano anche al PC.",
                    color = TestoSecondario, fontSize = 12.sp)
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    CampoCompatto(nuova, { nuova = it.take(Elenchi.lunghezzaMax(elenco)).let { t -> if (marche) t else t.uppercase() }; esito = null },
                        if (elenco == "marche") "Nuova marca" else "Nuovo tipo (es. PEEK)", Modifier.weight(1f))
                    Button(onClick = { aggiungi() }, colors = ButtonDefaults.buttonColors(containerColor = Arancione)) { Text("Aggiungi") }
                }
                avviso?.let { testo ->
                    LaunchedEffect(testo) { kotlinx.coroutines.delay(1600); avviso = null }
                    Popup(alignment = Alignment.Center) {
                        Row(Modifier.clip(RoundedCornerShape(12.dp)).background(Color(0xFF2E7D32))
                            .padding(horizontal = 18.dp, vertical = 12.dp), verticalAlignment = Alignment.CenterVertically) {
                            Text("✓", color = Color.White, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                            Spacer(Modifier.width(10.dp))
                            Text(testo, color = Color.White, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                }
                esito?.let { (testo, ok) -> Text(testo, color = if (ok) Color(0xFF81C784) else Color(0xFFE57373), fontSize = 13.sp) }
                LazyColumn(Modifier.heightIn(max = 360.dp)) {
                    items(voci, key = { it }) { v ->
                        Row(Modifier.fillMaxWidth().padding(vertical = 2.dp).clip(RoundedCornerShape(6.dp)).background(Card2)
                            .padding(start = 12.dp), verticalAlignment = Alignment.CenterVertically) {
                            Text(v, Modifier.weight(1f), fontSize = 15.sp)
                            TextButton(onClick = { daEliminare = v }) {
                                Text("Elimina", color = Rosso)
                            }
                        }
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = onChiudi) { Text("Chiudi") } },
    )
}

@Suppress("unused")
private val coloriEsito = listOf(Verde, Rosso)
