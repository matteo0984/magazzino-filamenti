"""Traduzioni dell'interfaccia (programma Windows; la stessa tabella genera quella dell'app Android).

Le chiavi sono i testi italiani cosi' come compaiono a schermo; "{}" sta per un valore variabile
(numero, nome file, ...). tr() traduce un testo gia' composto: prima cerca la frase esatta, poi i
modelli con "{}" (i valori trovati vengono a loro volta tradotti se sono frasi note).

Le scritte dei widget customtkinter, i titoli delle finestre e i messaggi vengono tradotti in
automatico da installa_tkinter(): non serve toccare ogni punto del codice.
"""
from __future__ import annotations

import re

LINGUE = {"en": "English", "es": "Español", "fr": "Français", "de": "Deutsch", "it": "Italiano"}
ORDINE = ("en", "es", "fr", "de")
PREDEFINITA = "en"

# Testo italiano -> (inglese, spagnolo, francese, tedesco)
TRADUZIONI: dict[str, tuple[str, str, str, str]] = {
    # ---------------------------------------------------------------- generali
    "Magazzino Filamenti": ("Filament Inventory", "Almacén de Filamentos", "Stock de Filaments", "Filamentlager"),
    "Magazzino Bobine": ("Spool Inventory", "Almacén de bobinas", "Stock de bobines", "Spulenlager"),
    "Magazzino": ("Inventory", "Almacén", "Stock", "Lager"),
    "Stampanti": ("Printers", "Impresoras", "Imprimantes", "Drucker"),
    "Storico & Impostazioni": ("History & Settings", "Historial y ajustes", "Historique et réglages", "Verlauf & Einstellungen"),
    "Impostazioni": ("Settings", "Ajustes", "Réglages", "Einstellungen"),
    "Dettagli": ("Details", "Detalles", "Détails", "Details"),
    "Elimina": ("Delete", "Eliminar", "Supprimer", "Löschen"),
    "Annulla": ("Cancel", "Cancelar", "Annuler", "Abbrechen"),
    "Chiudi": ("Close", "Cerrar", "Fermer", "Schließen"),
    "Salva": ("Save", "Guardar", "Enregistrer", "Speichern"),
    "Cancella": ("Delete", "Borrar", "Effacer", "Löschen"),
    "Cambia": ("Change", "Cambiar", "Changer", "Ändern"),
    "cambia": ("change", "cambiar", "changer", "ändern"),
    "OK": ("OK", "OK", "OK", "OK"),
    "Errore": ("Error", "Error", "Erreur", "Fehler"),
    "Errore: {}": ("Error: {}", "Error: {}", "Erreur : {}", "Fehler: {}"),
    "Nome": ("Name", "Nombre", "Nom", "Name"),
    "Tipo": ("Type", "Tipo", "Type", "Typ"),
    "Utente": ("User", "Usuario", "Utilisateur", "Benutzer"),
    "Marca": ("Brand", "Marca", "Marque", "Marke"),
    "Materiale": ("Material", "Material", "Matériau", "Material"),
    "Colore": ("Color", "Color", "Couleur", "Farbe"),
    "Note": ("Notes", "Notas", "Notes", "Notizen"),
    "Foto": ("Photo", "Foto", "Photo", "Foto"),
    "Modello": ("Model", "Modelo", "Modèle", "Modell"),
    "Stampante": ("Printer", "Impresora", "Imprimante", "Drucker"),
    "Bobina": ("Spool", "Bobina", "Bobine", "Spule"),
    "Grammi": ("Grams", "Gramos", "Grammes", "Gramm"),
    "Esito": ("Result", "Resultado", "Résultat", "Ergebnis"),
    "Data/Ora": ("Date/Time", "Fecha/Hora", "Date/Heure", "Datum/Zeit"),
    "File": ("File", "Archivo", "Fichier", "Datei"),
    "Lingua": ("Language", "Idioma", "Langue", "Sprache"),
    "mai": ("never", "nunca", "jamais", "nie"),
    "(senza nome)": ("(no name)", "(sin nombre)", "(sans nom)", "(ohne Namen)"),
    "— Nessuna —": ("— None —", "— Ninguna —", "— Aucune —", "— Keine —"),
    "Luminosità": ("Brightness", "Brillo", "Luminosité", "Helligkeit"),
    "Scatta": ("Take photo", "Hacer foto", "Prendre", "Aufnehmen"),
    "Galleria": ("Gallery", "Galería", "Galerie", "Galerie"),
    "Togli": ("Remove", "Quitar", "Retirer", "Entfernen"),

    # ---------------------------------------------------------------- lingua
    "Tocca la foto per ingrandirla": ("Tap the photo to enlarge it", "Toca la foto para ampliarla", "Touchez la photo pour l'agrandir", "Foto antippen zum Vergrößern"),
    "Due dita per ingrandire · doppio tocco per zoom": ("Pinch to zoom · double-tap to zoom", "Pellizca para ampliar · doble toque para zoom",
                                                          "Pincez pour agrandir · double toucher pour zoomer", "Mit zwei Fingern vergrößern · Doppeltippen zum Zoomen"),
    "La lingua cambia al prossimo avvio del programma. Riavviarlo adesso?": (
        "The language changes the next time the program starts. Restart it now?",
        "El idioma cambia la próxima vez que se inicie el programa. ¿Reiniciarlo ahora?",
        "La langue change au prochain démarrage du programme. Le redémarrer maintenant ?",
        "Die Sprache ändert sich beim nächsten Programmstart. Jetzt neu starten?"),
    "Lingua dell'interfaccia": ("Interface language", "Idioma de la interfaz", "Langue de l'interface", "Sprache der Oberfläche"),

    # ---------------------------------------------------------------- filtri
    "Tutti i tipi": ("All types", "Todos los tipos", "Tous les types", "Alle Typen"),
    "Tutte le marche": ("All brands", "Todas las marcas", "Toutes les marques", "Alle Marken"),
    "Altri": ("Other", "Otros", "Autres", "Andere"),
    "Altre": ("Other", "Otras", "Autres", "Andere"),
    "Altra": ("Other", "Otra", "Autre", "Andere"),
    "Tipo non in elenco (scrivilo a mano)": ("Type not in the list (type it)", "Tipo no incluido (escríbelo)",
                                              "Type hors liste (saisissez-le)", "Typ nicht in der Liste (eintippen)"),
    # ---------------------------------------------------------------- elenchi marche e tipi
    "Elenchi": ("Lists", "Listas", "Listes", "Listen"),
    "Aggiungi marca filamento ad elenco": ("Add filament brand to list", "Añadir marca de filamento a la lista",
                                           "Ajouter une marque de filament à la liste", "Filamentmarke zur Liste hinzufügen"),
    "Aggiungi tipo filamento ad elenco": ("Add filament type to list", "Añadir tipo de filamento a la lista",
                                          "Ajouter un type de filament à la liste", "Filamenttyp zur Liste hinzufügen"),
    "Marche filamento": ("Filament brands", "Marcas de filamento", "Marques de filament", "Filamentmarken"),
    "Tipi di filamento": ("Filament types", "Tipos de filamento", "Types de filament", "Filamenttypen"),
    "Nuova marca": ("New brand", "Nueva marca", "Nouvelle marque", "Neue Marke"),
    "Nuovo tipo (es. PEEK)": ("New type (e.g. PEEK)", "Nuevo tipo (p. ej. PEEK)", "Nouveau type (ex. PEEK)",
                              "Neuer Typ (z. B. PEEK)"),
    "Voci dei menu di Nuova bobina e dei filtri del magazzino. Le modifiche arrivano anche all'app Android.": (
        "Entries of the New spool menus and of the warehouse filters. Changes also reach the Android app.",
        "Opciones de los menús de Nueva bobina y de los filtros del almacén. Los cambios llegan también a la app Android.",
        "Entrées des menus Nouvelle bobine et des filtres du stock. Les modifications arrivent aussi sur l'app Android.",
        "Einträge der Menüs Neue Spule und der Lagerfilter. Änderungen erreichen auch die Android-App."),
    "Voci dei menu di Nuova bobina e dei filtri del magazzino. Le modifiche arrivano anche al PC.": (
        "Entries of the New spool menus and of the warehouse filters. Changes also reach the PC.",
        "Opciones de los menús de Nueva bobina y de los filtros del almacén. Los cambios llegan también al PC.",
        "Entrées des menus Nouvelle bobine et des filtres du stock. Les modifications arrivent aussi sur le PC.",
        "Einträge der Menüs Neue Spule und der Lagerfilter. Änderungen erreichen auch den PC."),
    "Aggiungi": ("Add", "Añadir", "Ajouter", "Hinzufügen"),
    "Marca \"{}\" aggiunta all'elenco": ("Brand \"{}\" added to the list", "Marca \"{}\" añadida a la lista",
                                        "Marque \"{}\" ajoutée à la liste", "Marke \"{}\" zur Liste hinzugefügt"),
    "Marca \"{}\" tolta dall'elenco": ("Brand \"{}\" removed from the list", "Marca \"{}\" quitada de la lista",
                                      "Marque \"{}\" retirée de la liste", "Marke \"{}\" aus der Liste entfernt"),
    "Tipo \"{}\" aggiunto all'elenco": ("Type \"{}\" added to the list", "Tipo \"{}\" añadido a la lista",
                                       "Type \"{}\" ajouté à la liste", "Typ \"{}\" zur Liste hinzugefügt"),
    "Tipo \"{}\" tolto dall'elenco": ("Type \"{}\" removed from the list", "Tipo \"{}\" quitado de la lista",
                                     "Type \"{}\" retiré de la liste", "Typ \"{}\" aus der Liste entfernt"),
    "Marca \"{}\" aggiunta all'elenco dal telefono": ("Brand \"{}\" added to the list from the phone",
                                                     "Marca \"{}\" añadida a la lista desde el teléfono",
                                                     "Marque \"{}\" ajoutée à la liste depuis le téléphone",
                                                     "Marke \"{}\" vom Telefon zur Liste hinzugefügt"),
    "Marca \"{}\" tolta dall'elenco dal telefono": ("Brand \"{}\" removed from the list from the phone",
                                                   "Marca \"{}\" quitada de la lista desde el teléfono",
                                                   "Marque \"{}\" retirée de la liste depuis le téléphone",
                                                   "Marke \"{}\" vom Telefon aus der Liste entfernt"),
    "Tipo \"{}\" aggiunto all'elenco dal telefono": ("Type \"{}\" added to the list from the phone",
                                                    "Tipo \"{}\" añadido a la lista desde el teléfono",
                                                    "Type \"{}\" ajouté à la liste depuis le téléphone",
                                                    "Typ \"{}\" vom Telefon zur Liste hinzugefügt"),
    "Tipo \"{}\" tolto dall'elenco dal telefono": ("Type \"{}\" removed from the list from the phone",
                                                  "Tipo \"{}\" quitado de la lista desde el teléfono",
                                                  "Type \"{}\" retiré de la liste depuis le téléphone",
                                                  "Typ \"{}\" vom Telefon aus der Liste entfernt"),
    "Eliminare la marca \"{}\" dall'elenco?": ("Delete the brand \"{}\" from the list?",
                                              "¿Eliminar la marca \"{}\" de la lista?",
                                              "Supprimer la marque \"{}\" de la liste ?",
                                              "Marke \"{}\" aus der Liste löschen?"),
    "Eliminare il tipo \"{}\" dall'elenco?": ("Delete the type \"{}\" from the list?",
                                             "¿Eliminar el tipo \"{}\" de la lista?",
                                             "Supprimer le type \"{}\" de la liste ?",
                                             "Typ \"{}\" aus der Liste löschen?"),
    "Le eventuali bobine di marca \"{}\" verranno spostate in \"Altre\" nel filtro del magazzino.": (
        "Any spools of the brand \"{}\" will be moved to \"Other\" in the warehouse filter.",
        "Las bobinas de la marca \"{}\" pasarán a \"Otras\" en el filtro del almacén.",
        "Les bobines de la marque \"{}\" seront déplacées dans \"Autres\" dans le filtre du stock.",
        "Spulen der Marke \"{}\" werden im Lagerfilter unter \"Andere\" eingeordnet."),
    "Le eventuali bobine di tipo \"{}\" verranno spostate in \"Altri\" nel filtro del magazzino.": (
        "Any spools of the type \"{}\" will be moved to \"Other\" in the warehouse filter.",
        "Las bobinas del tipo \"{}\" pasarán a \"Otros\" en el filtro del almacén.",
        "Les bobines du type \"{}\" seront déplacées dans \"Autres\" dans le filtre du stock.",
        "Spulen des Typs \"{}\" werden im Lagerfilter unter \"Andere\" eingeordnet."),
    "Bobine interessate in magazzino: {}": ("Spools affected in the warehouse: {}", "Bobinas afectadas en el almacén: {}",
                                            "Bobines concernées dans le stock : {}", "Betroffene Spulen im Lager: {}"),
    "La marca scritta sulle bobine non cambia.": ("The brand written on the spools does not change.",
                                                  "La marca escrita en las bobinas no cambia.",
                                                  "La marque inscrite sur les bobines ne change pas.",
                                                  "Die auf den Spulen eingetragene Marke ändert sich nicht."),
    "Il tipo scritto sulle bobine non cambia.": ("The type written on the spools does not change.",
                                                 "El tipo escrito en las bobinas no cambia.",
                                                 "Le type inscrit sur les bobines ne change pas.",
                                                 "Der auf den Spulen eingetragene Typ ändert sich nicht."),
    "Scrivi il nome da aggiungere": ("Type the name to add", "Escribe el nombre que quieres añadir",
                                     "Saisissez le nom à ajouter", "Namen zum Hinzufügen eingeben"),
    "\"{}\" non si può usare come nome": ("\"{}\" cannot be used as a name", "\"{}\" no se puede usar como nombre",
                                         "\"{}\" ne peut pas servir de nom", "\"{}\" kann nicht als Name verwendet werden"),
    "\"{}\" è già nell'elenco": ("\"{}\" is already in the list", "\"{}\" ya está en la lista",
                                "\"{}\" est déjà dans la liste", "\"{}\" ist bereits in der Liste"),
    "L'elenco deve contenere almeno una voce": ("The list must contain at least one entry",
                                                "La lista debe contener al menos un elemento",
                                                "La liste doit contenir au moins une entrée",
                                                "Die Liste muss mindestens einen Eintrag enthalten"),
    "Scegli la marca": ("Choose the brand", "Elige la marca", "Choisissez la marque", "Marke wählen"),
    "Marca non in elenco (scrivila a mano)": ("Brand not in the list (type it)", "Marca no incluida (escríbela)",
                                               "Marque hors liste (saisissez-la)", "Marke nicht in der Liste (eintippen)"),
    "ALTRO": ("OTHER", "OTRO", "AUTRE", "ANDERE"),
    "Tutti": ("All", "Todos", "Tous", "Alle"),
    "Cerca marca, colore, numero": ("Search brand, color, number", "Buscar marca, color, número",
                                    "Rechercher marque, couleur, numéro", "Marke, Farbe, Nummer suchen"),

    # ---------------------------------------------------------------- colori rapidi
    "Nero": ("Black", "Negro", "Noir", "Schwarz"),
    "Bianco": ("White", "Blanco", "Blanc", "Weiß"),
    "Grigio": ("Gray", "Gris", "Gris", "Grau"),
    "Argento": ("Silver", "Plata", "Argent", "Silber"),
    "Rosso": ("Red", "Rojo", "Rouge", "Rot"),
    "Arancione": ("Orange", "Naranja", "Orange", "Orange"),
    "Giallo": ("Yellow", "Amarillo", "Jaune", "Gelb"),
    "Oro": ("Gold", "Oro", "Or", "Gold"),
    "Verde": ("Green", "Verde", "Vert", "Grün"),
    "Blu": ("Blue", "Azul", "Bleu", "Blau"),
    "Azzurro": ("Light blue", "Celeste", "Bleu clair", "Hellblau"),
    "Viola": ("Purple", "Morado", "Violet", "Lila"),
    "Rosa": ("Pink", "Rosa", "Rose", "Rosa"),
    "Marrone": ("Brown", "Marrón", "Marron", "Braun"),
    "Beige": ("Beige", "Beige", "Beige", "Beige"),
    "Trasparente": ("Transparent", "Transparente", "Transparent", "Transparent"),

    # ---------------------------------------------------------------- magazzino (PC)
    "Nuova Bobina": ("New Spool", "Nueva bobina", "Nouvelle bobine", "Neue Spule"),
    "Nuova bobina": ("New spool", "Nueva bobina", "Nouvelle bobine", "Neue Spule"),
    "{} bobine mostrate — {} kg totali — prossimi numeri liberi: {}": (
        "{} spools shown — {} kg total — next free numbers: {}",
        "{} bobinas mostradas — {} kg en total — próximos números libres: {}",
        "{} bobines affichées — {} kg au total — prochains numéros libres : {}",
        "{} Spulen angezeigt — {} kg gesamt — nächste freie Nummern: {}"),
    "Nessuna bobina. Usa 'Nuova Bobina' per iniziare.": (
        "No spools. Use 'New Spool' to get started.", "No hay bobinas. Usa 'Nueva bobina' para empezar.",
        "Aucune bobine. Utilisez « Nouvelle bobine » pour commencer.", "Keine Spulen. Mit „Neue Spule“ beginnen."),
    "Residuo {} g   |   Lordo teorico {} g   |   Essiccata: {}{}": (
        "Remaining {} g   |   Theoretical gross {} g   |   Dried: {}{}",
        "Restante {} g   |   Bruto teórico {} g   |   Secada: {}{}",
        "Restant {} g   |   Brut théorique {} g   |   Séchée : {}{}",
        "Rest {} g   |   Brutto (theor.) {} g   |   Getrocknet: {}{}"),
    "{}   [ESAURITA — era #{}]": ("{}   [EMPTY — was #{}]", "{}   [AGOTADA — era #{}]",
                                  "{}   [ÉPUISÉE — était #{}]", "{}   [LEER — war #{}]"),
    "Ricalibra Bilancia": ("Recalibrate (scale)", "Recalibrar (báscula)", "Recalibrer (balance)", "Neu wiegen"),
    "⚖  Ricalibra Bilancia": ("⚖  Recalibrate (scale)", "⚖  Recalibrar (báscula)", "⚖  Recalibrer (balance)", "⚖  Neu wiegen"),
    "Essiccata Oggi": ("Dried Today", "Secada hoy", "Séchée aujourd'hui", "Heute getrocknet"),
    "Gestione bobina": ("Spool management", "Gestión de la bobina", "Gestion de la bobine", "Spulenverwaltung"),
    "Bobina #{}: peso LORDO attuale sulla bilancia (g)?\nVerra' sottratta la tara di {} g.": (
        "Spool #{}: current GROSS weight on the scale (g)?\nThe tare of {} g will be subtracted.",
        "Bobina #{}: ¿peso BRUTO actual en la báscula (g)?\nSe restará la tara de {} g.",
        "Bobine #{} : poids BRUT actuel sur la balance (g) ?\nLa tare de {} g sera soustraite.",
        "Spule #{}: aktuelles BRUTTOGEWICHT auf der Waage (g)?\nDas Leergewicht von {} g wird abgezogen."),
    "Bobina #{} ricalibrata: {} -> {} g": ("Spool #{} recalibrated: {} -> {} g", "Bobina #{} recalibrada: {} -> {} g",
                                           "Bobine #{} recalibrée : {} -> {} g", "Spule #{} neu gewogen: {} -> {} g"),
    "Bobina #{} segnata come essiccata oggi": ("Spool #{} marked as dried today", "Bobina #{} marcada como secada hoy",
                                               "Bobine #{} marquée séchée aujourd'hui", "Spule #{} als heute getrocknet markiert"),
    "Bobina #{} {} eliminata: numero di nuovo libero": (
        "Spool #{} {} deleted: number free again", "Bobina #{} {} eliminada: número libre de nuevo",
        "Bobine #{} {} supprimée : numéro à nouveau libre", "Spule #{} {} gelöscht: Nummer wieder frei"),
    "Note della bobina #{} salvate": ("Notes of spool #{} saved", "Notas de la bobina #{} guardadas",
                                      "Notes de la bobine #{} enregistrées", "Notizen der Spule #{} gespeichert"),
    "Note della bobina #{} cancellate": ("Notes of spool #{} deleted", "Notas de la bobina #{} borradas",
                                         "Notes de la bobine #{} effacées", "Notizen der Spule #{} gelöscht"),
    "Elimina bobina": ("Delete spool", "Eliminar bobina", "Supprimer la bobine", "Spule löschen"),
    "Eliminare definitivamente la bobina #{} {}?\n\nVerranno cancellati i dati della bobina, le note e la foto (anche da Google Drive e dal telefono). Il numero #{} tornera' libero.\nLo storico dei consumi resta.\n\nL'operazione non si puo' annullare.": (
        "Permanently delete spool #{} {}?\n\nThe spool data, notes and photo will be deleted (also from Google Drive and the phone). Number #{} will be free again.\nThe usage history is kept.\n\nThis cannot be undone.",
        "¿Eliminar definitivamente la bobina #{} {}?\n\nSe borrarán los datos de la bobina, las notas y la foto (también de Google Drive y del teléfono). El número #{} quedará libre.\nEl historial de consumos se conserva.\n\nLa operación no se puede deshacer.",
        "Supprimer définitivement la bobine #{} {} ?\n\nLes données de la bobine, les notes et la photo seront effacées (aussi de Google Drive et du téléphone). Le numéro #{} sera à nouveau libre.\nL'historique des consommations est conservé.\n\nCette opération est irréversible.",
        "Spule #{} {} endgültig löschen?\n\nSpulendaten, Notizen und Foto werden gelöscht (auch aus Google Drive und vom Telefon). Die Nummer #{} wird wieder frei.\nDer Verbrauchsverlauf bleibt erhalten.\n\nDas kann nicht rückgängig gemacht werden."),
    "Dettagli bobina #{}": ("Spool details #{}", "Detalles de la bobina #{}", "Détails de la bobine #{}", "Spulendetails #{}"),
    "Residuo {} g  ·  tara {} g  ·  essiccata: {}": ("Remaining {} g  ·  tare {} g  ·  dried: {}",
                                                    "Restante {} g  ·  tara {} g  ·  secada: {}",
                                                    "Restant {} g  ·  tare {} g  ·  séchée : {}",
                                                    "Rest {} g  ·  Leergewicht {} g  ·  getrocknet: {}"),
    "Apri foto a schermo intero": ("Open photo full screen", "Abrir foto a pantalla completa",
                                   "Ouvrir la photo en plein écran", "Foto im Vollbild öffnen"),
    "Caricamento della foto da Google Drive...": ("Loading photo from Google Drive...", "Cargando la foto desde Google Drive...",
                                                  "Chargement de la photo depuis Google Drive...", "Foto wird aus Google Drive geladen..."),
    "Nessuna foto.\nLe foto arrivano dalle bobine registrate con l'app Android.": (
        "No photo.\nPhotos come from spools registered with the Android app.",
        "Sin foto.\nLas fotos llegan de las bobinas registradas con la app Android.",
        "Pas de photo.\nLes photos viennent des bobines enregistrées avec l'app Android.",
        "Kein Foto.\nFotos kommen von Spulen, die mit der Android-App erfasst wurden."),
    "Foto non disponibile:\n{}": ("Photo not available:\n{}", "Foto no disponible:\n{}", "Photo non disponible :\n{}", "Foto nicht verfügbar:\n{}"),
    "La foto non e' piu' presente su Google Drive.": ("The photo is no longer on Google Drive.", "La foto ya no está en Google Drive.",
                                                      "La photo n'est plus sur Google Drive.", "Das Foto ist nicht mehr in Google Drive."),
    "Foto non leggibile: {}": ("Photo not readable: {}", "Foto ilegible: {}", "Photo illisible : {}", "Foto nicht lesbar: {}"),
    "Lo script su Google Drive e' ancora la versione vecchia.\nIncolla il nuovo MagazzinoSync.gs e pubblicalo con\nGestisci deployment -> matita -> Versione: Nuova versione.": (
        "The script on Google Drive is still the old version.\nPaste the new MagazzinoSync.gs and publish it with\nManage deployments -> pencil -> Version: New version.",
        "El script de Google Drive sigue siendo la versión antigua.\nPega el nuevo MagazzinoSync.gs y publícalo con\nGestionar implementaciones -> lápiz -> Versión: Nueva versión.",
        "Le script sur Google Drive est encore l'ancienne version.\nCollez le nouveau MagazzinoSync.gs et publiez-le avec\nGérer les déploiements -> crayon -> Version : Nouvelle version.",
        "Das Skript in Google Drive ist noch die alte Version.\nNeues MagazzinoSync.gs einfügen und veröffentlichen über\nBereitstellungen verwalten -> Stift -> Version: Neue Version."),
    "Note e foto vengono cancellate quando la bobina viene eliminata.": (
        "Notes and photo are deleted when the spool is deleted.", "Las notas y la foto se borran al eliminar la bobina.",
        "Les notes et la photo sont effacées quand la bobine est supprimée.", "Notizen und Foto werden beim Löschen der Spule entfernt."),
    "Salva note": ("Save notes", "Guardar notas", "Enregistrer les notes", "Notizen speichern"),
    "Valore non valido": ("Invalid value", "Valor no válido", "Valeur non valide", "Ungültiger Wert"),
    "'{}' non e' un numero.": ("'{}' is not a number.", "'{}' no es un número.", "« {} » n'est pas un nombre.", "„{}“ ist keine Zahl."),

    # ---------------------------------------------------------------- nuova bobina
    "Numero (#)": ("Number (#)", "Número (#)", "Numéro (#)", "Nummer (#)"),
    "Primo libero: #{} — scrivilo sulla flangia\nOccupati: {}": (
        "First free: #{} — write it on the flange\nTaken: {}", "Primer libre: #{} — escríbelo en la brida\nOcupados: {}",
        "Premier libre : #{} — écrivez-le sur le flasque\nOccupés : {}", "Erste freie: #{} — auf den Flansch schreiben\nBelegt: {}"),
    "Primo libero: #{}\nscrivilo sulla flangia": ("First free: #{}\nwrite it on the flange", "Primer libre: #{}\nescríbelo en la brida",
                                                 "Premier libre : #{}\nécrivez-le sur le flasque", "Erste freie: #{}\nauf den Flansch schreiben"),
    "Variante (Silk, CF, Matte...)": ("Variant (Silk, CF, Matte...)", "Variante (Silk, CF, Mate...)", "Variante (Silk, CF, Mat...)", "Variante (Silk, CF, Matt...)"),
    "Peso netto (g)": ("Net weight (g)", "Peso neto (g)", "Poids net (g)", "Nettogewicht (g)"),
    "Tara bobina (g)": ("Spool tare (g)", "Tara de la bobina (g)", "Tare de la bobine (g)", "Leergewicht Spule (g)"),
    "Peso lordo attuale (g)": ("Current gross weight (g)", "Peso bruto actual (g)", "Poids brut actuel (g)", "Aktuelles Bruttogewicht (g)"),
    "Peso lordo (g)": ("Gross weight (g)", "Peso bruto (g)", "Poids brut (g)", "Bruttogewicht (g)"),
    "Costo (€)": ("Cost (€)", "Coste (€)", "Coût (€)", "Kosten (€)"),
    "Peso lordo: lascialo vuoto se la bobina è nuova (residuo = peso netto). Se è già usata, pesala sulla bilancia.": (
        "Gross weight: leave it empty if the spool is new (remaining = net weight). If it is already used, weigh it on the scale.",
        "Peso bruto: déjalo vacío si la bobina es nueva (restante = peso neto). Si ya está usada, pésala en la báscula.",
        "Poids brut : laissez vide si la bobine est neuve (restant = poids net). Si elle est déjà entamée, pesez-la.",
        "Bruttogewicht: leer lassen, wenn die Spule neu ist (Rest = Nettogewicht). Ist sie schon benutzt, auf der Waage wiegen."),
    "Note (facoltative)": ("Notes (optional)", "Notas (opcionales)", "Notes (facultatives)", "Notizen (optional)"),
    "Salva bobina": ("Save spool", "Guardar bobina", "Enregistrer la bobine", "Spule speichern"),
    "Dati non validi": ("Invalid data", "Datos no válidos", "Données non valides", "Ungültige Daten"),
    "Controlla i campi numerici.": ("Check the numeric fields.", "Revisa los campos numéricos.",
                                    "Vérifiez les champs numériques.", "Zahlenfelder prüfen."),
    "Colore del filo": ("Filament color", "Color del filamento", "Couleur du filament", "Filamentfarbe"),
    "Codice HEX": ("HEX code", "Código HEX", "Code HEX", "HEX-Code"),
    "Scala cromatica": ("Color spectrum", "Espectro de color", "Spectre de couleurs", "Farbspektrum"),
    "6 cifre dopo il #": ("6 digits after the #", "6 cifras después de #", "6 chiffres après le #", "6 Ziffern nach dem #"),
    "Tocca un colore, scegli dalla scala cromatica o scrivi il codice HEX (lo trovi sul sito del produttore).": (
        "Tap a color, pick from the spectrum or type the HEX code (you'll find it on the maker's website).",
        "Toca un color, elige del espectro o escribe el código HEX (está en la web del fabricante).",
        "Touchez une couleur, choisissez dans le spectre ou saisissez le code HEX (sur le site du fabricant).",
        "Farbe antippen, aus dem Spektrum wählen oder HEX-Code eingeben (steht auf der Herstellerseite)."),
    "Il numero bobina deve essere >= 1": ("The spool number must be >= 1", "El número de bobina debe ser >= 1",
                                          "Le numéro de bobine doit être >= 1", "Die Spulennummer muss >= 1 sein"),
    "Il numero #{} e' gia' usato da una bobina attiva": (
        "Number #{} is already used by an active spool", "El número #{} ya lo usa una bobina activa",
        "Le numéro #{} est déjà utilisé par une bobine active", "Die Nummer #{} wird bereits von einer aktiven Spule verwendet"),
    "Numero bobina gia' usato da un'altra bobina attiva": (
        "Spool number already used by another active spool", "Número de bobina ya usado por otra bobina activa",
        "Numéro de bobine déjà utilisé par une autre bobine active", "Spulennummer wird bereits von einer anderen aktiven Spule verwendet"),
    "Bobina inesistente": ("Spool not found", "Bobina inexistente", "Bobine introuvable", "Spule nicht vorhanden"),

    # ---------------------------------------------------------------- stampanti
    "+ Aggiungi stampante": ("+ Add printer", "+ Añadir impresora", "+ Ajouter une imprimante", "+ Drucker hinzufügen"),
    "Aggiungi stampante": ("Add printer", "Añadir impresora", "Ajouter une imprimante", "Drucker hinzufügen"),
    "Impostazioni stampante": ("Printer settings", "Ajustes de la impresora", "Réglages de l'imprimante", "Druckereinstellungen"),
    "Elimina stampante": ("Delete printer", "Eliminar impresora", "Supprimer l'imprimante", "Drucker löschen"),
    "Eliminare la stampante '{}'?\n\nLo storico dei consumi resta; la stampante non verra' piu' monitorata.": (
        "Delete printer '{}'?\n\nThe usage history is kept; the printer will no longer be monitored.",
        "¿Eliminar la impresora '{}'?\n\nEl historial de consumos se conserva; la impresora ya no se supervisará.",
        "Supprimer l'imprimante « {} » ?\n\nL'historique est conservé ; l'imprimante ne sera plus surveillée.",
        "Drucker „{}“ löschen?\n\nDer Verbrauchsverlauf bleibt; der Drucker wird nicht mehr überwacht."),
    "es. Prusa CORE One+, Voron 2.4": ("e.g. Prusa CORE One+, Voron 2.4", "p. ej. Prusa CORE One+, Voron 2.4",
                                       "ex. Prusa CORE One+, Voron 2.4", "z. B. Prusa CORE One+, Voron 2.4"),
    "es. 192.168.1.50": ("e.g. 192.168.1.50", "p. ej. 192.168.1.50", "ex. 192.168.1.50", "z. B. 192.168.1.50"),
    "IP locale": ("Local IP", "IP local", "IP locale", "Lokale IP"),
    "Password / API key": ("Password / API key", "Contraseña / clave API", "Mot de passe / clé API", "Passwort / API-Schlüssel"),
    "API key (opzionale)": ("API key (optional)", "Clave API (opcional)", "Clé API (facultative)", "API-Schlüssel (optional)"),
    "PrusaLink: utente e password si leggono sul display della stampante in Impostazioni → Rete → PrusaLink (utente predefinito: maker).": (
        "PrusaLink: user and password are shown on the printer display in Settings → Network → PrusaLink (default user: maker).",
        "PrusaLink: usuario y contraseña aparecen en la pantalla de la impresora en Ajustes → Red → PrusaLink (usuario predeterminado: maker).",
        "PrusaLink : utilisateur et mot de passe s'affichent sur l'écran de l'imprimante dans Réglages → Réseau → PrusaLink (utilisateur par défaut : maker).",
        "PrusaLink: Benutzer und Passwort stehen am Druckerdisplay unter Einstellungen → Netzwerk → PrusaLink (Standardbenutzer: maker)."),
    "Klipper/Moonraker: basta l'IP (o IP:porta se Moonraker non e' sulla porta 80). L'API key serve solo se Moonraker la richiede.": (
        "Klipper/Moonraker: the IP is enough (or IP:port if Moonraker is not on port 80). The API key is only needed if Moonraker requires it.",
        "Klipper/Moonraker: basta la IP (o IP:puerto si Moonraker no está en el puerto 80). La clave API solo hace falta si Moonraker la pide.",
        "Klipper/Moonraker : l'IP suffit (ou IP:port si Moonraker n'est pas sur le port 80). La clé API n'est nécessaire que si Moonraker la demande.",
        "Klipper/Moonraker: die IP genügt (oder IP:Port, wenn Moonraker nicht auf Port 80 läuft). Der API-Schlüssel nur, wenn Moonraker ihn verlangt."),
    "Testa connessione": ("Test connection", "Probar conexión", "Tester la connexion", "Verbindung testen"),
    "Inserisci un nome per la stampante.": ("Enter a name for the printer.", "Escribe un nombre para la impresora.",
                                            "Saisissez un nom pour l'imprimante.", "Namen für den Drucker eingeben."),
    "Inserisci l'IP della stampante.": ("Enter the printer IP.", "Escribe la IP de la impresora.",
                                        "Saisissez l'IP de l'imprimante.", "IP des Druckers eingeben."),
    "Impossibile salvare:\n{}": ("Cannot save:\n{}", "No se puede guardar:\n{}", "Impossible d'enregistrer :\n{}", "Speichern nicht möglich:\n{}"),
    "Test di {} in corso...": ("Testing {}...", "Probando {}...", "Test de {} en cours...", "Teste {}..."),
    "Connessione OK — stato: {}": ("Connection OK — status: {}", "Conexión OK — estado: {}", "Connexion OK — état : {}", "Verbindung OK — Status: {}"),
    "Connessione OK — stato: {} — file: {}": ("Connection OK — status: {} — file: {}", "Conexión OK — estado: {} — archivo: {}",
                                              "Connexion OK — état : {} — fichier : {}", "Verbindung OK — Status: {} — Datei: {}"),
    "Connessione fallita: {}": ("Connection failed: {}", "Conexión fallida: {}", "Échec de la connexion : {}", "Verbindung fehlgeschlagen: {}"),
    "Credenziali PrusaLink errate": ("Wrong PrusaLink credentials", "Credenciales de PrusaLink incorrectas",
                                     "Identifiants PrusaLink incorrects", "Falsche PrusaLink-Zugangsdaten"),
    "Nessuna stampante configurata.\nPremi \"+ Aggiungi stampante\" e scegli se e' una Prusa (PrusaLink) o una stampante Klipper (Moonraker).": (
        "No printer configured.\nPress \"+ Add printer\" and choose whether it is a Prusa (PrusaLink) or a Klipper printer (Moonraker).",
        "Ninguna impresora configurada.\nPulsa \"+ Añadir impresora\" y elige si es una Prusa (PrusaLink) o una impresora Klipper (Moonraker).",
        "Aucune imprimante configurée.\nAppuyez sur « + Ajouter une imprimante » et choisissez Prusa (PrusaLink) ou Klipper (Moonraker).",
        "Kein Drucker eingerichtet.\n„+ Drucker hinzufügen“ drücken und Prusa (PrusaLink) oder Klipper (Moonraker) wählen."),
    "Nessuna stampante configurata": ("No printer configured", "Ninguna impresora configurada", "Aucune imprimante configurée", "Kein Drucker eingerichtet"),
    "IP non impostato": ("IP not set", "IP no configurada", "IP non définie", "IP nicht gesetzt"),
    "IP non configurato": ("IP not configured", "IP no configurada", "IP non configurée", "IP nicht konfiguriert"),
    "NON CONFIGURATA": ("NOT CONFIGURED", "NO CONFIGURADA", "NON CONFIGURÉE", "NICHT EINGERICHTET"),
    "Stato: {}": ("Status: {}", "Estado: {}", "État : {}", "Status: {}"),
    "Stato: —": ("Status: —", "Estado: —", "État : —", "Status: —"),
    "File: {}": ("File: {}", "Archivo: {}", "Fichier : {}", "Datei: {}"),
    "File: —": ("File: —", "Archivo: —", "Fichier : —", "Datei: —"),
    "({})": ("({})", "({})", "({})", "({})"),
    "non raggiungibile in rete": ("not reachable on the network", "no accesible en la red", "injoignable sur le réseau", "im Netzwerk nicht erreichbar"),
    "Consumati finora: —": ("Used so far: —", "Consumido hasta ahora: —", "Consommé jusqu'ici : —", "Bisher verbraucht: —"),
    "Consumati finora: {} g di {} g": ("Used so far: {} g of {} g", "Consumido hasta ahora: {} g de {} g",
                                       "Consommé jusqu'ici : {} g sur {} g", "Bisher verbraucht: {} g von {} g"),
    "Registro eventi": ("Event log", "Registro de eventos", "Journal des événements", "Ereignisprotokoll"),
    "Stampe da confermare: {}": ("Prints to confirm: {}", "Impresiones por confirmar: {}", "Impressions à confirmer : {}", "Zu bestätigende Drucke: {}"),
    "Stampante eliminata: {}": ("Printer deleted: {}", "Impresora eliminada: {}", "Imprimante supprimée : {}", "Drucker gelöscht: {}"),
    "Stampante {}: {} ({}, IP {})": ("Printer {}: {} ({}, IP {})", "Impresora {}: {} ({}, IP {})",
                                    "Imprimante {} : {} ({}, IP {})", "Drucker {}: {} ({}, IP {})"),
    "aggiunta": ("added", "añadida", "ajoutée", "hinzugefügt"),
    "aggiornata": ("updated", "actualizada", "mise à jour", "aktualisiert"),
    "[{}] Bobina attiva impostata: {}": ("[{}] Active spool set: {}", "[{}] Bobina activa establecida: {}",
                                         "[{}] Bobine active définie : {}", "[{}] Aktive Spule gesetzt: {}"),
    "Magazzino avviato, monitoraggio LAN ogni 5 s": ("Inventory started, LAN monitoring every 5 s",
                                                     "Almacén iniciado, supervisión LAN cada 5 s",
                                                     "Stock démarré, surveillance LAN toutes les 5 s",
                                                     "Lager gestartet, LAN-Überwachung alle 5 s"),
    "Apri Magazzino": ("Open Inventory", "Abrir almacén", "Ouvrir le stock", "Lager öffnen"),
    "Esci definitivamente": ("Quit", "Salir", "Quitter", "Beenden"),

    # ---------------------------------------------------------------- monitor (registro)
    "[{}] Stampa avviata: {} — {} g, bobina {} ({})": ("[{}] Print started: {} — {} g, spool {} ({})",
                                                      "[{}] Impresión iniciada: {} — {} g, bobina {} ({})",
                                                      "[{}] Impression démarrée : {} — {} g, bobine {} ({})",
                                                      "[{}] Druck gestartet: {} — {} g, Spule {} ({})"),
    "[{}] Recupero {}: bobina {} ({})": ("[{}] Recovering {}: spool {} ({})", "[{}] Recuperando {}: bobina {} ({})",
                                         "[{}] Récupération {} : bobine {} ({})", "[{}] Wiederherstellung {}: Spule {} ({})"),
    "prenotazione #{}": ("reservation #{}", "reserva #{}", "réservation #{}", "Reservierung #{}"),
    "bobina da confermare": ("spool to be confirmed", "bobina por confirmar", "bobine à confirmer", "Spule zu bestätigen"),
    "avvio dal display: a fine stampa ti chiedero' la bobina usata": (
        "started from the display: when the print ends I'll ask which spool was used",
        "iniciada desde la pantalla: al terminar te preguntaré qué bobina se usó",
        "lancée depuis l'écran : à la fin je vous demanderai la bobine utilisée",
        "am Display gestartet: am Ende frage ich nach der verwendeten Spule"),
    "[{}] Grammi previsti letti dal file sulla stampante: {} g": ("[{}] Expected grams read from the file on the printer: {} g",
                                                                 "[{}] Gramos previstos leídos del archivo en la impresora: {} g",
                                                                 "[{}] Grammes prévus lus dans le fichier de l'imprimante : {} g",
                                                                 "[{}] Erwartete Gramm aus der Datei am Drucker: {} g"),
    "[{}] Grammi non ancora disponibili (la stampante blocca il file in stampa): verranno letti dal file a fine stampa": (
        "[{}] Grams not available yet (the printer locks the file being printed): they will be read from the file at the end",
        "[{}] Gramos aún no disponibles (la impresora bloquea el archivo en impresión): se leerán al terminar",
        "[{}] Grammes pas encore disponibles (l'imprimante bloque le fichier en cours) : ils seront lus à la fin",
        "[{}] Gramm noch nicht verfügbar (der Drucker sperrt die Datei): sie werden am Ende gelesen"),
    "[{}] ATTENZIONE: grammi previsti sconosciuti, lo scarico sara' 0 g": (
        "[{}] WARNING: expected grams unknown, 0 g will be deducted", "[{}] ATENCIÓN: gramos previstos desconocidos, se descontarán 0 g",
        "[{}] ATTENTION : grammes prévus inconnus, 0 g sera déduit", "[{}] ACHTUNG: erwartete Gramm unbekannt, es werden 0 g abgezogen"),
    "[{}] Grammi letti dal file a fine stampa: {} g": ("[{}] Grams read from the file at the end of the print: {} g",
                                                      "[{}] Gramos leídos del archivo al terminar: {} g",
                                                      "[{}] Grammes lus dans le fichier en fin d'impression : {} g",
                                                      "[{}] Gramm am Druckende aus der Datei gelesen: {} g"),
    "[{}] Grammi non recuperabili dal file: registro 0 g (usa Rettifica nello storico)": (
        "[{}] Grams not recoverable from the file: recording 0 g (use Correct in the history)",
        "[{}] Gramos no recuperables del archivo: registro 0 g (usa Corregir en el historial)",
        "[{}] Grammes non récupérables : j'enregistre 0 g (utilisez Corriger dans l'historique)",
        "[{}] Gramm nicht aus der Datei lesbar: 0 g gebucht (Korrigieren im Verlauf verwenden)"),
    "[{}] Stampa {}: {} ({}%) — {}": ("[{}] Print {}: {} ({}%) — {}", "[{}] Impresión {}: {} ({}%) — {}",
                                      "[{}] Impression {} : {} ({}%) — {}", "[{}] Druck {}: {} ({}%) — {}"),
    "scalati {} g dalla bobina #{}, residuo {} g": ("{} g deducted from spool #{}, {} g left", "descontados {} g de la bobina #{}, quedan {} g",
                                                    "{} g déduits de la bobine #{}, reste {} g", "{} g von Spule #{} abgezogen, Rest {} g"),
    "{} g registrati, nessuna bobina associata (magazzino non scalato)": (
        "{} g recorded, no spool linked (inventory not updated)", "{} g registrados, ninguna bobina asociada (almacén sin descontar)",
        "{} g enregistrés, aucune bobine associée (stock non déduit)", "{} g gebucht, keine Spule verknüpft (Lager nicht reduziert)"),
    "COMPLETATA": ("COMPLETED", "COMPLETADA", "TERMINÉE", "ABGESCHLOSSEN"),
    "INTERROTTA": ("STOPPED", "INTERRUMPIDA", "INTERROMPUE", "ABGEBROCHEN"),
    "completata": ("completed", "completada", "terminée", "abgeschlossen"),
    "interrotta": ("stopped", "interrumpida", "interrompue", "abgebrochen"),
    "Stampa completata": ("Print completed", "Impresión completada", "Impression terminée", "Druck abgeschlossen"),
    "Stampa interrotta": ("Print stopped", "Impresión interrumpida", "Impression interrompue", "Druck abgebrochen"),
    "Stampa rilevata": ("Print detected", "Impresión detectada", "Impression détectée", "Druck erkannt"),
    "Stampa recuperata": ("Print recovered", "Impresión recuperada", "Impression récupérée", "Druck wiederhergestellt"),
    "[{}] Stampa rilevata {}: {} — {} {}%, {} g. Scegli la bobina usata per scalare il magazzino": (
        "[{}] Print detected {}: {} — {} {}%, {} g. Choose the spool used to update the inventory",
        "[{}] Impresión detectada {}: {} — {} {}%, {} g. Elige la bobina usada para descontar del almacén",
        "[{}] Impression détectée {} : {} — {} {}%, {} g. Choisissez la bobine utilisée",
        "[{}] Druck erkannt {}: {} — {} {}%, {} g. Verwendete Spule wählen, um das Lager zu reduzieren"),
    "a PC spento / app chiusa": ("with the PC off / app closed", "con el PC apagado / app cerrada",
                                 "PC éteint / app fermée", "bei ausgeschaltetem PC / geschlossener App"),
    "dal display della stampante": ("from the printer display", "desde la pantalla de la impresora",
                                    "depuis l'écran de l'imprimante", "vom Druckerdisplay"),
    "[{}] Storico stampe collegato: da ora verranno recuperate anche le stampe fatte ad app chiusa": (
        "[{}] Print history linked: prints made while the app is closed will now be recovered too",
        "[{}] Historial de impresiones vinculado: ahora también se recuperarán las hechas con la app cerrada",
        "[{}] Historique des impressions lié : les impressions faites app fermée seront aussi récupérées",
        "[{}] Druckverlauf verbunden: auch Drucke bei geschlossener App werden jetzt übernommen"),
    "[{}] Trovata stampa conclusa mentre l'app era chiusa: {} ({}, {}%)": (
        "[{}] Found a print finished while the app was closed: {} ({}, {}%)",
        "[{}] Encontrada una impresión terminada con la app cerrada: {} ({}, {}%)",
        "[{}] Impression terminée pendant que l'app était fermée : {} ({}, {}%)",
        "[{}] Druck gefunden, der bei geschlossener App endete: {} ({}, {}%)"),
    "[{}] Bobina del job in corso aggiornata manualmente": ("[{}] Spool of the current job changed manually",
                                                           "[{}] Bobina del trabajo en curso cambiada manualmente",
                                                           "[{}] Bobine du travail en cours modifiée manuellement",
                                                           "[{}] Spule des laufenden Auftrags manuell geändert"),
    "Richiesta di conferma da PrusaSlicer: {} ({} g)": ("Confirmation request from the slicer: {} ({} g)",
                                                        "Solicitud de confirmación del slicer: {} ({} g)",
                                                        "Demande de confirmation du slicer : {} ({} g)",
                                                        "Bestätigungsanfrage vom Slicer: {} ({} g)"),
    "Richiesta PrusaSlicer: {}": ("Slicer request: {}", "Solicitud del slicer: {}", "Demande du slicer : {}", "Slicer-Anfrage: {}"),
    "confermato: invio alla stampante in corso": ("confirmed: sending to the printer", "confirmado: enviando a la impresora",
                                                  "confirmé : envoi à l'imprimante", "bestätigt: wird an den Drucker gesendet"),
    "invio annullato": ("sending cancelled", "envío cancelado", "envoi annulé", "Senden abgebrochen"),
    "invio senza scalare il filamento": ("sent without deducting filament", "envío sin descontar filamento",
                                         "envoi sans déduire le filament", "gesendet, ohne Filament abzuziehen"),
    "Stampa rilevata confermata: scalati {} g dalla bobina #{}, residuo {} g": (
        "Detected print confirmed: {} g deducted from spool #{}, {} g left",
        "Impresión detectada confirmada: descontados {} g de la bobina #{}, quedan {} g",
        "Impression détectée confirmée : {} g déduits de la bobine #{}, reste {} g",
        "Erkannter Druck bestätigt: {} g von Spule #{} abgezogen, Rest {} g"),
    "Stampa rilevata registrata senza scalare il magazzino": ("Detected print recorded without updating the inventory",
                                                              "Impresión detectada registrada sin descontar del almacén",
                                                              "Impression détectée enregistrée sans déduire du stock",
                                                              "Erkannter Druck gebucht, ohne das Lager zu reduzieren"),
    "Stampa rilevata rimandata: la ritrovi con il pulsante 'Stampe da confermare' nella scheda Stampanti": (
        "Detected print postponed: find it with the 'Prints to confirm' button in the Printers tab",
        "Impresión detectada aplazada: la encontrarás con el botón 'Impresiones por confirmar' en la pestaña Impresoras",
        "Impression détectée reportée : retrouvez-la avec le bouton « Impressions à confirmer » dans l'onglet Imprimantes",
        "Erkannter Druck verschoben: über „Zu bestätigende Drucke“ im Reiter Drucker wiederfinden"),
    "Errore durante la registrazione: vedi magazzino_app.log": ("Error while recording: see magazzino_app.log",
                                                                "Error al registrar: ver magazzino_app.log",
                                                                "Erreur lors de l'enregistrement : voir magazzino_app.log",
                                                                "Fehler beim Buchen: siehe magazzino_app.log"),

    # ---------------------------------------------------------------- storico / impostazioni (PC)
    "Storico consumi": ("Usage history", "Historial de consumos", "Historique des consommations", "Verbrauchsverlauf"),
    "Nessun consumo registrato.": ("No usage recorded.", "Ningún consumo registrado.", "Aucune consommation enregistrée.", "Kein Verbrauch gebucht."),
    "Rettifica / Annulla": ("Correct / Undo", "Corregir / Anular", "Corriger / Annuler", "Korrigieren / Rückgängig"),
    "Rettifica scarico": ("Correct deduction", "Corregir descuento", "Corriger la déduction", "Abzug korrigieren"),
    "{}\nScaricati attualmente: {} g\nNuovi grammi da scalare (0 = annulla lo scarico):": (
        "{}\nCurrently deducted: {} g\nNew grams to deduct (0 = undo the deduction):",
        "{}\nDescontados actualmente: {} g\nNuevos gramos a descontar (0 = anular el descuento):",
        "{}\nDéduits actuellement : {} g\nNouveaux grammes à déduire (0 = annuler la déduction) :",
        "{}\nDerzeit abgezogen: {} g\nNeue abzuziehende Gramm (0 = Abzug rückgängig):"),
    "Rettifica storico #{}: {} g {} alla bobina": ("History correction #{}: {} g {} the spool",
                                                   "Corrección del historial #{}: {} g {} la bobina",
                                                   "Correction de l'historique #{} : {} g {} la bobine",
                                                   "Verlaufskorrektur #{}: {} g {} der Spule"),
    "restituiti": ("returned to", "devueltos a", "rendus à", "zurück an"),
    "addebitati": ("charged to", "cargados a", "imputés à", "belastet"),
    "Avvia con Windows (nascosto vicino all'orologio): le stampe vengono monitorate anche senza aprire il programma": (
        "Start with Windows (hidden next to the clock): prints are monitored even without opening the program",
        "Iniciar con Windows (oculto junto al reloj): las impresiones se supervisan sin abrir el programa",
        "Démarrer avec Windows (caché près de l'horloge) : les impressions sont surveillées sans ouvrir le programme",
        "Mit Windows starten (versteckt neben der Uhr): Drucke werden auch ohne geöffnetes Programm überwacht"),
    "Avvio con Windows": ("Start with Windows", "Inicio con Windows", "Démarrage avec Windows", "Start mit Windows"),
    "Impossibile modificare l'avvio automatico:\n{}": ("Cannot change automatic startup:\n{}", "No se puede cambiar el inicio automático:\n{}",
                                                       "Impossible de modifier le démarrage automatique :\n{}", "Autostart kann nicht geändert werden:\n{}"),
    "Avvio automatico con Windows attivato": ("Automatic startup with Windows enabled", "Inicio automático con Windows activado",
                                             "Démarrage automatique avec Windows activé", "Autostart mit Windows aktiviert"),
    "Avvio automatico con Windows disattivato": ("Automatic startup with Windows disabled", "Inicio automático con Windows desactivado",
                                                "Démarrage automatique avec Windows désactivé", "Autostart mit Windows deaktiviert"),
    "App Android (sincronizzazione via Google Drive)": ("Android app (sync via Google Drive)", "App Android (sincronización vía Google Drive)",
                                                        "App Android (synchronisation via Google Drive)", "Android-App (Synchronisierung über Google Drive)"),
    "App Android": ("Android app", "App Android", "App Android", "Android-App"),
    "URL App web": ("Web app URL", "URL de la app web", "URL de l'app web", "Web-App-URL"),
    "Codice segreto": ("Secret code", "Código secreto", "Code secret", "Geheimcode"),
    "Sincronizza ora": ("Sync now", "Sincronizar ahora", "Synchroniser", "Jetzt synchronisieren"),
    "Stato: sincronizzazione in corso...": ("Status: syncing...", "Estado: sincronizando...", "État : synchronisation...", "Status: wird synchronisiert..."),
    "L'URL deve iniziare con https://": ("The URL must start with https://", "La URL debe empezar por https://",
                                         "L'URL doit commencer par https://", "Die URL muss mit https:// beginnen"),
    "Impostazioni sincronizzazione app Android salvate": ("Android app sync settings saved", "Ajustes de sincronización de la app Android guardados",
                                                         "Réglages de synchronisation de l'app Android enregistrés",
                                                         "Synchronisierungseinstellungen der Android-App gespeichert"),
    "Non configurata": ("Not configured", "No configurada", "Non configurée", "Nicht eingerichtet"),
    "Sincronizzazione non configurata": ("Sync not configured", "Sincronización no configurada", "Synchronisation non configurée",
                                         "Synchronisierung nicht eingerichtet"),
    "OK — ultimo controllo {}": ("OK — last check {}", "OK — última comprobación {}", "OK — dernière vérification {}", "OK — letzte Prüfung {}"),
    "OK — ultimo controllo {} — aggiorna lo script su Google Drive (note, foto e modifiche dal telefono)": (
        "OK — last check {} — update the script on Google Drive (notes, photos and phone changes)",
        "OK — última comprobación {} — actualiza el script en Google Drive (notas, fotos y cambios del teléfono)",
        "OK — dernière vérification {} — mettez à jour le script sur Google Drive (notes, photos, modifications du téléphone)",
        "OK — letzte Prüfung {} — Skript in Google Drive aktualisieren (Notizen, Fotos und Telefonänderungen)"),
    "Rete non raggiungibile: {}": ("Network not reachable: {}", "Red no accesible: {}", "Réseau injoignable : {}", "Netzwerk nicht erreichbar: {}"),
    "Risposta HTTP {}": ("HTTP response {}", "Respuesta HTTP {}", "Réponse HTTP {}", "HTTP-Antwort {}"),
    "Risposta non valida: controlla che l'App web sia pubblicata con accesso 'Chiunque'": (
        "Invalid response: check that the web app is published with access 'Anyone'",
        "Respuesta no válida: comprueba que la app web esté publicada con acceso 'Cualquier usuario'",
        "Réponse non valide : vérifiez que l'app web est publiée avec l'accès « Tout le monde »",
        "Ungültige Antwort: prüfen, ob die Web-App mit Zugriff „Jeder“ veröffentlicht ist"),
    "Errore sconosciuto dallo script": ("Unknown error from the script", "Error desconocido del script", "Erreur inconnue du script", "Unbekannter Fehler vom Skript"),
    "Foto senza bobina eliminate da Google Drive: {}": ("Photos without a spool deleted from Google Drive: {}",
                                                        "Fotos sin bobina eliminadas de Google Drive: {}",
                                                        "Photos sans bobine supprimées de Google Drive : {}",
                                                        "Fotos ohne Spule aus Google Drive gelöscht: {}"),
    "Bobina dal telefono importata: #{} {}": ("Spool from the phone imported: #{} {}", "Bobina del teléfono importada: #{} {}",
                                              "Bobine du téléphone importée : #{} {}", "Spule vom Telefon importiert: #{} {}"),
    "Bobina dal telefono importata: #{} {} (il #{} era occupato: scrivi #{} sulla flangia)": (
        "Spool from the phone imported: #{} {} (#{} was taken: write #{} on the flange)",
        "Bobina del teléfono importada: #{} {} (el #{} estaba ocupado: escribe #{} en la brida)",
        "Bobine du téléphone importée : #{} {} (le #{} était pris : écrivez #{} sur le flasque)",
        "Spule vom Telefon importiert: #{} {} (#{} war belegt: #{} auf den Flansch schreiben)"),
    "Nuova bobina dal telefono": ("New spool from the phone", "Nueva bobina del teléfono", "Nouvelle bobine du téléphone", "Neue Spule vom Telefon"),
    "Nota della bobina #{} aggiornata dal telefono": ("Note of spool #{} updated from the phone", "Nota de la bobina #{} actualizada desde el teléfono",
                                                      "Note de la bobine #{} mise à jour depuis le téléphone", "Notiz der Spule #{} vom Telefon aktualisiert"),
    "Foto della bobina #{} aggiornata dal telefono": ("Photo of spool #{} updated from the phone", "Foto de la bobina #{} actualizada desde el teléfono",
                                                      "Photo de la bobine #{} mise à jour depuis le téléphone", "Foto der Spule #{} vom Telefon aktualisiert"),
    "Foto della bobina #{} tolta dal telefono": ("Photo of spool #{} removed from the phone", "Foto de la bobina #{} quitada desde el teléfono",
                                                 "Photo de la bobine #{} retirée depuis le téléphone", "Foto der Spule #{} vom Telefon entfernt"),
    "Bobina {} {} eliminata dal telefono: numero di nuovo libero": (
        "Spool {} {} deleted from the phone: number free again", "Bobina {} {} eliminada desde el teléfono: número libre de nuevo",
        "Bobine {} {} supprimée depuis le téléphone : numéro à nouveau libre", "Spule {} {} vom Telefon gelöscht: Nummer wieder frei"),
    "Bobina {} ricalibrata dal telefono: {} -> {} g": ("Spool {} recalibrated from the phone: {} -> {} g",
                                                       "Bobina {} recalibrada desde el teléfono: {} -> {} g",
                                                       "Bobine {} recalibrée depuis le téléphone : {} -> {} g",
                                                       "Spule {} vom Telefon neu gewogen: {} -> {} g"),
    "Bobina {} segnata come essiccata il {} dal telefono": ("Spool {} marked as dried on {} from the phone",
                                                            "Bobina {} marcada como secada el {} desde el teléfono",
                                                            "Bobine {} marquée séchée le {} depuis le téléphone",
                                                            "Spule {} am {} vom Telefon als getrocknet markiert"),
    "Modifica dal telefono non riconosciuta ({}): aggiorna il programma del PC": (
        "Change from the phone not recognized ({}): update the PC program",
        "Cambio del teléfono no reconocido ({}): actualiza el programa del PC",
        "Modification du téléphone non reconnue ({}) : mettez à jour le programme du PC",
        "Änderung vom Telefon nicht erkannt ({}): PC-Programm aktualisieren"),
    "Modifica dal telefono non applicata: {}": ("Change from the phone not applied: {}", "Cambio del teléfono no aplicado: {}",
                                                "Modification du téléphone non appliquée : {}", "Änderung vom Telefon nicht übernommen: {}"),

    # ---------------------------------------------------------------- pannello di conferma
    "Controllo filamento prima dell'invio": ("Filament check before sending", "Control del filamento antes del envío",
                                             "Contrôle du filament avant l'envoi", "Filamentprüfung vor dem Senden"),
    "Lo Slicer attende la tua conferma prima di inviare il file": (
        "The slicer is waiting for your confirmation before sending the file", "El slicer espera tu confirmación antes de enviar el archivo",
        "Le slicer attend votre confirmation avant d'envoyer le fichier", "Der Slicer wartet auf deine Bestätigung, bevor er die Datei sendet"),
    "(file senza nome)": ("(unnamed file)", "(archivo sin nombre)", "(fichier sans nom)", "(Datei ohne Namen)"),
    "Materiale: {}     Tempo stimato: {}": ("Material: {}     Estimated time: {}", "Material: {}     Tiempo estimado: {}",
                                            "Matériau : {}     Durée estimée : {}", "Material: {}     Geschätzte Zeit: {}"),
    "filamento totale richiesto": ("total filament required", "filamento total necesario", "filament total nécessaire", "benötigtes Filament gesamt"),
    "Impossibile leggere i grammi dal G-code.": ("Unable to read the grams from the G-code.", "No se pueden leer los gramos del G-code.",
                                                 "Impossible de lire les grammes du G-code.", "Gramm können nicht aus dem G-Code gelesen werden."),
    "(rilevata automaticamente dal G-code)": ("(detected automatically from the G-code)", "(detectada automáticamente del G-code)",
                                              "(détectée automatiquement depuis le G-code)", "(automatisch aus dem G-Code erkannt)"),
    "Bobina montata": ("Loaded spool", "Bobina montada", "Bobine montée", "Eingelegte Spule"),
    "Bobina usata": ("Spool used", "Bobina usada", "Bobine utilisée", "Verwendete Spule"),
    "Invia alla Stampante": ("Send to Printer", "Enviar a la impresora", "Envoyer à l'imprimante", "An Drucker senden"),
    "Annulla Invio": ("Cancel Sending", "Cancelar envío", "Annuler l'envoi", "Senden abbrechen"),
    "Continua senza scalare il filamento": ("Continue without deducting filament", "Continuar sin descontar filamento",
                                            "Continuer sans déduire le filament", "Weiter, ohne Filament abzuziehen"),
    "OK — Resteranno {} g sulla bobina #{}": ("OK — {} g will be left on spool #{}", "OK — Quedarán {} g en la bobina #{}",
                                              "OK — Il restera {} g sur la bobine #{}", "OK — Es bleiben {} g auf Spule #{}"),
    "ATTENZIONE: Filamento insufficiente! Mancano {} g": ("WARNING: Not enough filament! {} g missing",
                                                          "ATENCIÓN: ¡Filamento insuficiente! Faltan {} g",
                                                          "ATTENTION : Filament insuffisant ! Il manque {} g",
                                                          "ACHTUNG: Nicht genug Filament! Es fehlen {} g"),
    "Nessuna bobina selezionata: aggiungine una dal Magazzino\noppure usa 'Continua senza scalare il filamento'.": (
        "No spool selected: add one from the Inventory\nor use 'Continue without deducting filament'.",
        "Ninguna bobina seleccionada: añade una desde el almacén\no usa 'Continuar sin descontar filamento'.",
        "Aucune bobine sélectionnée : ajoutez-en une depuis le stock\nou utilisez « Continuer sans déduire le filament ».",
        "Keine Spule gewählt: eine im Lager hinzufügen\noder „Weiter, ohne Filament abzuziehen“ verwenden."),
    "Scegli la bobina": ("Choose the spool", "Elige la bobina", "Choisissez la bobine", "Spule wählen"),
    "Nessuna bobina trovata": ("No spool found", "Ninguna bobina encontrada", "Aucune bobine trouvée", "Keine Spule gefunden"),
    "Nessuna bobina trovata.": ("No spool found.", "Ninguna bobina encontrada.", "Aucune bobine trouvée.", "Keine Spule gefunden."),
    "Nessuna bobina attiva in magazzino": ("No active spool in the inventory", "Ninguna bobina activa en el almacén",
                                           "Aucune bobine active dans le stock", "Keine aktive Spule im Lager"),
    "Nessuna bobina scelta": ("No spool chosen", "Ninguna bobina elegida", "Aucune bobine choisie", "Keine Spule gewählt"),
    "Aggiungine una dal Magazzino": ("Add one from the Inventory", "Añade una desde el almacén", "Ajoutez-en une depuis le stock", "Eine im Lager hinzufügen"),
    "Premi Cambia": ("Press Change", "Pulsa Cambiar", "Appuyez sur Changer", "„Ändern“ drücken"),
    "{} g residui": ("{} g left", "quedan {} g", "{} g restants", "{} g übrig"),
    "{} g residui · {}%": ("{} g left · {}%", "quedan {} g · {}%", "{} g restants · {}%", "{} g übrig · {}%"),
    "#{} — {} ({} g residui)": ("#{} — {} ({} g left)", "#{} — {} (quedan {} g)", "#{} — {} ({} g restants)", "#{} — {} ({} g übrig)"),
    "Seleziona la bobina con la quale e' stata effettuata la stampa": (
        "Select the spool the print was made with", "Selecciona la bobina con la que se hizo la impresión",
        "Sélectionnez la bobine utilisée pour l'impression", "Spule wählen, mit der gedruckt wurde"),
    "Stampante: {}     Rilevata: {}": ("Printer: {}     Detected: {}", "Impresora: {}     Detectada: {}",
                                       "Imprimante : {}     Détectée : {}", "Drucker: {}     Erkannt: {}"),
    "Grammi consumati:": ("Grams used:", "Gramos consumidos:", "Grammes consommés :", "Verbrauchte Gramm:"),
    "Grammi non letti dal file: inseriscili a mano se li conosci.": (
        "Grams not read from the file: enter them by hand if you know them.", "Gramos no leídos del archivo: introdúcelos a mano si los sabes.",
        "Grammes non lus dans le fichier : saisissez-les à la main si vous les connaissez.", "Gramm nicht aus der Datei gelesen: von Hand eingeben, falls bekannt."),
    "(preselezionata l'ultima bobina usata su questa stampante)": (
        "(preselected: the last spool used on this printer)", "(preseleccionada la última bobina usada en esta impresora)",
        "(présélection : dernière bobine utilisée sur cette imprimante)", "(vorausgewählt: zuletzt an diesem Drucker verwendete Spule)"),
    "Conferma e scala dalla bobina": ("Confirm and deduct from the spool", "Confirmar y descontar de la bobina",
                                      "Confirmer et déduire de la bobine", "Bestätigen und von der Spule abziehen"),
    "Non scalare": ("Don't deduct", "No descontar", "Ne pas déduire", "Nicht abziehen"),
    "Decidi dopo": ("Decide later", "Decidir después", "Décider plus tard", "Später entscheiden"),
    "Nessuna bobina selezionata: aggiungine una dal Magazzino": ("No spool selected: add one from the Inventory",
                                                                 "Ninguna bobina seleccionada: añade una desde el almacén",
                                                                 "Aucune bobine sélectionnée : ajoutez-en une depuis le stock",
                                                                 "Keine Spule gewählt: eine im Lager hinzufügen"),
    "Grammi non validi": ("Invalid grams", "Gramos no válidos", "Grammes non valides", "Ungültige Gramm"),
    "Resteranno {} g sulla bobina #{}": ("{} g will be left on spool #{}", "Quedarán {} g en la bobina #{}",
                                         "Il restera {} g sur la bobine #{}", "Es bleiben {} g auf Spule #{}"),
    "La bobina #{} andrebbe sotto zero di {} g: controlla la bobina scelta": (
        "Spool #{} would go {} g below zero: check the chosen spool", "La bobina #{} quedaría {} g por debajo de cero: revisa la bobina elegida",
        "La bobine #{} passerait {} g sous zéro : vérifiez la bobine choisie", "Spule #{} ginge {} g unter null: gewählte Spule prüfen"),
    "Conferma stampa - Magazzino Filamenti": ("Confirm print - Filament Inventory", "Confirmar impresión - Almacén de Filamentos",
                                              "Confirmer l'impression - Stock de Filaments", "Druck bestätigen - Filamentlager"),
    "1 di {}": ("1 of {}", "1 de {}", "1 sur {}", "1 von {}"),
    "PRONTA": ("READY", "LISTA", "PRÊTE", "BEREIT"),
    "IN STAMPA": ("PRINTING", "IMPRIMIENDO", "EN IMPRESSION", "DRUCKT"),
    "IN PAUSA": ("PAUSED", "EN PAUSA", "EN PAUSE", "PAUSIERT"),
    "FINITA": ("FINISHED", "TERMINADA", "TERMINÉE", "FERTIG"),
    "ERRORE": ("ERROR", "ERROR", "ERREUR", "FEHLER"),
    "OCCUPATA": ("BUSY", "OCUPADA", "OCCUPÉE", "BESCHÄFTIGT"),
    "ACCESSO NEGATO": ("ACCESS DENIED", "ACCESO DENEGADO", "ACCÈS REFUSÉ", "ZUGRIFF VERWEIGERT"),
    "[{}] Recuperata stampa fatta ad app chiusa ({}): {} — {} {}%, scalati {} g dalla bobina #{}": (
        "[{}] Recovered print made while the app was closed ({}): {} — {} {}%, {} g deducted from spool #{}",
        "[{}] Recuperada impresión hecha con la app cerrada ({}): {} — {} {}%, descontados {} g de la bobina #{}",
        "[{}] Impression récupérée faite pendant que l'app était fermée ({}) : {} — {} {} %, {} g déduits de la bobine #{}",
        "[{}] Druck bei geschlossener App wiederhergestellt ({}): {} — {} {}%, {} g von Spule #{} abgezogen"),
    "[{}] Recuperata stampa fatta ad app chiusa ({}): {} — {} {}%, {} g, nessuna bobina associata": (
        "[{}] Recovered print made while the app was closed ({}): {} — {} {}%, {} g, no spool linked",
        "[{}] Recuperada impresión hecha con la app cerrada ({}): {} — {} {}%, {} g, ninguna bobina asociada",
        "[{}] Impression récupérée faite pendant que l'app était fermée ({}) : {} — {} {} %, {} g, aucune bobine associée",
        "[{}] Druck bei geschlossener App wiederhergestellt ({}): {} — {} {}%, {} g, keine Spule verknüpft"),
    "in attesa del PC": ("waiting for the PC", "esperando al PC", "en attente du PC", "wartet auf den PC"),
    "es. {}": ("e.g. {}", "p. ej. {}", "ex. {}", "z. B. {}"),
    "Foto della bobina": ("Spool photo", "Foto de la bobina", "Photo de la bobine", "Spulenfoto"),
    "{} di {}": ("{} of {}", "{} de {}", "{} sur {}", "{} von {}"),

    # ---------------------------------------------------------------- app Android
    "Nessun elenco ricevuto dal PC": ("No list received from the PC", "Ninguna lista recibida del PC", "Aucune liste reçue du PC", "Keine Liste vom PC erhalten"),
    "{} bobine — {} kg — agg. {}": ("{} spools — {} kg — upd. {}", "{} bobinas — {} kg — act. {}", "{} bobines — {} kg — m. à j. {}", "{} Spulen — {} kg — akt. {}"),
    "lordo {} g": ("gross {} g", "bruto {} g", "brut {} g", "brutto {} g"),
    "essiccata {}": ("dried {}", "secada {}", "séchée {}", "getrocknet {}"),
    "su {}": ("on {}", "en {}", "sur {}", "auf {}"),
    "Inviate dal telefono": ("Sent from the phone", "Enviadas desde el teléfono", "Envoyées depuis le téléphone", "Vom Telefon gesendet"),
    "Cancellare il registro?": ("Clear the log?", "¿Borrar el registro?", "Effacer le journal ?", "Protokoll löschen?"),
    "Verranno tolte dal registro le {} bobine già registrate dal PC. Le bobine restano in magazzino; quelle ancora in attesa del PC rimangono nell'elenco.": (
        "The {} spools already registered by the PC will be removed from the log. The spools stay in the inventory; those still waiting for the PC remain in the list.",
        "Se quitarán del registro las {} bobinas ya registradas por el PC. Las bobinas siguen en el almacén; las que esperan al PC se quedan en la lista.",
        "Les {} bobines déjà enregistrées par le PC seront retirées du journal. Les bobines restent en stock ; celles en attente du PC restent dans la liste.",
        "Die {} bereits vom PC erfassten Spulen werden aus dem Protokoll entfernt. Die Spulen bleiben im Lager; noch wartende bleiben in der Liste."),
    "Nessuna bobina inviata dal telefono.": ("No spool sent from the phone.", "Ninguna bobina enviada desde el teléfono.",
                                             "Aucune bobine envoyée depuis le téléphone.", "Keine Spule vom Telefon gesendet."),
    "in attesa del PC — {}": ("waiting for the PC — {}", "esperando al PC — {}", "en attente du PC — {}", "wartet auf den PC — {}"),
    "numero cambiato: scrivi #{} sulla flangia": ("number changed: write #{} on the flange", "número cambiado: escribe #{} en la brida",
                                                  "numéro changé : écrivez #{} sur le flasque", "Nummer geändert: #{} auf den Flansch schreiben"),
    "registrata dal PC — {}": ("registered by the PC — {}", "registrada por el PC — {}", "enregistrée par le PC — {}", "vom PC erfasst — {}"),
    "Cancella log": ("Clear log", "Borrar registro", "Effacer le journal", "Protokoll löschen"),
    "Eliminare la bobina #{}?": ("Delete spool #{}?", "¿Eliminar la bobina #{}?", "Supprimer la bobine #{} ?", "Spule #{} löschen?"),
    "{}\n\nVerranno cancellati i dati della bobina, le note e la foto, anche sul PC e su Google Drive. Il numero #{} tornerà libero. Lo storico dei consumi sul PC resta.\n\nL'operazione non si può annullare.": (
        "{}\n\nThe spool data, notes and photo will be deleted, also on the PC and on Google Drive. Number #{} will be free again. The usage history on the PC is kept.\n\nThis cannot be undone.",
        "{}\n\nSe borrarán los datos de la bobina, las notas y la foto, también en el PC y en Google Drive. El número #{} quedará libre. El historial de consumos del PC se conserva.\n\nLa operación no se puede deshacer.",
        "{}\n\nLes données de la bobine, les notes et la photo seront effacées, aussi sur le PC et sur Google Drive. Le numéro #{} sera à nouveau libre. L'historique sur le PC est conservé.\n\nCette opération est irréversible.",
        "{}\n\nSpulendaten, Notizen und Foto werden gelöscht, auch am PC und in Google Drive. Die Nummer #{} wird wieder frei. Der Verbrauchsverlauf am PC bleibt.\n\nDas kann nicht rückgängig gemacht werden."),
    "Ricalibra bilancia #{}": ("Recalibrate (scale) #{}", "Recalibrar (báscula) #{}", "Recalibrer (balance) #{}", "Neu wiegen #{}"),
    "Pesa la bobina e inserisci il peso LORDO. Verrà sottratta la tara di {} g.": (
        "Weigh the spool and enter the GROSS weight. The tare of {} g will be subtracted.",
        "Pesa la bobina e introduce el peso BRUTO. Se restará la tara de {} g.",
        "Pesez la bobine et saisissez le poids BRUT. La tare de {} g sera soustraite.",
        "Spule wiegen und BRUTTOGEWICHT eingeben. Das Leergewicht von {} g wird abgezogen."),
    "Residuo: {} g": ("Remaining: {} g", "Restante: {} g", "Restant : {} g", "Rest: {} g"),
    "Lo script su Google Drive è ancora la versione vecchia: aggiornalo (Gestisci deployment → matita → Nuova versione).": (
        "The script on Google Drive is still the old version: update it (Manage deployments → pencil → New version).",
        "El script de Google Drive sigue siendo la versión antigua: actualízalo (Gestionar implementaciones → lápiz → Nueva versión).",
        "Le script sur Google Drive est encore l'ancienne version : mettez-le à jour (Gérer les déploiements → crayon → Nouvelle version).",
        "Das Skript in Google Drive ist noch die alte Version: aktualisieren (Bereitstellungen verwalten → Stift → Neue Version)."),
    "Togliere la foto?": ("Remove the photo?", "¿Quitar la foto?", "Retirer la photo ?", "Foto entfernen?"),
    "La foto viene cancellata anche dal PC e da Google Drive.": ("The photo is also deleted from the PC and Google Drive.",
                                                                 "La foto también se borra del PC y de Google Drive.",
                                                                 "La photo est aussi effacée du PC et de Google Drive.",
                                                                 "Das Foto wird auch vom PC und aus Google Drive gelöscht."),
    "Residuo {} g · tara {} g · essiccata: {}": ("Remaining {} g · tare {} g · dried: {}", "Restante {} g · tara {} g · secada: {}",
                                                "Restant {} g · tare {} g · séchée : {}", "Rest {} g · Leergewicht {} g · getrocknet: {}"),
    "Caricamento foto...": ("Loading photo...", "Cargando foto...", "Chargement de la photo...", "Foto wird geladen..."),
    "Nessuna foto per questa bobina": ("No photo for this spool", "Sin foto para esta bobina", "Pas de photo pour cette bobine", "Kein Foto für diese Spule"),
    "Foto non disponibile: {}": ("Photo not available: {}", "Foto no disponible: {}", "Photo non disponible : {}", "Foto nicht verfügbar: {}"),
    "Invio foto...": ("Sending photo...", "Enviando foto...", "Envoi de la photo...", "Foto wird gesendet..."),
    "Es. stampa bene a 215 °C, essiccare prima dell'uso...": ("E.g. prints well at 215 °C, dry before use...",
                                                              "Ej. imprime bien a 215 °C, secar antes de usar...",
                                                              "Ex. imprime bien à 215 °C, sécher avant usage...",
                                                              "Z. B. druckt gut bei 215 °C, vor Gebrauch trocknen..."),
    "⚖ Ricalibra": ("⚖ Recalibrate", "⚖ Recalibrar", "⚖ Recalibrer", "⚖ Neu wiegen"),
    "Essiccata oggi": ("Dried today", "Secada hoy", "Séchée aujourd'hui", "Heute getrocknet"),
    "Fotografa l'etichetta: Gemini legge marca, materiale, colore e peso. Controlla i dati e invia al PC.": (
        "Photograph the label: Gemini reads brand, material, color and weight. Check the data and send it to the PC.",
        "Fotografía la etiqueta: Gemini lee marca, material, color y peso. Revisa los datos y envíalos al PC.",
        "Photographiez l'étiquette : Gemini lit marque, matériau, couleur et poids. Vérifiez puis envoyez au PC.",
        "Etikett fotografieren: Gemini liest Marke, Material, Farbe und Gewicht. Daten prüfen und an den PC senden."),
    "Fotografa etichetta": ("Photograph label", "Fotografiar etiqueta", "Photographier l'étiquette", "Etikett fotografieren"),
    "Gemini sta leggendo l'etichetta...": ("Gemini is reading the label...", "Gemini está leyendo la etiqueta...",
                                           "Gemini lit l'étiquette...", "Gemini liest das Etikett..."),
    "Letto anche: {}": ("Also read: {}", "También leído: {}", "Lu aussi : {}", "Außerdem gelesen: {}"),
    "Invia al PC": ("Send to PC", "Enviar al PC", "Envoyer au PC", "An den PC senden"),
    "Svuota modulo": ("Clear form", "Vaciar formulario", "Vider le formulaire", "Formular leeren"),
    "Google Drive (stessi dati inseriti nel programma PC)": ("Google Drive (same data as in the PC program)",
                                                             "Google Drive (mismos datos que en el programa del PC)",
                                                             "Google Drive (mêmes données que dans le programme PC)",
                                                             "Google Drive (gleiche Daten wie im PC-Programm)"),
    "URL App web (…/exec)": ("Web app URL (…/exec)", "URL de la app web (…/exec)", "URL de l'app web (…/exec)", "Web-App-URL (…/exec)"),
    "Gemini (gratuito)": ("Gemini (free)", "Gemini (gratis)", "Gemini (gratuit)", "Gemini (kostenlos)"),
    "Crea la chiave su aistudio.google.com → Get API key (account Google, nessun costo).": (
        "Create the key on aistudio.google.com → Get API key (Google account, free of charge).",
        "Crea la clave en aistudio.google.com → Get API key (cuenta de Google, sin coste).",
        "Créez la clé sur aistudio.google.com → Get API key (compte Google, gratuit).",
        "Schlüssel auf aistudio.google.com → Get API key erstellen (Google-Konto, kostenlos)."),
    "Chiave API Gemini": ("Gemini API key", "Clave API de Gemini", "Clé API Gemini", "Gemini-API-Schlüssel"),
    "Prova connessione a Google Drive": ("Test connection to Google Drive", "Probar conexión con Google Drive",
                                         "Tester la connexion à Google Drive", "Verbindung zu Google Drive testen"),
    "Il telefono non usa il Wi-Fi di casa: comunica con il PC tramite una cartella del tuo Google Drive, anche con i dati mobili.": (
        "The phone does not use your home Wi-Fi: it talks to the PC through a folder on your Google Drive, even on mobile data.",
        "El teléfono no usa el Wi-Fi de casa: se comunica con el PC a través de una carpeta de tu Google Drive, también con datos móviles.",
        "Le téléphone n'utilise pas le Wi-Fi de la maison : il communique avec le PC via un dossier de votre Google Drive, même en données mobiles.",
        "Das Telefon nutzt nicht das WLAN: es kommuniziert über einen Ordner in deinem Google Drive mit dem PC, auch mit mobilen Daten."),
    "Analisi non riuscita: {}": ("Analysis failed: {}", "Análisis fallido: {}", "Échec de l'analyse : {}", "Analyse fehlgeschlagen: {}"),
    "Dati letti da Gemini: controllali prima di inviare": ("Data read by Gemini: check it before sending",
                                                          "Datos leídos por Gemini: revísalos antes de enviar",
                                                          "Données lues par Gemini : vérifiez-les avant l'envoi",
                                                          "Von Gemini gelesene Daten: vor dem Senden prüfen"),
    "Etichetta poco leggibile: Gemini ha dovuto indovinare, controlla bene i dati": (
        "Label hard to read: Gemini had to guess, check the data carefully",
        "Etiqueta poco legible: Gemini tuvo que adivinar, revisa bien los datos",
        "Étiquette peu lisible : Gemini a dû deviner, vérifiez bien les données",
        "Etikett schwer lesbar: Gemini musste raten, Daten genau prüfen"),
    "Impossibile leggere la foto": ("Unable to read the photo", "No se puede leer la foto", "Impossible de lire la photo", "Foto kann nicht gelesen werden"),
    "Numero bobina non valido": ("Invalid spool number", "Número de bobina no válido", "Numéro de bobine non valide", "Ungültige Spulennummer"),
    "Inserisci almeno marca o colore": ("Enter at least brand or color", "Introduce al menos marca o color",
                                        "Saisissez au moins la marque ou la couleur", "Mindestens Marke oder Farbe eingeben"),
    "Bobina #{} inviata: il PC la importera' al prossimo controllo (entro 1 minuto)": (
        "Spool #{} sent: the PC will import it at the next check (within 1 minute)",
        "Bobina #{} enviada: el PC la importará en la próxima comprobación (en 1 minuto)",
        "Bobine #{} envoyée : le PC l'importera au prochain contrôle (sous 1 minute)",
        "Spule #{} gesendet: der PC importiert sie bei der nächsten Prüfung (innerhalb 1 Minute)"),
    "Invio non riuscito: {}": ("Sending failed: {}", "Envío fallido: {}", "Échec de l'envoi : {}", "Senden fehlgeschlagen: {}"),
    "Bobina {} eliminata: il PC la cancella entro un minuto": ("Spool {} deleted: the PC removes it within a minute",
                                                               "Bobina {} eliminada: el PC la borra en un minuto",
                                                               "Bobine {} supprimée : le PC l'efface sous une minute",
                                                               "Spule {} gelöscht: der PC entfernt sie innerhalb einer Minute"),
    "Bobina {} ricalibrata: il PC la registra entro un minuto": ("Spool {} recalibrated: the PC records it within a minute",
                                                                 "Bobina {} recalibrada: el PC la registra en un minuto",
                                                                 "Bobine {} recalibrée : le PC l'enregistre sous une minute",
                                                                 "Spule {} neu gewogen: der PC übernimmt es innerhalb einer Minute"),
    "Bobina {} segnata come essiccata oggi": ("Spool {} marked as dried today", "Bobina {} marcada como secada hoy",
                                              "Bobine {} marquée séchée aujourd'hui", "Spule {} als heute getrocknet markiert"),
    "Azione sconosciuta": ("Unknown action", "Acción desconocida", "Action inconnue", "Unbekannte Aktion"),
    "Aggiorna lo script su Google Drive (Gestisci deployment → Nuova versione)": (
        "Update the script on Google Drive (Manage deployments → New version)",
        "Actualiza el script en Google Drive (Gestionar implementaciones → Nueva versión)",
        "Mettez à jour le script sur Google Drive (Gérer les déploiements → Nouvelle version)",
        "Skript in Google Drive aktualisieren (Bereitstellungen verwalten → Neue Version)"),
    "Modifica non inviata: {}": ("Change not sent: {}", "Cambio no enviado: {}", "Modification non envoyée : {}", "Änderung nicht gesendet: {}"),
    "Foto aggiornata: il PC la registra entro un minuto": ("Photo updated: the PC records it within a minute",
                                                           "Foto actualizada: el PC la registra en un minuto",
                                                           "Photo mise à jour : le PC l'enregistre sous une minute",
                                                           "Foto aktualisiert: der PC übernimmt es innerhalb einer Minute"),
    "Foto tolta: il PC la cancella entro un minuto": ("Photo removed: the PC deletes it within a minute",
                                                      "Foto quitada: el PC la borra en un minuto",
                                                      "Photo retirée : le PC l'efface sous une minute",
                                                      "Foto entfernt: der PC löscht es innerhalb einer Minute"),
    "Nota inviata: il PC la registra entro un minuto": ("Note sent: the PC records it within a minute",
                                                        "Nota enviada: el PC la registra en un minuto",
                                                        "Note envoyée : le PC l'enregistre sous une minute",
                                                        "Notiz gesendet: der PC übernimmt sie innerhalb einer Minute"),
    "Aggiorna lo script su Google Drive per usare le note": ("Update the script on Google Drive to use notes",
                                                             "Actualiza el script en Google Drive para usar las notas",
                                                             "Mettez à jour le script sur Google Drive pour utiliser les notes",
                                                             "Skript in Google Drive aktualisieren, um Notizen zu nutzen"),
    "Nota non inviata: {}": ("Note not sent: {}", "Nota no enviada: {}", "Note non envoyée : {}", "Notiz nicht gesendet: {}"),
    "Impostazioni salvate": ("Settings saved", "Ajustes guardados", "Réglages enregistrés", "Einstellungen gespeichert"),
    "Connessione a Google Drive OK": ("Connection to Google Drive OK", "Conexión con Google Drive OK", "Connexion à Google Drive OK", "Verbindung zu Google Drive OK"),
    "Connessione non riuscita: {}": ("Connection failed: {}", "Conexión fallida: {}", "Échec de la connexion : {}", "Verbindung fehlgeschlagen: {}"),
    "Imposta URL e codice segreto nelle Impostazioni": ("Set URL and secret code in Settings", "Configura URL y código secreto en Ajustes",
                                                        "Définissez l'URL et le code secret dans Réglages", "URL und Geheimcode in den Einstellungen eintragen"),
    "Risposta HTTP {} dal server Google": ("HTTP response {} from the Google server", "Respuesta HTTP {} del servidor de Google",
                                           "Réponse HTTP {} du serveur Google", "HTTP-Antwort {} vom Google-Server"),
    "Risposta non valida: l'App web deve essere pubblicata con accesso 'Chiunque'": (
        "Invalid response: the web app must be published with access 'Anyone'",
        "Respuesta no válida: la app web debe publicarse con acceso 'Cualquier usuario'",
        "Réponse non valide : l'app web doit être publiée avec l'accès « Tout le monde »",
        "Ungültige Antwort: die Web-App muss mit Zugriff „Jeder“ veröffentlicht sein"),
    "Errore dallo script": ("Error from the script", "Error del script", "Erreur du script", "Fehler vom Skript"),
    "Inserisci la chiave API di Gemini nelle Impostazioni": ("Enter the Gemini API key in Settings", "Introduce la clave API de Gemini en Ajustes",
                                                             "Saisissez la clé API Gemini dans Réglages", "Gemini-API-Schlüssel in den Einstellungen eintragen"),
    "Chiave Gemini non valida o modello non disponibile: {}": ("Invalid Gemini key or model not available: {}",
                                                               "Clave de Gemini no válida o modelo no disponible: {}",
                                                               "Clé Gemini non valide ou modèle indisponible : {}",
                                                               "Ungültiger Gemini-Schlüssel oder Modell nicht verfügbar: {}"),
    "Modello Gemini \"{}\" non trovato: cambialo nelle Impostazioni": ("Gemini model \"{}\" not found: change it in Settings",
                                                                       "Modelo de Gemini \"{}\" no encontrado: cámbialo en Ajustes",
                                                                       "Modèle Gemini « {} » introuvable : changez-le dans Réglages",
                                                                       "Gemini-Modell „{}“ nicht gefunden: in den Einstellungen ändern"),
    "Limite gratuito di Gemini raggiunto: riprova tra qualche minuto": ("Gemini free limit reached: try again in a few minutes",
                                                                       "Límite gratuito de Gemini alcanzado: inténtalo en unos minutos",
                                                                       "Limite gratuite de Gemini atteinte : réessayez dans quelques minutes",
                                                                       "Gemini-Gratislimit erreicht: in ein paar Minuten erneut versuchen"),
    "Errore Gemini {}: {}": ("Gemini error {}: {}", "Error de Gemini {}: {}", "Erreur Gemini {} : {}", "Gemini-Fehler {}: {}"),
    "Gemini non ha restituito testo": ("Gemini returned no text", "Gemini no devolvió texto", "Gemini n'a renvoyé aucun texte", "Gemini hat keinen Text geliefert"),
}

_lingua = PREDEFINITA
_modelli: list[tuple[re.Pattern, str]] = []
_cache: dict[tuple[str, str], str] = {}


def _compila():
    """Modelli con "{}" ordinati dal piu' specifico (piu' testo fisso) al piu' generico."""
    global _modelli
    voci = []
    for chiave in TRADUZIONI:
        if "{}" not in chiave:
            continue
        fisso = chiave.replace("{}", "")
        if len(fisso.strip()) < 3 and not (chiave[:1].isalpha() and chiave.endswith(" {}")):
            continue  # modelli troppo generici (es. "({})"); "su {}" invece va bene
        schema = "^" + re.escape(chiave).replace(r"\{\}", "(.*?)") + "$"
        voci.append((len(fisso), re.compile(schema, re.S), chiave))
    voci.sort(key=lambda v: -v[0])
    _modelli = [(rx, k) for _, rx, k in voci]


_compila()


def imposta_lingua(codice: str) -> None:
    global _lingua
    _lingua = codice if codice in LINGUE else PREDEFINITA
    _cache.clear()


def lingua_corrente() -> str:
    return _lingua


def _destinazione(chiave: str) -> str | None:
    voce = TRADUZIONI.get(chiave)
    if voce is None:
        return None
    return voce[ORDINE.index(_lingua)]


def tr(testo, _profondita: int = 0):
    """Traduce un testo italiano nella lingua corrente (lo restituisce invariato se non e' noto)."""
    if _lingua == "it" or not isinstance(testo, str) or not testo.strip():
        return testo
    chiave = (_lingua, testo)
    if chiave in _cache:
        return _cache[chiave]
    risultato = _traduci(testo, _profondita)
    if len(_cache) < 5000:
        _cache[chiave] = risultato
    return risultato


def _traduci(testo: str, profondita: int) -> str:
    esatta = _destinazione(testo)
    if esatta is not None:
        return esatta
    # spazi o "a capo" ai lati restano come sono
    nucleo = testo.strip()
    if nucleo != testo:
        t = _destinazione(nucleo)
        if t is not None:
            return testo.replace(nucleo, t, 1)
    if profondita > 2:
        return testo
    for rx, k in _modelli:
        m = rx.match(testo)
        if not m:
            continue
        destinazione = _destinazione(k)
        valori = [tr(g, profondita + 1) for g in m.groups()]
        pezzi = destinazione.split("{}")
        out = pezzi[0]
        for i, p in enumerate(pezzi[1:]):
            out += (valori[i] if i < len(valori) else "") + p
        return out
    # testi composti: "a  ·  b", "a   |   b", "(a)"
    for sep in ("   |   ", "  ·  ", " · ", " — "):
        if sep in testo:
            pezzi = [tr(x, profondita + 1) for x in testo.split(sep)]
            return sep.join(pezzi)
    if len(testo) > 2 and testo.startswith("(") and testo.endswith(")"):
        return "(" + tr(testo[1:-1], profondita + 1) + ")"
    return testo


# ---------------------------------------------------------------------------
# Traduzione automatica delle scritte di customtkinter / tkinter
# ---------------------------------------------------------------------------
_installato = False


def installa_tkinter() -> None:
    """Fa passare da tr() i testi di etichette, pulsanti, segnaposto, titoli, menu a tendina e messaggi."""
    global _installato
    if _installato:
        return
    _installato = True
    import customtkinter as ctk
    from tkinter import messagebox

    def avvolgi(cls, chiavi=("text",)):
        init0, conf0 = cls.__init__, cls.configure

        def init(self, *a, **kw):
            for c in chiavi:
                if c in kw:
                    kw[c] = tr(kw[c])
            init0(self, *a, **kw)

        def conf(self, *a, **kw):
            for c in chiavi:
                if c in kw:
                    kw[c] = tr(kw[c])
            return conf0(self, *a, **kw)

        cls.__init__, cls.configure = init, conf
        if hasattr(cls, "config"):
            cls.config = conf

    for nome in ("CTkLabel", "CTkButton", "CTkCheckBox", "CTkSwitch", "CTkRadioButton"):
        avvolgi(getattr(ctk, nome))
    avvolgi(ctk.CTkEntry, ("placeholder_text",))

    for cls in (ctk.CTk, ctk.CTkToplevel):
        t0 = cls.title

        def titolo(self, testo=None, _t0=t0):
            return _t0(self, tr(testo)) if testo is not None else _t0(self)

        cls.title = titolo
        cls.wm_title = titolo

    # menu a tendina: il valore resta quello interno (italiano), si traduce solo cio' che si vede
    from customtkinter.windows.widgets.core_widget_classes import dropdown_menu as dm
    agg0 = dm.DropdownMenu._add_menu_commands

    def aggiungi_voci(self):
        agg0(self)
        for i, v in enumerate(self._values):
            try:
                self.entryconfigure(i, label=tr(v).ljust(self._min_character_width))
            except Exception:
                pass

    dm.DropdownMenu._add_menu_commands = aggiungi_voci

    om_init = ctk.CTkOptionMenu.__init__

    def om_nuovo(self, *a, **kw):
        om_init(self, *a, **kw)
        lbl = self._text_label
        c0 = lbl.configure

        def c(*aa, **kk):
            if "text" in kk:
                kk["text"] = tr(kk["text"])
            return c0(*aa, **kk)

        lbl.configure = lbl.config = c
        try:
            c(text=self._current_value)
        except Exception:
            pass

    ctk.CTkOptionMenu.__init__ = om_nuovo

    for nome in ("showinfo", "showwarning", "showerror", "askyesno", "askokcancel", "askyesnocancel"):
        f0 = getattr(messagebox, nome)

        def f(title=None, message=None, _f0=f0, **kw):
            return _f0(tr(title), tr(message), **kw)

        setattr(messagebox, nome, f)


def esporta_kotlin(percorso: str) -> None:
    """Genera la tabella per l'app Android (Traduzioni.kt) dalla stessa TRADUZIONI."""
    def esc(s):
        return s.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", "\\n").replace("$", "\\$")
    righe = ["// File generato da lingue.py (esporta_kotlin): non modificarlo a mano.",
             "package it.magazzino.filamenti.data", "",
             "/** Testo italiano -> (inglese, spagnolo, francese, tedesco). \"{}\" = valore variabile. */",
             "val TRADUZIONI: Map<String, Array<String>> = hashMapOf("]
    for k, v in TRADUZIONI.items():
        righe.append(f'    "{esc(k)}" to arrayOf(' + ", ".join(f'"{esc(x)}"' for x in v) + "),")
    righe.append(")")
    with open(percorso, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(righe) + "\n")
