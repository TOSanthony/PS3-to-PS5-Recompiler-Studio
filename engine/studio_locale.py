"""Offline UI catalogues and language preferences."""
from functools import lru_cache
import json
import os
from pathlib import Path
import re
from string import Formatter


DEFAULT = "en-US"
LANGUAGES = {
    "en-US": "English (US)", "en-GB": "English (UK)", "it-IT": "Italiano",
    "ar-AE": "العربية", "cs-CZ": "Čeština", "da-DK": "Dansk", "de-DE": "Deutsch",
    "el-GR": "Ελληνικά", "es-419": "Español (Latinoamérica)", "es-ES": "Español (España)",
    "fi-FI": "Suomi", "fr-CA": "Français (Canada)", "fr-FR": "Français (France)", "hu-HU": "Magyar",
    "id-ID": "Bahasa Indonesia", "ja-JP": "日本語", "ko-KR": "한국어", "nl-NL": "Nederlands",
    "no-NO": "Norsk (bokmål)", "pl-PL": "Polski", "pt-BR": "Português (Brasil)",
    "pt-PT": "Português (Portugal)", "ro-RO": "Română", "ru-RU": "Русский", "sv-SE": "Svenska",
    "th-TH": "ไทย", "tr-TR": "Türkçe", "uk-UA": "Українська", "vi-VN": "Tiếng Việt",
    "zh-CN": "简体中文", "zh-TW": "繁體中文",
    "bg-BG": "Български", "bn-BD": "বাংলা", "ca-ES": "Català", "et-EE": "Eesti",
    "fa-IR": "فارسی", "fil-PH": "Filipino", "he-IL": "עברית", "hi-IN": "हिन्दी",
    "hr-HR": "Hrvatski", "lt-LT": "Lietuvių", "lv-LV": "Latviešu", "ms-MY": "Bahasa Melayu",
    "sk-SK": "Slovenčina", "sl-SI": "Slovenščina", "sr-RS": "Српски", "sw-KE": "Kiswahili",
    "ta-IN": "தமிழ்", "ur-PK": "اُردُو",
}
LANGUAGE_CODES = {name: code for code, name in LANGUAGES.items()}
PREFERENCE = Path(os.environ.get("RECOMPILER_DATA") or (Path.home() / ".local/share/recompiler-studio")) / "language.txt"


EN = {
    "Premi il touchpad a sinistra, al centro o a destra.": "Press the left, center or right side of the touchpad.",
    "Trofei   ·   RPCN   ·   Impostazioni di rete": "Trophies   ·   RPCN   ·   Network settings",
    "Update (PKG)": "Update (PKG)",
    "Il PKG selezionato è cambiato. Selezionalo di nuovo.": "The selected PKG has changed. Select it again.",
    "Nessun risultato": "No results found", "Database non disponibile": "Database unavailable",
    "Interprete PPU coerente": "Coherent PPU interpreter",
    "Diagnostica RSX": "RSX diagnostics",
    "Interprete PPU coerente: seleziona Interpreter (static) su entrambi i profili e disattiva la rigenerazione LLVM.":
        "The coherent PPU interpreter requires Interpreter (static) in both profiles with LLVM regeneration disabled.",
    "Gioco": "Game", "Grafica": "Graphics", "CPU e SPU": "CPU and SPU", "Audio": "Audio",
    "Sistema e input": "System and input", "Avanzate": "Advanced",
    "Copertine e audio": "Artwork and audio", "Update e DLC": "Updates and DLC", "Verifica": "Verify",
    "Importa profilo": "Import profile", "Esporta profilo": "Export profile", "Prepara gioco": "Prepare game",
    "Sfoglia": "Browse", "Dump PS3": "PS3 dump", "Cartella del dump": "Dump folder",
    "Nessun dump selezionato.": "Select a PS3 dump folder.",
    "Seleziona un dump PS3, oppure inizia dal profilo grafico.": "Select a PS3 dump or start with a graphics profile.",
    "ISO di riferimento": "Reference ISO", "File IRD": "IRD file", "Chiave disco locale": "Local disc key",
    "Verifica dati disco": "Verify disc data", "Runtime e destinazione": "Runtime and destination",
    "Compatibilità RPCS3": "RPCS3 compatibility",
    "Cerca il titolo per ID e importa le impostazioni grafiche del Wiki nel profilo selezionato.":
        "Look up the game by ID and import the Wiki graphics settings into the selected profile.",
    "Apri lista compatibilità": "Open compatibility list",
    "Importa consigli grafici": "Import recommended graphics",
    "Database locale (facoltativo)": "Local database (optional)",
    "Database RPCS3 locale": "Local RPCS3 database", "Database RPCS3 online": "Online RPCS3 database",
    "Consigli grafici RPCS3": "RPCS3 graphics recommendations", "Impostazioni fuori profilo": "Settings outside this profile",
    "Nessuna impostazione grafica importabile per questo ID.": "No importable graphics settings for this ID.",
    "Impostazioni applicate al profilo. Usa Prepara gioco per scriverle nel dump.":
        "Settings applied to the profile. Use Prepare game to write them to the dump.",
    "Cerco le impostazioni RPCS3…": "Looking up RPCS3 settings…",
    "Scarica patch RPCS3": "Download RPCS3 patches", "Gestisci patch del gioco": "Manage game patches",
    "Scarico le patch RPCS3…": "Downloading RPCS3 patches…", "Cerco le patch del titolo…": "Looking up game patches…",
    "Catalogo patch scaricato.": "Patch catalog downloaded.",
    "Il catalogo patch è già aggiornato.": "The patch catalog is already up to date.",
    "Nessuna patch per questo ID e versione.": "No patches for this ID and version.",
    "Versione sconosciuta": "Unknown version",
    "La selezione salvata viene usata da Prepara dati privati.": "Prepare private data uses the saved selection.",
    "Selezione patch salvata.": "Patch selection saved.", "Annulla": "Cancel",
    "Applica selezione": "Apply selection", "Salva selezione": "Save selection", "Attivo": "On", "Disattivo": "Off",
    "Runtime PS5 (eboot.bin)": "PS5 runtime (eboot.bin)", "Metadati PS5 (param.json)": "PS5 metadata (param.json)",
    "EBOOT esterno (facoltativo)": "External EBOOT (optional)",
    "Lascia il campo vuoto per generare EBOOT dal core incluso.": "Leave this empty to generate the EBOOT from the bundled core.",
    "Core PS5 incluso. Target firmware 4.xx.": "Built-in PS5 core. Target firmware 4.xx.",
    "PPSA assegnato al titolo": "Assigned PS5 title ID (PPSA)",
    "PPSA (automatico se vuoto)": "PPSA (automatic when blank)",
    "param.json esistente (facoltativo)": "Existing param.json (optional)",
    "Inserisci il PPSA assegnato al titolo o scegli un param.json.": "Enter the assigned PPSA or select a param.json file.",
    "Firmware locale (dev_flash)": "Local firmware (dev_flash)", "Titolo nel menu PS5": "PS5 menu title",
    "Firmware PS3 (.PUP)": "PS3 firmware (.PUP)",
    "File firmware PS3": "PS3 firmware file",
    "Scarica firmware PS3 4.93": "Download PS3 firmware 4.93",
    "Scarico il firmware PS3 4.93…": "Downloading PS3 firmware 4.93…",
    "Preparo il firmware PS3…": "Preparing PS3 firmware…",
    "Estraggo dev_flash dal firmware PS3…": "Extracting dev_flash from PS3 firmware…",
    "Il firmware PS3 è pronto.": "PS3 firmware is ready.",
    "Il firmware PS3 PUP è incompleto o non valido.": "The PS3 firmware PUP is incomplete or invalid.",
    "Il controllo d’integrità del firmware PS3 è fallito.": "The PS3 firmware integrity check failed.",
    "Un archivio dev_flash del firmware PS3 non è valido.": "A dev_flash archive in the PS3 firmware is invalid.",
    "La versione del firmware PS3 non è riconosciuta.": "The PS3 firmware version is unrecognised.",
    "Il firmware PS3 non contiene gli archivi dev_flash attesi.": "The PS3 firmware is missing the expected dev_flash archives.",
    "Il firmware PS3 contiene un percorso non valido per Windows.": "The PS3 firmware contains a path that is invalid on Windows.",
    "Il dev_flash estratto è incompleto.": "The extracted dev_flash is incomplete.",
    "La cache firmware di Studio è incompleta.": "The Studio firmware cache is incomplete.",
    "L’impronta del firmware scaricato non corrisponde.": "The downloaded firmware hash does not match.",
    "Il download firmware ha restituito un reindirizzamento inatteso.": "The firmware download returned an unexpected redirect.",
    "La dimensione del firmware scaricato non corrisponde.": "The downloaded firmware size does not match.",
    "Impossibile scaricare il firmware PS3. Seleziona un file PUP locale.": "Could not download PS3 firmware. Select a local PUP file.",
    "Gli ID PS5 automatici disponibili sono esauriti.": "No automatic PS5 IDs remain available.",
    "L’assegnazione PPSA richiede un ID gioco PS3 valido.": "PPSA assignment requires a valid PS3 game ID.",
    "Inserisci un PPSA valido o lascia il campo vuoto.": "Enter a valid PPSA or leave the field blank.",
    "Il registro degli ID PS5 di Studio è illeggibile.": "Studio's PS5 title ID registry could not be read.",
    "Questo PPSA appartiene già a un altro gioco PS3 nel registro di Studio.": "This PPSA already belongs to another PS3 game in Studio.",
    "Il PPSA del param.json deve corrispondere a quello del dump preparato.": "The PPSA in param.json must match the prepared dump.",
    "Uscita video PS5": "PS5 video output", "Attiva il profilo PS5 Pro nella cartella generata": "Activate the PS5 Pro profile in the prepared folder",
    "Lavora direttamente nella cartella del dump (scelta predefinita)": "Work directly in the dump folder (default)",
    "Nuova cartella (facoltativa)": "New folder (optional)",
    "Target firmware 4.xx. I driver provengono dall’EBOOT e dai moduli del runtime selezionato.":
        "Target firmware 4.xx. Drivers come from the selected EBOOT and runtime modules.",
    "Se il dump è già preparato, aggiorna profili e risorse selezionate. I file sostituiti vengono conservati per il ripristino.":
        "For a prepared dump, update the selected resources and profiles. Replaced files are backed up for rollback.",
    "L’app confronta il codice IRD con il dump e controlla il formato della chiave. Per preparare il gioco, seleziona la cartella già estratta.":
        "The app compares the IRD disc ID and validates the key format. Select an extracted dump folder to prepare the title.",
    "Rendering nominale ": "Nominal rendering ", "Rendering rigoroso attivo · scala disabilitata": "Strict rendering enabled · scaling disabled",
    "Inserisci una scala valida per il rendering.": "Enter a valid rendering scale.",
    "100% · Base PS3": "100% · PS3 base", "* A partire da 1280×720.": "* Based on 1280×720.",
    "Modalità condivise da PS5 base e Pro": "Modes shared by PS5 base and Pro",
    "Modalità SPU": "SPU mode", "DualSense · predefinito": "DualSense · default",
    "Isolamento del compilatore SPU LLVM (sperimentale)": "Isolate the SPU LLVM compiler (experimental)",
    "Rigenerazione PPU LLVM (sperimentale)": "Regenerate PPU LLVM modules (experimental)",
    "Il core usa ScePad e abilita accelerometro e giroscopio quando l’API della PS5 è disponibile. I giochi compatibili leggono i dati come Sixaxis.":
        "The core uses ScePad and enables the accelerometer and gyro when the PS5 API is available. Compatible games receive Sixaxis motion.",
    "Buffer, volume e time stretching sono impostazioni del profilo.": "Buffering, volume and time stretching are saved in the profile.",
    "Ripristina questa sezione": "Reset this section",
    "Impostazioni · ": "Settings · ",
    "Risoluzione base PS3": "PS3 base resolution", "Scala di rendering (%)": "Rendering scale (%)",
    "Soglia di scaling": "Scaling threshold", "Rapporto d’aspetto": "Aspect ratio",
    "Limite fotogrammi": "Frame limit", "VBlank guest (Hz)": "Guest VBlank (Hz)",
    "Anti-aliasing (MSAA)": "Anti-aliasing (MSAA)", "Filtro anisotropico (0 = Auto)": "Anisotropic filtering (0 = Auto)",
    "Compilazione shader": "Shader mode", "Qualità shader": "Shader quality", "Filtro di uscita": "Output scaling",
    "ZCULL precisa": "Precise ZCULL", "Sincronizzazione ZCULL rilassata": "Relaxed ZCULL sync",
    "Rendering rigoroso": "Strict rendering", "Scrivi buffer colore": "Write color buffers", "Leggi buffer colore": "Read color buffers",
    "Scrivi buffer profondità": "Write depth buffer", "Leggi buffer profondità": "Read depth buffer",
    "RSX multithread": "Multithreaded RSX", "Streaming asincrono texture": "Asynchronous texture streaming",
    "Limite allocazioni VRAM (MB)": "VRAM allocation limit (MB)",
    "Da 1280×720, 200% = 1440p e 300% = 4K. L’uscita HDMI è separata.":
        "With a 1280×720 base, 200% = 1440p and 300% = 4K. HDMI output is set separately.",
    "512 mantiene alla scala originale più buffer piccoli.": "512 keeps more small buffers at their original scale.",
    "Può cambiare la velocità del gioco. Non imposta la frequenza della TV.": "This may change game speed. Set TV refresh separately.",
    "Decoder PPU": "PPU decoder", "Decoder SPU": "SPU decoder", "Precisione XFloat": "XFloat accuracy",
    "Dimensione blocchi SPU": "SPU block size", "Thread SPU preferiti (0 = Auto)": "Preferred SPU threads (0 = Auto)",
    "Thread compilazione LLVM (0 = Auto)": "LLVM compile threads (0 = Auto)",
    "Preemption CPU per fotogramma": "CPU preemptions per frame", "Precompilazione LLVM": "LLVM precompilation",
    "Cache SPU": "SPU cache", "Reservation SPU precise": "Accurate SPU reservations", "DMA SPU preciso": "Accurate SPU DMA",
    "Stime vettoriali PPU precise": "Accurate PPU vector estimates", "Reservation RSX precise": "Accurate RSX reservations",
    "Precisione FIFO RSX": "RSX FIFO accuracy", "Layout audio": "Audio layout", "Porta audio guest": "Guest audio port",
    "Volume (%)": "Volume (%)", "Buffer audio": "Audio buffering", "Durata buffer (ms)": "Buffer duration (ms)",
    "Soglia time stretching (%)": "Time stretching threshold (%)", "Converti in PCM a 16 bit": "Convert to 16-bit PCM",
    "Lingua guest di riserva": "Fallback guest language", "Il core usa la lingua della PS5 quando disponibile.":
        "The core uses the PS5 system language when available.",
    "Conferma guest": "Guest confirm button", "Formato data": "Date format", "Formato orario": "Time format",
    "Gestione controller": "Controller mode", "Mantieni controller connessi": "Keep controllers connected",
    "Overlay riservato al giocatore 1": "Lock overlay to player 1", "Limita la cache su disco": "Limit disk cache",
    "Limite cache (MB)": "Cache limit (MB)", "Supporto tiling RSX": "RSX tiling",
    "Disattiva cache vertici": "Disable vertex cache", "Confronto profondità speciale": "Special depth comparison",
    "Resolve MSAA hardware": "Hardware MSAA resolve", "Disattiva scaling blit": "Disable blit scaling",
    "Overlay prestazioni": "Performance overlay", "Grafico FPS": "FPS chart", "Grafico frametime": "Frame-time chart",
    "Usa artwork nella schermata shader": "Use artwork on shader loading screen",
    "Oscuramento artwork (%)": "Artwork dimming (%)", "Sfocatura artwork (%)": "Artwork blur (%)",
    "Anteprima e conversione": "Preview and convert",
    "L’icona viene adattata a PNG 512×512. Gli sfondi vengono adattati a 4K e convertiti in DDS BC7.":
        "The icon is fitted to a 512×512 PNG. Backgrounds are fitted to 4K and converted to BC7 DDS.",
    "Importa risorse dal dump": "Import disc artwork", "Aggiorna anteprime": "Refresh previews",
    "ICON0 · icona": "ICON0 · icon", "PIC0 · schermata PS5": "PIC0 · PS5 artwork", "PIC1 · sfondo PS5": "PIC1 · PS5 background",
    "Nessuna immagine": "No image", "Schermata di compilazione PS3": "PS3 compilation screen",
    "Anteprima di PIC0 per lingua. Il runtime seleziona la variante usando la lingua della PS5.":
        "Browse PIC0 by language. The runtime selects the variant using the PS5 system language.",
    "Lingua anteprima": "Preview language", "Anteprima audio": "Audio preview",
    "Ascolta SND0 originale. La preparazione converte AT3 in ATRAC9 stereo a 48 kHz.":
        "Play the original SND0. Preparation converts AT3 to 48 kHz stereo ATRAC9.",
    "SND0 (AT3 o AT9)": "SND0 (AT3 or AT9)", "Ascolta": "Play", "Ferma": "Stop", "Esporta AT9": "Export AT9",
    "Update, DLC e patch": "Updates, DLC and patches",
    "Importa update e DLC in PKG": "Import PKG updates and DLC",
    "Seleziona uno o più PKG dello stesso gioco. Studio li estrae nella cartella dati del dump.":
        "Select one or more PKGs for this game. Studio extracts them into the dump's data folder.",
    "Importa file PKG": "Import PKG files", "Leggo i PKG PS3…": "Reading PS3 PKGs…", "PKG importati": "PKGs imported",
    "Usa i dati importati dai PKG oppure scegli una cartella già estratta per lo stesso ID.":
        "Use data imported from PKGs or select an extracted folder for the same ID.",
    "Cartella estratta (facoltativa)": "Extracted folder (optional)", "Patch YAML": "Patch YAML", "Opzioni patch YAML": "Patch options YAML",
    "Nuova cartella dati": "New data folder", "Utente locale PS3": "Local PS3 user", "Scegli RAP / EDAT locali": "Select local RAP / EDAT files",
    "Nessun file selezionato": "No files selected", "Prepara dati privati": "Prepare private data",
    "Update in formato BIN": "BIN update",
    "Prepara gioco genera UPDATE.BIN ed EBOOT dagli update PKG importati. Puoi anche esportare l’archivio e il manifest.":
        "Prepare game creates UPDATE.BIN and the EBOOT from imported update PKGs. You can also export the archive and manifest.",
    "Genera UPDATE.BIN e il manifest. La coppia va usata con un EBOOT compilato con quel manifest.":
        "Generate UPDATE.BIN with its manifest. Use an EBOOT compiled with the matching manifest.",
    "Nuova cartella update": "New update folder", "Crea UPDATE.BIN e manifest": "Create UPDATE.BIN and manifest",
    "Cartella UPDATE.BIN": "UPDATE.BIN folder", "Verifica update ed EBOOT": "Verify update and EBOOT",
    "Diagnostica locale": "Local diagnostics", "Log del runtime": "Runtime log", "Leggi eventi del core": "Read core events",
    "Cache del titolo": "Title cache", "Cartella titolo PS5": "PS5 title folder", "Programma pulizia": "Schedule cleanup",
    "Rimuovi richiesta": "Remove request", "Audit runtime 4.xx": "4.xx runtime audit",
    "Richiedi al runtime la pulizia della cache del titolo al prossimo avvio. Dopo l’avvio di pulizia, rimuovi la richiesta da qui.":
        "Ask the runtime to clear the title cache at next boot. Remove the request here after the cleanup run.",
    "Confronta le importazioni di due ELF convertiti e i moduli del firmware 4.xx locale.":
        "Compare imports from two converted ELFs with modules in a local 4.xx firmware sample.",
    "ELF del runtime": "Runtime ELF", "ELF di riferimento 4.xx": "4.xx reference ELF",
    "Cartella campione 4.xx": "4.xx sample folder", "Controlla importazioni": "Check imports",
    "Tutti i file": "All files", "Nuova cartella": "New folder", "Operazione da verificare": "Check operation",
    "Preparazione interrotta": "Preparation stopped", "Pulizia cache": "Cache cleanup",
    "Programmare la pulizia di questo titolo al prossimo avvio?": "Schedule cleanup for this title at the next boot?",
    "Preparo il titolo…": "Preparing the title…", "Aggiorno la cartella del gioco…": "Updating the game folder…",
    "Copia del runtime e del firmware locale…": "Copying the runtime and local firmware…",
    "Copio il firmware locale…": "Copying local firmware…",
    "Genero EBOOT dal core incluso…": "Generating the EBOOT from the bundled core…",
    "Copia del dump nella nuova cartella…": "Copying the dump to the new folder…",
    "Aggiorno profili, risorse e contenuti selezionati…": "Updating selected profiles, artwork and content…",
    "Preparo l’anteprima audio…": "Preparing audio preview…", "Riproduzione SND0 in corso.": "Playing SND0.",
    "Converto audio in ATRAC9…": "Converting audio to ATRAC9…", "Preparo i dati privati…": "Preparing private data…",
    "Creo l’archivio dell’update…": "Creating the update archive…", "Controllo update ed EBOOT…": "Checking update and EBOOT…",
    "Verifico le importazioni del runtime…": "Checking runtime imports…",
    "Richiesta di pulizia salvata.": "Cleanup request saved.", "Richiesta di pulizia rimossa.": "Cleanup request removed.",
    "Attendi il completamento della copia in corso.": "Wait for the current copy to finish.",
    "Risorse del dump selezionate.": "Imported artwork and audio from the dump.",
    "Formato chiave valido": "Key file format is valid",
    "La chiave corrisponde all’IRD.": "The disc key matches the IRD.",
    "La chiave non corrisponde all’IRD.": "The disc key does not match the IRD.",
    "IRD danneggiato o non valido.": "The IRD file is damaged or invalid.",
}


EN.update({
    "Lingua dell’app": "App language", "Dal param.json": "From param.json", "Ibrido": "Hybrid",
    "Background": "Background", "Standard": "Standard", "Disabled": "Disabled", "Adaptive": "Adaptive",
    "Full": "Full", "High": "High", "Low": "Low", "Ultra": "Ultra", "Off": "Off",
    "Infinite": "Unlimited", "Display": "Display", "PS3 Native": "PS3 native",
    "Accurate": "Accurate", "Approximate": "Approximate", "Relaxed": "Relaxed",
    "Inaccurate": "Inaccurate", "Safe": "Safe", "Automatic": "Automatic",
    "Single-threaded": "Single-threaded", "Multi-threaded": "Multi-threaded",
    "Enter with cross": "Confirm with cross", "Enter with circle": "Confirm with circle",
    "Interpreter (static)": "Interpreter (static)", "Interpreter (dynamic)": "Interpreter (dynamic)",
    "Recompiler (LLVM)": "Recompiler (LLVM)", "Recompiler (ASMJIT)": "Recompiler (AsmJit)",
    "Async Recompiler with Shader Interpreter": "Async recompiler with shader interpreter",
    "Async Recompiler (multi-threaded)": "Async recompiler (multi-threaded)",
    "Legacy Recompiler (single-threaded)": "Legacy recompiler (single-threaded)",
    "Shader Interpreter only": "Shader interpreter only", "Nearest": "Nearest neighbour", "Bilinear": "Bilinear",
    "Ordered & Atomic": "Ordered and atomic", "Atomic": "Atomic", "Fast": "Fast",
    "Immagine disco": "Disc image", "Metadati disco": "Disc metadata", "Chiave disco": "Disc key",
    "Eseguibile runtime": "Runtime executable", "Metadati PS5": "PS5 metadata",
    "Immagine": "Image", "Audio del titolo": "Title audio", "Licenze locali": "Local licences",
    "Opzioni patch": "Patch options", "Profilo YAML": "YAML profile",
    "il dump PS3": "the PS3 dump", "il runtime PS5": "the PS5 runtime",
    "la nuova cartella": "the new folder", "i dati privati": "the private data",
    "i dati installati in RPCS3": "the data installed in RPCS3", "l’update": "the update", "il log": "the log",
    "il titolo PS5": "the PS5 title", "l’ELF del runtime": "the runtime ELF",
    "l’ELF di riferimento": "the reference ELF", "il campione firmware 4.xx": "the 4.xx firmware sample",
    "Impossibile aprire il browser predefinito.": "The default browser could not be opened.",
    "È già in corso una preparazione.": "An operation is already in progress.",
    "Seleziona un file audio del titolo.": "Select an audio file for the title.",
    "Scegli un file di destinazione diverso dalla sorgente.": "Choose a destination file different from the source.",
    "Importa prima un PKG di update con EBOOT PS3 oppure scegli una cartella di update estratta.":
        "Import an update PKG with a PS3 EBOOT or choose an extracted update folder.",
    "Il dump o il profilo è cambiato. Avvia nuovamente l’importazione.":
        "The dump or profile changed. Start the import again.",
    "Il dump o l’update è cambiato. Riapri il gestore patch.": "The dump or update changed. Reopen the patch manager.",
    "La cartella installata non corrisponde al TITLE_ID del dump.": "The installed folder does not match the dump's TITLE_ID.",
    "Il campione selezionato non è un firmware 4.xx.": "The selected firmware sample is outside the 4.xx series.",
    "Il candidato richiede importazioni o moduli assenti dal riferimento 4.xx.":
        "The candidate requires imports or modules absent from the 4.xx reference.",
    "Tabelle ELF PS5 non riconosciute.": "The PS5 ELF tables could not be recognised.",
    "Audit statico 4.xx superato. Compatibilità su console da provare.":
        "The 4.xx static audit passed. Console compatibility still needs testing.",
    "Il codec di SND0.at9 non risulta ATRAC9.": "SND0.at9 does not contain ATRAC9 audio.",
    "Profilo YAML superiore a 1 MB.": "The YAML profile exceeds 1 MB.",
    "Il profilo deve essere un documento YAML con sezioni.": "The profile must be a YAML document with sections.",
    "Scegli un file locale, senza collegamenti.": "Choose a regular local file.",
    "Scegli una nuova cartella con una cartella superiore esistente.": "Choose a new folder under an existing folder.",
    "La destinazione deve essere esterna alle cartelle di origine.": "Choose a destination outside the source folders.",
    "param.json troppo grande.": "param.json is too large.",
    "Seleziona un param.json PS5 con PPSA valido assegnato al titolo.": "Select a PS5 param.json with a valid PPSA title ID.",
    "contentId e titleId nel param.json devono corrispondere.": "The contentId and titleId in param.json must match.",
    "localizedParameters non valido.": "Invalid localizedParameters.",
    "Lingua predefinita del param.json non valida.": "Invalid default language in param.json.",
    "Titolo localizzato non valido.": "Invalid localised title.",
    "attribute3 non valido nel param.json.": "Invalid attribute3 in param.json.",
    "La rigenerazione PPU richiede il decoder LLVM in entrambi i profili.":
        "PPU regeneration requires the LLVM decoder in both profiles.",
    "I profili SPU ibrido, background e isolato richiedono il decoder LLVM.":
        "Hybrid, background and isolated SPU modes require the LLVM decoder.",
    "Seleziona l’eboot.bin di un runtime PS5 già preparato.": "Select eboot.bin from a prepared PS5 runtime.",
    "Seleziona una cartella dev_flash con sys/external.": "Select a dev_flash folder containing sys/external.",
    "Usa sorgenti di runtime e firmware esterne al dump da preparare.": "Choose runtime and firmware sources outside the target dump.",
    "L’utente locale deve avere otto cifre.": "The local user ID must have eight digits.",
    "Scegli i dati privati da preparare.": "Choose the private data to prepare.",
    "Seleziona un titolo PS5 preparato con il recompiler.": "Select a PS5 title prepared with the recompiler.",
    "Il marker della cache punta a un collegamento.": "The cache marker points to a link.",
    "Il profilo contiene ancore o tag YAML personalizzati.": "The profile contains custom YAML anchors or tags.",
    "Seleziona un file ISO locale valido.": "Select a valid local ISO file.",
    "Intestazione IRD non valida o non supportata.": "The IRD header is invalid or unsupported.",
    "Chiave disco con formato non riconosciuto.": "The disc key format is unrecognised.",
    "SND0 deve essere un file ATRAC9 (RIFF/WAVE) già convertito.": "SND0 must be a converted ATRAC9 (RIFF/WAVE) file.",
    "L’eboot.bin deve essere quello del runtime PS5 preparato per il launcher.":
        "Select the eboot.bin of the PS5 runtime prepared for your launcher.",
    "Formato licenza locale non valido.": "Invalid local licence format.",
    "Due licenze hanno lo stesso nome.": "Two licences have the same file name.",
    "Il percorso del marker non è un file vuoto.": "The marker path does not contain an empty file.",
    "Il YAML contiene una chiave duplicata o non valida.": "The YAML contains a duplicate or invalid key.",
    "Il profilo contiene troppe sezioni annidate.": "The profile contains too many nested sections.",
    "Seleziona un’immagine PNG, JPEG, WebP o DDS.": "Select a PNG, JPEG, WebP or DDS image.",
    "Il decoder non ha prodotto campioni audio.": "The decoder did not produce audio samples.",
    "Manifest dell’update troppo grande.": "The update manifest is too large.",
    "Manifest UPDATE.BIN non valido.": "Invalid UPDATE.BIN manifest.",
    "Hash dell’archivio non valido nel manifest.": "Invalid archive checksum in the manifest.",
    "UPDATE.BIN non corrisponde al manifest.": "UPDATE.BIN does not match its manifest.",
    "L’EBOOT selezionato non contiene il manifest di questo update.": "The selected EBOOT lacks this update's manifest.",
    "La cartella del gioco punta a un collegamento.": "The game folder points to a link.",
    "La cartella dei ripristini punta a un collegamento.": "The backups folder points to a link.",
    "Per modificare un dump già pronto seleziona il suo eboot.bin.": "Select the prepared dump's own eboot.bin to edit it.",
    "Immagine superiore a 40 megapixel.": "The image exceeds 40 megapixels.",
    "I file PS3 originali restano nella cartella del dump.": "The original PS3 files stay in the dump folder.",
    "L’indice dei file dell’update punta a un collegamento.": "The update file index points to a link.",
    "L’indice dei file dell’update è troppo grande.": "The update file index is too large.",
    "L’indice dei file dell’update non è valido.": "The update file index is invalid.",
    "Il PKG contiene un percorso non valido per Windows.": "The PKG contains a path that is invalid on Windows.",
    "La cartella dei dati privati punta a un collegamento.": "The private data folder points to a link.",
    "Seleziona da uno a 64 PKG.": "Select between 1 and 64 PKG files.",
    "Seleziona un pacchetto PS3 nel formato PKG.": "Select a PS3 package in PKG format.",
    "Il PKG è incompleto oppure le dimensioni dichiarate sono errate.": "The PKG is incomplete or has invalid size information.",
    "Il PKG non contiene un ID PS3 valido.": "The PKG does not contain a valid PS3 title ID.",
    "Il PKG non è un pacchetto dati PS3 di gioco.": "The PKG is not a PS3 game-data package.",
    "L’update richiede il PARAM.SFO del titolo con una versione valida.": "The update requires the title's PARAM.SFO with a valid version.",
    "Il PKG contiene un altro eseguibile di gioco. Seleziona un update o un DLC.":
        "The PKG contains another game executable. Select an update or DLC.",
    "Il PKG si interrompe prima della fine dei dati.": "The PKG ends before all data could be read.",
    "Una voce PKG supera i limiti dell’archivio.": "A PKG entry extends beyond the archive.",
    "Il PARAM.SFO del PKG appartiene a un altro titolo.": "The PKG's PARAM.SFO belongs to a different title.",
    "Metadati PKG incompleti.": "Incomplete PKG metadata.",
    "Record dei metadati PKG fuori dai limiti.": "A PKG metadata record extends beyond its container.",
    "La tabella dei file PKG contiene una voce non valida.": "The PKG file table contains an invalid entry.",
    "Il PKG contiene due voci con lo stesso percorso.": "Two PKG entries use the same path.",
    "La dimensione estratta supera il contenuto del PKG.": "The extracted data would exceed the PKG size.",
    "Record del tipo di pacchetto PKG non valido.": "Invalid PKG content type record.",
    "Il PKG contiene un percorso ambiguo per Windows.": "Two PKG paths are indistinguishable on Windows.",
    "Scarica le patch RPCS3 oppure scegli un catalogo patch.yml locale.": "Download the RPCS3 patches or choose a local patch.yml catalogue.",
    "Il catalogo RPCS3 supera la dimensione supportata.": "The RPCS3 catalogue exceeds the supported size.",
    "Risposta RPCS3 non valida.": "Invalid response from RPCS3.",
    "Database configurazioni RPCS3 non valido.": "Invalid RPCS3 configuration database.",
    "Configurazione RPCS3 non valida per questo ID.": "Invalid RPCS3 configuration for this ID.",
    "Configurazione YAML RPCS3 non valida per questo ID.": "Invalid RPCS3 YAML configuration for this ID.",
    "Il catalogo patch deve usare il formato RPCS3 1.2.": "The patch catalogue must use RPCS3 format 1.2.",
    "Il server RPCS3 non ha restituito un catalogo patch valido.": "The RPCS3 server did not return a valid patch catalogue.",
    "L’impronta del catalogo patch RPCS3 non corrisponde.": "The RPCS3 patch catalogue checksum does not match.",
    "ID o versione PS3 non validi per le patch.": "Invalid PS3 title ID or version for patches.",
    "Le preferenze patch locali non sono valide.": "The local patch preferences are invalid.",
    "RPCS3 ha restituito un reindirizzamento non riconosciuto.": "RPCS3 returned an unrecognised redirect.",
    "Sezione Video del database RPCS3 non valida.": "Invalid Video section in the RPCS3 database.",
    "Il catalogo YAML contiene troppe sezioni annidate.": "The YAML catalogue contains too many nested sections.",
    "Database RPCS3 non raggiungibile. Puoi scegliere il file config_database.dat locale.":
        "The RPCS3 database is unreachable. You can choose a local config_database.dat file.",
    "PARAM.SFO has an invalid size": "PARAM.SFO has an invalid size.",
    "PARAM.SFO has invalid tables": "PARAM.SFO has invalid tables.",
    "PARAM.SFO entry is out of bounds": "A PARAM.SFO entry extends beyond the file.",
    "Select the folder containing PS3_DISC.SFB and PS3_GAME/USRDIR/EBOOT.BIN":
        "Select the folder containing PS3_DISC.SFB and PS3_GAME/USRDIR/EBOOT.BIN.",
    "The disc does not specify a valid PS3 title ID": "The disc does not specify a valid PS3 title ID.",
    "The installed update must contain its executable and PARAM.SFO":
        "The installed update must contain its executable and PARAM.SFO.",
    "The update must be game data for the exact disc title ID and a valid APP_VER":
        "The update must match the disc title ID and contain a valid APP_VER.",
    "Choose a new output folder outside the disc and update folders":
        "Choose a new output folder outside the disc and update folders.",
})

# Format fields carry file names, paths, setting names and numeric values.
FORMATTED = {
    "Profilo importato in {profile}.": "Imported the profile into {profile}.",
    "Salvato {name}.": "Saved {name}.",
    "Seleziona il percorso per {field}.": "Choose a path for {field}.",
    "{count} file selezionati": "Selected files: {count}",
    "Rendering nominale {size}": "Nominal rendering: {size}",
    "{title} · {serial} · versione {version}": "{title} · {serial} · version {version}",
    "ATRAC9 salvato in {path}": "Saved ATRAC9 in {path}",
    "Update {version} · titolo, archivio e manifest dell’EBOOT verificati.":
        "Update {version} · title, archive and EBOOT manifest verified.",
    "UPDATE.BIN e manifest salvati in {path}": "Saved UPDATE.BIN and its manifest in {path}",
    "Dati privati per {title} • {path}": "Private data for {title} • {path}",
    "Importo {name}…": "Importing {name}…",
    "Il PKG è per {target}. Il dump selezionato è {serial}.": "The PKG is for {target}. The selected dump is {serial}.",
    "È già presente una versione più recente ({version}).": "A newer version is already present ({version}).",
    "L’update è per {target}, il dump è {serial}.": "The update is for {target}, and the dump is {serial}.",
    "IRD per {target}, dump per {serial}.": "The IRD is for {target}, and the dump is {serial}.",
    "{title} · {count} file aggiornati nella cartella del dump.": "{title} · updated {count} files in the dump folder.",
    "Scegli una sola patch del gruppo {group}.": "Choose only one patch from group {group}.",
    "Componente mancante nell’EXE di Studio: {name}.": "Missing bundled component: {name}.",
    "{tool}: tempo di elaborazione scaduto.": "{tool}: the operation timed out.",
    "{setting}: usa true o false.": "{setting}: use true or false.",
    "{setting}: inserisci un numero intero.": "{setting}: enter an integer.",
    "{setting}: valore da {low} a {high}.": "{setting}: enter a value from {low} to {high}.",
    "{setting}: valore non riconosciuto ({value}).": "{setting}: unrecognised value ({value}).",
}


def load_language(path=None):
    try:
        with (path or PREFERENCE).open("rb") as stream:
            code = stream.read(32).decode("ascii").strip()
    except (OSError, UnicodeError):
        return DEFAULT
    return code if code in LANGUAGES else DEFAULT


@lru_cache(maxsize=1)
def catalogues():
    path = Path(__file__).with_name("assets") / "translations.json"
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def patterns():
    for template in FORMATTED:
        regex = "".join(re.escape(part) + (rf"(?P<{field}>.+?)" if field else "")
                        for part, field, _, _ in Formatter().parse(template))
        yield template, re.compile(regex)


PATTERNS = tuple(patterns())


def translated(text, language):
    if not text or language == "it-IT":
        return text
    terms = {} if language == DEFAULT else catalogues().get(language, {})
    if text in EN:
        return terms.get(text, EN[text])
    for label, separator in (("PKG importati", " · "), ("Nessuna patch per questo ID e versione.", " ("),
                             ("Nessuna impostazione grafica importabile per questo ID.", " (")):
        if text.startswith(label + separator):
            return terms.get(label, EN[label]) + text[len(label):]
    if text.startswith("Impostazioni · "):
        prefix = "Impostazioni · "
        return terms.get(prefix, EN[prefix]) + translated(text[len(prefix):], language)
    if " · " in text or "  —  " in text:
        if "  —  " in text:
            return "  —  ".join(translated(part, language) for part in text.split("  —  "))
        name, _, detail = text.partition(" · ")
        if name.casefold().endswith((".pkg", ".rap", ".edat")):
            return name + " · " + translated(detail, language)
    for template, pattern in PATTERNS:
        if match := pattern.fullmatch(text):
            values = {key: terms.get(value, EN.get(value, value)) for key, value in match.groupdict().items()}
            return terms.get(template, FORMATTED[template]).format_map(values)
    return text
