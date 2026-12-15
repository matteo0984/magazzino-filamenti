/**
 * Magazzino Filamenti - "ufficio postale" su Google Drive tra il programma PC e l'app Android.
 *
 * INSTALLAZIONE (una volta sola, circa 5 minuti):
 *  1. Vai su https://script.google.com  ->  "Nuovo progetto".
 *  2. Cancella il contenuto di Codice.gs e incolla TUTTO questo file.
 *  3. OBBLIGATORIO: sostituisci CAMBIA_QUESTO_CODICE qui sotto con un codice tuo (almeno 16 caratteri, lettere
 *     e numeri). Deve essere identico nel programma PC e nell'app. Finché non lo cambi lo script non funziona.
 *  4. Salva (icona dischetto), poi in alto a destra "Esegui il deployment" -> "Nuovo deployment":
 *       - Tipo: "App web"
 *       - Esegui come: "Me"
 *       - Chi ha accesso: "Chiunque"
 *     -> "Esegui il deployment", autorizza l'accesso al tuo Drive (Avanzate -> Vai al progetto).
 *  5. Copia l'"URL dell'app web" (finisce con /exec): va inserito nel programma PC e nell'app Android.
 *
 * I dati vengono salvati nella cartella "Magazzino Filamenti (sync)" del tuo Google Drive:
 *  - inventario.json        elenco bobine pubblicato dal PC
 *  - nuove/<id>.json        bobine registrate dal telefono, in attesa che il PC le importi
 *  - foto/<id>.jpg          foto dell'etichetta scattata dal telefono (cancellata quando la bobina e' esaurita;
 *                           all'avvio il PC fa cancellare anche quelle che non appartengono a nessuna bobina)
 *  - esiti.json             numeri assegnati dal PC alle bobine importate (ultimi 200)
 *  - note/<bobina>.json     note scritte dal telefono, in attesa che il PC le registri
 *  - cambi_foto/<bobina>.json  foto cambiata o tolta dal telefono, in attesa che il PC la registri
 *  - operazioni/<id>.json  modifiche fatte dal telefono (elimina, ricalibra, essiccata...) in attesa del PC
 *
 * Se modifichi lo script dopo il primo deployment: "Gestisci deployment" -> matita -> Versione "Nuova versione".
 */

var CODICE_SEGRETO = "CAMBIA_QUESTO_CODICE";
var NOME_CARTELLA = "Magazzino Filamenti (sync)";

function codiceImpostato_() {
  return CODICE_SEGRETO !== "CAMBIA_QUESTO_CODICE" && CODICE_SEGRETO.length >= 16;
}

function doGet(e) {
  return risposta_({ ok: true, servizio: "Magazzino Filamenti", ora: new Date().toISOString(),
                     codice_segreto_impostato: codiceImpostato_(),
                     nota: "Usa POST con il codice segreto" });
}

function doPost(e) {
  var dati;
  try {
    dati = JSON.parse(e.postData.contents);
  } catch (err) {
    return risposta_({ ok: false, errore: "JSON non valido" });
  }
  if (!codiceImpostato_()) {
    return risposta_({ ok: false, errore: "Imposta CODICE_SEGRETO nello script (almeno 16 caratteri) e ripubblicalo" });
  }
  if (!dati || dati.token !== CODICE_SEGRETO) {
    return risposta_({ ok: false, errore: "Codice segreto errato" });
  }
  var lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    switch (dati.azione) {
      case "ping":
        return risposta_({ ok: true, ora: new Date().toISOString() });
      case "carica_inventario":
        scriviJson_(cartella_(), "inventario.json", dati.inventario || {});
        return risposta_({ ok: true });
      case "leggi_inventario":
        return risposta_({ ok: true, inventario: leggiJson_(cartella_(), "inventario.json", null),
                           in_attesa: idInAttesa_(), esiti: leggiJson_(cartella_(), "esiti.json", []),
                           // modifiche del telefono non ancora registrate dal PC: il telefono le riapplica
                           in_sospeso: { note: leggiCartellaJson_("note"), cambi_foto: leggiCartellaJson_("cambi_foto"),
                                         operazioni: leggiCartellaJson_("operazioni") } });
      case "nuova_bobina":
        return risposta_(nuovaBobina_(dati));
      case "leggi_nuove":
        return risposta_({ ok: true, nuove: leggiNuove_() });
      case "conferma_nuove":
        return risposta_(confermaNuove_(dati.esiti || []));
      case "leggi_foto":
        return risposta_(leggiFoto_(dati.nome));
      case "elimina_foto":
        return risposta_(eliminaFoto_(dati.nomi || []));
      case "pulisci_foto":
        return risposta_(pulisciFoto_(dati.in_uso || []));
      case "salva_nota":
        return risposta_(salvaNota_(dati));
      case "leggi_note":
        return risposta_({ ok: true, note: leggiNote_() });
      case "conferma_note":
        return risposta_(confermaNote_(dati.bobine || []));
      case "imposta_foto":
        return risposta_(impostaFoto_(dati));
      case "leggi_cambi_foto":
        return risposta_({ ok: true, cambi: leggiCartellaJson_("cambi_foto") });
      case "conferma_cambi_foto":
        return risposta_(confermaCambiFoto_(dati.bobine || []));
      case "operazione":
        return risposta_(salvaOperazione_(dati.operazione || {}));
      case "leggi_operazioni":
        return risposta_({ ok: true, operazioni: leggiCartellaJson_("operazioni") });
      case "conferma_operazioni":
        return risposta_(confermaOperazioni_(dati.id || []));
      default:
        return risposta_({ ok: false, errore: "Azione sconosciuta: " + dati.azione });
    }
  } catch (err) {
    return risposta_({ ok: false, errore: String(err) });
  } finally {
    lock.releaseLock();
  }
}

// ---------------------------------------------------------------------------
function nuovaBobina_(dati) {
  var b = dati.bobina || {};
  var id = String(b.id_telefono || "").replace(/[^A-Za-z0-9_-]/g, "");
  if (!id) return { ok: false, errore: "id_telefono mancante" };
  b.ricevuta = new Date().toISOString();
  if (dati.foto_jpeg_base64) {
    var foto = sottocartella_("foto");
    var blob = Utilities.newBlob(Utilities.base64Decode(dati.foto_jpeg_base64), "image/jpeg", id + ".jpg");
    eliminaFile_(foto, id + ".jpg");
    b.foto_id = foto.createFile(blob).getId();
  }
  scriviJson_(sottocartella_("nuove"), id + ".json", b);
  return { ok: true, id_telefono: id };
}

function leggiNuove_() {
  var it = sottocartella_("nuove").getFiles();
  var out = [];
  while (it.hasNext()) {
    var f = it.next();
    if (!/\.json$/.test(f.getName())) continue;
    try { out.push(JSON.parse(f.getBlob().getDataAsString("UTF-8"))); } catch (err) {}
  }
  out.sort(function (a, b) { return String(a.ricevuta).localeCompare(String(b.ricevuta)); });
  return out;
}

function idInAttesa_() {
  var it = sottocartella_("nuove").getFiles();
  var out = [];
  while (it.hasNext()) {
    var n = it.next().getName();
    if (/\.json$/.test(n)) out.push(n.replace(/\.json$/, ""));
  }
  return out;
}

function confermaNuove_(esiti) {
  var nuove = sottocartella_("nuove");
  var storico = leggiJson_(cartella_(), "esiti.json", []);
  esiti.forEach(function (es) {
    var id = String(es.id_telefono || "").replace(/[^A-Za-z0-9_-]/g, "");
    if (!id) return;
    eliminaFile_(nuove, id + ".json");
    es.data = new Date().toISOString();
    storico.push(es);
  });
  scriviJson_(cartella_(), "esiti.json", storico.slice(-200));
  return { ok: true, confermate: esiti.length };
}

// --------------------------------------------------------------- foto e note
function nomeFoto_(nome) {
  nome = String(nome || "");
  return /^[A-Za-z0-9_-]{1,80}\.jpg$/.test(nome) ? nome : "";
}

function leggiFoto_(nome) {
  nome = nomeFoto_(nome);
  if (!nome) return { ok: false, errore: "Nome foto non valido" };
  var it = sottocartella_("foto").getFilesByName(nome);
  if (!it.hasNext()) return { ok: true, trovata: false };
  return { ok: true, trovata: true, foto_jpeg_base64: Utilities.base64Encode(it.next().getBlob().getBytes()) };
}

function eliminaFoto_(nomi) {
  var foto = sottocartella_("foto");
  var eliminate = [];
  nomi.forEach(function (n) {
    n = nomeFoto_(n);
    if (!n) return;
    eliminaFile_(foto, n);
    eliminate.push(n);
  });
  return { ok: true, eliminate: eliminate };
}

// Foto rimaste su Drive senza bobina (per esempio dopo aver reinstallato da zero il programma PC).
// Il PC manda le foto che usa; restano anche quelle di bobine e cambi foto ancora in attesa del PC
// e quelle caricate nell'ultima ora. Le altre vanno nel cestino di Drive.
function pulisciFoto_(inUso) {
  var tieni = {};
  inUso.forEach(function (n) { tieni[String(n)] = true; });
  leggiNuove_().forEach(function (b) {
    tieni[String(b.id_telefono || "").replace(/[^A-Za-z0-9_-]/g, "") + ".jpg"] = true;
  });
  leggiCartellaJson_("cambi_foto").forEach(function (c) { if (c.foto) tieni[String(c.foto)] = true; });
  var limite = Date.now() - 60 * 60 * 1000;
  var it = sottocartella_("foto").getFiles();
  var eliminate = [];
  while (it.hasNext()) {
    var f = it.next();
    var n = f.getName();
    if (tieni[n] || f.getDateCreated().getTime() > limite) continue;
    f.setTrashed(true);
    eliminate.push(n);
  }
  return { ok: true, eliminate: eliminate };
}

function salvaNota_(dati) {
  var id = parseInt(dati.bobina_id, 10);
  if (!(id > 0)) return { ok: false, errore: "bobina_id mancante" };
  var testo = String(dati.note || "").slice(0, 2000);
  scriviJson_(sottocartella_("note"), id + ".json",
              { bobina_id: id, note: testo, data: new Date().toISOString() });
  return { ok: true };
}

function leggiNote_() {
  return leggiCartellaJson_("note");
}

function leggiCartellaJson_(nomeCartella) {
  var it = sottocartella_(nomeCartella).getFiles();
  var out = [];
  while (it.hasNext()) {
    var f = it.next();
    if (!/\.json$/.test(f.getName())) continue;
    try { out.push(JSON.parse(f.getBlob().getDataAsString("UTF-8"))); } catch (err) {}
  }
  out.sort(function (a, b) { return String(a.data).localeCompare(String(b.data)); });
  return out;
}

function confermaNote_(bobine) {
  var cartella = sottocartella_("note");
  bobine.forEach(function (id) {
    id = parseInt(id, 10);
    if (id > 0) eliminaFile_(cartella, id + ".json");
  });
  return { ok: true };
}

// Foto cambiata (foto_jpeg_base64) o tolta (vuoto) dal telefono per una bobina gia' registrata.
function impostaFoto_(dati) {
  var id = parseInt(dati.bobina_id, 10);
  if (!(id > 0)) return { ok: false, errore: "bobina_id mancante" };
  var cambi = sottocartella_("cambi_foto");
  var foto = sottocartella_("foto");
  // un cambio precedente non ancora registrato dal PC viene sostituito: la sua foto non serve piu'
  var prima = leggiJson_(cambi, id + ".json", null);
  if (prima && nomeFoto_(prima.foto)) eliminaFile_(foto, prima.foto);
  var nome = "";
  if (dati.foto_jpeg_base64) {
    nome = "b" + id + "_" + Utilities.formatDate(new Date(), "UTC", "yyyyMMddHHmmss") + ".jpg";
    foto.createFile(Utilities.newBlob(Utilities.base64Decode(dati.foto_jpeg_base64), "image/jpeg", nome));
  }
  scriviJson_(cambi, id + ".json", { bobina_id: id, foto: nome, data: new Date().toISOString() });
  return { ok: true, foto: nome };
}

function confermaCambiFoto_(bobine) {
  var cartella = sottocartella_("cambi_foto");
  bobine.forEach(function (id) {
    id = parseInt(id, 10);
    if (id > 0) eliminaFile_(cartella, id + ".json");
  });
  return { ok: true };
}

// Modifica fatta dal telefono su una bobina (tipo: elimina, ricalibra, essiccata, ...): resta in
// attesa finche' il PC non la registra. Il PC decide cosa fare con ogni tipo, quindi nuove
// operazioni non richiedono di aggiornare questo script.
function idOperazione_(id) {
  id = String(id || "").replace(/[^A-Za-z0-9_-]/g, "");
  return id.length >= 8 && id.length <= 80 ? id : "";
}

function salvaOperazione_(op) {
  var id = idOperazione_(op.id);
  if (!id) return { ok: false, errore: "id operazione mancante" };
  if (!(parseInt(op.bobina_id, 10) > 0) || !op.tipo) return { ok: false, errore: "Operazione incompleta" };
  op.ricevuta = new Date().toISOString();
  if (!op.data) op.data = op.ricevuta;
  var testo = JSON.stringify(op);
  if (testo.length > 5000) return { ok: false, errore: "Operazione troppo grande" };
  scriviJson_(sottocartella_("operazioni"), id + ".json", op);
  return { ok: true, id: id };
}

function confermaOperazioni_(ids) {
  var cartella = sottocartella_("operazioni");
  ids.forEach(function (id) {
    id = idOperazione_(id);
    if (id) eliminaFile_(cartella, id + ".json");
  });
  return { ok: true };
}

// ---------------------------------------------------------------------------
function cartella_() {
  var props = PropertiesService.getScriptProperties();
  var id = props.getProperty("CARTELLA_ID");
  if (id) {
    try { return DriveApp.getFolderById(id); } catch (err) {}
  }
  var it = DriveApp.getFoldersByName(NOME_CARTELLA);
  var c = it.hasNext() ? it.next() : DriveApp.createFolder(NOME_CARTELLA);
  props.setProperty("CARTELLA_ID", c.getId());
  return c;
}

function sottocartella_(nome) {
  var c = cartella_();
  var it = c.getFoldersByName(nome);
  return it.hasNext() ? it.next() : c.createFolder(nome);
}

function leggiJson_(cartella, nome, predefinito) {
  var it = cartella.getFilesByName(nome);
  if (!it.hasNext()) return predefinito;
  try { return JSON.parse(it.next().getBlob().getDataAsString("UTF-8")); } catch (err) { return predefinito; }
}

function scriviJson_(cartella, nome, oggetto) {
  var testo = JSON.stringify(oggetto);
  var it = cartella.getFilesByName(nome);
  if (it.hasNext()) {
    var f = it.next();
    f.setContent(testo);
    while (it.hasNext()) it.next().setTrashed(true);  // eventuali duplicati
  } else {
    cartella.createFile(nome, testo, "application/json");
  }
}

function eliminaFile_(cartella, nome) {
  var it = cartella.getFilesByName(nome);
  while (it.hasNext()) it.next().setTrashed(true);
}

function risposta_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
