"""Backend texts: English msgids with Czech and German translations.

The language of a request comes from the panel (X-Lang header, the HA user's language); background work
(notifications, the live card) uses the HA system language, set at startup. Unknown languages fall back to English.
"""
import contextvars

LANGS = ("en", "cs", "de")
_default = "en"
_request: contextvars.ContextVar = contextvars.ContextVar("lang", default="")


def norm(lang) -> str:
    code = str(lang or "").strip().lower()[:2]
    return code if code in LANGS else "en"


def set_lang(lang) -> None:
    """Default language (HA system language)."""
    global _default
    _default = norm(lang)


def use(lang) -> None:
    """Language of the current request (and of the tasks it starts)."""
    _request.set(norm(lang) if lang else "")


def current() -> str:
    return _request.get() or _default


def tr(msg: str, lang: str = "", /, **kw) -> str:
    code = norm(lang) if lang else current()
    t = CATALOG.get(msg)
    text = t[LANGS.index(code) - 1] if t and code != "en" else msg
    return text.format(**kw) if kw else text


def any_lang(msg: str) -> set:
    """msg in every language (matching a stored text whatever language it was written in)."""
    return {tr(msg, code) for code in LANGS}


# msgid: (cs, de)
CATALOG = {
    # printer, live notification, card
    "Preparing": ("Připravuje se", "Wird vorbereitet"),
    "Printing": ("Tiskne se", "Druckt"),
    "Paused": ("Pozastaveno", "Pausiert"),
    "Finished": ("Dokončeno", "Fertig"),
    "Failed": ("Selhalo", "Fehlgeschlagen"),
    "Printer idle": ("Tiskárna volná", "Drucker bereit"),
    "{time} left": ("zbývá {time}", "noch {time}"),
    "done at {time}": ("hotovo {time}", "fertig um {time}"),
    "layer {layer}/{layers}": ("vrstva {layer}/{layers}", "Schicht {layer}/{layers}"),
    "The print is finished": ("Tisk je hotový", "Der Druck ist fertig"),
    "The print failed": ("Tisk selhal", "Der Druck ist fehlgeschlagen"),
    "The print failed on the printer.": ("Tisk selhal na tiskárně.", "Der Druck ist am Drucker fehlgeschlagen."),
    "Left": ("Zbývá", "Verbleibend"),
    "Done at": ("Hotovo", "Fertig um"),
    "Layer": ("Vrstva", "Schicht"),
    "Nozzle": ("Tryska", "Düse"),
    "Bed": ("Podložka", "Druckbett"),
    "Chamber": ("Komora", "Bauraum"),
    "AMS humidity": ("vlhkost AMS", "AMS-Feuchte"),
    "No ha-bambulab printer found in Home Assistant.": (
        "V Home Assistantu není žádná tiskárna ha-bambulab.", "In Home Assistant wurde kein ha-bambulab-Drucker gefunden."),
    "No printer with serial {serial} found in ha-bambulab.": (
        "Tiskárna se sériovým číslem {serial} v ha-bambulab není.", "Kein Drucker mit der Seriennummer {serial} in ha-bambulab gefunden."),
    "Uploading the file to the printer failed. Check that the printer has storage inserted "
    "and that saving sent files to external storage is enabled.": (
        "Nahrání souboru do tiskárny selhalo. Zkontrolujte, že je v tiskárně vložené úložiště "
        "a zapnuté ukládání odeslaných souborů na externí úložiště.",
        "Das Hochladen der Datei zum Drucker ist fehlgeschlagen. Prüfen Sie, ob im Drucker ein Speicher steckt "
        "und das Speichern gesendeter Dateien auf externem Speicher aktiviert ist."),
    "Uploading the file to the printer returned an unexpected answer ({status}).": (
        "Nahrání souboru do tiskárny vrátilo neočekávanou odpověď ({status}).",
        "Das Hochladen der Datei zum Drucker lieferte eine unerwartete Antwort ({status})."),
    "Preview not available.": ("Náhled není k dispozici.", "Vorschau nicht verfügbar."),
    "Invalid file path.": ("Neplatná cesta k souboru.", "Ungültiger Dateipfad."),
    "The ha-bambulab integration does not list the printer files, update it.": (
        "Integrace ha-bambulab nevrací seznam souborů tiskárny, aktualizujte ji.",
        "Die Integration ha-bambulab liefert keine Dateiliste des Druckers, aktualisieren Sie sie."),
    "Cannot read the printer storage: {err}": (
        "Úložiště tiskárny nelze přečíst: {err}", "Der Speicher des Druckers kann nicht gelesen werden: {err}"),
    "The file is not on the printer storage.": ("Soubor v úložišti tiskárny není.", "Die Datei ist nicht im Speicher des Druckers."),
    "The printer address and access code are not set.": (
        "Není nastavená adresa tiskárny a přístupový kód.", "Drucker-Adresse und Zugangscode sind nicht gesetzt."),
    # Home Assistant
    "Home Assistant returned HTTP {status}": ("Home Assistant vrátil HTTP {status}", "Home Assistant hat HTTP {status} zurückgegeben"),
    "Home Assistant is not reachable ({err})": ("Home Assistant není dostupný ({err})", "Home Assistant ist nicht erreichbar ({err})"),
    "Home Assistant websocket failed ({err})": ("Websocket Home Assistantu selhal ({err})", "Home-Assistant-Websocket fehlgeschlagen ({err})"),
    "The Home Assistant websocket refused authorization": (
        "Websocket Home Assistantu odmítl autorizaci", "Der Home-Assistant-Websocket hat die Autorisierung abgelehnt"),
    "Websocket command failed": ("Příkaz websocketu selhal", "Websocket-Befehl fehlgeschlagen"),
    "Image not available (HTTP {status})": ("Obrázek není k dispozici (HTTP {status})", "Bild nicht verfügbar (HTTP {status})"),
    "Image is too large.": ("Obrázek je příliš velký.", "Das Bild ist zu groß."),
    # AMS
    "Filament {id} ({ftype}) does not match AMS slot {slot} ({stype}). Choose a slot with the same material.": (
        "Filament {id} ({ftype}) nesedí se slotem {slot} v AMS ({stype}). Vyberte slot se stejným materiálem.",
        "Filament {id} ({ftype}) passt nicht zu AMS-Slot {slot} ({stype}). Wählen Sie einen Slot mit demselben Material."),
    "No AMS slot is loaded.": ("V AMS není žádný naplněný slot.", "Kein AMS-Slot ist bestückt."),
    "The AMS mapping must have {n} values (slot 0-3, -1 = unused).": (
        "Mapování AMS musí mít {n} hodnot (slot 0-3, -1 = nepoužito).",
        "Die AMS-Zuordnung muss {n} Werte haben (Slot 0-3, -1 = unbenutzt)."),
    "Filament {id} has no AMS slot assigned.": ("Filament {id} nemá přiřazený slot AMS.", "Filament {id} ist kein AMS-Slot zugewiesen."),
    "AMS slot {slot} is empty (filament {id}).": ("Slot {slot} v AMS je prázdný (filament {id}).", "AMS-Slot {slot} ist leer (Filament {id})."),
    "Could not load the AMS slots from Home Assistant.": (
        "Sloty AMS se nepodařilo načíst z Home Assistantu.", "Die AMS-Slots konnten nicht aus Home Assistant geladen werden."),
    # jobs
    "Processing was interrupted by an add-on restart.": (
        "Zpracování bylo přerušeno restartem doplňku.", "Die Verarbeitung wurde durch einen Neustart des Add-ons unterbrochen."),
    "The job does not exist.": ("Úloha neexistuje.", "Der Auftrag existiert nicht."),
    "You are not signed in to MakerWorld.": ("Nejste přihlášeni k MakerWorldu.", "Sie sind bei MakerWorld nicht angemeldet."),
    "Unexpected error ({err}).": ("Neočekávaná chyba ({err}).", "Unerwarteter Fehler ({err})."),
    "The model has no profile.": ("Model nemá žádný profil.", "Das Modell hat kein Profil."),
    "The selected model profile does not exist.": ("Vybraný profil modelu neexistuje.", "Das gewählte Modellprofil existiert nicht."),
    "The downloaded file is not a valid 3MF.": ("Stažený soubor není platné 3MF.", "Die heruntergeladene Datei ist kein gültiges 3MF."),
    "The model has only {plates} plates, plate {plate} does not exist.": (
        "Model má jen {plates} desek, deska {plate} neexistuje.", "Das Modell hat nur {plates} Platten, Platte {plate} existiert nicht."),
    "The job cannot be re-sliced now.": ("Úlohu teď nelze přeslicovat.", "Der Auftrag kann jetzt nicht neu geslict werden."),
    "The original file of the job is no longer available.": (
        "Původní soubor úlohy už není k dispozici.", "Die Originaldatei des Auftrags ist nicht mehr verfügbar."),
    "Stop a running print on the printer.": ("Probíhající tisk zastavte na tiskárně.", "Stoppen Sie einen laufenden Druck am Drucker."),
    "The job is running, cancel it first or wait until it ends.": (
        "Úloha právě běží, nejdřív ji zrušte nebo počkejte na konec.",
        "Der Auftrag läuft, brechen Sie ihn zuerst ab oder warten Sie, bis er endet."),
    "The job is not ready to print.": ("Úloha není připravená k tisku.", "Der Auftrag ist nicht druckbereit."),
    "Another job is printing or being sent to the printer.": (
        "Jiná úloha se právě tiskne nebo odesílá do tiskárny.", "Ein anderer Auftrag wird gedruckt oder an den Drucker gesendet."),
    "The printer is not idle (state: {state}).": ("Tiskárna není volná (stav: {state}).", "Der Drucker ist nicht bereit (Status: {state})."),
    "The job is already being processed.": ("Úloha už se zpracovává.", "Der Auftrag wird bereits verarbeitet."),
    "The printer started other work in the meantime (state: {state}), print not started.": (
        "Tiskárna mezitím začala jinou práci (stav: {state}), tisk nespuštěn.",
        "Der Drucker hat inzwischen etwas anderes begonnen (Status: {state}), Druck nicht gestartet."),
    "The printer did not start the print within 90 s. Check the printer and the Home Assistant log.": (
        "Tiskárna tisk do 90 s nespustila. Zkontrolujte tiskárnu a log Home Assistantu.",
        "Der Drucker hat den Druck nicht innerhalb von 90 s gestartet. Prüfen Sie den Drucker und das Home-Assistant-Protokoll."),
    "Print monitoring timed out.": ("Sledování tisku vypršelo.", "Die Drucküberwachung ist abgelaufen."),
    # server
    "Bad request.": ("Chyba požadavku.", "Fehlerhafte Anfrage."),
    "Internal add-on error.": ("Interní chyba doplňku.", "Interner Fehler des Add-ons."),
    "Invalid JSON in the request.": ("Neplatný JSON v požadavku.", "Ungültiges JSON in der Anfrage."),
    "Invalid offset.": ("Neplatný offset.", "Ungültiger Offset."),
    "Invalid value of {name}.": ("Neplatná hodnota {name}.", "Ungültiger Wert für {name}."),
    "Enter a valid e-mail.": ("Zadejte platný e-mail.", "Geben Sie eine gültige E-Mail-Adresse ein."),
    "Enter the e-mail and the code from the e-mail.": ("Zadejte e-mail a kód z e-mailu.", "Geben Sie die E-Mail-Adresse und den Code aus der E-Mail ein."),
    "Enter a search term.": ("Zadejte hledaný výraz.", "Geben Sie einen Suchbegriff ein."),
    "Missing on: true/false.": ("Chybí on: true/false.", "Es fehlt on: true/false."),
    "Only 3MF and STL files are supported.": ("Podporované jsou jen soubory 3MF a STL.", "Nur 3MF- und STL-Dateien werden unterstützt."),
    "The file is too large.": ("Soubor je příliš velký.", "Die Datei ist zu groß."),
    "Missing file.": ("Chybí soubor.", "Datei fehlt."),
    "Only 3MF files have plates.": ("Desky jsou jen u 3MF.", "Nur 3MF-Dateien haben Platten."),
    "The plate has no preview.": ("Deska nemá náhled.", "Die Platte hat keine Vorschau."),
    # notifications
    "Print": ("Tisknout", "Drucken"),
    "Cancel": ("Zrušit", "Abbrechen"),
    "Sliced, but the print cannot start: {reason}": (
        "Naslicováno, ale tisk nelze spustit: {reason}", "Geslict, aber der Druck kann nicht starten: {reason}"),
    "Sliced: {time}, {weight:g} g": ("Naslicováno: {time}, {weight:g} g", "Geslict: {time}, {weight:g} g"),
    "Error: {error}": ("Chyba: {error}", "Fehler: {error}"),
    "unknown": ("neznámá", "unbekannt"),
    "The result has changed in the meantime, confirm the print again.": (
        "Výsledek se mezitím změnil, potvrďte tisk znovu.", "Das Ergebnis hat sich inzwischen geändert, bestätigen Sie den Druck erneut."),
    "The action failed: {error}": ("Akci se nepodařilo provést: {error}", "Die Aktion ist fehlgeschlagen: {error}"),
    "Shared from MakerWorld": ("Sdílení z MakerWorldu", "Von MakerWorld geteilt"),
    "Model received, downloading and slicing.": ("Model přijat, stahuji a slicuji.", "Modell empfangen, wird heruntergeladen und geslict."),
    "Could not process the share: {error}": ("Sdílení se nepodařilo zpracovat: {error}", "Die Freigabe konnte nicht verarbeitet werden: {error}"),
    # 3MF and slicing
    "The 3MF file contains a suspiciously large entry.": (
        "Soubor 3MF obsahuje podezřele velkou položku.", "Die 3MF-Datei enthält einen verdächtig großen Eintrag."),
    "slice_info.config does not contain the requested plate": (
        "slice_info.config neobsahuje požadovanou desku", "slice_info.config enthält die angeforderte Platte nicht"),
    "Slicing returned no filament.": ("Slicování nevrátilo žádný filament.", "Das Slicen hat kein Filament geliefert."),
    "The model uses {n} filaments, the AMS has only {max} slots.": (
        "Model používá {n} filamentů, AMS má jen {max} sloty.", "Das Modell verwendet {n} Filamente, das AMS hat nur {max} Slots."),
    "Slicing returned zero filament use (filament profile missing).": (
        "Slicování vrátilo nulovou spotřebu filamentu (chybí profil filamentu).",
        "Das Slicen ergab null Filamentverbrauch (Filamentprofil fehlt)."),
    "The slicer did not recognise the filament profile (filament_vendor undefined), the print would use a fallback PLA.": (
        "Slicer nerozpoznal profil filamentu (filament_vendor je nedefinovaný), tisk by použil náhradní PLA.",
        "Der Slicer hat das Filamentprofil nicht erkannt (filament_vendor undefiniert), der Druck würde ein Ersatz-PLA verwenden."),
    "filament_ids missing in the output.": ("Ve výstupu chybí filament_ids.", "filament_ids fehlen in der Ausgabe."),
    "The start G-code lacks gcode_claim_action, the printer would not start correctly.": (
        "Start G-code neobsahuje gcode_claim_action, tiskárna by se nespustila správně.",
        "Dem Start-G-Code fehlt gcode_claim_action, der Drucker würde nicht korrekt starten."),
    "The file is not prepared for the P2S (another printer model).": (
        "Soubor není připravený pro tiskárnu P2S (jiný model tiskárny).",
        "Die Datei ist nicht für den P2S vorbereitet (anderes Druckermodell)."),
    "The slicing output has no slice_info.config.": (
        "Výstup slicování neobsahuje slice_info.config.", "Die Slicer-Ausgabe enthält keine slice_info.config."),
    "The slicing output has no G-code for plate {plate}.": (
        "Výstup slicování neobsahuje G-code desky {plate}.", "Die Slicer-Ausgabe enthält keinen G-Code für Platte {plate}."),
    "Four filaments on one plate: slicing used to fail, check the result.": (
        "Čtyři filamenty na jedné desce: slicování mohlo dříve padat, výsledek zkontrolujte.",
        "Vier Filamente auf einer Platte: das Slicen ist früher abgestürzt, prüfen Sie das Ergebnis."),
    "layer {h:g} mm": ("vrstva {h:g} mm", "Schicht {h:g} mm"),
    "walls {n}": ("stěny {n}", "Wände {n}"),
    "infill {v}": ("výplň {v}", "Füllung {v}"),
    "another printer": ("jinou tiskárnu", "einen anderen Drucker"),
    "The profile is for {src}, re-sliced for the P2S (author's settings kept: {bits}).": (
        "Profil je pro {src}, přeslicováno pro P2S (nastavení autora převzato: {bits}).",
        "Das Profil ist für {src}, für den P2S neu geslict (Einstellungen des Autors übernommen: {bits})."),
    "Unknown filament type ({types}), Generic PLA profile used.": (
        "Neznámý typ filamentu ({types}), použit profil Generic PLA.",
        "Unbekannter Filamenttyp ({types}), Profil Generic PLA verwendet."),
    "Slicing failed (HTTP {status}): {msg}": ("Slicování selhalo (HTTP {status}): {msg}", "Slicen fehlgeschlagen (HTTP {status}): {msg}"),
    "The slicer is not reachable ({err}).": ("Slicer není dostupný ({err}).", "Der Slicer ist nicht erreichbar ({err})."),
    "The slicer did not return a 3MF file.": ("Slicer nevrátil soubor 3MF.", "Der Slicer hat keine 3MF-Datei geliefert."),
    # previews
    "Preview from a server that is not allowed.": ("Náhled z nepovoleného serveru.", "Vorschau von einem nicht erlaubten Server."),
    "The preview is too large.": ("Náhled je příliš velký.", "Die Vorschau ist zu groß."),
    "Could not load the preview.": ("Náhled se nepodařilo načíst.", "Die Vorschau konnte nicht geladen werden."),
    # MakerWorld
    "The link does not lead to MakerWorld.": ("Odkaz nevede na MakerWorld.", "Der Link führt nicht zu MakerWorld."),
    "The link has no model number.": ("V odkazu chybí číslo modelu.", "Im Link fehlt die Modellnummer."),
    "Bambu asks for a captcha, communication is paused for a while (about {hours} h). Try again later.": (
        "Bambu požaduje captcha, komunikace je na čas pozastavena (zhruba {hours} h). Zkuste to později.",
        "Bambu verlangt ein Captcha, die Kommunikation ist eine Weile pausiert (etwa {hours} h). Versuchen Sie es später."),
    "Bambu asks for a captcha, communication is paused for 6 hours.": (
        "Bambu požaduje captcha, komunikace je na 6 hodin pozastavena.",
        "Bambu verlangt ein Captcha, die Kommunikation ist für 6 Stunden pausiert."),
    "MakerWorld is not reachable ({err}).": ("MakerWorld je nedostupný ({err}).", "MakerWorld ist nicht erreichbar ({err})."),
    "The MakerWorld sign-in expired, sign in again.": (
        "Přihlášení k MakerWorldu vypršelo, přihlaste se znovu.", "Die MakerWorld-Anmeldung ist abgelaufen, melden Sie sich erneut an."),
    "Wrong code or e-mail.": ("Nesprávný kód nebo e-mail.", "Falscher Code oder falsche E-Mail-Adresse."),
    "The daily MakerWorld download limit was reached. Try again tomorrow.": (
        "Byl dosažen denní limit stahování z MakerWorldu. Zkuste to zítra.",
        "Das tägliche Download-Limit von MakerWorld ist erreicht. Versuchen Sie es morgen."),
    "MakerWorld returned error {status}.": ("MakerWorld vrátil chybu {status}.", "MakerWorld hat den Fehler {status} zurückgegeben."),
    "A code was sent to your e-mail, enter it instead of the password.": (
        "Kód byl odeslán na váš e-mail, zadejte ho místo hesla.",
        "Ein Code wurde an Ihre E-Mail gesendet, geben Sie ihn statt des Passworts ein."),
    "The account uses two-factor authentication, sign in with an e-mail code.": (
        "Účet má dvoufázové ověření, přihlaste se e-mailovým kódem.",
        "Das Konto nutzt Zwei-Faktor-Authentifizierung, melden Sie sich mit einem E-Mail-Code an."),
    "Sign-in failed (answer without a token).": ("Přihlášení se nezdařilo (odpověď bez tokenu).", "Anmeldung fehlgeschlagen (Antwort ohne Token)."),
    "Could not determine the user id.": ("Nepodařilo se zjistit identifikátor uživatele.", "Die Benutzerkennung konnte nicht ermittelt werden."),
    "MakerWorld did not return the collections of the model.": (
        "MakerWorld nevrátil seznam kolekcí modelu.", "MakerWorld hat die Sammlungen des Modells nicht geliefert."),
    "This collection does not belong to your account.": ("Tahle kolekce nepatří k vašemu účtu.", "Diese Sammlung gehört nicht zu Ihrem Konto."),
    "MakerWorld did not return a valid download link for the model.": (
        "MakerWorld nevrátil platný odkaz ke stažení modelu.", "MakerWorld hat keinen gültigen Download-Link für das Modell geliefert."),
    "The download link points to a server that is not allowed.": (
        "Odkaz ke stažení míří na nepovolený server.", "Der Download-Link zeigt auf einen nicht erlaubten Server."),
    "Downloading the model failed (HTTP {status}).": ("Stažení modelu selhalo (HTTP {status}).", "Herunterladen des Modells fehlgeschlagen (HTTP {status})."),
    "The model is too large.": ("Model je příliš velký.", "Das Modell ist zu groß."),
    "Downloading the model failed ({err}).": ("Stažení modelu selhalo ({err}).", "Herunterladen des Modells fehlgeschlagen ({err})."),
}
