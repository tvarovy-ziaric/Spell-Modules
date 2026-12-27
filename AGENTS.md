# Pokyny pre Codex a ďalšie LLM

1. Prečítaj README.md, TEAM-MODULES.md a FX.md alebo VOICE.md. Skontroluj stav Gitu, origin a zadanie. Nové obmedzenia konzultuj s vlastníkom. Zmeny mimo zadania ponechaj kolegom.
2. Pracuj vo svojom forku Spell-Modules. Začni z aktuálneho upstream/main vo vetve fx/meno-uloha alebo voice/meno-uloha. Ak pokračuješ, zachovaj svoju vetvu. Pre nové hlavné zmeny použi fetch a merge, vyrieš konflikty, zopakuj skúšky. Nevynucuj push.
3. Uprav požadovaný profil, shader alebo Java zdroj. Zachovaj zmluvy a over, že po aktualizácii základu nevraciaš starú prácu kolegu. Zmena protokolu, fyziky či balenia potrebuje aj súvisiacu úpravu v jadre a integračný test.
4. Spusti python validate.py a python -m unittest discover -s tests. Pri hlase aj python tests/check_voice.py, ak je k dispozícii Android SDK a JAR. Výstrahu výkonu uveď v reporte. Aj pri nej zostav APK. Bez merania na telefóne nesľubuj FPS.
5. Prekontroluj diff a verejný obsah. Do commitu pridaj len súbory zadania. Keď chce vývojár APK, po commite zavolaj python fx.py apk. Odovzdaj SHA, cieľový kanál a postup skúšky. Samotný push nie je dôkazom doručenia. Ak je dostupný adresár s výsledkom, spusti python fx.py verify CESTA, odovzdaj odkaz na súbor a číslo APK. Nikdy nezverejni logy hráčov, prihlasovacie údaje alebo výstupy hry.
6. Po potvrdení terénnej skúšky otvor PR do upstream/main so zmenami, SHA, buildom, telefónom, výsledkami a rizikami. Zlúčenie schvaľuje vlastník. Neznámy prispievateľ žiada o prvé zostavenie cez PR a svoj profil v Spell.
