'use strict';
/* Tisk P2S frontend: vanilla JS, hash router, relative URLs only (HA ingress).
   All API/MakerWorld text goes through textContent (see h()). Nothing is stored in the browser. */

// ---------- i18n ----------
// Message ids are the English texts; English is the fallback, so only cs and de need a dictionary.
// Plural ids hold forms joined by '|' (en/de: 1 / other, cs: 1 / 2-4 / 5+), see tn().
function detectLang() {
  const pick = (l) => { l = String(l || '').slice(0, 2).toLowerCase(); return ['en', 'cs', 'de'].includes(l) ? l : null; };
  let hl = null;
  try { hl = window.parent.document.querySelector('home-assistant')?.hass?.language; } catch (e) { /* cross-origin: use the browser language */ }
  return pick(hl) || pick(navigator.language) || 'en';
}
const LANG = detectLang();

const I18N = {
  cs: {
    'Connection to the add-on failed.': 'Spojení s doplňkem selhalo.',
    'Error {status}': 'Chyba {status}',
    'today': 'dnes',
    'tomorrow': 'zítra',
    '{m}/{d}': '{d}. {m}.',
    'Printer is free': 'Tiskárna je volná',
    'Printing': 'Tiskne',
    'Paused': 'Pozastaveno',
    'Print finished': 'Tisk dokončen',
    'Print failed': 'Tisk selhal',
    'Preparing print': 'Příprava tisku',
    'Unknown state': 'Stav neznámý',
    'Printer unavailable': 'Tiskárna nedostupná',
    'Queued': 'Ve frontě',
    'Downloading': 'Stahuje se',
    'Being sliced': 'Slicuje se',
    'Ready': 'Připraveno',
    'Uploading': 'Nahrává se',
    'Starting': 'Spouští se',
    'Printing now': 'Tiskne se',
    'Done': 'Hotovo',
    'Error': 'Chyba',
    'Cancelled': 'Zrušeno',
    'Silent': 'Tichý',
    'Standard': 'Standardní',
    'Sport': 'Sport',
    'Ludicrous': 'Šílený',
    'empty': 'prázdný',
    'No connection': 'Bez spojení',
    'Loading status…': 'Načítám stav…',
    'No connection, last state: {state}': 'Bez spojení, poslední stav: {state}',
    '{time} left': 'zbývá {time}',
    'Printer details': 'Detail tiskárny',
    'For you': 'Pro vás',
    'Trending': 'Trendy',
    'Popular': 'Populární',
    'Likes': 'Srdíčka',
    'Collections': 'Kolekce',
    'Viewed': 'Prohlížené',
    'Printed': 'Vytištěné',
    'You have not liked any models yet.': 'Zatím jste nedali srdíčko žádnému modelu.',
    'You have no collections.': 'Nemáte žádnou kolekci.',
    'Your browsing history is empty.': 'Historie prohlížení je prázdná.',
    'MakerWorld has no record of any prints.': 'MakerWorld nemá záznam o žádném tisku.',
    'To like, save and download models, ': 'Pro srdíčka, oblíbené a stahování modelů se ',
    'log in to MakerWorld': 'přihlaste k MakerWorldu',
    'Model {id}': 'Model {id}',
    'You liked this': 'Má vaše srdíčko',
    'Saved in a collection': 'Uloženo v kolekci',
    '{n} model|{n} models': '{n} model|{n} modely|{n} modelů',
    'Default': 'Výchozí',
    'Collection {id}': 'Kolekce {id}',
    'Completed': 'Dokončeno',
    'Not completed': 'Nedokončeno',
    'Untitled print': 'Tisk bez názvu',
    'Link to a MakerWorld model': 'Odkaz na model z MakerWorldu',
    'Open': 'Otevřít',
    'Paste from clipboard': 'Vložit ze schránky',
    'Cannot read the clipboard, paste the link manually.': 'Schránku nelze přečíst, vložte odkaz ručně.',
    'Have a MakerWorld link?': 'Máte odkaz z MakerWorldu?',
    'Search models on MakerWorld': 'Hledat modely na MakerWorldu',
    'Search': 'Hledat',
    'Clear search': 'Vymazat hledání',
    'Search models': 'Hledat modely',
    'Model selection': 'Výběr modelů',
    'Load more': 'Načíst další',
    'Log in': 'Přihlásit se',
    'Results for “{q}”': 'Výsledky pro „{q}“',
    'Cancel': 'Zrušit',
    'Prints in LAN Only mode are not recorded in MakerWorld history. You can find prints from the add-on in ': 'Tisky v LAN Only se do historie MakerWorldu nezapisují. Tisky z doplňku najdete v ',
    'the Jobs tab': 'Úlohách',
    'Nothing found': 'Nic jsme nenašli',
    'Try another word, maybe in English.': 'Zkuste jiné slovo, třeba anglicky.',
    'There is nothing here yet.': 'Tady zatím nic není.',
    'What are we ': 'Co dnes ',
    'printing today?': 'vytiskneme?',
    'Pick a model, the add-on will slice it for the P2S and send it to the printer.': 'Vyberte model, doplněk ho naslicuje pro P2S a pošle do tiskárny.',
    'Default collection': 'Výchozí kolekce',
    'Collection': 'Kolekce',
    'Collection is empty': 'Kolekce je prázdná',
    'Save models with the Save button on the model page.': 'Modely uložíte tlačítkem Uložit na stránce modelu.',
    'Liked': 'Srdíčko dáno',
    'Like': 'Dát srdíčko',
    'Saved': 'Uloženo',
    'Save': 'Uložit',
    'Like added.': 'Srdíčko přidáno.',
    'Like removed.': 'Srdíčko odebráno.',
    'You have no collections on MakerWorld.': 'Na MakerWorldu nemáte žádnou kolekci.',
    'Saved to “{title}”.': 'Uloženo do „{title}“.',
    'Removed from “{title}”.': 'Odebráno z „{title}“.',
    'Save to collections': 'Uložit do kolekcí',
    'Gallery': 'Galerie',
    'Image {n} of {total}': 'Obrázek {n} z {total}',
    'Image {n}': 'Obrázek {n}',
    'Previous image': 'Předchozí obrázek',
    'Next image': 'Další obrázek',
    'Back': 'Zpět',
    'Open on MakerWorld': 'Otevřít na MakerWorldu',
    'Slice for P2S': 'Slicovat pro P2S',
    'P2S profile': 'Profil pro P2S',
    'P2S, will be re-sliced': 'P2S, přeslicuje se',
    'Other printer, will be re-sliced': 'Jiná tiskárna, přeslicuje se',
    'Profile {id}': 'Profil {id}',
    '{n} plate|{n} plates': '{n} deska|{n} desky|{n} desek',
    'Originally for: {printers}': 'Původně pro: {printers}',
    '{n} likes': '{n} srdíček',
    '{n} downloads': '{n} stažení',
    '{n} prints': '{n} tisků',
    '{n} saves': '{n} uložení',
    'Show full description': 'Zobrazit celý popis',
    'Collapse description': 'Sbalit popis',
    'About this model': 'O modelu',
    'Machine translation': 'Strojový překlad',
    'author on MakerWorld': 'autor na MakerWorldu',
    'License {license}': 'Licence {license}',
    'License not specified': 'Licence neuvedena',
    'Search “{tag}”': 'Hledat „{tag}“',
    'Print profiles': 'Tiskové profily',
    'No profile': 'Žádný profil',
    'This model has no profile that can be sliced.': 'Model nemá profil, který by šel slicovat.',
    'Nozzle': 'Tryska',
    'Bed': 'Podložka',
    'Chamber': 'Komora',
    'Empty slot': 'Prázdný slot',
    'Remaining': 'Zbývá',
    'Printer camera': 'Kamera tiskárny',
    'Printer': 'Tiskárna',
    'Live': 'Živě',
    'Job preview': 'Náhled úlohy',
    'layer {layer} of {layers}': 'vrstva {layer} z {layers}',
    'No connection to the add-on, data may be outdated. {error}': 'Bez spojení s doplňkem, údaje mohou být staré. {error}',
    'Printer status is not available.': 'Stav tiskárny není k dispozici.',
    'paused': 'pauza',
    'done': 'hotovo',
    'remaining': 'zbývá',
    'estimated end': 'předpokládaný konec',
    'Layer {layer} / {layers}': 'Vrstva {layer} / {layers}',
    'Speed profile': 'Rychlostní profil',
    'Speed: {speed}': 'Rychlost: {speed}',
    'Home Assistant cannot see the printer right now. Is it on and connected to the network?': 'Home Assistant teď tiskárnu nevidí. Je zapnutá a v síti?',
    'Pick a model and send it to print.': 'Vyberte model a pošlete ho do tisku.',
    'Find a model': 'Najít model',
    'Upload': 'Nahrát',
    'AMS humidity': 'Vlhkost v AMS',
    'AMS temperature': 'Teplota v AMS',
    'AMS slots are not available.': 'Sloty AMS nejsou k dispozici.',
    'Job {id}': 'Úloha {id}',
    'Uploading file…': 'Nahrávám soubor…',
    'Jobs': 'Úlohy',
    'My prints': 'Moje tisky',
    'Upload 3MF or STL': 'Nahrát 3MF nebo STL',
    'A file from your phone will be sliced for the P2S': 'Soubor z telefonu se naslicuje pro P2S',
    'In progress': 'Právě probíhá',
    'Ready to print': 'Připraveno k tisku',
    'Earlier': 'Dříve',
    'On the printer': 'V tiskárně',
    '(print history)': '(historie tisků)',
    'No print files on the printer.': 'V tiskárně nejsou žádné tiskové soubory.',
    'Show more': 'Zobrazit další',
    'No jobs yet': 'Zatím žádné úlohy',
    'Open a model and press Slice, or upload your own file.': 'Otevřete model a stiskněte Slicovat, nebo nahrajte vlastní soubor.',
    'Discover models': 'Objevovat modely',
    'Download': 'Stažení',
    'Slicing': 'Slicování',
    'Print': 'Tisk',
    'Job progress': 'Průběh úlohy',
    'Plate {n}': 'Deska {n}',
    'Object list is not available.': 'Seznam objektů není k dispozici.',
    'Printing is blocked by the problems listed above.': 'Tisk blokují problémy uvedené výše.',
    'The printer is not free right now ({state}).': 'Tiskárna teď není volná ({state}).',
    'unknown state': 'neznámý stav',
    'Select a loaded AMS slot for each filament.': 'Vyberte naplněný slot AMS pro každý filament.',
    'Filament {id} ({type}) does not match slot A{slot} ({slotType}).': 'Filament {id} ({type}) nesedí se slotem A{slot} ({slotType}).',
    'AMS slot for filament {id}': 'Slot AMS pro filament {id}',
    'The model wants {type}, slot A{slot} holds {slotType}. Choose a slot with the same material.': 'Model chce {type}, ve slotu A{slot} je {slotType}. Vyberte slot se stejným materiálem.',
    'Back to jobs': 'Zpět na úlohy',
    'Open printer': 'Otevřít tiskárnu',
    'Plate preview': 'Náhled desky',
    'print time': 'čas tisku',
    'filament': 'filament',
    'plate': 'deska',
    'Re-slice': 'Přeslicovat',
    'Plate': 'Deska',
    'Warnings': 'Upozornění',
    'Cannot start printing': 'Tisk nelze spustit',
    'Filaments and AMS slots': 'Filamenty a sloty AMS',
    'Filaments': 'Filamenty',
    'Video from the camera during printing': 'Video z kamery během tisku',
    'Bed leveling': 'Vyrovnání podložky',
    'Recommended, adds about a minute': 'Doporučeno, přidá asi minutu',
    'Print now': 'Tisknout',
    'Try again': 'Zkusit znovu',
    'Delete': 'Smazat',
    'Delete job?': 'Smazat úlohu?',
    'The sliced file will be deleted too.': 'Smaže se i naslicovaný soubor.',
    'Filament {id} ({type}) → slot A{slot}': 'Filament {id} ({type}) → slot A{slot}',
    'Timelapse: {value}': 'Timelapse: {value}',
    'Bed leveling: {value}': 'Vyrovnání podložky: {value}',
    'yes': 'ano',
    'no': 'ne',
    'Make sure the printer bed is empty.': 'Ujistěte se, že je deska tiskárny prázdná.',
    'Start printing “{title}”?': 'Spustit tisk „{title}“?',
    'Start print': 'Spustit tisk',
    'Starting print…': 'Tisk se spouští…',
    'Your password is never stored. After you log in with the e-mail code, the add-on stores only an access token, and only in Home Assistant, not in the browser.': 'Heslo se nikam neukládá. Po přihlášení kódem z e-mailu si doplněk uloží jen přístupový token, a to pouze v Home Assistantu, ne v prohlížeči.',
    'Log out of MakerWorld?': 'Odhlásit z MakerWorldu?',
    'The token will be deleted from the add-on. Likes and downloads will stop working.': 'Token se z doplňku smaže. Srdíčka a stahování pak nepůjdou.',
    'Log out': 'Odhlásit',
    'Logged out.': 'Odhlášeno.',
    'Account': 'Účet',
    'Logged in': 'Přihlášeno',
    'Logged in.': 'Přihlášeno.',
    'since {date}': 'od {date}',
    'My likes and favorites': 'Moje srdíčka a oblíbené',
    'Find them in Discover': 'Najdete je v Objevovat',
    'Camera, temperatures and AMS': 'Kamera, teploty a AMS',
    'Bambu Lab account e-mail': 'E-mail účtu Bambu Lab',
    'E-mail': 'E-mail',
    'Send code': 'Poslat kód',
    'Code from the e-mail': 'Kód z e-mailu',
    'Sign in': 'Přihlásit',
    'The code was sent to your e-mail.': 'Kód byl odeslán na e-mail.',
    'Send again': 'Poslat znovu',
    '2. Code from the e-mail': '2. Kód z e-mailu',
    '1. E-mail': '1. E-mail',
    'Logging in to MakerWorld': 'Přihlášení k MakerWorldu',
    'For your likes, favorite models and profile downloads. You log in with a code from an e-mail, no password.': 'Pro vaše srdíčka, oblíbené modely a stahování profilů. Přihlašuje se kódem z e-mailu, bez hesla.',
    'Discover': 'Objevovat',
    'Main navigation': 'Hlavní navigace',
  },
  de: {
    'Connection to the add-on failed.': 'Verbindung zum Add-on fehlgeschlagen.',
    'Error {status}': 'Fehler {status}',
    'today': 'heute',
    'tomorrow': 'morgen',
    '{m}/{d}': '{d}.{m}.',
    'Printer is free': 'Drucker ist frei',
    'Printing': 'Druckt',
    'Paused': 'Pausiert',
    'Print finished': 'Druck abgeschlossen',
    'Print failed': 'Druck fehlgeschlagen',
    'Preparing print': 'Druckvorbereitung',
    'Unknown state': 'Status unbekannt',
    'Printer unavailable': 'Drucker nicht verfügbar',
    'Queued': 'In Warteschlange',
    'Downloading': 'Wird heruntergeladen',
    'Being sliced': 'Wird geslict',
    'Ready': 'Bereit',
    'Uploading': 'Wird hochgeladen',
    'Starting': 'Wird gestartet',
    'Printing now': 'Druckt gerade',
    'Done': 'Fertig',
    'Error': 'Fehler',
    'Cancelled': 'Abgebrochen',
    'Silent': 'Leise',
    'Standard': 'Standard',
    'Sport': 'Sport',
    'Ludicrous': 'Ludicrous',
    'empty': 'leer',
    'No connection': 'Keine Verbindung',
    'Loading status…': 'Status wird geladen…',
    'No connection, last state: {state}': 'Keine Verbindung, letzter Status: {state}',
    '{time} left': '{time} verbleibend',
    'Printer details': 'Druckerdetails',
    'For you': 'Für dich',
    'Trending': 'Trends',
    'Popular': 'Beliebt',
    'Likes': 'Likes',
    'Collections': 'Sammlungen',
    'Viewed': 'Angesehen',
    'Printed': 'Gedruckt',
    'You have not liked any models yet.': 'Du hast noch keinem Modell ein Like gegeben.',
    'You have no collections.': 'Du hast keine Sammlungen.',
    'Your browsing history is empty.': 'Dein Verlauf ist leer.',
    'MakerWorld has no record of any prints.': 'MakerWorld hat keinen Druck aufgezeichnet.',
    'To like, save and download models, ': 'Um Modelle zu liken, zu speichern und herunterzuladen, ',
    'log in to MakerWorld': 'melde dich bei MakerWorld an',
    'Model {id}': 'Modell {id}',
    'You liked this': 'Von dir geliked',
    'Saved in a collection': 'In einer Sammlung gespeichert',
    '{n} model|{n} models': '{n} Modell|{n} Modelle',
    'Default': 'Standard',
    'Collection {id}': 'Sammlung {id}',
    'Completed': 'Abgeschlossen',
    'Not completed': 'Nicht abgeschlossen',
    'Untitled print': 'Druck ohne Namen',
    'Link to a MakerWorld model': 'Link zu einem MakerWorld-Modell',
    'Open': 'Öffnen',
    'Paste from clipboard': 'Aus Zwischenablage einfügen',
    'Cannot read the clipboard, paste the link manually.': 'Zwischenablage kann nicht gelesen werden, füge den Link manuell ein.',
    'Have a MakerWorld link?': 'Hast du einen MakerWorld-Link?',
    'Search models on MakerWorld': 'Modelle auf MakerWorld suchen',
    'Search': 'Suchen',
    'Clear search': 'Suche löschen',
    'Search models': 'Modelle suchen',
    'Model selection': 'Modellauswahl',
    'Load more': 'Mehr laden',
    'Log in': 'Anmelden',
    'Results for “{q}”': 'Ergebnisse für „{q}“',
    'Cancel': 'Abbrechen',
    'Prints in LAN Only mode are not recorded in MakerWorld history. You can find prints from the add-on in ': 'Drucke im LAN-Only-Modus werden nicht im MakerWorld-Verlauf erfasst. Drucke aus dem Add-on findest du unter ',
    'the Jobs tab': 'Aufträge',
    'Nothing found': 'Nichts gefunden',
    'Try another word, maybe in English.': 'Versuche ein anderes Wort, zum Beispiel auf Englisch.',
    'There is nothing here yet.': 'Hier ist noch nichts.',
    'What are we ': 'Was drucken ',
    'printing today?': 'wir heute?',
    'Pick a model, the add-on will slice it for the P2S and send it to the printer.': 'Wähle ein Modell, das Add-on slict es für den P2S und sendet es an den Drucker.',
    'Default collection': 'Standardsammlung',
    'Collection': 'Sammlung',
    'Collection is empty': 'Sammlung ist leer',
    'Save models with the Save button on the model page.': 'Modelle speicherst du mit der Schaltfläche „Speichern“ auf der Modellseite.',
    'Liked': 'Geliked',
    'Like': 'Liken',
    'Saved': 'Gespeichert',
    'Save': 'Speichern',
    'Like added.': 'Like hinzugefügt.',
    'Like removed.': 'Like entfernt.',
    'You have no collections on MakerWorld.': 'Du hast keine Sammlungen auf MakerWorld.',
    'Saved to “{title}”.': 'In „{title}“ gespeichert.',
    'Removed from “{title}”.': 'Aus „{title}“ entfernt.',
    'Save to collections': 'In Sammlungen speichern',
    'Gallery': 'Galerie',
    'Image {n} of {total}': 'Bild {n} von {total}',
    'Image {n}': 'Bild {n}',
    'Previous image': 'Vorheriges Bild',
    'Next image': 'Nächstes Bild',
    'Back': 'Zurück',
    'Open on MakerWorld': 'Auf MakerWorld öffnen',
    'Slice for P2S': 'Für P2S slicen',
    'P2S profile': 'P2S-Profil',
    'P2S, will be re-sliced': 'P2S, wird neu geslict',
    'Other printer, will be re-sliced': 'Anderer Drucker, wird neu geslict',
    'Profile {id}': 'Profil {id}',
    '{n} plate|{n} plates': '{n} Platte|{n} Platten',
    'Originally for: {printers}': 'Ursprünglich für: {printers}',
    '{n} likes': '{n} Likes',
    '{n} downloads': '{n} Downloads',
    '{n} prints': '{n} Drucke',
    '{n} saves': '{n} Speicherungen',
    'Show full description': 'Ganze Beschreibung anzeigen',
    'Collapse description': 'Beschreibung einklappen',
    'About this model': 'Über dieses Modell',
    'Machine translation': 'Maschinelle Übersetzung',
    'author on MakerWorld': 'Autor auf MakerWorld',
    'License {license}': 'Lizenz {license}',
    'License not specified': 'Lizenz nicht angegeben',
    'Search “{tag}”': 'Nach „{tag}“ suchen',
    'Print profiles': 'Druckprofile',
    'No profile': 'Kein Profil',
    'This model has no profile that can be sliced.': 'Dieses Modell hat kein Profil, das sich slicen lässt.',
    'Nozzle': 'Düse',
    'Bed': 'Druckbett',
    'Chamber': 'Kammer',
    'Empty slot': 'Leerer Slot',
    'Remaining': 'Verbleibend',
    'Printer camera': 'Druckerkamera',
    'Printer': 'Drucker',
    'Live': 'Live',
    'Job preview': 'Auftragsvorschau',
    'layer {layer} of {layers}': 'Schicht {layer} von {layers}',
    'No connection to the add-on, data may be outdated. {error}': 'Keine Verbindung zum Add-on, die Daten sind möglicherweise veraltet. {error}',
    'Printer status is not available.': 'Druckerstatus ist nicht verfügbar.',
    'paused': 'pausiert',
    'done': 'fertig',
    'remaining': 'verbleibend',
    'estimated end': 'voraussichtliches Ende',
    'Layer {layer} / {layers}': 'Schicht {layer} / {layers}',
    'Speed profile': 'Geschwindigkeitsprofil',
    'Speed: {speed}': 'Geschwindigkeit: {speed}',
    'Home Assistant cannot see the printer right now. Is it on and connected to the network?': 'Home Assistant kann den Drucker gerade nicht sehen. Ist er eingeschaltet und im Netzwerk?',
    'Pick a model and send it to print.': 'Wähle ein Modell und sende es zum Drucken.',
    'Find a model': 'Modell finden',
    'Upload': 'Hochladen',
    'AMS humidity': 'AMS-Luftfeuchtigkeit',
    'AMS temperature': 'AMS-Temperatur',
    'AMS slots are not available.': 'AMS-Slots sind nicht verfügbar.',
    'Job {id}': 'Auftrag {id}',
    'Uploading file…': 'Datei wird hochgeladen…',
    'Jobs': 'Aufträge',
    'My prints': 'Meine Drucke',
    'Upload 3MF or STL': '3MF oder STL hochladen',
    'A file from your phone will be sliced for the P2S': 'Eine Datei von deinem Handy wird für den P2S geslict',
    'In progress': 'Läuft gerade',
    'Ready to print': 'Bereit zum Drucken',
    'Earlier': 'Früher',
    'On the printer': 'Im Drucker',
    '(print history)': '(Druckverlauf)',
    'No print files on the printer.': 'Keine Druckdateien im Drucker.',
    'Show more': 'Mehr anzeigen',
    'No jobs yet': 'Noch keine Aufträge',
    'Open a model and press Slice, or upload your own file.': 'Öffne ein Modell und drücke Slicen, oder lade eine eigene Datei hoch.',
    'Discover models': 'Modelle entdecken',
    'Download': 'Herunterladen',
    'Slicing': 'Slicen',
    'Print': 'Druck',
    'Job progress': 'Auftragsfortschritt',
    'Plate {n}': 'Platte {n}',
    'Object list is not available.': 'Objektliste ist nicht verfügbar.',
    'Printing is blocked by the problems listed above.': 'Der Druck wird durch die oben genannten Probleme blockiert.',
    'The printer is not free right now ({state}).': 'Der Drucker ist gerade nicht frei ({state}).',
    'unknown state': 'unbekannter Status',
    'Select a loaded AMS slot for each filament.': 'Wähle für jedes Filament einen gefüllten AMS-Slot.',
    'Filament {id} ({type}) does not match slot A{slot} ({slotType}).': 'Filament {id} ({type}) passt nicht zu Slot A{slot} ({slotType}).',
    'AMS slot for filament {id}': 'AMS-Slot für Filament {id}',
    'The model wants {type}, slot A{slot} holds {slotType}. Choose a slot with the same material.': 'Das Modell benötigt {type}, in Slot A{slot} ist {slotType}. Wähle einen Slot mit demselben Material.',
    'Back to jobs': 'Zurück zu den Aufträgen',
    'Open printer': 'Drucker öffnen',
    'Plate preview': 'Plattenvorschau',
    'print time': 'Druckzeit',
    'filament': 'Filament',
    'plate': 'Platte',
    'Re-slice': 'Neu slicen',
    'Plate': 'Platte',
    'Warnings': 'Warnungen',
    'Cannot start printing': 'Druck kann nicht gestartet werden',
    'Filaments and AMS slots': 'Filamente und AMS-Slots',
    'Filaments': 'Filamente',
    'Video from the camera during printing': 'Video der Kamera während des Drucks',
    'Bed leveling': 'Druckbett-Nivellierung',
    'Recommended, adds about a minute': 'Empfohlen, dauert etwa eine Minute länger',
    'Print now': 'Jetzt drucken',
    'Try again': 'Erneut versuchen',
    'Delete': 'Löschen',
    'Delete job?': 'Auftrag löschen?',
    'The sliced file will be deleted too.': 'Die geslicte Datei wird ebenfalls gelöscht.',
    'Filament {id} ({type}) → slot A{slot}': 'Filament {id} ({type}) → Slot A{slot}',
    'Timelapse: {value}': 'Zeitraffer: {value}',
    'Bed leveling: {value}': 'Druckbett-Nivellierung: {value}',
    'yes': 'ja',
    'no': 'nein',
    'Make sure the printer bed is empty.': 'Stelle sicher, dass die Druckplatte leer ist.',
    'Start printing “{title}”?': '„{title}“ drucken?',
    'Start print': 'Druck starten',
    'Starting print…': 'Druck wird gestartet…',
    'Your password is never stored. After you log in with the e-mail code, the add-on stores only an access token, and only in Home Assistant, not in the browser.': 'Dein Passwort wird nirgends gespeichert. Nach der Anmeldung mit dem Code aus der E-Mail speichert das Add-on nur ein Zugriffstoken, und zwar ausschließlich in Home Assistant, nicht im Browser.',
    'Log out of MakerWorld?': 'Von MakerWorld abmelden?',
    'The token will be deleted from the add-on. Likes and downloads will stop working.': 'Das Token wird aus dem Add-on gelöscht. Likes und Downloads funktionieren dann nicht mehr.',
    'Log out': 'Abmelden',
    'Logged out.': 'Abgemeldet.',
    'Account': 'Konto',
    'Logged in': 'Angemeldet',
    'Logged in.': 'Angemeldet.',
    'since {date}': 'seit {date}',
    'My likes and favorites': 'Meine Likes und Favoriten',
    'Find them in Discover': 'Du findest sie unter Entdecken',
    'Camera, temperatures and AMS': 'Kamera, Temperaturen und AMS',
    'Bambu Lab account e-mail': 'E-Mail des Bambu-Lab-Kontos',
    'E-mail': 'E-Mail',
    'Send code': 'Code senden',
    'Code from the e-mail': 'Code aus der E-Mail',
    'Sign in': 'Anmelden',
    'The code was sent to your e-mail.': 'Der Code wurde an deine E-Mail gesendet.',
    'Send again': 'Erneut senden',
    '2. Code from the e-mail': '2. Code aus der E-Mail',
    '1. E-mail': '1. E-Mail',
    'Logging in to MakerWorld': 'Anmeldung bei MakerWorld',
    'For your likes, favorite models and profile downloads. You log in with a code from an e-mail, no password.': 'Für deine Likes, Lieblingsmodelle und das Herunterladen von Profilen. Die Anmeldung erfolgt mit einem Code aus der E-Mail, ohne Passwort.',
    'Discover': 'Entdecken',
    'Main navigation': 'Hauptnavigation',
  },
};

const fill = (s, vars) => (vars ? s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m)) : s);
function t(msg, vars) { return fill(I18N[LANG]?.[msg] ?? msg, vars); }
function tn(n, msg, vars) {
  const f = (I18N[LANG]?.[msg] ?? msg).split('|');
  const i = LANG === 'cs' ? (n === 1 ? 0 : n > 1 && n < 5 ? 1 : 2) : (n === 1 ? 0 : 1);
  return fill(f[Math.min(i, f.length - 1)], { n, ...vars });
}

const view = document.getElementById('view');
let status = null;       // last api/status
let statusErr = null;
let gen = 0;             // route generation; async code bails out when it changes
let timer = null;        // page poll timer
let onStatus = null;     // per-page hook called after each status refresh
let cleanup = [];        // per-page teardown (observers)

/* ---------- Home Assistant theme ---------- */

// The ingress iframe is same-origin with HA: copy the live theme variables (light/dark, custom themes).
const HA_VARS = {
  '--bg': ['--primary-background-color'],
  '--surface': ['--ha-card-background', '--card-background-color'],
  '--surface2': ['--secondary-background-color'],
  '--text': ['--primary-text-color'],
  '--muted': ['--secondary-text-color'],
  '--border': ['--divider-color'],
  '--accent': ['--primary-color'],
  '--accent-text': ['--text-primary-color'],
  '--c-ok': ['--success-color'],
  '--c-warn': ['--warning-color'],
  '--c-err': ['--error-color'],
  '--c-info': ['--info-color'],
  '--radius': ['--ha-card-border-radius'],
  '--font': ['--ha-font-family-body', '--paper-font-body1_-_font-family'],
};
let themeKey = '';
function syncTheme() {
  let cs;
  try {
    if (window.parent === window) return;
    cs = window.parent.getComputedStyle(window.parent.document.documentElement);
  } catch (e) { return; } // not same-origin: keep the defaults
  const vals = {};
  for (const [ours, theirs] of Object.entries(HA_VARS)) {
    const v = theirs.map((n) => cs.getPropertyValue(n).trim()).find(Boolean);
    if (v && !/[;{}<>]|url\(/i.test(v)) vals[ours] = v;
  }
  const key = JSON.stringify(vals);
  if (key === themeKey || !vals['--bg']) return;
  themeKey = key;
  const root = document.documentElement;
  for (const [k, v] of Object.entries(vals)) root.style.setProperty(k, v);
  root.dataset.ha = '';
  const dark = cs.getPropertyValue('color-scheme').includes('dark') || isDark(vals['--bg']);
  root.style.colorScheme = dark ? 'dark' : 'light';
  root.toggleAttribute('data-dark', dark);
}
function isDark(color) {
  const c = document.createElement('canvas').getContext('2d');
  c.fillStyle = '#fff'; c.fillStyle = color; c.fillRect(0, 0, 1, 1);
  const [r, g, b] = c.getImageData(0, 0, 1, 1).data;
  return 0.299 * r + 0.587 * g + 0.114 * b < 128;
}
syncTheme();
setInterval(syncTheme, 3000);

/* ---------- helpers ---------- */

// Create element; props: class, text, on* handlers, value/checked/disabled/selected as properties.
function h(tag, props, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') e.className = v;
    else if (k === 'text') e.textContent = v;
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'value' || k === 'checked' || k === 'disabled' || k === 'selected') e[k] = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  const add = (c) => {
    if (c == null || c === false) return;
    if (Array.isArray(c)) c.forEach(add);
    else e.append(c instanceof Node ? c : document.createTextNode(String(c)));
  };
  kids.forEach(add);
  return e;
}

// Replace children of parent, flattening arrays and skipping null/false (replaceChildren would stringify them).
function put(parent, ...kids) { parent.replaceChildren(...h('div', null, ...kids).childNodes); }

const SVG = 'http://www.w3.org/2000/svg';
function svgEl(tag, attrs) {
  const e = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  return e;
}

// Own stroke icons, 24x24.
const ICONS = {
  explore: 'M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18zM15.5 8.5l-2 5-5 2 2-5z',
  printer: 'M4 3h16v18H4zM4 7h16M8 11h8M12 11v4M10 15h4M7 18.5h10',
  jobs: 'M9 3.5h6v3H9zM8 5H5v16h14V5h-3M8.5 11h7M8.5 15h5',
  user: 'M12 4a4 4 0 1 0 0 8a4 4 0 0 0 0-8zM4 20c1.5-4 4.5-6 8-6s6.5 2 8 6',
  search: 'M11 4a7 7 0 1 0 0 14a7 7 0 0 0 0-14zM20 20l-4-4',
  star: 'M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z',
  heart: 'M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z',
  link: 'M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1',
  download: 'M12 4v11M7 10l5 5 5-5M5 20h14',
  bookmark: 'M6 4h12v17l-6-4-6 4z',
  flame: 'M12 3c1 3 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3.5 2-4.5 0 2 1 3 2 3 0-3-1-5 1-8.5z',
  bed: 'M3 15h18M5 15v4M19 15v4M6 11c1-1 2-1 3 0s2 1 3 0 2-1 3 0 2 1 3 0M6 7c1-1 2-1 3 0s2 1 3 0 2-1 3 0 2 1 3 0',
  thermo: 'M10 4a2 2 0 0 1 4 0v10a4 4 0 1 1-4 0zM12 9v7',
  droplet: 'M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z',
  clock: 'M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18zM12 7v5l3 2',
  weight: 'M9.5 5.5a2.5 2.5 0 1 1 5 0a2.5 2.5 0 0 1-5 0zM6 8h12l3 12H3z',
  layers: 'M12 3l9 5-9 5-9-5zM3 12.5l9 5 9-5M3 16.5l9 5 9-5',
  plate: 'M2 14l10-5 10 5-10 5zM2 14v2.5l10 5 10-5V14',
  spool: 'M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18zM12 9a3 3 0 1 0 0 6a3 3 0 0 0 0-6z',
  box: 'M12 3l8 4.5v9L12 21l-8-4.5v-9zM4 7.5l8 4.5 8-4.5M12 12v9',
  back: 'M15 5l-7 7 7 7',
  chevron: 'M9 5l7 7-7 7',
  close: 'M6 6l12 12M18 6L6 18',
  check: 'M5 12.5l4.5 4.5L19 7',
  alert: 'M12 3.5l9.5 17h-19zM12 10v4.5M12 17.5v.5',
  info: 'M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18zM12 11v6M12 7.5v.5',
  upload: 'M12 20V9M7 14l5-5 5 5M5 4h14',
  trash: 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6',
  play: 'M7 4.5v15l13-7.5z',
  pause: 'M8 5v14M16 5v14',
  sparkle: 'M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM19 15.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8z',
  refresh: 'M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7',
  external: 'M14 4h6v6M20 4l-9 9M18 14v6H4V6h6',
  clipboard: 'M9 3.5h6v3H9zM8 5H5v16h14V5h-3',
  camera: 'M4 7h4l2-3h4l2 3h4v13H4zM12 10a3.5 3.5 0 1 0 0 7a3.5 3.5 0 0 0 0-7z',
  video: 'M3 6h13v12H3zM16 10l5-3v10l-5-3',
  logout: 'M10 4H5v16h5M15 8l4 4-4 4M19 12H9',
  mail: 'M3 5h18v14H3zM3 6l9 7 9-7',
  key: 'M7.5 11a4.5 4.5 0 1 0 0 9a4.5 4.5 0 0 0 0-9zM10.7 12.3L20 3M17 6l3 3M14.5 8.5l2 2',
  gauge: 'M4 18a8 8 0 1 1 16 0M12 18l4-6',
  shield: 'M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM8.5 12l2.5 2.5 4.5-5',
  level: 'M3 12h18M7 8l-4 4 4 4M17 8l4 4-4 4',
  flag: 'M5 21V4M5 4h11l-2 4 2 4H5',
};
function icon(name, cls) {
  const s = svgEl('svg', { viewBox: '0 0 24 24', class: 'ico' + (cls ? ' ' + cls : ''), 'aria-hidden': 'true' });
  s.append(svgEl('path', { d: ICONS[name] || ICONS.info }));
  return s;
}
document.querySelectorAll('[data-icon]').forEach((el) => el.prepend(icon(el.dataset.icon)));

async function api(path, opts = {}) {
  const o = { method: opts.method || 'GET', headers: { 'X-Lang': LANG }, cache: 'no-store' };
  if (opts.json !== undefined) { o.headers['Content-Type'] = 'application/json'; o.body = JSON.stringify(opts.json); }
  if (opts.form) o.body = opts.form;
  let r;
  try { r = await fetch(path, o); } catch (e) { throw new Error(t('Connection to the add-on failed.')); }
  const txt = await r.text();
  let data = null;
  try { data = txt ? JSON.parse(txt) : {}; } catch (e) { data = null; }
  if (!r.ok) throw new Error((data && data.error) || t('Error {status}', { status: r.status }));
  return data || {};
}

function toast(msg, isErr) {
  const t = h('div', { class: 'toast' + (isErr ? ' err' : ''), role: isErr ? 'alert' : 'status' },
    icon(isErr ? 'alert' : 'check'), h('span', { text: msg }));
  document.getElementById('toasts').append(t);
  setTimeout(() => t.remove(), isErr ? 7000 : 3500);
}
const fail = (e) => toast(e && e.message ? e.message : String(e), true);

// Run async action with button disabled; errors go to toast.
async function act(btn, fn) {
  if (btn) btn.disabled = true;
  try { return await fn(); } catch (e) { fail(e); } finally { if (btn) btn.disabled = false; }
}

// lines: string (paragraph) or [iconName, text] (highlighted row).
function confirmDialog(title, lines, okText, danger, iconName) {
  const dlg = document.getElementById('dlg');
  const plain = lines.map((l) => (Array.isArray(l) ? l[1] : l instanceof Node ? l.textContent : l));
  if (typeof dlg.showModal !== 'function') return Promise.resolve(window.confirm([title, ...plain].join('\n')));
  const ic = document.getElementById('dlg-icon');
  ic.className = 'dlg-icon' + (danger ? ' danger' : '');
  ic.replaceChildren(icon(iconName || (danger ? 'trash' : 'info')));
  document.getElementById('dlg-title').textContent = title;
  document.getElementById('dlg-body').replaceChildren(...lines.map((l) => (l instanceof Node ? l : Array.isArray(l)
    ? h('div', { class: 'dl' }, icon(l[0], 's'), h('span', { text: l[1] }))
    : h('p', { text: l }))));
  const ok = document.getElementById('dlg-ok');
  ok.textContent = okText || 'OK';
  ok.className = 'btn filled' + (danger ? ' danger' : '');
  dlg.returnValue = '';
  return new Promise((resolve) => {
    dlg.addEventListener('close', () => resolve(dlg.returnValue === 'ok'), { once: true });
    dlg.showModal();
  });
}
document.getElementById('dlg').addEventListener('click', (e) => { if (e.target.id === 'dlg') e.target.close(); });

const enc = encodeURIComponent;
const compact = (n) => Number(n || 0).toLocaleString(LANG, { notation: 'compact', maximumFractionDigits: 1 });
const baseType = (t) => String(t || '').toUpperCase().trim().split(/[-+ _]/)[0]; // same as ams.base_type
const numOrNull = (v) => (v == null || v === '' || isNaN(Number(v)) ? null : Number(v));

function fmtTime(s) {
  if (s == null) return '–';
  const m = Math.round(s / 60);
  if (m < 1) return '< 1 min';
  const hh = Math.floor(m / 60);
  return hh ? `${hh} h ${m % 60} min` : `${m} min`;
}
const fmtGrams = (g) => (g == null ? '–' : `${Number(g).toLocaleString(LANG, { maximumFractionDigits: 1 })} g`);

function fmtDate(v) {
  if (v == null || v === '') return '';
  const d = new Date(typeof v === 'number' ? (v < 1e12 ? v * 1000 : v) : v);
  return isNaN(d) ? '' : d.toLocaleString(LANG, { day: 'numeric', month: 'numeric', hour: '2-digit', minute: '2-digit' });
}
// "today 21:53" / "tomorrow 08:10" / "12. 12. 09:00"
function fmtEnd(v) {
  const d = new Date(v);
  if (!v || isNaN(d)) return null;
  const now = new Date();
  const days = Math.round((new Date(d.getFullYear(), d.getMonth(), d.getDate()) - new Date(now.getFullYear(), now.getMonth(), now.getDate())) / 864e5);
  const day = days === 0 ? t('today') : days === 1 ? t('tomorrow') : t('{m}/{d}', { d: d.getDate(), m: d.getMonth() + 1 });
  return `${day} ${d.toLocaleTimeString(LANG, { hour: '2-digit', minute: '2-digit' })}`;
}

// Only #RRGGBB / #RRGGBBAA accepted; returns "#RRGGBB" or null.
function safeColor(c) { return typeof c === 'string' && /^#[0-9a-f]{6}([0-9a-f]{2})?$/i.test(c) ? c.slice(0, 7) : null; }
function swatch(color) {
  const c = safeColor(color);
  return h('span', { class: 'swatch', style: c ? `background:${c}` : null });
}
const thumbUrl = (u, w = 's') => (u ? `thumb?u=${enc(u)}&w=${w}` : '');
const safeHttps = (u) => (typeof u === 'string' && u.startsWith('https://') ? u : null);

function avatar(name, cls) {
  const s = String(name || '').trim() || '?';
  let n = 0;
  for (const ch of s) n = (n * 31 + ch.codePointAt(0)) >>> 0;
  return h('span', { class: 'avatar' + (cls ? ' ' + cls : ''), style: `background:hsl(${n % 360} 52% 38%)`, text: s.charAt(0).toUpperCase(), 'aria-hidden': 'true' });
}

// Circular progress; inner = nodes shown in the middle.
function ring(pct, size, sw, cls, ...inner) {
  const r = (size - sw) / 2, c = 2 * Math.PI * r, v = Math.max(0, Math.min(100, Number(pct) || 0));
  const svg = svgEl('svg', { width: size, height: size, viewBox: `0 0 ${size} ${size}`, 'aria-hidden': 'true' });
  svg.append(
    svgEl('circle', { class: 'track', cx: size / 2, cy: size / 2, r, 'stroke-width': sw }),
    svgEl('circle', { class: 'val', cx: size / 2, cy: size / 2, r, 'stroke-width': sw, 'stroke-dasharray': c, 'stroke-dashoffset': c * (1 - v / 100) }));
  return h('div', { class: 'ring ' + cls, style: `width:${size}px;height:${size}px`, role: 'progressbar', 'aria-valuenow': Math.round(v), 'aria-valuemin': '0', 'aria-valuemax': '100' },
    svg, h('div', { class: 'in' }, inner));
}
const lbar = (pct) => h('div', { class: 'lbar' }, h('i', { style: `width:${Math.max(0, Math.min(100, pct))}%` }));
const emptyState = (ic, title, text, ...extra) => h('div', { class: 'empty' },
  h('div', { class: 'bubble' }, icon(ic)), h('b', { text: title }), text ? h('span', { text }) : null, extra);
const note = (tone, ic, ...kids) => h('div', { class: 'note ' + tone }, icon(ic), h('div', null, kids));
const pageHead = (eyebrow, title, sub) => h('div', { class: 'page-head' },
  eyebrow ? h('span', { class: 'eyebrow', text: eyebrow }) : null, h('h1', { text: title }), sub ? h('p', { class: 'muted', text: sub }) : null);
const page = (...kids) => h('div', { class: 'page' }, kids);

const PRINTER_STATE = {
  idle: t('Printer is free'), running: t('Printing'), pause: t('Paused'), finish: t('Print finished'),
  failed: t('Print failed'), prepare: t('Preparing print'), unknown: t('Unknown state'), unavailable: t('Printer unavailable'),
};
const PRINTER_LOOK = { // [tone, icon]
  idle: ['ok', 'check'], finish: ['ok', 'flag'], running: ['info', 'printer'], prepare: ['info', 'refresh'],
  pause: ['warn', 'pause'], failed: ['err', 'alert'], unavailable: ['err', 'alert'],
};
const JOB_STATE = {
  queued: t('Queued'), downloading: t('Downloading'), slicing: t('Being sliced'), ready: t('Ready'),
  uploading: t('Uploading'), starting: t('Starting'), printing: t('Printing now'), done: t('Done'), error: t('Error'), cancelled: t('Cancelled'),
};
const JOB_LOOK = {
  queued: ['info', 'clock'], downloading: ['info', 'download'], slicing: ['info', 'sparkle'], ready: ['ok', 'check'],
  uploading: ['info', 'upload'], starting: ['info', 'play'], printing: ['accent', 'printer'], done: ['ok', 'flag'],
  error: ['err', 'alert'], cancelled: ['', 'close'],
};
const SPEED = { silent: t('Silent'), standard: t('Standard'), sport: t('Sport'), ludicrous: t('Ludicrous') };
const ACTIVE = ['queued', 'downloading', 'slicing', 'uploading', 'starting', 'printing'];
const FREE_PRINTER = ['idle', 'finish', 'failed'];
const RUNNING = ['running', 'pause', 'prepare'];

function badge(state) {
  const [tone, ic] = JOB_LOOK[state] || ['', 'info'];
  return h('span', { class: 'badge ' + tone }, icon(ic), JOB_STATE[state] || state);
}

function clearPage() {
  gen++;
  clearTimeout(timer);
  timer = null;
  onStatus = null;
  cleanup.splice(0).forEach((f) => f());
}
function poll(fn, ms) { const g = gen; clearTimeout(timer); timer = setTimeout(() => { if (g === gen) fn(); }, ms); }

/* ---------- status bar ---------- */

async function refreshStatus() {
  try { status = await api('api/status'); statusErr = null; } catch (e) { statusErr = e.message; }
  renderStatus();
  if (onStatus) onStatus();
}

function slotTitle(s) {
  return `A${s.slot}: ${s.empty ? t('empty') : [s.type, s.name, s.remaining_g != null ? `${Math.round(s.remaining_g)} g` : ''].filter(Boolean).join(' ')}`;
}

function renderStatus() {
  const bar = document.getElementById('st-main'); // #status also holds barSearch, keep it out of the rebuild
  if (!status) {
    bar.replaceChildren(h('div', { class: 'st-link' },
      h('span', { class: 'st-ico' + (statusErr ? ' err' : '') }, icon(statusErr ? 'alert' : 'refresh', statusErr ? '' : 'spin')),
      h('span', { class: 'st-text' }, h('b', { text: statusErr ? t('No connection') : t('Loading status…') }), statusErr ? h('span', { text: statusErr }) : null)));
    return;
  }
  const p = status.printer || {};
  const run = RUNNING.includes(p.state);
  const [tone, ic] = statusErr ? ['err', 'alert'] : PRINTER_LOOK[p.state] || ['', 'printer'];
  const lead = run && p.progress != null && !statusErr
    ? ring(p.progress, 38, 4, 'sm' + (p.state === 'pause' ? ' pause' : ''), `${Math.round(p.progress)}`)
    : h('span', { class: 'st-ico ' + tone }, icon(ic));
  const sub = statusErr ? t('No connection, last state: {state}', { state: PRINTER_STATE[p.state] || p.state || '?' }) : run
    ? [p.remaining_h ? t('{time} left', { time: fmtTime(p.remaining_h * 3600) }) : null, p.job].filter(Boolean).join(' · ')
    : (p.state === 'finish' || p.state === 'failed') && p.job ? p.job : 'Bambu Lab P2S';
  bar.replaceChildren(
    h('a', { class: 'st-link', href: '#/printer', title: t('Printer details') }, lead,
      h('span', { class: 'st-text' }, h('b', { text: PRINTER_STATE[p.state] || p.state || t('Unknown state') }), h('span', { text: sub }))),
    h('div', { class: 'slots-mini' }, (status.slots || []).map((s) => {
      const c = s.empty ? null : safeColor(s.color);
      return h('span', { class: 'slot-dot' + (s.empty ? ' empty' : '') + (s.active ? ' active' : ''), title: slotTitle(s), style: c ? `background:${c}` : null });
    })));
  document.querySelector('.navdot').hidden = !status.busy;
}

/* ---------- router ---------- */

function route() {
  if (browse.active) browse.scroll = window.scrollY;
  browse.active = false;
  clearPage();
  const parts = location.hash.replace(/^#\/?/, '').split('/').map((x) => { try { return decodeURIComponent(x); } catch (e) { return x; } });
  const name = parts[0] || 'browse';
  document.querySelectorAll('#nav a').forEach((a) => {
    const on = a.dataset.route === (name === 'model' || name === 'collection' ? 'browse' : name === 'job' ? 'jobs' : name);
    a.classList.toggle('on', on);
    if (on) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  });
  window.scrollTo(0, 0);
  if (name === 'model' && parts[1]) viewModel(parts[1], parts[2]);
  else if (name === 'collection' && parts[1]) viewCollection(parts[1]);
  else if (name === 'printer') viewPrinter();
  else if (name === 'jobs') viewJobs();
  else if (name === 'job' && parts[1]) viewJob(parts[1]);
  else if (name === 'account') viewAccount();
  else viewBrowse();
}
window.addEventListener('hashchange', route);

/* ---------- Objevovat ---------- */

const browse = { tab: 'trending', kind: 'trending', q: '', items: [], next: 0, loaded: false, error: null, loading: false, scroll: 0, active: false, req: 0 };
const TABS = [['foryou', t('For you'), 'sparkle'], ['trending', t('Trending'), 'flame'], ['popular', t('Popular'), 'star'], ['likes', t('Likes'), 'heart'], ['collections', t('Collections'), 'bookmark'],
  ['history', t('Viewed'), 'clock'], ['prints', t('Printed'), 'printer']];
const EMPTY_TAB = {
  likes: t('You have not liked any models yet.'), collections: t('You have no collections.'),
  history: t('Your browsing history is empty.'), prints: t('MakerWorld has no record of any prints.'),
};
let barSearch = null; // search form shown in #status after scrolling past the page search

function loginBanner() {
  if (!status || (status.auth && status.auth.logged_in)) return null;
  return note('info', 'user', t('To like, save and download models, '),
    h('a', { href: '#/account', text: t('log in to MakerWorld') }), '.');
}

function modelTile(it) {
  return h('a', { class: 'tile', href: `#/model/${enc(it.id)}` },
    h('div', { class: 'pic' },
      it.thumb ? h('img', { src: thumbUrl(it.thumb), loading: 'lazy', alt: '' }) : h('div', { class: 'pic-ph' }, icon('box', 'l')),
      h('div', { class: 'badges' },
        it.likes ? h('span', { class: 'badge glass' }, icon('heart', 'fill'), compact(it.likes)) : null,
        it.downloads ? h('span', { class: 'badge glass' }, icon('download'), compact(it.downloads)) : null),
      it.liked || it.collected ? h('div', { class: 'flags' },
        it.liked ? h('span', { class: 'badge glass', title: t('You liked this') }, icon('heart', 'fill')) : null,
        it.collected ? h('span', { class: 'badge glass', title: t('Saved in a collection') }, icon('bookmark', 'fill')) : null) : null),
    h('span', { class: 'name', text: it.title || t('Model {id}', { id: it.id }) }),
    it.author ? h('span', { class: 'who' }, avatar(it.author), h('span', { text: it.author })) : null);
}

function collectionTile(c) {
  const covers = c.covers || [];
  return h('a', { class: 'tile', href: `#/collection/${enc(c.id)}` },
    h('div', { class: 'pic' },
      covers.length ? h('div', { class: 'mosaic n' + covers.length }, covers.map((u) => h('img', { src: thumbUrl(u), loading: 'lazy', alt: '' })))
        : h('div', { class: 'pic-ph' }, icon('bookmark', 'l')),
      h('div', { class: 'badges' },
        h('span', { class: 'badge glass' }, icon('layers'), tn(c.count, '{n} model|{n} models')),
        c.default ? h('span', { class: 'badge glass' }, t('Default')) : null)),
    h('span', { class: 'name', text: c.title || t('Collection {id}', { id: c.id }) }));
}

const PRINT_LOOK = { 2: ['ok', 'check', t('Completed')], 3: ['err', 'close', t('Not completed')] };
function printTile(pt) {
  const [tone, ic, label] = PRINT_LOOK[pt.status] || ['', 'info', t('Unknown state')];
  const href = pt.design_id ? `#/model/${enc(pt.design_id)}` + (pt.instance_id ? `/${enc(pt.instance_id)}` : '') : null;
  const when = fmtDate(pt.start || pt.end);
  return h(href ? 'a' : 'div', { class: 'tile', href },
    h('div', { class: 'pic' },
      pt.thumb ? h('img', { src: thumbUrl(pt.thumb), loading: 'lazy', alt: '' }) : h('div', { class: 'pic-ph' }, icon('printer', 'l')),
      h('div', { class: 'badges' }, h('span', { class: 'badge ' + tone }, icon(ic), label))),
    h('span', { class: 'name', text: pt.title || t('Untitled print') }),
    h('span', { class: 'who', text: [when, pt.time_s ? fmtTime(pt.time_s) : null, pt.weight_g ? fmtGrams(pt.weight_g) : null].filter(Boolean).join(' · ') }));
}
const tileOf = (kind) => (kind === 'collections' ? collectionTile : kind === 'prints' ? printTile : modelTile);
const skTile = () => h('div', { class: 'tile', 'aria-hidden': 'true' },
  h('div', { class: 'pic sk' }), h('div', { class: 'sk sk-line', style: 'width:85%' }), h('div', { class: 'sk sk-line', style: 'width:50%' }));

function searchTag(t) {
  Object.assign(browse, { q: t, items: [], next: 0, loaded: false, error: null, scroll: 0 });
  location.hash = '#/browse';
}

async function viewBrowse() {
  browse.active = true;
  const g = gen;
  if (browse.loading) { browse.req++; browse.loading = false; browse.loaded = browse.items.length > 0; } // drop a request from the previous visit
  if (!status) await refreshStatus();
  if (g !== gen) return;

  // link from MakerWorld
  const linkIn = h('input', { type: 'text', inputmode: 'url', placeholder: 'https://makerworld.com/…', autocomplete: 'off', 'aria-label': t('Link to a MakerWorld model') });
  const linkBtn = h('button', { class: 'btn filled', type: 'submit', text: t('Open') });
  const openLink = () => {
    const url = linkIn.value.trim();
    if (!url) { linkIn.focus(); return; }
    act(linkBtn, async () => {
      const r = await api('api/mw/resolve', { method: 'POST', json: { url } });
      location.hash = `#/model/${enc(r.design_id)}` + (r.instance_id ? `/${enc(r.instance_id)}` : '');
    });
  };
  const pasteBtn = navigator.clipboard && navigator.clipboard.readText ? h('button', {
    class: 'icon-btn', type: 'button', title: t('Paste from clipboard'), 'aria-label': t('Paste from clipboard'),
    onclick: async () => {
      try { linkIn.value = (await navigator.clipboard.readText()).trim(); if (linkIn.value) openLink(); } catch (e) { linkIn.focus(); toast(t('Cannot read the clipboard, paste the link manually.')); }
    },
  }, icon('clipboard')) : null;
  const linkCard = h('form', { class: 'card tonal link-card', onsubmit: (e) => { e.preventDefault(); openLink(); } },
    h('span', { class: 'lbl' }, icon('link', 's'), t('Have a MakerWorld link?')),
    h('div', { class: 'row' }, h('label', { class: 'field' }, linkIn, pasteBtn), linkBtn));

  // search
  const qIn = h('input', { type: 'search', placeholder: t('Search models on MakerWorld'), value: browse.q, 'aria-label': t('Search'), enterkeyhint: 'search' });
  const clearBtn = h('button', { class: 'icon-btn', type: 'button', 'aria-label': t('Clear search'), hidden: !browse.q,
    onclick: () => { qIn.value = ''; clearBtn.hidden = true; if (browse.q) { browse.q = ''; load(true); } qIn.focus(); } }, icon('close'));
  qIn.addEventListener('input', () => { clearBtn.hidden = !qIn.value; });
  const search = (q) => {
    browse.q = q;
    qIn.value = q; clearBtn.hidden = !q; barIn.value = q;
    qIn.blur(); barIn.blur();
    load(true);
  };
  const searchForm = h('form', { role: 'search', onsubmit: (e) => { e.preventDefault(); search(qIn.value.trim()); } },
    h('label', { class: 'field' }, icon('search'), qIn, clearBtn));

  // compact copy in the top bar once the page search scrolls away
  const barIn = h('input', { type: 'search', placeholder: t('Search models'), value: browse.q, 'aria-label': t('Search'), enterkeyhint: 'search' });
  barSearch = h('form', { role: 'search', class: 'bar-search', onsubmit: (e) => {
    e.preventDefault();
    search(barIn.value.trim());
    window.scrollTo(0, Math.max(0, searchForm.getBoundingClientRect().top + window.scrollY - 70));
  } }, h('label', { class: 'field' }, icon('search', 's'), barIn));
  const bar = document.getElementById('status');
  bar.append(barSearch);
  cleanup.push(() => { barSearch.remove(); barSearch = null; bar.classList.remove('searching'); });
  if ('IntersectionObserver' in window) {
    const so = new IntersectionObserver(([e]) => {
      const away = !e.isIntersecting && e.boundingClientRect.top < 100;
      if (!away && document.activeElement === barIn) return; // keep it while typing
      bar.classList.toggle('searching', away);
    }, { rootMargin: '-56px 0px 0px 0px' });
    so.observe(searchForm);
    cleanup.push(() => so.disconnect());
  }

  const chips = h('div', { class: 'chips', role: 'group', 'aria-label': t('Model selection') });
  const grid = h('div', { class: 'grid' });
  const msg = h('div');
  const moreBtn = h('button', { class: 'btn tonal block', onclick: () => load(false) }, icon('refresh'), t('Load more'));
  const sentinel = h('div', { class: 'sentinel' });
  const io = 'IntersectionObserver' in window ? new IntersectionObserver((ents) => {
    if (g !== gen) return;
    if (ents.some((x) => x.isIntersecting) && browse.next != null && !browse.loading && browse.items.length) load(false);
  }, { rootMargin: '600px' }) : null;
  if (io) cleanup.push(() => io.disconnect());

  function drawChips() {
    chips.replaceChildren(...TABS.map(([k, label, ic]) => {
      const on = !browse.q && browse.tab === k;
      return h('button', { type: 'button', 'aria-pressed': on ? 'true' : 'false', class: 'chip' + (on ? ' on' : ''),
        onclick: () => { browse.tab = k; browse.q = ''; qIn.value = ''; clearBtn.hidden = true; load(true); } },
      icon(on ? 'check' : ic, 's'), label);
    }));
  }
  function drawMsg() {
    const kids = [];
    if (browse.error) {
      kids.push(note('err', 'alert', browse.error,
        status && status.auth && !status.auth.logged_in ? [' ', h('a', { href: '#/account', text: t('Log in') })] : null));
    } else if (browse.q) {
      kids.push(h('div', { class: 'section-title' }, h('h3', { text: t('Results for “{q}”', { q: browse.q }) }),
        h('button', { class: 'btn text', onclick: () => { browse.q = ''; qIn.value = ''; clearBtn.hidden = true; load(true); } }, icon('close', 's'), t('Cancel'))));
    }
    if (!browse.q && browse.tab === 'prints' && !browse.error) {
      kids.push(note('info', 'info', t('Prints in LAN Only mode are not recorded in MakerWorld history. You can find prints from the add-on in '),
        h('a', { href: '#/jobs', text: t('the Jobs tab') }), '.'));
    }
    if (browse.loaded && !browse.loading && !browse.items.length && !browse.error) {
      kids.push(emptyState('search', t('Nothing found'), browse.q ? t('Try another word, maybe in English.') : EMPTY_TAB[browse.tab] || t('There is nothing here yet.')));
    }
    msg.replaceChildren(...kids);
    moreBtn.hidden = browse.next == null || browse.loading || !browse.items.length;
  }

  async function load(reset) {
    if (reset) { browse.items = []; browse.next = 0; grid.replaceChildren(); }
    const req = ++browse.req;
    if (document.activeElement !== barIn) barIn.value = browse.q;
    browse.loading = true; browse.error = null;
    const sk = Array.from({ length: browse.items.length ? 4 : 8 }, skTile);
    grid.append(...sk);
    drawChips(); drawMsg();
    const off = browse.next || 0;
    const kind = browse.q ? 'search' : browse.tab;
    const path = browse.q ? `api/mw/search?q=${enc(browse.q)}&offset=${off}` : `api/mw/${browse.tab}?offset=${off}`;
    try {
      const r = await api(path);
      if (req !== browse.req) return;
      const items = r.items || [];
      browse.items.push(...items);
      browse.kind = kind;
      browse.next = r.next_offset == null || !items.length ? null : r.next_offset;
      sk.forEach((x) => x.remove());
      grid.append(...items.map(tileOf(kind)));
    } catch (e) {
      if (req !== browse.req) return;
      sk.forEach((x) => x.remove());
      browse.error = e.message;
      browse.next = null;
    }
    browse.loading = false; browse.loaded = true;
    if (g === gen) {
      drawChips(); drawMsg();
      if (io && browse.next != null) { io.unobserve(sentinel); io.observe(sentinel); } // re-check: sentinel may still be visible
    }
  }

  const banner = h('div');
  const drawBanner = () => put(banner, loginBanner());
  drawBanner();
  put(view, page(
    h('div', { class: 'hello' }, h('h1', null, t('What are we '), h('span', { text: t('printing today?') })),
      h('p', { class: 'muted', text: t('Pick a model, the add-on will slice it for the P2S and send it to the printer.') })),
    banner, searchForm, linkCard, chips, msg, grid, sentinel, moreBtn));
  onStatus = drawBanner;

  if (io) io.observe(sentinel);

  if (browse.loaded && !browse.error) {
    grid.append(...browse.items.map(tileOf(browse.kind)));
    drawChips(); drawMsg();
    window.scrollTo(0, browse.scroll);
  } else load(true);
}

async function viewCollection(id) {
  const g = gen;
  const grid = h('div', { class: 'grid' });
  const head = h('div', { class: 'page-head' }, h('div', { class: 'sk sk-line', style: 'height:26px;width:60%' }));
  const msg = h('div');
  let next = 0, loading = false;
  const moreBtn = h('button', { class: 'btn tonal block', hidden: true, onclick: () => load() }, icon('refresh'), t('Load more'));
  const sentinel = h('div', { class: 'sentinel' });
  const io = 'IntersectionObserver' in window ? new IntersectionObserver((ents) => {
    if (ents.some((x) => x.isIntersecting) && next != null && !loading && grid.children.length) load();
  }, { rootMargin: '600px' }) : null;
  if (io) cleanup.push(() => io.disconnect());

  async function load() {
    loading = true;
    moreBtn.hidden = true;
    const sk = Array.from({ length: next ? 4 : 8 }, skTile);
    grid.append(...sk);
    try {
      const r = await api(`api/mw/collections/${enc(id)}?offset=${next}`);
      if (g !== gen) return;
      const items = r.items || [];
      if (!next) {
        const c = r.collection || {};
        put(head, h('span', { class: 'eyebrow', text: c.default ? t('Default collection') : t('Collection') }),
          h('h1', { text: c.title || t('Collection {id}', { id }) }),
          r.total != null || c.count != null ? h('p', { class: 'muted', text: tn(r.total != null ? r.total : c.count, '{n} model|{n} models') }) : null);
        if (!items.length) put(msg, emptyState('bookmark', t('Collection is empty'), t('Save models with the Save button on the model page.')));
      }
      sk.forEach((x) => x.remove());
      grid.append(...items.map(modelTile));
      next = r.next_offset == null || !items.length ? null : r.next_offset;
    } catch (e) {
      if (g !== gen) return;
      sk.forEach((x) => x.remove());
      if (!next) put(head, h('h1', { text: t('Collection') }));
      put(msg, note('err', 'alert', e.message));
      next = null;
    }
    loading = false;
    moreBtn.hidden = next == null;
    if (io && next != null) { io.unobserve(sentinel); io.observe(sentinel); }
  }

  put(view, page(h('a', { class: 'btn text', href: '#/browse', style: 'align-self:flex-start' }, icon('back'), t('Collections')),
    head, msg, grid, sentinel, moreBtn));
  if (io) io.observe(sentinel);
  load();
}

/* ---------- Model ---------- */

// Heart and Save buttons; MakerWorld state changes only on click, the reply decides the shown state.
function modelActions(d) {
  if (!status || !status.auth || !status.auth.logged_in) return null;
  let liked = !!d.liked, saved = !!d.collected;
  const likeBtn = h('button', { class: 'btn tonal', type: 'button' });
  const saveBtn = h('button', { class: 'btn tonal', type: 'button' });
  const draw = () => {
    likeBtn.replaceChildren(icon('heart', liked ? 'fill' : ''), liked ? t('Liked') : t('Like'));
    likeBtn.classList.toggle('on', liked); likeBtn.setAttribute('aria-pressed', String(liked));
    saveBtn.replaceChildren(icon('bookmark', saved ? 'fill' : ''), saved ? t('Saved') : t('Save'));
    saveBtn.classList.toggle('on', saved);
  };
  likeBtn.onclick = () => act(likeBtn, async () => {
    const r = await api(`api/mw/design/${enc(d.id)}/like`, { method: 'POST', json: { on: !liked } });
    liked = !!r.liked; draw();
    toast(liked ? t('Like added.') : t('Like removed.'));
  });
  saveBtn.onclick = () => act(saveBtn, async () => {
    const r = await api(`api/mw/design/${enc(d.id)}/collections`);
    const cols = r.collections || [];
    const has = new Set((r.ids || []).map(String));
    if (!cols.length) { toast(t('You have no collections on MakerWorld.'), true); return; }
    const setIn = async (c, on) => {
      const x = await api(`api/mw/design/${enc(d.id)}/collect`, { method: 'POST', json: { collection: c.id, on } });
      has.clear(); (x.ids || []).forEach((i) => has.add(String(i)));
      saved = has.size > 0; draw();
    };
    if (cols.length === 1) { // one collection: plain toggle
      const on = !has.has(String(cols[0].id));
      await setIn(cols[0], on);
      toast(on ? t('Saved to “{title}”.', { title: cols[0].title }) : t('Removed from “{title}”.', { title: cols[0].title }));
      return;
    }
    const list = h('div', { class: 'col-list' }, cols.map((c) => {
      const cb = h('input', { type: 'checkbox', checked: has.has(String(c.id)) });
      cb.onchange = async () => {
        cb.disabled = true;
        try { await setIn(c, cb.checked); } catch (e) { fail(e); }
        cb.checked = has.has(String(c.id)); cb.disabled = false;
      };
      return h('label', { class: 'dl' }, cb, h('span', { text: c.title || t('Collection {id}', { id: c.id }) }), h('small', { class: 'muted', text: String(c.count) }));
    }));
    await confirmDialog(t('Save to collections'), [list], t('Done'), false, 'bookmark');
  });
  draw();
  return h('div', { class: 'actions' }, likeBtn, saveBtn);
}

function carousel(pics, link) {
  const strip = h('div', { class: 'carousel', tabindex: '0', role: 'region', 'aria-label': t('Gallery') }, pics.map((u, n) => {
    const src = thumbUrl(u, 'l'), loading = n ? 'lazy' : 'eager';
    return h('div', { class: 'slide' },
      h('img', { class: 'bg', src, loading, alt: '', 'aria-hidden': 'true' }), // blurred fill instead of empty side bars
      h('img', { src, loading, alt: t('Image {n} of {total}', { n: n + 1, total: pics.length }) }));
  }));
  const counter = pics.length > 1 ? h('span', { class: 'badge glass counter', text: `1 / ${pics.length}` }) : null;
  const cur = () => Math.round(strip.scrollLeft / Math.max(1, strip.clientWidth));
  const go = (i) => strip.scrollTo({ left: Math.max(0, Math.min(pics.length - 1, i)) * strip.clientWidth, behavior: 'smooth' });
  const dots = pics.length > 1 && pics.length <= 12 ? h('div', { class: 'dots' }, pics.map((_, n) => h('button', {
    type: 'button', class: n ? '' : 'on', 'aria-label': t('Image {n}', { n: n + 1 }), onclick: () => go(n) }))) : null;
  // mouse has no swipe: arrows (shown on hover devices) and the keyboard
  const arrows = pics.length > 1 ? [
    h('button', { type: 'button', class: 'icon-btn glass cnav prev', disabled: true, 'aria-label': t('Previous image'), onclick: () => go(cur() - 1) }, icon('back')),
    h('button', { type: 'button', class: 'icon-btn glass cnav next', 'aria-label': t('Next image'), onclick: () => go(cur() + 1) }, icon('back'))] : null;
  strip.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); go(cur() + (e.key === 'ArrowRight' ? 1 : -1)); }
  });
  strip.addEventListener('scroll', () => {
    const i = cur();
    if (arrows) { arrows[0].disabled = i === 0; arrows[1].disabled = i === pics.length - 1; }
    if (counter) counter.textContent = `${i + 1} / ${pics.length}`;
    if (dots) [...dots.children].forEach((d, n) => d.classList.toggle('on', n === i));
  }, { passive: true });
  return h('div', { class: 'carousel-wrap' },
    pics.length ? strip : h('div', { class: 'carousel' }, h('div', { class: 'pic-ph' }, icon('box', 'l'))),
    h('div', { class: 'top' },
      h('a', { class: 'icon-btn glass', href: '#/browse', 'aria-label': t('Back') }, icon('back')),
      link ? h('a', { class: 'icon-btn glass', href: link, target: '_blank', rel: 'noopener noreferrer', 'aria-label': t('Open on MakerWorld') }, icon('external')) : null),
    arrows, dots, counter);
}

function profileCard(d, i, best, hl) {
  const btn = h('button', { class: 'btn block ' + (best ? 'filled' : 'tonal'), onclick: () => act(btn, async () => {
    const r = await api('api/jobs', { method: 'POST', json: { design_id: d.id, instance_id: i.id, plate: 1 } });
    location.hash = `#/job/${enc(r.job_id)}`;
  }) }, icon('sparkle'), t('Slice for P2S'));
  const compat = i.p2s ? h('span', { class: 'badge ok' }, icon('check'), t('P2S profile'))
    : h('span', { class: 'badge warn' }, icon('refresh'), i.p2s_other ? t('P2S, will be re-sliced') : t('Other printer, will be re-sliced'));
  return h('div', { class: 'card prof' + (hl ? ' hl' : '') },
    h('div', { class: 'top' },
      i.thumb ? h('img', { class: 'thumb', src: thumbUrl(i.thumb), loading: 'lazy', alt: '' }) : h('div', { class: 'thumb' }),
      h('div', { class: 'info' },
        h('span', { class: 'name', text: i.title || t('Profile {id}', { id: i.id }) }),
        h('span', null, compat),
        h('div', { class: 'meta' },
          i.time_s != null ? h('span', null, icon('clock'), fmtTime(i.time_s)) : null,
          i.weight_g != null ? h('span', null, icon('weight'), fmtGrams(i.weight_g)) : null,
          i.plates ? h('span', null, icon('plate'), tn(i.plates, '{n} plate|{n} plates')) : null,
          i.need_ams ? h('span', null, icon('box'), 'AMS') : null))),
    !i.p2s && i.printers && i.printers.length ? h('span', { class: 'printers', text: t('Originally for: {printers}', { printers: i.printers.join(', ') }) }) : null,
    btn);
}

async function viewModel(id, hlInst) {
  const g = gen;
  put(view, page(h('div', { class: 'carousel-wrap' }, h('div', { class: 'carousel sk' })),
    h('div', { class: 'sk sk-line', style: 'height:26px;width:70%' }), h('div', { class: 'sk sk-line', style: 'width:40%' }),
    h('div', { class: 'card' }, h('div', { class: 'sk sk-line' }), h('div', { class: 'sk sk-line' }), h('div', { class: 'sk sk-line', style: 'width:60%' }))));
  let d;
  try { d = await api(`api/mw/design/${enc(id)}`); } catch (e) {
    if (g !== gen) return;
    put(view, page(h('a', { class: 'btn text', href: '#/browse', style: 'align-self:flex-start' }, icon('back'), t('Back')),
      note('err', 'alert', e.message)));
    return;
  }
  if (g !== gen) return;
  const link = safeHttps(d.url);
  const rank = (x) => (x.p2s ? 2 : x.p2s_other ? 1 : 0);
  const insts = (d.instances || []).slice().sort((a, b) => rank(b) - rank(a));
  const pics = (d.gallery && d.gallery.length) ? d.gallery : (d.thumb ? [d.thumb] : []);
  const st = d.stats || {};

  const statBadges = [['heart', st.likes, t('{n} likes', { n: st.likes })], ['download', st.downloads, t('{n} downloads', { n: st.downloads })],
    ['printer', st.prints, t('{n} prints', { n: st.prints })], ['bookmark', st.collects, t('{n} saves', { n: st.collects })]]
    .filter(([, n]) => n).map(([ic, n, tip]) => h('span', { class: 'badge soft', title: tip }, icon(ic), compact(n)));

  let desc = null;
  const paras = d.description || [];
  if (paras.length) {
    const long = paras.length > 4 || paras.join(' ').length > 420;
    const body = h('div', { class: 'body' + (long ? ' clamp' : '') }, paras.map((para) => h('p', { text: para })));
    const more = long ? h('button', { class: 'btn text', style: 'margin:8px 0 -8px -12px', onclick: () => {
      const c = body.classList.toggle('clamp');
      more.lastChild.textContent = c ? t('Show full description') : t('Collapse description');
    } }, icon('chevron', 's'), h('span', { text: t('Show full description') })) : null;
    desc = h('div', { class: 'card desc' },
      h('div', { class: 'card-head' }, h('h3', { text: t('About this model') }), d.translated ? h('span', { class: 'badge info' }, icon('sparkle'), t('Machine translation')) : null),
      body, more);
  }

  put(view, page(
    carousel(pics, link),
    h('div', { class: 'model-head' },
      h('h1', { text: d.title || t('Model {id}', { id: d.id }) }),
      d.author ? h('div', { class: 'who', style: 'font-size:.9rem' }, avatar(d.author, 'l'),
        h('span', null, h('b', { text: d.author, style: 'color:var(--text);display:block' }), t('author on MakerWorld'))) : null,
      statBadges.length ? h('div', { class: 'tags' }, statBadges) : null,
      modelActions(d),
      h('div', { class: 'tags' },
        h('span', { class: 'badge ' + (d.license ? 'info' : '') }, icon('shield'), d.license ? t('License {license}', { license: d.license }) : t('License not specified')))),
    desc,
    (d.tags || []).length ? h('div', { class: 'tags' }, d.tags.map((tag) => h('button', { class: 'tag', type: 'button', text: `#${tag}`, title: t('Search “{tag}”', { tag }), onclick: () => searchTag(tag) }))) : null,
    h('div', { class: 'section-title' }, icon('layers'), h('h3', { text: t('Print profiles') }), h('span', { class: 'count', text: String(insts.length) })),
    insts.length ? insts.map((i, n) => profileCard(d, i, n === 0, String(i.id) === String(hlInst)))
      : emptyState('layers', t('No profile'), t('This model has no profile that can be sliced.')),
  ));
  if (hlInst) {
    const el = view.querySelector('.prof.hl');
    if (el) el.scrollIntoView({ block: 'center' });
  }
}

/* ---------- Tiskárna ---------- */

function tempTile(ic, tone, label, cur, target) {
  const c = numOrNull(cur), t = numOrNull(target);
  return h('div', { class: 'temp' },
    h('span', { class: 'ti ' + tone }, icon(ic, 's')),
    h('b', null, c == null ? '–' : `${Math.round(c)}°`, t ? h('small', { text: ` / ${Math.round(t)}°` }) : null),
    h('span', { text: label }));
}

function spoolCard(s) {
  const c = s.empty ? null : safeColor(s.color);
  const g = numOrNull(s.remaining_g);
  return h('div', { class: 'spool' + (s.empty ? ' empty' : '') + (s.active ? ' active' : '') },
    h('div', { class: 'row1' },
      h('span', { class: 'disc', style: c ? `background:${c}` : null }),
      h('span', { class: 'badge ' + (s.active ? 'accent' : 'soft'), text: `A${s.slot}` })),
    h('span', { class: 'nm', text: s.empty ? t('Empty slot') : [s.type, s.name].filter(Boolean).join(' · ') || '?' }),
    !s.empty && g != null ? [h('span', { class: 'g' }, h('span', { text: s.active ? t('Printing now') : t('Remaining') }), h('b', { text: `${Math.round(g)} g` })), lbar(g / 10)] : null);
}

async function viewPrinter() {
  const g = gen;
  if (!status) await refreshStatus();
  if (g !== gen) return;

  // camera stays across redraws; a new frame is swapped in only after it loads (no flicker)
  let live = false, camN = 0;
  const camImg = h('img', { alt: t('Printer camera'), hidden: true });
  const camPh = h('div', { class: 'ph' }, icon('camera', 'l'));
  const camTop = h('div', { class: 'top' });
  const camBottom = h('div', { class: 'bottom' });
  camImg.addEventListener('load', () => { camImg.hidden = false; camPh.hidden = true; if (g === gen) draw(); });
  camImg.addEventListener('error', () => { camImg.hidden = true; camPh.hidden = false; if (g === gen) draw(); });
  const cam = h('div', { class: 'cam' }, camImg, camPh, camTop, camBottom);
  const body = h('div', { class: 'page', style: 'animation:none' });
  put(view, page(pageHead(t('Printer'), 'Bambu Lab P2S'), cam, body));

  function draw() {
    const p = (status && status.printer) || {};
    const run = RUNNING.includes(p.state);
    const [tone] = PRINTER_LOOK[p.state] || ['', 'printer'];
    put(camTop,
      h('span', { class: 'badge ' + (tone === 'info' ? 'accent' : tone || 'glass') }, PRINTER_STATE[p.state] || p.state || t('Unknown state')),
      camImg.hidden ? null : h('span', { class: 'badge glass' + (live ? ' live' : '') }, live ? t('Live') : t('Job preview')));
    put(camBottom, p.job ? [h('b', { text: p.job }),
      run && p.layers ? h('span', { text: t('layer {layer} of {layers}', { layer: p.layer || 0, layers: p.layers }) }) : null] : null);
    camBottom.hidden = !p.job;

    const kids = [];
    if (!status || statusErr) kids.push(note('err', 'alert', statusErr ? t('No connection to the add-on, data may be outdated. {error}', { error: statusErr }) : t('Printer status is not available.')));
    if (run) {
      const pct = Math.round(Number(p.progress) || 0);
      const end = fmtEnd(p.end);
      const layers = numOrNull(p.layers), layer = numOrNull(p.layer) || 0;
      kids.push(h('div', { class: 'card prog' },
        ring(pct, 118, 10, 'lg' + (p.state === 'pause' ? ' pause' : ''), h('b', { text: `${pct} %` }), h('span', { text: p.state === 'pause' ? t('paused') : t('done') })),
        h('div', { class: 'facts' },
          h('div', { class: 'fact' }, h('span', { class: 'fi' }, icon('clock', 's')),
            h('div', null, h('b', { text: p.remaining_h ? fmtTime(p.remaining_h * 3600) : '–' }), h('span', { text: t('remaining') }))),
          end ? h('div', { class: 'fact' }, h('span', { class: 'fi' }, icon('flag', 's')),
            h('div', null, h('b', { text: end }), h('span', { text: t('estimated end') }))) : null,
          layers ? h('div', null, h('div', { class: 'meta', style: 'justify-content:space-between;margin-bottom:6px' },
            h('span', null, icon('layers'), t('Layer {layer} / {layers}', { layer, layers })),
            p.speed ? h('span', { class: 'badge soft', title: t('Speed profile') }, icon('gauge'), t('Speed: {speed}', { speed: SPEED[p.speed] || p.speed })) : null), lbar(layer / layers * 100)) : null)));
    } else if (status) {
      kids.push(h('div', { class: 'card' }, emptyState(p.state === 'unavailable' ? 'alert' : 'printer',
        PRINTER_STATE[p.state] || t('Unknown state'),
        p.state === 'unavailable' ? t('Home Assistant cannot see the printer right now. Is it on and connected to the network?') : t('Pick a model and send it to print.'),
        p.state === 'unavailable' ? null : h('div', { class: 'actions', style: 'width:100%;max-width:360px;margin-top:6px' },
          h('a', { class: 'btn filled', href: '#/browse' }, icon('explore'), t('Find a model')),
          h('a', { class: 'btn tonal', href: '#/jobs' }, icon('upload'), t('Upload'))))));
    }
    if (status) {
      kids.push(h('div', { class: 'temps' },
        tempTile('flame', 'hot', t('Nozzle'), p.nozzle, p.nozzle_target),
        tempTile('bed', 'warm', t('Bed'), p.bed, p.bed_target),
        tempTile('thermo', 'cool', t('Chamber'), p.chamber, null)));
      const hum = numOrNull(p.humidity), at = numOrNull(p.ams_temp);
      kids.push(h('div', { class: 'card' },
        h('div', { class: 'card-head' }, h('h3', null, icon('box'), 'AMS 2 Pro'),
          hum != null ? h('span', { class: 'badge info', title: t('AMS humidity') }, icon('droplet'), `${Math.round(hum)} %`) : null,
          at != null ? h('span', { class: 'badge soft', title: t('AMS temperature') }, icon('thermo'), `${Math.round(at)} °C`) : null),
        (status.slots || []).length ? h('div', { class: 'ams-grid' }, status.slots.map(spoolCard)) : h('p', { class: 'muted', text: t('AMS slots are not available.') })));
    }
    put(body, kids);
  }

  function camTick() {
    const p = (status && status.printer) || {};
    if (p.state !== 'unavailable') {
      const im = new Image();
      im.onload = () => { if (g !== gen) return; live = true; camImg.src = im.src; };
      im.onerror = () => {
        if (g !== gen) return;
        live = false;
        if (p.cover) camImg.src = `api/printer/cover?c=${enc(p.cover)}`;
        else { camImg.hidden = true; camPh.hidden = false; draw(); }
      };
      im.src = `api/printer/camera.jpg?t=${++camN}`;
    }
    refreshStatus();
    poll(camTick, document.hidden ? 20000 : 5000);
  }
  onStatus = draw;
  draw();
  camTick();
}

/* ---------- Úlohy ---------- */

function jobThumb(j) {
  const ph = () => h('div', { class: 'jthumb' }, icon((JOB_LOOK[j.state] || [])[1] || 'layers'));
  if (!j.result) return ph();
  return h('img', { class: 'jthumb', alt: '', loading: 'lazy', src: `api/jobs/${enc(j.id)}/preview.png?p=${enc(j.plate || 1)}&s=${enc(j.state)}`,
    onerror: (e) => e.target.replaceWith(ph()) });
}

function jobCard(j) {
  const r = j.result;
  const meta = [r ? fmtTime(r.time_s) : null, r ? fmtGrams(r.weight_g) : null, fmtDate(j.created)].filter(Boolean).join(' · ');
  return h('a', { class: 'card job', href: `#/job/${enc(j.id)}` },
    jobThumb(j),
    h('div', { class: 'jmain' },
      h('span', { class: 'name', text: j.title || t('Job {id}', { id: j.id }) }),
      h('div', { class: 'meta' }, badge(j.state), meta ? h('span', { text: meta }) : null),
      j.error ? h('span', { class: 'err-t', text: j.error }) : null),
    icon('chevron'),
    ACTIVE.includes(j.state) && j.state !== 'printing' ? h('div', { class: 'lbar indet' }, h('i')) : null);
}

const fmtBytes = (n) => (n == null ? '' : n >= 1048576
  ? `${(n / 1048576).toLocaleString(LANG, { maximumFractionDigits: 1 })} MB` : `${Math.max(1, Math.round(n / 1024))} kB`);

function printerFileCard(f) {
  const ph = () => h('div', { class: 'jthumb' }, icon('layers'));
  const meta = [fmtBytes(f.size), fmtDate(f.modified)].filter(Boolean).join(' · ');
  const b = h('button', { type: 'button', class: 'card job', onclick: () => act(b, async () => {
    const r = await api('api/jobs', { method: 'POST', json: { printer_file: f.path } });
    location.hash = `#/job/${enc(r.job_id)}`;
  }) },
  f.thumb ? h('img', { class: 'jthumb', alt: '', loading: 'lazy', src: `api/printer/file_thumb?path=${enc(f.thumb)}`, onerror: (e) => e.target.replaceWith(ph()) }) : ph(),
  h('div', { class: 'jmain' }, h('span', { class: 'name', text: f.name }), h('div', { class: 'meta' }, h('span', { text: meta }))),
  icon('chevron'));
  return b;
}

async function uploadFile(file) {
  const fd = new FormData();
  fd.append('file', file, file.name);
  fd.append('plate', '1');
  toast(t('Uploading file…'));
  const r = await api('api/jobs', { method: 'POST', form: fd });
  location.hash = `#/job/${enc(r.job_id)}`;
}

async function viewJobs() {
  const g = gen;
  const list = h('div', { class: 'list' }, [1, 2, 3].map(() => h('div', { class: 'card job' },
    h('div', { class: 'jthumb sk' }), h('div', { class: 'jmain' }, h('div', { class: 'sk sk-line', style: 'width:70%' }), h('div', { class: 'sk sk-line', style: 'width:40%' })))));
  const files = h('div', { class: 'list' });
  const fileIn = h('input', { type: 'file', accept: '.3mf,.stl', class: 'sr', tabindex: '-1', onchange: () => {
    const f = fileIn.files[0];
    fileIn.value = '';
    if (f) act(null, () => uploadFile(f));
  } });
  put(view, page(
    pageHead(t('Jobs'), t('My prints')),
    h('label', { class: 'drop', tabindex: '0', onkeydown: (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileIn.click(); } } },
      h('span', { class: 'bubble' }, icon('upload')),
      h('span', null, h('b', { text: t('Upload 3MF or STL') }), h('span', { text: t('A file from your phone will be sliced for the P2S') })), fileIn),
    list, files));

  async function loadFiles() {
    let items, source;
    const title = (n) => h('div', { class: 'section-title' }, h('h3', { text: t('On the printer') }),
      source === 'cache' ? h('span', { class: 'muted small', text: t('(print history)') }) : null, n ? h('span', { class: 'count', text: String(n) }) : null);
    try { const r = await api('api/printer/files'); items = r.files || []; source = r.source; } catch (e) {
      if (g === gen) put(files, title(0), note('err', 'alert', e.message));
      return;
    }
    if (g !== gen) return;
    let shown = 20;
    const draw = () => put(files, title(items.length),
      items.length ? items.slice(0, shown).map(printerFileCard) : h('p', { class: 'muted small', text: t('No print files on the printer.') }),
      items.length > shown ? h('button', { class: 'btn tonal block', onclick: () => { shown += 20; draw(); } }, t('Show more')) : null);
    draw();
  }

  async function load() {
    let jobs;
    try { jobs = (await api('api/jobs')).jobs || []; } catch (e) {
      if (g !== gen) return;
      put(list, note('err', 'alert', e.message));
      poll(load, 5000);
      return;
    }
    if (g !== gen) return;
    jobs.sort((a, b) => String(b.created).localeCompare(String(a.created)) || String(b.id).localeCompare(String(a.id)));
    const groups = [
      [t('In progress'), jobs.filter((j) => ACTIVE.includes(j.state))],
      [t('Ready to print'), jobs.filter((j) => j.state === 'ready')],
      [t('Earlier'), jobs.filter((j) => !ACTIVE.includes(j.state) && j.state !== 'ready')],
    ].filter(([, l]) => l.length);
    put(list, jobs.length
      ? groups.map(([title, l]) => [h('div', { class: 'section-title' }, h('h3', { text: title }), h('span', { class: 'count', text: String(l.length) })), l.map(jobCard)])
      : h('div', { class: 'card' }, emptyState('jobs', t('No jobs yet'), t('Open a model and press Slice, or upload your own file.'),
        h('a', { class: 'btn filled', href: '#/browse', style: 'margin-top:6px' }, icon('explore'), t('Discover models')))));
    poll(load, jobs.some((j) => ACTIVE.includes(j.state)) ? 3000 : 10000);
  }
  load();
  loadFiles();
}

const STEPS = [[t('Download'), 'download'], [t('Slicing'), 'sparkle'], [t('Ready'), 'check'], [t('Print'), 'printer'], [t('Done'), 'flag']];
const STEP_OF = { queued: 0, downloading: 0, slicing: 1, ready: 2, uploading: 3, starting: 3, printing: 3, done: 5 };

function stepper(job) {
  if (job.state === 'cancelled') return null;
  const bad = job.state === 'error';
  const cur = bad ? (job.result ? 3 : 1) : STEP_OF[job.state] != null ? STEP_OF[job.state] : 0;
  return h('div', { class: 'card flat steps', role: 'list', 'aria-label': t('Job progress') }, STEPS.map(([label, ic], i) => {
    const cls = i < cur ? 'done' : i === cur ? (bad ? 'bad' : 'cur') : '';
    return h('div', { class: 'step ' + cls, role: 'listitem', 'aria-current': i === cur ? 'step' : null },
      h('span', { class: 'sd' }, i < cur ? icon('check') : i === cur && bad ? icon('close') : i === cur ? icon(ic) : h('span', { text: String(i + 1) })),
      h('span', { text: label }));
  }));
}

async function viewJob(id) {
  const g = gen;
  if (!status) await refreshStatus();
  if (g !== gen) return;
  let job = null;
  const sel = { map: null, timelapse: !!(status && status.defaults && status.defaults.timelapse), bed: !(status && status.defaults) || status.defaults.bed_leveling !== false, plate: null };
  let printBtn = null, printNote = null, printTxt = null, printing = false;
  const root = h('div', { class: 'page' });
  put(view, root);
  const plateImg = {}, plateObjs = {}; // per plate number, kept across draw()

  // what is on plate n: picture and object names from the 3MF
  function platePeek(n) {
    if (!plateImg[n]) {
      plateImg[n] = h('img', { src: `api/jobs/${enc(job.id)}/plates/${n}.png`, alt: t('Plate {n}', { n }), loading: 'lazy',
        onerror: (e) => { plateImg[n] = h('div', { class: 'pic-ph' }, icon('plate', 'l')); e.target.replaceWith(plateImg[n]); } });
      plateObjs[n] = null;
      api(`api/jobs/${enc(job.id)}/plates/${n}`).then((r) => { plateObjs[n] = r.objects || []; }, () => { plateObjs[n] = []; })
        .then(() => { if (g === gen && (sel.plate || job.plate) === n) draw(); });
    }
    const objs = plateObjs[n];
    const counts = new Map();
    (objs || []).map((o) => String(o).replace(/\.(stl|3mf|obj|step)$/i, '')).forEach((o) => counts.set(o, (counts.get(o) || 0) + 1));
    return h('div', { class: 'plate-peek' },
      h('div', { class: 'pp-img' }, plateImg[n]),
      objs == null ? h('div', { class: 'sk sk-line', style: 'width:70%' })
        : objs.length ? h('ul', { class: 'pp-list' }, [...counts].map(([name, k]) => h('li', null, h('span', { text: name }), k > 1 ? h('b', { text: `×${k}` }) : null)))
          : h('span', { class: 'muted small', text: t('Object list is not available.') }));
  }

  const slotList = () => (status && status.slots) || [];
  const used = () => ((job.result && job.result.filaments) || []);
  const mapped = (f) => (sel.map && sel.map[f.id - 1] != null ? sel.map[f.id - 1] : -1);
  const slotOf = (f) => slotList().find((x) => x.slot - 1 === mapped(f));
  // problems no slot choice can fix (old jobs have only `blocking`)
  const sliceBlock = () => (job.result.slice_blocking !== undefined ? job.result.slice_blocking : job.result.blocking) || [];
  const typeClash = (f, s) => !!(s && f.type && s.type && baseType(f.type) !== baseType(s.type));

  function printBlock() {
    if (!status) return t('Printer status is not available.');
    if (sliceBlock().length) return t('Printing is blocked by the problems listed above.');
    const ps = status.printer && status.printer.state;
    if (!FREE_PRINTER.includes(ps)) return t('The printer is not free right now ({state}).', { state: PRINTER_STATE[ps] || ps || t('unknown state') });
    for (const f of used()) {
      const s = slotOf(f);
      if (!s || s.empty) return t('Select a loaded AMS slot for each filament.');
      if (typeClash(f, s)) return t('Filament {id} ({type}) does not match slot A{slot} ({slotType}).', { id: f.id, type: f.type, slot: s.slot, slotType: s.type });
    }
    return null;
  }
  function updatePrint() {
    if (!printBtn || !job || job.state !== 'ready') return;
    const why = printBlock();
    printBtn.disabled = !!why || printing;
    printTxt.textContent = why || '';
    printNote.hidden = !why;
  }
  let slotsKey = '';
  onStatus = () => {
    if (!job) return;
    if (job.state === 'ready' && JSON.stringify(slotList()) !== slotsKey) draw();
    else if (job.state === 'printing') draw();
    else updatePrint();
  };

  function filRow(f) {
    const interactive = job.state === 'ready';
    const row = h('div', { class: 'fil' },
      h('div', { class: 'l' }, swatch(f.color), h('b', { text: f.type || 'Filament' }), h('span', { class: 'muted small', text: fmtGrams(f.used_g) })));
    if (!interactive) return row;
    const s = slotOf(f);
    row.append(h('div', { class: 'slot-pick', role: 'radiogroup', 'aria-label': t('AMS slot for filament {id}', { id: f.id }) }, slotList().map((x) => {
      const on = mapped(f) === x.slot - 1;
      return h('button', { class: 'sp' + (on ? ' on' : ''), type: 'button', role: 'radio', 'aria-checked': on ? 'true' : 'false',
        disabled: !!x.empty, title: slotTitle(x),
        onclick: () => { sel.map[f.id - 1] = x.slot - 1; draw(); } },
      swatch(x.empty ? null : x.color), h('b', { text: `A${x.slot}` }), h('span', { text: x.empty ? t('empty') : x.type || '?' }));
    })));
    if (typeClash(f, s)) row.append(note('err', 'alert', t('The model wants {type}, slot A{slot} holds {slotType}. Choose a slot with the same material.', { type: f.type, slot: s.slot, slotType: s.type })));
    return row;
  }

  function draw() {
    const r = job.result;
    const st = job.state;
    const kids = [];
    kids.push(h('div', { class: 'row' }, h('a', { class: 'icon-btn tonal', href: '#/jobs', 'aria-label': t('Back to jobs') }, icon('back')),
      h('span', { style: 'flex:1' }), badge(st)));
    kids.push(h('div', { class: 'page-head' }, h('h2', { text: job.title || t('Job {id}', { id: job.id }) }),
      job.source ? h('span', { class: 'muted small', text: job.source }) : null));
    kids.push(stepper(job));

    if (['queued', 'downloading', 'slicing', 'uploading', 'starting'].includes(st)) {
      kids.push(h('div', { class: 'card flat' }, h('div', { class: 'meta', style: 'margin-bottom:10px' }, icon('refresh', 'spin'), `${JOB_STATE[st]}…`),
        h('div', { class: 'lbar indet', role: 'progressbar', 'aria-label': JOB_STATE[st] }, h('i'))));
    }
    const pr = status && status.printer;
    if (st === 'printing' && pr && RUNNING.includes(pr.state)) {
      const p = Math.round(Number(pr.progress) || 0);
      kids.push(h('a', { class: 'card prog', href: '#/printer', style: 'color:inherit;text-decoration:none' },
        ring(p, 72, 7, 'lg' + (pr.state === 'pause' ? ' pause' : ''), h('b', { text: `${p}`, style: 'font-size:1.2rem' })),
        h('div', { class: 'facts' },
          h('div', null, h('b', { text: pr.state === 'pause' ? t('Paused') : t('Printing now') }),
            h('span', { class: 'muted small', style: 'display:block', text: pr.remaining_h ? t('{time} left', { time: fmtTime(pr.remaining_h * 3600) }) : t('Open printer') }))),
        icon('chevron')));
    }
    if (job.error) kids.push(note('err', 'alert', job.error));

    if (r) {
      kids.push(h('div', { class: 'preview' }, h('img', { src: `api/jobs/${enc(job.id)}/preview.png?p=${enc(job.plate)}&s=${enc(st)}`, alt: t('Plate preview'),
        onerror: (e) => e.target.parentNode.remove() })));
      kids.push(h('div', { class: 'stats' },
        h('div', { class: 'stat' }, icon('clock'), h('b', { text: fmtTime(r.time_s) }), h('span', { text: t('print time') })),
        h('div', { class: 'stat' }, icon('weight'), h('b', { text: fmtGrams(r.weight_g) }), h('span', { text: t('filament') })),
        job.plates_count > 1 ? h('div', { class: 'stat' }, icon('plate'), h('b', { text: `${job.plate} / ${job.plates_count}` }), h('span', { text: t('plate') })) : null));
    }
    if (['ready', 'error', 'cancelled'].includes(st) && job.plates_count > 1) {
      const pb = h('button', { class: 'btn tonal', disabled: (sel.plate || job.plate) === job.plate && st === 'ready', onclick: () => act(pb, async () => {
        await api(`api/jobs/${enc(job.id)}/slice`, { method: 'POST', json: { plate: sel.plate } });
        sel.map = null;
        tick();
      }) }, icon('sparkle'), t('Re-slice'));
      kids.push(h('div', { class: 'card' }, h('div', { class: 'card-head' }, h('h3', null, icon('plate'), t('Plate'))),
        h('div', { class: 'chips', style: 'flex-wrap:wrap;margin-bottom:12px' }, Array.from({ length: job.plates_count }, (_, i) => {
          const on = (sel.plate || job.plate) === i + 1;
          return h('button', { class: 'chip' + (on ? ' on' : ''), type: 'button', onclick: () => { sel.plate = i + 1; draw(); } },
            on ? icon('check', 's') : null, t('Plate {n}', { n: i + 1 }));
        })), platePeek(sel.plate || job.plate), pb));
    }

    if (r) {
      if (r.warnings && r.warnings.length) kids.push(note('warn', 'alert', h('b', { text: t('Warnings') }), h('ul', null, r.warnings.map((w) => h('li', { text: w })))));
      if (sliceBlock().length) kids.push(note('err', 'alert', h('b', { text: t('Cannot start printing') }), h('ul', null, sliceBlock().map((w) => h('li', { text: w })))));
      if (used().length) {
        kids.push(h('div', { class: 'card' },
          h('div', { class: 'card-head' }, h('h3', null, icon('spool'), st === 'ready' ? t('Filaments and AMS slots') : t('Filaments')),
            h('span', { class: 'count', text: String(used().length) })),
          used().map(filRow)));
      }
    }

    if (st === 'ready') {
      const opt = (ic, label, sub, key) => {
        const cb = h('input', { type: 'checkbox', role: 'switch', checked: sel[key], onchange: () => { sel[key] = cb.checked; } });
        return h('label', { class: 'opt' }, h('span', { class: 'oi' }, icon(ic)),
          h('span', { class: 'ot' }, h('b', { text: label }), h('span', { text: sub })), cb);
      };
      kids.push(h('div', { class: 'card', style: 'padding-top:4px;padding-bottom:4px' },
        opt('video', 'Timelapse', t('Video from the camera during printing'), 'timelapse'),
        opt('level', t('Bed leveling'), t('Recommended, adds about a minute'), 'bed')));
      printTxt = h('div');
      printNote = h('div', { class: 'note warn', hidden: true }, icon('info'), printTxt);
      printBtn = h('button', { class: 'btn hero-btn', onclick: onPrint }, icon('play', 'fill'), t('Print now'));
      kids.push(h('div', { class: 'print-zone' }, printNote, printBtn));
    } else { printBtn = null; printNote = null; printTxt = null; }

    const acts = [];
    if (['queued', 'downloading', 'slicing', 'ready'].includes(st)) {
      const b = h('button', { class: 'btn outlined', onclick: () => act(b, async () => {
        await api(`api/jobs/${enc(job.id)}/cancel`, { method: 'POST' });
        tick();
      }) }, icon('close'), t('Cancel'));
      acts.push(b);
    }
    if (['error', 'cancelled'].includes(st) && !(job.plates_count > 1)) {
      const b = h('button', { class: 'btn tonal', onclick: () => act(b, async () => {
        await api(`api/jobs/${enc(job.id)}/slice`, { method: 'POST', json: { plate: job.plate || 1 } });
        sel.map = null;
        tick();
      }) }, icon('refresh'), t('Try again'));
      acts.push(b);
    }
    if (['ready', 'done', 'error', 'cancelled'].includes(st)) {
      const b = h('button', { class: 'btn danger', onclick: async () => {
        if (!(await confirmDialog(t('Delete job?'), [job.title || String(job.id), t('The sliced file will be deleted too.')], t('Delete'), true))) return;
        act(b, async () => { await api(`api/jobs/${enc(job.id)}`, { method: 'DELETE' }); location.hash = '#/jobs'; });
      } }, icon('trash'), t('Delete'));
      acts.push(b);
    }
    if (acts.length) kids.push(h('div', { class: 'actions' }, acts));

    slotsKey = JSON.stringify(slotList());
    put(root, kids);
    updatePrint();
  }

  async function onPrint() {
    const r = job.result;
    const lines = [['clock', `${fmtTime(r.time_s)} · ${fmtGrams(r.weight_g)}`],
      ...used().map((f) => ['spool', t('Filament {id} ({type}) → slot A{slot}', { id: f.id, type: f.type || '?', slot: mapped(f) + 1 })]),
      ['video', t('Timelapse: {value}', { value: sel.timelapse ? t('yes') : t('no') })],
      ['level', t('Bed leveling: {value}', { value: sel.bed ? t('yes') : t('no') })],
      t('Make sure the printer bed is empty.')];
    if (printing) return;
    printing = true; // also blocks a redrawn button while the dialog is open
    updatePrint();
    let sent = false;
    try {
      if (!(await confirmDialog(t('Start printing “{title}”?', { title: job.title || job.id }), lines, t('Start print'), false, 'printer'))) return;
      await api(`api/jobs/${enc(job.id)}/print`, { method: 'POST', json: { ams_mapping: sel.map.slice(), timelapse: sel.timelapse, bed_leveling: sel.bed } });
      sent = true;
      toast(t('Starting print…'));
    } catch (e) { fail(e); } finally {
      printing = false;
      if (g === gen) { if (sent) tick(); else updatePrint(); }
    }
  }

  async function tick() {
    clearTimeout(timer);
    try {
      job = await api(`api/jobs/${enc(id)}`);
    } catch (e) {
      if (g !== gen) return;
      if (!job) {
        put(root, h('a', { class: 'btn text', href: '#/jobs', style: 'align-self:flex-start' }, icon('back'), t('Jobs')), note('err', 'alert', e.message));
        return;
      }
      fail(e); poll(tick, 4000); return;
    }
    if (g !== gen) return;
    if (job.state === 'ready') {
      if (!sel.map) {
        const maxId = Math.max(0, ...used().map((f) => f.id));
        const m = ((job.result && job.result.mapping) || []).slice(0, maxId);
        while (m.length < maxId) m.push(-1);
        sel.map = m;
      }
    } else sel.map = null;
    if (!sel.plate) sel.plate = job.plate;
    draw();
    if (ACTIVE.includes(job.state)) poll(tick, job.state === 'printing' ? 5000 : 2000);
  }
  tick();
}

/* ---------- Účet ---------- */

async function viewAccount() {
  const g = gen;
  await refreshStatus();
  if (g !== gen) return;
  const auth = (status && status.auth) || {};
  const box = h('div', { class: 'page', style: 'animation:none' });
  put(view, page(box));
  const privacy = () => note('info', 'shield', t('Your password is never stored. After you log in with the e-mail code, the add-on stores only an access token, and only in Home Assistant, not in the browser.'));

  function drawLoggedIn() {
    const btn = h('button', { class: 'btn danger', onclick: async () => {
      if (!(await confirmDialog(t('Log out of MakerWorld?'), [t('The token will be deleted from the add-on. Likes and downloads will stop working.')], t('Log out'), true, 'logout'))) return;
      act(btn, async () => { await api('api/auth/logout', { method: 'POST' }); toast(t('Logged out.')); await refreshStatus(); drawLoggedOut(); });
    } }, icon('logout'), t('Log out'));
    put(box,
      pageHead(t('Account'), 'MakerWorld'),
      h('div', { class: 'card profile' }, avatar(auth.user, 'xl'), h('h2', { text: auth.user || '?' }),
        h('span', { class: 'badge ok' }, icon('check'), t('Logged in')),
        auth.since ? h('span', { class: 'muted small', text: t('since {date}', { date: fmtDate(auth.since) }) }) : null, btn),
      h('div', { class: 'card' },
        h('a', { class: 'opt', href: '#/browse', style: 'color:inherit;text-decoration:none' }, h('span', { class: 'oi' }, icon('heart')),
          h('span', { class: 'ot' }, h('b', { text: t('My likes and favorites') }), h('span', { text: t('Find them in Discover') })), icon('chevron')),
        h('a', { class: 'opt', href: '#/printer', style: 'color:inherit;text-decoration:none' }, h('span', { class: 'oi' }, icon('printer')),
          h('span', { class: 'ot' }, h('b', { text: t('Printer') }), h('span', { text: t('Camera, temperatures and AMS') })), icon('chevron'))),
      privacy());
  }

  function drawLoggedOut(email) {
    const emailIn = h('input', { type: 'email', inputmode: 'email', autocomplete: 'email', placeholder: t('Bambu Lab account e-mail'), value: email || '', 'aria-label': t('E-mail') });
    const sendBtn = h('button', { class: 'btn filled block', type: 'submit' }, icon('mail'), h('span', { text: t('Send code') }));
    const codeIn = h('input', { type: 'text', class: 'otp', inputmode: 'numeric', autocomplete: 'one-time-code', pattern: '[0-9]*', placeholder: '••••••', maxlength: '12', 'aria-label': t('Code from the e-mail') });
    const loginBtn = h('button', { class: 'btn filled block', type: 'submit' }, icon('key'), t('Sign in'));
    const bars = h('div', { class: 'stepper', 'aria-hidden': 'true' }, h('i', { class: 'on' }), h('i'));
    const step2 = h('form', { class: 'card stack', hidden: true, onsubmit: (e) => {
      e.preventDefault();
      const code = codeIn.value.trim();
      if (!code) return;
      act(loginBtn, async () => {
        const res = await api('api/auth/login', { method: 'POST', json: { email: emailIn.value.trim(), code } });
        toast(t('Logged in.'));
        await refreshStatus();
        if (g !== gen) return;
        Object.assign(auth, { logged_in: true, user: res.user }, status && status.auth && status.auth.logged_in ? status.auth : {});
        drawLoggedIn();
      });
    } }, h('b', null, t('2. Code from the e-mail')), h('label', { class: 'field box' }, codeIn), loginBtn);
    const step1 = h('form', { class: 'card stack', onsubmit: (e) => {
      e.preventDefault();
      const em = emailIn.value.trim();
      if (!em) return;
      act(sendBtn, async () => {
        await api('api/auth/send_code', { method: 'POST', json: { email: em } });
        toast(t('The code was sent to your e-mail.'));
        step2.hidden = false;
        bars.lastChild.classList.add('on');
        sendBtn.lastChild.textContent = t('Send again');
        sendBtn.className = 'btn tonal block';
        codeIn.focus();
      });
    } }, h('b', null, t('1. E-mail')), h('label', { class: 'field box' }, icon('mail'), emailIn), sendBtn);
    put(box,
      h('div', { class: 'login-hero' }, h('div', { class: 'bubble' }, icon('user')),
        h('h1', { text: t('Logging in to MakerWorld') }),
        h('p', { class: 'muted', text: t('For your likes, favorite models and profile downloads. You log in with a code from an e-mail, no password.') }), bars),
      step1, step2, privacy());
  }

  if (auth.logged_in) drawLoggedIn(); else drawLoggedOut();
}

/* ---------- start ---------- */

document.documentElement.lang = LANG;
document.querySelectorAll('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n); });
document.querySelectorAll('[data-i18n-aria]').forEach((el) => { el.setAttribute('aria-label', t(el.dataset.i18nAria)); });

refreshStatus();
setInterval(refreshStatus, 10000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshStatus(); });
route();
