# Hlasový modul Spell pre Android

Hra načítava hlas cez názvy tried a metód v Jave. Pri práci na rozpoznávaní stačí tento modul a prístup k doručeniu APK. Zdrojový kód Unity nepotrebuješ. Hlas vracia pozorovania, hra rozhoduje o zoslaní kúzla.

## Prvý pokus na vlastnej vetve

1. V [SpellWords.java](voice/SpellWords.java) uprav jednu výslovnosť v `ALTERNATIVES`. Prvá položka riadka je pôvodné slovo. Táto zmena ovplyvní iba zvýrazňovanie slov. Pre rozpoznanie **celej formulky** uprav [SpellKeywords.java](voice/SpellKeywords.java), napríklad generovanie riadka v `keywordLine`. Nižší prah môže zvýšiť počet falošných zásahov.
2. Pre voliteľnú lokálnu skúšku vlož JAR opísaný nižšie do libs/ a spusti `python tests/check_voice.py` z koreňa repozitára. Potrebuješ Python 3.10+, `JAVA_HOME` smerujúce na JDK 17 a `ANDROID_SDK_ROOT` alebo `ANDROID_HOME` s Android SDK Platform 36 a Build Tools 36.0.0. Ďalšie balíky Pythonu netreba.
3. Test overí SHA-256 knižnice, skompiluje `voice/` pomocou `javac`, cez `javap` skontroluje 10 podpisov a pomocou D8 vytvorí dočasný DEX pre API 25+. Test nevyžaduje telefón ani Unity a nevyrába APK.
4. V testovacom APK svojej vetvy skús rovnaké formulky aj bežnú reč pred a po zmene. Zvlášť sleduj správne zvýraznené slová, správne zoslania, vynechané a falošné zásahy. Over zamietnutie povolenia, návrat z pozadia a ukončenie mikrofónu. Na rovnakom telefóne porovnaj odozvu a čas snímky v tréningu aj dueli. Do PR uveď zariadenie, verziu APK a výsledky. Zvuk z duelu neukladaj ani neposielaj.

## Rozhranie, ktoré používa binárna hra

V balíku `site.arnavigator.spell` zachovaj verejné triedy s verejným bezparametrovým konštruktorom a nasledujúcimi verejnými inštančnými metódami. Ak zapneš minimalizáciu, ochráň triedy aj podpisy pred premenovaním a odstránením.

| Trieda | Metódy volané cez JNI |
|---|---|
| [SherpaVoice](voice/SherpaVoice.java) | `void start(Activity, String, float[])`, `void start(Activity, String, float[], String)`, `String poll()`, `float level()`, `void stop()` |
| [LocalVoice](voice/LocalVoice.java) | `void start(Activity)`, `String poll()`, `void stop()` |

Pri odovzdanom slovníku hra volá `SherpaVoice.start(activity, words, thresholds, tokens)`. V `words` je na každom riadku jedna prijímaná fráza, oddeľovač je `\n`. Každej patrí na rovnakom indexe akustický prah väčší ako 0 a najviac 1. `tokens` je samostatný zoznam slov po riadkoch pre voliteľné zvýrazňovanie. Kratší variant `start` pracuje bez zvýrazňovania. Bez slovníka hra volá `LocalVoice`, ktorý využíva lokálne rozpoznávanie v Androide od API 31, ak je dostupné.

### Čo vracia poll()

Volanie vráti hneď jednu udalosť alebo `null`, ak je front prázdny. V jednom cykle hra prečíta najviac 16 udalostí. Pri rozpoznaní alternatívnej výslovnosti vždy vráť pôvodný názov zo slovníka.

| Výsledok | Význam |
|---|---|
| `listening`, `begin` | Mikrofón pripravený, začiatok reči |
| `word:ignis` | Zvýrazni jedno slovo |
| `partial:0.8:ignis` | Priebežná hypotéza |
| `final:1:ignis orbis` | Ukončená fráza, skóre v rozsahu 0 až 1 s desatinnou bodkou |
| `pulse` | Krátky zvukový impulz |
| `error:model`, `error:3`, `error:9`, `error:offline` | Problém s modelom, mikrofónom, oprávnením alebo nedostupná služba |

## Ako vymeniť rozpoznávač

Najmenší zásah je ponechať nahrávanie v `SherpaVoice` a zameniť dekodér v `SpellKeywords`. Metóda `accept(float[])` dostáva mono PCM normalizované približne na −1 až 1, po 640 vzorkách pri 16 kHz (40 ms). Vráť index frázy alebo −1. Vstupný buffer sa používa opakovane. Rozpoznávanie samostatných slov má vlastnú inštanciu dekodéra a nižšiu prioritu. `nextSample()` vynuluje jej stav po preskočení snímok. V `close()` uvoľni zdroje.

Ak používaš vlastný zber zvuku, vymeň vnútro `SherpaVoice`. Zachovaj oba varianty `start`, presuň inicializáciu a výpočty na pracovné vlákno a uprednostni celé frázy pred zvýraznením. `level()` vracia poslednú efektívnu amplitúdu v rozsahu 0 až 1, pri zastavení alebo po 125 ms bez vzorky nulu. Používajú ju blesky. V `poll()` ani `level()` nevytváraj objekty pri nečinnosti. `stop()` musí dať pokyn na uvoľnenie mikrofónu bez čakania na hlavnom vlákne. Pri obnovení dostaneš novú inštanciu.

Nová natívna knižnica, model alebo oprávnenie vyžaduje aj úpravu balenia aplikácie. Predvolená verzia používa `lib/arm64-v8a/libsherpa-onnx-jni.so` a v `assets/spell-kws/` súbory `encoder.onnx`, `decoder.onnx`, `joiner.onnx`, `tokens.txt`, `scores.txt` a `aliases.txt`. APK má obsahovať každú triedu iba raz. Ak základ už obsahuje `com.k2fsa.sherpa.onnx`, JAR pridaj iba na kompiláciu.

## Závislosti

Na lokálny test je potrebný `libs/sherpa-onnx-jvm-2.0.4.jar` od [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx/releases/tag/v2.0.4). Kontrolný súčet je v tests/check_voice.py. Pri zostavení u vlastníka je knižnica už pripravená.
